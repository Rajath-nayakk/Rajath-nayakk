<div align="center">
  <picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/engineering-lab/hero/hero-global-identity-dark.gif">
  <source media="(prefers-color-scheme: light)" srcset="assets/engineering-lab/hero/hero-global-identity-light.gif">
  <img src="assets/engineering-lab/hero/hero-global-identity-light.png" alt="Rajath Nayak — Global Engineering Identity Profile" width="100%">
</picture>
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

[Portfolio](https://rajath-portfolio-ashen.vercel.app) &middot; [LinkedIn](https://www.linkedin.com/in/rajath-nayak-601678335/) &middot; [LeetCode](https://leetcode.com/u/Rajath_nayak/) &middot; [Email](mailto:rajathnayak2006@gmail.com)

---

## 01 / Selected engineering work

<sub>Projects below link directly to public source code, documentation, and live deployments. Architecture diagrams illustrate verified system pipelines.</sub>

### MiniRedis Java
Educational Redis-inspired in-memory database built in **Java 21** from standard JDK primitives (not affiliated with Redis Ltd.). Implements streaming RESP2 protocol parsing, TCP worker pools, concurrent storage, passive/scheduled TTL eviction, AOF persistence with crash replay, `MULTI`/`EXEC` transactions, and `AUTH`. Local `./mvnw test` passed **82 / 82** JUnit 5 tests (`commit ca11692`, MIT).

<div align="center">
  <picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/engineering-lab/projects/miniredis-arch-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/engineering-lab/projects/miniredis-arch-light.svg">
  <img src="assets/engineering-lab/projects/miniredis-arch-light.svg" alt="MiniRedis Java Architecture" width="100%">
</picture>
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
  <picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/engineering-lab/projects/cyberfusion-arch-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/engineering-lab/projects/cyberfusion-arch-light.svg">
  <img src="assets/engineering-lab/projects/cyberfusion-arch-light.svg" alt="CyberFusion Architecture" width="100%">
</picture>
</div>

`Flow:` Evidence Input &rarr; Case Management &rarr; Integrity Chain (SHA-256 + Ed25519) &rarr; Analysis Modules &rarr; Audit Report

[Repository](https://github.com/Rajath-nayakk/cyber) &middot; [Live deployment](https://cyber-eight-mauve.vercel.app)

### NOVA Browser
Original Electron + React 19 + TypeScript desktop browser focused on local request filtering (`@ghostery/adblocker`), offline threat lookup (`threats.json`), volatile RAM incognito partitions, AES-256-GCM encrypted vault, and optional Tor SOCKS5 routing with explicit non-anonymity disclosures ([`PRIVACY.md`](https://github.com/Rajath-nayakk/nova-browser/blob/main/PRIVACY.md)).

<div align="center">
  <picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/engineering-lab/projects/novabrowser-arch-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/engineering-lab/projects/novabrowser-arch-light.svg">
  <img src="assets/engineering-lab/projects/novabrowser-arch-light.svg" alt="NOVA Browser Architecture" width="100%">
</picture>
</div>

`Flow:` Browser UI &rarr; Electron Main &rarr; Session Isolation / Request Filtering / Threat Check / AES-256-GCM Vault

[Source and documentation](https://github.com/Rajath-nayakk/nova-browser)

### SolSafe
Original Next.js 15 / TypeScript **Solana Devnet** assistant that compiles natural-language prompts into `VersionedTransaction` payloads, runs pre-flight Devnet RPC simulation, audits deterministic risk rules (drainers, rent reserve, Token-2022 hooks), and renders plain-English explanations before wallet confirmation.

<div align="center">
  <picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/engineering-lab/projects/solsafe-arch-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/engineering-lab/projects/solsafe-arch-light.svg">
  <img src="assets/engineering-lab/projects/solsafe-arch-light.svg" alt="SolSafe Pre-Signing Devnet Pipeline" width="100%">
</picture>
</div>

`Flow:` Intent &rarr; Tx Builder &rarr; Devnet Simulation &rarr; Deterministic Risk Engine &rarr; Plain-English Confirmation Gate

[Source and documentation](https://github.com/Rajath-nayakk/solasafe) &middot; [Live Devnet demo](https://solsafe-rajath-creates-projects.vercel.app)

---

## 02 / Systems in motion

<sub>Signal propagation across four implemented project architectures: MiniRedis Java, CyberFusion, NOVA Browser, and SolSafe.</sub>

<div align="center">
  <picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/engineering-lab/architecture/systems-in-motion-dark.gif">
  <source media="(prefers-color-scheme: light)" srcset="assets/engineering-lab/architecture/systems-in-motion-light.gif">
  <img src="assets/engineering-lab/architecture/systems-in-motion-dark.png" alt="Systems in Motion — Request Parsing, Integrity Chains, Privacy Isolation & Pre-Signing Simulation" width="100%">
</picture>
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
  <picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/engineering-lab/knowledge/knowledge-graph-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/engineering-lab/knowledge/knowledge-graph-light.svg">
  <img src="assets/engineering-lab/knowledge/knowledge-graph-light.svg" alt="Engineering Knowledge Graph — Stack to Verified Projects and Domains" width="100%">
</picture>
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
  <picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/engineering-lab/analytics/activity-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/engineering-lab/analytics/activity-light.svg">
  <img src="assets/engineering-lab/analytics/activity-light.svg" alt="Verified GitHub Engineering Activity Dashboard" width="100%">
</picture>
</div>

<br/>

<div align="center">
  <picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/engineering-lab/contributions/contribution-city-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/engineering-lab/contributions/contribution-city-light.svg">
  <img src="assets/engineering-lab/contributions/contribution-city-light.svg" alt="Activity Contribution City — Logarithmic Isometric Contribution Skyline" width="100%">
</picture>
</div>

<sub>Snapshot across <strong>35</strong> public repositories (28 original, 7 forked) and <strong>5,320</strong> contributions (2025-12-11 &ndash; 2026-12-11). Contribution counts cover multiple types of GitHub activity and are not commit counts or measures of skill.</sub>

---

## 06 / Engineering notes & timeline

<div align="center">
  <picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/engineering-lab/analytics/timeline-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/engineering-lab/analytics/timeline-light.svg">
  <img src="assets/engineering-lab/analytics/timeline-light.svg" alt="Chronological Engineering Timeline" width="100%">
</picture>
</div>

- [MiniRedis Java Architecture](https://github.com/Rajath-nayakk/mini-redis-java/blob/main/docs/ARCHITECTURE.md) &amp; [RESP2 Protocol](https://github.com/Rajath-nayakk/mini-redis-java/blob/main/docs/RESP_PROTOCOL.md)
- [NOVA Browser Privacy &amp; Threat Boundaries](https://github.com/Rajath-nayakk/nova-browser/blob/main/PRIVACY.md)
- [SolSafe Devnet Security Rules](https://github.com/Rajath-nayakk/solasafe/blob/main/README.md)
- [How this Engineering Lab profile is generated](ARCHITECTURE.md)

---

## 07 / Connect

[GitHub](https://github.com/Rajath-nayakk) &middot; [LinkedIn](https://www.linkedin.com/in/rajath-nayak-601678335/) &middot; [Portfolio](https://rajath-portfolio-ashen.vercel.app) &middot; [LeetCode](https://leetcode.com/u/Rajath_nayak/) &middot; [Instagram](https://instagram.com/rajath_nayak__) &middot; [Discord](https://discord.gg/rajath0074) &middot; [Email](mailto:rajathnayak2006@gmail.com)

<sub>Learning by building. Improving by testing.</sub>
