"""
Verified GitHub Contribution Calendar Collector for RAJATH / ENGINEERING LAB.

Uses the GitHub GraphQL ContributionCalendar query when GITHUB_TOKEN is present,
and automatically falls back to GitHub's official public contributions calendar HTML
(without fabrication) when running unauthenticated. Preserves the last valid snapshot
on transient network failures.
"""

from __future__ import annotations

import json
import os
import re
from datetime import datetime, timedelta, timezone
from typing import Any

import requests
from bs4 import BeautifulSoup

from . import DATA_DIR, USERNAME, ensure_lab_dirs

CONTRIB_CACHE_PATH = DATA_DIR / "contributions.json"

GRAPHQL_QUERY = """
query ContributionCalendar($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
            color
          }
        }
      }
    }
  }
}
"""


def _collect_via_graphql(token: str) -> dict[str, Any] | None:
    now = datetime.now(timezone.utc)
    frm = (now - timedelta(days=365)).strftime("%Y-%m-%dT00:00:00Z")
    to = now.strftime("%Y-%m-%dT23:59:59Z")
    resp = requests.post(
        "https://api.github.com/graphql",
        headers={
            "Authorization": f"Bearer {token}",
            "User-Agent": "RN-Engineering-Lab",
            "Content-Type": "application/json",
        },
        json={"query": GRAPHQL_QUERY, "variables": {"login": USERNAME, "from": frm, "to": to}},
        timeout=25,
    )
    if resp.status_code != 200:
        return None
    body = resp.json()
    cal = (
        body.get("data", {})
        .get("user", {})
        .get("contributionsCollection", {})
        .get("contributionCalendar")
    )
    if not cal:
        return None

    days: list[dict[str, Any]] = []
    weeks_out: list[list[dict[str, Any]]] = []
    for w_idx, wk in enumerate(cal.get("weeks", [])):
        wk_days = []
        for d in wk.get("contributionDays", []):
            rec = {
                "date": d["date"],
                "count": int(d["contributionCount"]),
                "color": d.get("color", ""),
                "week": w_idx,
            }
            days.append(rec)
            wk_days.append(rec)
        weeks_out.append(wk_days)

    return {
        "source": "github_graphql",
        "total_contributions": int(cal.get("totalContributions", sum(d["count"] for d in days))),
        "days": days,
        "weeks": weeks_out,
    }


def _collect_via_public_html() -> dict[str, Any] | None:
    resp = requests.get(
        f"https://github.com/users/{USERNAME}/contributions",
        headers={"User-Agent": "RN-Engineering-Lab"},
        timeout=25,
    )
    if resp.status_code != 200:
        return None
    soup = BeautifulSoup(resp.text, "html.parser")
    total = 0
    h2 = soup.find("h2", id="js-contribution-activity-description")
    if h2:
        m = re.search(r"([\d,]+)\s+contributions?", h2.get_text(" ", strip=True))
        if m:
            total = int(m.group(1).replace(",", ""))

    tips: dict[str, int] = {}
    for tt in soup.find_all("tool-tip"):
        fid = tt.get("for")
        txt = tt.get_text(" ", strip=True)
        if fid:
            if txt.startswith("No "):
                tips[fid] = 0
            else:
                mc = re.search(r"(\d+)\s+contribution", txt)
                tips[fid] = int(mc.group(1)) if mc else 0

    days_by_week: dict[int, list[dict[str, Any]]] = {}
    days: list[dict[str, Any]] = []
    for td in soup.find_all("td", class_="ContributionCalendar-day"):
        date = td.get("data-date")
        if not date:
            continue
        cid = td.get("id", "")
        wk = int(td.get("data-ix", 0))
        rec = {
            "date": date,
            "count": tips.get(cid, 0),
            "level": int(td.get("data-level", 0)),
            "week": wk,
        }
        days.append(rec)
        days_by_week.setdefault(wk, []).append(rec)

    if not days:
        return None
    days.sort(key=lambda d: d["date"])
    weeks_out = [sorted(days_by_week[k], key=lambda d: d["date"]) for k in sorted(days_by_week)]
    return {
        "source": "github_public_contributions_html",
        "total_contributions": total or sum(d["count"] for d in days),
        "days": days,
        "weeks": weeks_out,
    }


def collect_contributions() -> dict[str, Any]:
    """Collect real GitHub contribution calendar and persist snapshot JSON."""
    ensure_lab_dirs()
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    raw = _collect_via_graphql(token) if token else None
    if raw is None:
        raw = _collect_via_public_html()

    if raw is None:
        if CONTRIB_CACHE_PATH.exists():
            cached = json.loads(CONTRIB_CACHE_PATH.read_text(encoding="utf-8"))
            if cached.get("days"):
                print("[CONTRIB] Collection failed; preserved last valid snapshot.")
                return cached
        raise RuntimeError("Unable to collect contribution calendar and no snapshot exists.")

    days = raw["days"]
    counts = [d["count"] for d in days]
    max_day = max(days, key=lambda d: d["count"], default={"date": "", "count": 0})
    active_days = sum(1 for c in counts if c > 0)

    longest_streak = 0
    cur_run = 0
    for c in counts:
        if c > 0:
            cur_run += 1
            longest_streak = max(longest_streak, cur_run)
        else:
            cur_run = 0

    payload = {
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "username": USERNAME,
        "source": raw["source"],
        "start_date": days[0]["date"] if days else "",
        "end_date": days[-1]["date"] if days else "",
        "total_contributions": int(raw["total_contributions"]),
        "active_days": active_days,
        "total_days": len(days),
        "max_single_day": {"date": max_day["date"], "count": int(max_day["count"])},
        "longest_streak_days": longest_streak,
        "weeks": raw["weeks"],
        "days": days,
    }

    CONTRIB_CACHE_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(
        f"[CONTRIB] Saved {payload['total_contributions']} contributions across "
        f"{payload['start_date']}..{payload['end_date']} ({payload['source']}) -> {CONTRIB_CACHE_PATH.name}"
    )
    return payload


if __name__ == "__main__":
    collect_contributions()
