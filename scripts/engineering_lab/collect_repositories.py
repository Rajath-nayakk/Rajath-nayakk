"""
Repository Intelligence Engine for RAJATH / ENGINEERING LAB.

Collects verified metadata across all public GitHub repositories for Rajath-nayakk:
  - Profile summary, repo visibility, fork status, default branch, license, timestamps
  - Language byte breakdown (/languages endpoint)
  - README presence, docs directory, CI workflows (.github/workflows), tests, releases
  - Retry/backoff + rate-limit header awareness + snapshot preservation on API errors
"""

from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests
from bs4 import BeautifulSoup

from . import DATA_DIR, USERNAME, ensure_lab_dirs

BASE_URL = "https://api.github.com"
REPO_CACHE_PATH = DATA_DIR / "repositories.json"


def github_session() -> requests.Session:
    session = requests.Session()
    session.headers.update({
        "Accept": "application/vnd.github+json",
        "User-Agent": "RN-Engineering-Lab",
    })
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        session.headers["Authorization"] = f"Bearer {token}"
    return session


def _get_json(session: requests.Session, url: str, params: dict[str, Any] | None = None, retries: int = 3) -> tuple[int, Any]:
    for attempt in range(retries):
        try:
            resp = session.get(url, params=params, timeout=25)
            rem = resp.headers.get("X-RateLimit-Remaining")
            if resp.status_code == 403 and rem == "0":
                return resp.status_code, {"rate_limited": True, "reset": resp.headers.get("X-RateLimit-Reset")}
            if resp.status_code >= 500 and attempt < retries - 1:
                time.sleep(1.2 * (attempt + 1))
                continue
            if resp.status_code == 200:
                return 200, resp.json()
            return resp.status_code, None
        except requests.RequestException:
            if attempt < retries - 1:
                time.sleep(1.0 * (attempt + 1))
                continue
            return 0, None
    return 0, None


def _scrape_html_repos_fallback() -> list[dict[str, Any]]:
    repos: list[dict[str, Any]] = []
    for page in (1, 2, 3):
        try:
            r = requests.get(f"https://github.com/{USERNAME}?page={page}&tab=repositories", timeout=20)
            if r.status_code != 200:
                break
            soup = BeautifulSoup(r.text, "html.parser")
            items = soup.select("#user-repositories-list li")
            if not items:
                break
            for li in items:
                a = li.select_one('a[itemprop="name codeRepository"]')
                if not a:
                    continue
                name = a.get_text(strip=True)
                desc_el = li.select_one('p[itemprop="description"]')
                lang_el = li.select_one('span[itemprop="programmingLanguage"]')
                star_el = li.select_one('a[href$="/stargazers"]')
                fork_el = li.select_one('a[href$="/forks"]')
                time_el = li.select_one("relative-time")
                repos.append({
                    "name": name,
                    "full_name": f"{USERNAME}/{name}",
                    "html_url": f"https://github.com{a['href']}",
                    "description": desc_el.get_text(" ", strip=True) if desc_el else "",
                    "primary_language": lang_el.get_text(strip=True) if lang_el else None,
                    "languages_bytes": {},
                    "default_branch": "main",
                    "private": False,
                    "fork": "Forked from" in li.get_text(),
                    "created_at": "",
                    "updated_at": time_el.get("datetime", "") if time_el else "",
                    "pushed_at": time_el.get("datetime", "") if time_el else "",
                    "license": None,
                    "homepage": "",
                    "topics": [],
                    "stargazers_count": int(star_el.get_text(strip=True).replace(",", "")) if star_el else 0,
                    "forks_count": int(fork_el.get_text(strip=True).replace(",", "")) if fork_el else 0,
                    "size_kb": 0,
                })
        except Exception:
            break
    return repos


def collect_repositories(enrich_deep: bool = True) -> dict[str, Any]:
    """Fetch public repositories with full metadata, keeping last valid snapshot on failure."""
    ensure_lab_dirs()
    session = github_session()

    st_user, user_json = _get_json(session, f"{BASE_URL}/users/{USERNAME}")
    raw_repos: list[dict[str, Any]] = []
    api_ok = False
    page = 1
    while True:
        st, batch = _get_json(session, f"{BASE_URL}/users/{USERNAME}/repos", params={"per_page": 100, "page": page, "type": "owner"})
        if st != 200 or not isinstance(batch, list):
            break
        if not batch:
            api_ok = True
            break
        raw_repos.extend([r for r in batch if not r.get("private", False)])
        api_ok = True
        if len(batch) < 100:
            break
        page += 1

    if not api_ok or not raw_repos:
        # Preserve previous valid snapshot if network/rate-limit unavailable and cache exists
        if REPO_CACHE_PATH.exists():
            cached = json.loads(REPO_CACHE_PATH.read_text(encoding="utf-8"))
            if cached.get("repositories"):
                print("[REPO-INTEL] API rate-limited/unavailable; preserved existing snapshot.")
                return cached
        fallback = _scrape_html_repos_fallback()
        if fallback:
            payload = {
                "collected_at": datetime.now(timezone.utc).isoformat(),
                "source": "github_html_fallback",
                "username": USERNAME,
                "user": user_json or {"login": USERNAME, "name": "Rajath Nayak"},
                "repositories": fallback,
            }
            REPO_CACHE_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")
            print(f"[REPO-INTEL] Collected {len(fallback)} repos via HTML fallback.")
            return payload
        raise RuntimeError("Unable to collect repositories and no valid cache exists.")

    enriched: list[dict[str, Any]] = []
    # Check remaining unauthenticated budget before firing per-repo calls
    _, rate_json = _get_json(session, f"{BASE_URL}/rate_limit")
    core_rem = int((rate_json or {}).get("resources", {}).get("core", {}).get("remaining", 0))
    allow_deep = enrich_deep and core_rem >= max(20, len(raw_repos) * 2)

    priority_names = {
        "mini-redis-java", "cyber", "nova-browser", "solasafe",
        "Bhuvirakshan", "Mechverse", "Task-Management-Application",
        "Personal-Portfolio-Website", "Rajath-nayakk", "HackHub",
    }

    for rp in raw_repos:
        name = rp["name"]
        owner_repo = rp["full_name"]
        langs: dict[str, int] = {}
        has_readme = False
        has_docs = False
        has_tests = False
        ci_workflows: list[str] = []
        releases: list[dict[str, Any]] = []
        root_entries: list[str] = []

        do_deep = allow_deep or (name in priority_names and core_rem > 8)
        if do_deep:
            st_l, lj = _get_json(session, f"{BASE_URL}/repos/{owner_repo}/languages")
            if st_l == 200 and isinstance(lj, dict):
                langs = {str(k): int(v) for k, v in lj.items()}
                core_rem = max(0, core_rem - 1)

            st_c, cj = _get_json(session, f"{BASE_URL}/repos/{owner_repo}/contents")
            if st_c == 200 and isinstance(cj, list):
                root_entries = [str(item.get("name", "")) for item in cj]
                lower_names = {x.lower() for x in root_entries}
                has_readme = any(x.startswith("readme") for x in lower_names)
                has_docs = any(x in lower_names for x in ("docs", "documentation", "architecture.md", "documentation.md"))
                has_tests = any(x in lower_names for x in ("tests", "test", "__tests__", "spec", "vitest.config.ts", "jest.config.js"))
                core_rem = max(0, core_rem - 1)

            if ".github" in root_entries and core_rem > 5:
                st_w, wj = _get_json(session, f"{BASE_URL}/repos/{owner_repo}/contents/.github/workflows")
                if st_w == 200 and isinstance(wj, list):
                    ci_workflows = [str(x.get("name", "")) for x in wj]
                core_rem = max(0, core_rem - 1)

            if name in priority_names and core_rem > 5:
                st_rel, relj = _get_json(session, f"{BASE_URL}/repos/{owner_repo}/releases", params={"per_page": 5})
                if st_rel == 200 and isinstance(relj, list):
                    releases = [{"tag": r.get("tag_name"), "name": r.get("name"), "published_at": r.get("published_at")} for r in relj]
                core_rem = max(0, core_rem - 1)

        enriched.append({
            "name": name,
            "full_name": owner_repo,
            "html_url": rp["html_url"],
            "description": rp.get("description") or "",
            "primary_language": rp.get("language"),
            "languages_bytes": langs,
            "default_branch": rp.get("default_branch", "main"),
            "private": bool(rp.get("private", False)),
            "fork": bool(rp.get("fork", False)),
            "created_at": rp.get("created_at", ""),
            "updated_at": rp.get("updated_at", ""),
            "pushed_at": rp.get("pushed_at", ""),
            "license": (rp.get("license") or {}).get("spdx_id") if rp.get("license") else None,
            "homepage": rp.get("homepage") or "",
            "topics": rp.get("topics") or [],
            "stargazers_count": int(rp.get("stargazers_count", 0)),
            "forks_count": int(rp.get("forks_count", 0)),
            "size_kb": int(rp.get("size", 0)),
            "has_readme": has_readme,
            "has_docs": has_docs,
            "has_tests": has_tests,
            "ci_workflows": ci_workflows,
            "releases": releases,
            "root_entries": root_entries,
        })

    # Aggregate verified language bytes across non-fork repositories + documented team project 'cyber'
    total_lang_bytes: dict[str, int] = {}
    for rp in enriched:
        if not rp["fork"] or rp["name"] == "cyber":
            for lang, bcount in rp["languages_bytes"].items():
                total_lang_bytes[lang] = total_lang_bytes.get(lang, 0) + int(bcount)

    payload = {
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "source": "github_rest_api",
        "username": USERNAME,
        "user": {
            "login": (user_json or {}).get("login", USERNAME),
            "name": (user_json or {}).get("name") or "Rajath Nayak",
            "bio": (user_json or {}).get("bio") or "",
            "blog": (user_json or {}).get("blog") or "",
            "location": (user_json or {}).get("location") or "",
            "public_repos": int((user_json or {}).get("public_repos", len(enriched))),
            "followers": int((user_json or {}).get("followers", 0)),
            "following": int((user_json or {}).get("following", 0)),
            "created_at": (user_json or {}).get("created_at", ""),
        },
        "summary": {
            "total_public_repos": len(enriched),
            "original_repos": sum(1 for r in enriched if not r["fork"]),
            "forked_repos": sum(1 for r in enriched if r["fork"]),
            "total_stars": sum(r["stargazers_count"] for r in enriched),
            "languages_bytes_original": dict(sorted(total_lang_bytes.items(), key=lambda kv: kv[1], reverse=True)),
        },
        "repositories": sorted(enriched, key=lambda r: r.get("pushed_at", ""), reverse=True),
    }

    REPO_CACHE_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"[REPO-INTEL] Saved {len(enriched)} verified public repos -> {REPO_CACHE_PATH.name} (deep={allow_deep}, rem={core_rem})")
    return payload


if __name__ == "__main__":
    collect_repositories(enrich_deep=True)
