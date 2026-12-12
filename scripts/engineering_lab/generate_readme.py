"""
README.md & ARCHITECTURE.md Generator for RAJATH / ENGINEERING LAB.

Creates a focused, editorial, dual-theme GitHub profile combining restrained
numbered sections (`01 / Selected engineering work` .. `07 / Connect`) with
real executed tests, live Vercel demonstrations, architecture diagrams,
Contribution City, Engineering Knowledge Graph, and live activity metrics.
"""

from __future__ import annotations

import json
from pathlib import Path

from . import DATA_DIR, ROOT_DIR
from .collect_contributions import CONTRIB_CACHE_PATH
from .collect_repositories import REPO_CACHE_PATH


def _picture(dark_path: str, light_path: str, fallback_path: str, alt: str, width: str = "100%") -> str:
    return (
        f'<picture>\n'
        f'  <source media="(prefers-color-scheme: dark)" srcset="{dark_path}">\n'
        f'  <source media="(prefers-color-scheme: light)" srcset="{light_path}">\n'
        f'  <img src="{fallback_path}" alt="{alt}" width="{width}">\n'
        f'</picture>'
    )


def generate_readme_and_docs() -> tuple[Path, Path]:
    evidence = json.loads((DATA_DIR / "project-evidence.json").read_text(encoding="utf-8"))
    repos_doc = json.loads(REPO_CACHE_PATH.read_text(encoding="utf-8"))
    contrib_doc = json.loads(CONTRIB_CACHE_PATH.read_text(encoding="utf-8"))

    ident = evidence["verified_identity"]
    total_repos = repos_doc["summary"]["total_public_repos"]
    orig_repos = repos_doc["summary"]["original_repos"]
    fork_repos = repos_doc["summary"]["forked_repos"]
    total_contrib = contrib_doc["total_contributions"]
    c_start = contrib_doc["start_date"]
    c_end = contrib_doc["end_date"]

    hero_pic = _picture(
        "assets/engineering-lab/hero/hero-global-identity-dark.gif",
        "assets/engineering-lab/hero/hero-global-identity-light.gif",
        "assets/engineering-lab/hero/hero-global-identity-light.png",
        "Rajath Nayak — Global Engineering Identity Profile",
    )
    motion_pic = _picture(
        "assets/engineering-lab/architecture/systems-in-motion-dark.gif",
        "assets/engineering-lab/architecture/systems-in-motion-light.gif",
        "assets/engineering-lab/architecture/systems-in-motion-dark.png",
        "Systems in Motion — Request Parsing, Integrity Chains, Privacy Isolation & Pre-Signing Simulation",
    )
    city_pic = _picture(
        "assets/engineering-lab/contributions/contribution-city-dark.svg",
        "assets/engineering-lab/contributions/contribution-city-light.svg",
        "assets/engineering-lab/contributions/contribution-city-light.svg",
        "Activity Contribution City — Logarithmic Isometric Contribution Skyline",
    )
    graph_pic = _picture(
        "assets/engineering-lab/knowledge/knowledge-graph-dark.svg",
        "assets/engineering-lab/knowledge/knowledge-graph-light.svg",
        "assets/engineering-lab/knowledge/knowledge-graph-light.svg",
        "Engineering Knowledge Graph — Stack to Verified Projects and Domains",
    )
    act_pic = _picture(
        "assets/engineering-lab/analytics/activity-dark.svg",
        "assets/engineering-lab/analytics/activity-light.svg",
        "assets/engineering-lab/analytics/activity-light.svg",
        "Verified GitHub Engineering Activity Dashboard",
    )
    tl_pic = _picture(
        "assets/engineering-lab/analytics/timeline-dark.svg",
        "assets/engineering-lab/analytics/timeline-light.svg",
        "assets/engineering-lab/analytics/timeline-light.svg",
        "Chronological Engineering Timeline",
    )

    mredis_arch = _picture(
        "assets/engineering-lab/projects/miniredis-arch-dark.svg",
        "assets/engineering-lab/projects/miniredis-arch-light.svg",
        "assets/engineering-lab/projects/miniredis-arch-light.svg",
        "MiniRedis Java Architecture",
    )
    cyber_arch = _picture(
        "assets/engineering-lab/projects/cyberfusion-arch-dark.svg",
        "assets/engineering-lab/projects/cyberfusion-arch-light.svg",
        "assets/engineering-lab/projects/cyberfusion-arch-light.svg",
        "CyberFusion Architecture",
    )
    nova_arch = _picture(
        "assets/engineering-lab/projects/novabrowser-arch-dark.svg",
        "assets/engineering-lab/projects/novabrowser-arch-light.svg",
        "assets/engineering-lab/projects/novabrowser-arch-light.svg",
        "NOVA Browser Architecture",
    )
    sol_arch = _picture(
        "assets/engineering-lab/projects/solsafe-arch-dark.svg",
        "assets/engineering-lab/projects/solsafe-arch-light.svg",
        "assets/engineering-lab/projects/solsafe-arch-light.svg",
        "SolSafe Pre-Signing Devnet Pipeline",
    )

    readme_md = f'''<div align="center">
  {hero_pic}
  <br/>
  <sub>
    <strong>RN / ENGINEERING LAB</strong> &middot;
    <a href="assets/engineering-lab/hero/hero-global-identity-dark.png">Static Dark</a> &middot;
    <a href="assets/engineering-lab/hero/hero-global-identity-light.png">Static Light</a> &middot;
    <a href="ARCHITECTURE.md">Lab Architecture</a>
  </sub>
</div>

# Rajath Nayak

Computer Science Engineering undergraduate at **Sahyadri College of Engineering and Management, Mangaluru**. I explore database internals, applied AI, security architecture, and full-stack software systems.

[Portfolio]({ident['portfolio']}) &middot; [LinkedIn]({ident['linkedin']}) &middot; [LeetCode]({ident['leetcode']}) &middot; [Email](mailto:{ident['email']})

---

## 01 / Selected engineering work

<sub>Projects below link directly to public source code, documentation, and live deployments. Architecture diagrams illustrate verified system pipelines.</sub>

### MiniRedis Java
Educational Redis-inspired in-memory database built in **Java 21** from standard JDK primitives (not affiliated with Redis Ltd.). Implements streaming RESP2 protocol parsing, TCP worker pools, concurrent storage, passive/scheduled TTL eviction, AOF persistence with crash replay, `MULTI`/`EXEC` transactions, and `AUTH`. Local `./mvnw test` passed **82 / 82** JUnit 5 tests (`commit ca11692`, MIT).

<div align="center">
  {mredis_arch}
</div>

`Flow:` Redis CLI &rarr; TCP Server &rarr; RESP2 Parser &rarr; Dispatcher &rarr; Memory / TTL / AOF

[Source and documentation](https://github.com/Rajath-nayakk/mini-redis-java)

<details>
<summary>Reproduced 127.0.0.1 TCP RESP2 execution &amp; JUnit 5 run</summary>
<br/>
<div align="center">
  <img src="assets/engineering-lab/projects/miniredis-cli-demo.png" alt="Verified live MiniRedis Java execution output" width="100%" />
</div>
</details>

### CyberFusion
Collaborative team project (forked from [`Pavan-2005-K/cyber`](https://github.com/Pavan-2005-K/cyber)) pairing React + TypeScript with FastAPI and Supabase PostgreSQL for digital evidence management, SHA-256 + Ed25519 integrity checkpoints, ML threat analyzers, and audit reporting.

<div align="center">
  {cyber_arch}
</div>

`Flow:` Evidence Input &rarr; Case Management &rarr; Integrity Chain (SHA-256 + Ed25519) &rarr; Analysis Modules &rarr; Audit Report

[Repository](https://github.com/Rajath-nayakk/cyber) &middot; [Live deployment](https://cyber-eight-mauve.vercel.app)

### NOVA Browser
Original Electron + React 19 + TypeScript desktop browser focused on local request filtering (`@ghostery/adblocker`), offline threat lookup (`threats.json`), volatile RAM incognito partitions, AES-256-GCM encrypted vault, and optional Tor SOCKS5 routing with explicit non-anonymity disclosures ([`PRIVACY.md`](https://github.com/Rajath-nayakk/nova-browser/blob/main/PRIVACY.md)).

<div align="center">
  {nova_arch}
</div>

`Flow:` Browser UI &rarr; Electron Main &rarr; Session Isolation / Request Filtering / Threat Check / AES-256-GCM Vault

[Source and documentation](https://github.com/Rajath-nayakk/nova-browser)

### SolSafe
Original Next.js 15 / TypeScript **Solana Devnet** assistant that compiles natural-language prompts into `VersionedTransaction` payloads, runs pre-flight Devnet RPC simulation, audits deterministic risk rules (drainers, rent reserve, Token-2022 hooks), and renders plain-English explanations before wallet confirmation.

<div align="center">
  {sol_arch}
</div>

`Flow:` Intent &rarr; Tx Builder &rarr; Devnet Simulation &rarr; Deterministic Risk Engine &rarr; Plain-English Confirmation Gate

[Source and documentation](https://github.com/Rajath-nayakk/solasafe) &middot; [Live Devnet demo](https://solsafe-rajath-creates-projects.vercel.app)

---

## 02 / Systems in motion

<sub>Signal propagation across four implemented project architectures: MiniRedis Java, CyberFusion, NOVA Browser, and SolSafe.</sub>

<div align="center">
  {motion_pic}
</div>

---

## 03 / Project demonstrations & more work

<table>
  <tr>
    <td width="50%" align="center">
      <a href="https://github.com/Rajath-nayakk/mini-redis-java">
        <img src="assets/engineering-lab/projects/miniredis-cli-demo.png" alt="MiniRedis Java reproduced JUnit 82/82 and TCP RESP2 output" width="100%" />
      </a>
      <br/><sub><strong>MiniRedis Java</strong> &mdash; Reproduced JUnit 5 (82/82) &amp; TCP RESP2 session</sub>
    </td>
    <td width="50%" align="center">
      <a href="https://cyber-eight-mauve.vercel.app">
        <img src="assets/engineering-lab/projects/cyberfusion-live.png" alt="CyberFusion live investigation portal screenshot" width="100%" />
      </a>
      <br/><sub><strong>CyberFusion (Team)</strong> &mdash; Live Vercel workspace</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <a href="https://solsafe-rajath-creates-projects.vercel.app">
        <img src="assets/engineering-lab/projects/solsafe-live.png" alt="SolSafe Devnet pre-signing assistant screenshot" width="100%" />
      </a>
      <br/><sub><strong>SolSafe (Devnet)</strong> &mdash; Pre-signing simulation UI</sub>
    </td>
    <td width="50%" align="center">
      <a href="https://hackhub-rosy.vercel.app">
        <img src="assets/engineering-lab/projects/hackhub-live.png" alt="HackHub live discovery UI screenshot" width="100%" />
      </a>
      <br/><sub><strong>HackHub</strong> &mdash; Hackathon discovery platform</sub>
    </td>
  </tr>
</table>

- **[BadgeForge](https://github.com/Rajath-nayakk/BadgeForge)** &mdash; Find open issues, check how easy it is to contribute to a repository, and estimate progress toward GitHub achievements. [Ask a question](https://github.com/Rajath-nayakk/BadgeForge/discussions/categories/q-a)
- **[Bhuvirakshan](https://github.com/Rajath-nayakk/Bhuvirakshan)** &mdash; Geospatial AI conservation prototype combining Siamese U-Net change detection, acoustic events, risk fusion, and FastAPI/Leaflet APIs (8 pytest modules).
- **[TaskBuddy](https://github.com/Rajath-nayakk/Task-Management-Application)** ([Live](https://frontend-ten-ashen-s5jgsdkqkc.vercel.app)) &mdash; Real-time task orchestration platform built with React, Express, and Socket.IO.
- **[Personal Portfolio](https://github.com/Rajath-nayakk/rajath-portfolio)** ([Live](https://rajath-portfolio-ashen.vercel.app)) &mdash; Companion Next.js developer showcase with scroll motion and editorial typography.
- **[Mechverse](https://github.com/Rajath-nayakk/Mechverse)** &mdash; Automotive engineering and diagnostics simulation repository.

<details>
<summary>Additional live captures: TaskBuddy &amp; Personal Portfolio</summary>
<br/>
<table>
  <tr>
    <td width="50%" align="center">
      <a href="https://frontend-ten-ashen-s5jgsdkqkc.vercel.app">
        <img src="assets/engineering-lab/projects/taskbuddy-live.png" alt="TaskBuddy live screenshot" width="100%" />
      </a>
      <br/><sub><strong>TaskBuddy</strong> &mdash; Live workspace</sub>
    </td>
    <td width="50%" align="center">
      <a href="https://rajath-portfolio-ashen.vercel.app">
        <img src="assets/engineering-lab/projects/portfolio-live.png" alt="Personal Portfolio live screenshot" width="100%" />
      </a>
      <br/><sub><strong>Personal Portfolio</strong> &mdash; Companion web showcase</sub>
    </td>
  </tr>
</table>
</details>

---

## 04 / Engineering toolkit

<div align="center">
  {graph_pic}
</div>

<details>
<summary>Additional tools, manifests &amp; verification records</summary>
<br/>

- **Languages:** Java 21, Python, TypeScript, JavaScript, C, C++, SQL
- **Infrastructure &amp; AI:** FastAPI, Express, Node.js, PostgreSQL (Supabase), SQLite, PyTorch, Zod, Docker, GitHub Actions
- **Verification records:** `mini-redis-java` (`ca11692`, MIT) passed **82 / 82** JUnit 5 tests locally; `nova-browser` (`a63c981`, MIT) includes Vitest unit/security specs &amp; CI; `solasafe` (`00b0129`, MIT) &amp; `cyber` (`d608798`, team fork) deployed live and checked HTTP 200.

</details>

---

## 05 / Engineering activity & Contribution City

<div align="center">
  {act_pic}
</div>

<br/>

<div align="center">
  {city_pic}
</div>

<sub>Snapshot across <strong>{total_repos}</strong> public repositories ({orig_repos} original, {fork_repos} forked) and <strong>{total_contrib:,}</strong> contributions ({c_start} &ndash; {c_end}). Contribution counts cover multiple types of GitHub activity and are not commit counts or measures of skill.</sub>

---

## 06 / Engineering notes & timeline

<div align="center">
  {tl_pic}
</div>

- [MiniRedis Java Architecture](https://github.com/Rajath-nayakk/mini-redis-java/blob/main/docs/ARCHITECTURE.md) &amp; [RESP2 Protocol](https://github.com/Rajath-nayakk/mini-redis-java/blob/main/docs/RESP_PROTOCOL.md)
- [NOVA Browser Privacy &amp; Threat Boundaries](https://github.com/Rajath-nayakk/nova-browser/blob/main/PRIVACY.md)
- [SolSafe Devnet Security Rules](https://github.com/Rajath-nayakk/solasafe/blob/main/README.md)
- [How this Engineering Lab profile is generated](ARCHITECTURE.md)

---

## 07 / Connect

[GitHub](https://github.com/Rajath-nayakk) &middot; [LinkedIn]({ident['linkedin']}) &middot; [Portfolio]({ident['portfolio']}) &middot; [LeetCode]({ident['leetcode']}) &middot; [Instagram]({ident['instagram']}) &middot; [Discord]({ident['discord']}) &middot; [Email](mailto:{ident['email']})

<sub>Learning by building. Improving by testing.</sub>
'''

    arch_md = '''# RAJATH / ENGINEERING LAB — System Architecture

Automated data-collection, vector diagram generation, single-play hero synthesis, and quality-gate verification pipeline for **github.com/Rajath-nayakk**.

## Repository Structure

```text
data/engineering-lab/
  ├── repositories.json        # Live GitHub REST repository metadata & language bytes
  ├── contributions.json       # Verified GitHub contribution calendar (GraphQL / HTML fallback)
  └── project-evidence.json    # Executed test counts, live deployment URLs & verified screenshots

scripts/
  ├── generate_global_identity_hero.py # Dual-theme single-play Global Identity Hero GIFs & PNGs
scripts/engineering_lab/
  ├── collect_repositories.py  # Rate-limit-aware GitHub REST + snapshot-preserving collector
  ├── collect_contributions.py # GraphQL ContributionCalendar + public HTML fallback collector
  ├── validate_project_data.py # Schema validation & reproduced MiniRedis CLI evidence image
  ├── generate_hero.py         # Dual-theme single-play RN silicon core GIFs & PNGs
  ├── generate_projects.py     # Dual-theme flagship architecture SVGs
  ├── generate_architecture.py # Systems in Motion signal-flow GIFs & PNGs
  ├── generate_contribution_city.py # Logarithmic isometric Contribution City SVGs with month axis
  ├── generate_knowledge_graph.py   # Manifest-verified stack->repo->domain graph SVGs
  ├── generate_analytics.py    # Live engineering activity & chronological timeline SVGs
  ├── generate_readme.py       # Dual-theme README.md & ARCHITECTURE.md generator
  └── validate_profile.py      # XML, single-play GIF, asset ref, placeholder & secret checks
```
'''

    readme_path = ROOT_DIR / "README.md"
    arch_path = ROOT_DIR / "ARCHITECTURE.md"
    readme_path.write_text(readme_md, encoding="utf-8")
    arch_path.write_text(arch_md, encoding="utf-8")
    print(f"[README] Wrote {readme_path.name} ({len(readme_md)} chars) & {arch_path.name}")
    return readme_path, arch_path


if __name__ == "__main__":
    generate_readme_and_docs()
