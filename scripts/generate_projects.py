"""
Generates bespoke ENGINEER.OS SVG project cards for Rajath Nayak's verified public repositories
and the Engineering Project Radar visualization (assets/stats/project-radar.svg).
"""

from __future__ import annotations

import html
import math

from common import HEX, PROJECTS_DIR, STATS_DIR, fetch_github_data


def _esc(text: str) -> str:
    return html.escape(text, quote=True)


def _wrap_lines(text: str, max_chars: int = 50, max_lines: int = 2) -> list[str]:
    words = text.split()
    lines: list[str] = []
    cur = ""
    for w in words:
        cand = f"{cur} {w}".strip()
        if len(cand) <= max_chars:
            cur = cand
        else:
            if cur:
                lines.append(cur)
            cur = w
            if len(lines) == max_lines:
                break
    if cur and len(lines) < max_lines:
        lines.append(cur)
    return lines[:max_lines]


def build_project_card_svg(spec: dict, repo_meta: dict | None) -> str:
    W, H = 430, 260
    accent = HEX["emerald"] if spec["accent"] == "emerald" else HEX["cyan"]
    lang = (repo_meta or {}).get("language") or spec["primary_lang"]
    pushed = (repo_meta or {}).get("pushed_at") or spec.get("pushed_fallback", "2026-11")
    stars = (repo_meta or {}).get("stars", 0)
    size_kb = (repo_meta or {}).get("size_kb", 0)
    stat_str = f"{lang} · Updated {pushed}"
    if size_kb > 0:
        stat_str += f" · {size_kb:,} KB"
    if stars > 0:
        stat_str += f" · ★ {stars}"

    desc_lines = _wrap_lines(spec["description"], max_chars=52, max_lines=2)
    desc_svg = "".join(
        f'<text x="20" y="{74 + idx * 16}" fill="{HEX["text_sec"]}" font-size="11.5" font-family="Consolas, \'DejaVu Sans Mono\', monospace">{_esc(ln)}</text>'
        for idx, ln in enumerate(desc_lines)
    )

    # Tech pills (wrap cleanly in one row up to 4-5)
    pills_svg = []
    px = 20
    for tech in spec["tech"][:5]:
        pw = max(44, len(tech) * 7 + 16)
        if px + pw > W - 20:
            break
        pills_svg.append(
            f'<rect x="{px}" y="108" width="{pw}" height="20" rx="4" fill="{HEX["bg_elev"]}" stroke="{HEX["border"]}" stroke-width="1"/>'
            f'<text x="{px + pw / 2:.1f}" y="122" text-anchor="middle" fill="{HEX["cyan"]}" font-size="10" font-family="Consolas, \'DejaVu Sans Mono\', monospace">{_esc(tech)}</text>'
        )
        px += pw + 6

    feat1, feat2 = spec["features"][0], spec["features"][1]

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{_esc(spec['title'])} Project Card">
  <rect width="{W}" height="{H}" rx="10" fill="{HEX["bg"]}"/>
  <rect x="2" y="2" width="{W - 4}" height="{H - 4}" rx="9" fill="{HEX["bg_sec"]}" stroke="{HEX["border"]}" stroke-width="1.5"/>
  <!-- Corner HUD brackets -->
  <path d="M 2 18 L 2 2 L 18 2" fill="none" stroke="{accent}" stroke-width="2"/>
  <path d="M {W - 18} 2 L {W - 2} 2 L {W - 2} 18" fill="none" stroke="{accent}" stroke-width="2"/>
  <path d="M 2 {H - 18} L 2 {H - 2} L 18 {H - 2}" fill="none" stroke="{accent}" stroke-width="2"/>
  <path d="M {W - 18} {H - 2} L {W - 2} {H - 2} L {W - 2} {H - 18}" fill="none" stroke="{accent}" stroke-width="2"/>

  <!-- Header -->
  <rect x="16" y="14" width="60" height="18" rx="4" fill="{HEX["bg_elev"]}" stroke="{accent}" stroke-width="1"/>
  <text x="46" y="26.5" text-anchor="middle" fill="{accent}" font-size="10" font-weight="bold" font-family="Consolas, \'DejaVu Sans Mono\', monospace">{_esc(spec["code"])}</text>
  <text x="86" y="26.5" fill="{HEX["text_muted"]}" font-size="10" font-family="Consolas, \'DejaVu Sans Mono\', monospace">{_esc(spec["domain"])}</text>
  <circle cx="{W - 22}" cy="23" r="4" fill="{accent}">
    <animate attributeName="opacity" values="1;0.4;1" dur="2.6s" repeatCount="indefinite"/>
  </circle>

  <!-- Title & Description -->
  <text x="20" y="53" fill="{HEX["text_pri"]}" font-size="16" font-weight="bold" font-family="Consolas, \'DejaVu Sans Mono\', monospace">{_esc(spec["title"])}</text>
  {desc_svg}

  <!-- Tech Stack Pills -->
  {"".join(pills_svg)}

  <!-- Engineering Concepts -->
  <text x="20" y="148" fill="{HEX["text_muted"]}" font-size="10" font-weight="bold" font-family="Consolas, \'DejaVu Sans Mono\', monospace">CONCEPTS:</text>
  <text x="82" y="148" fill="{HEX["text_pri"]}" font-size="10.5" font-family="Consolas, \'DejaVu Sans Mono\', monospace">{_esc(spec["concepts"])}</text>

  <!-- Technical Features -->
  <line x1="20" y1="160" x2="{W - 20}" y2="160" stroke="{HEX["border"]}" stroke-width="1"/>
  <text x="20" y="180" fill="{HEX["emerald"]}" font-size="10.5" font-family="Consolas, \'DejaVu Sans Mono\', monospace">&gt;</text>
  <text x="34" y="180" fill="{HEX["text_sec"]}" font-size="10.5" font-family="Consolas, \'DejaVu Sans Mono\', monospace">{_esc(feat1)}</text>
  <text x="20" y="199" fill="{HEX["emerald"]}" font-size="10.5" font-family="Consolas, \'DejaVu Sans Mono\', monospace">&gt;</text>
  <text x="34" y="199" fill="{HEX["text_sec"]}" font-size="10.5" font-family="Consolas, \'DejaVu Sans Mono\', monospace">{_esc(feat2)}</text>

  <!-- Footer -->
  <line x1="20" y1="220" x2="{W - 20}" y2="220" stroke="{HEX["border"]}" stroke-width="1"/>
  <text x="20" y="240" fill="{HEX["text_muted"]}" font-size="10.5" font-family="Consolas, \'DejaVu Sans Mono\', monospace">{_esc(stat_str)}</text>
  <text x="{W - 20}" y="240" text-anchor="end" fill="{accent}" font-size="10.5" font-weight="bold" font-family="Consolas, \'DejaVu Sans Mono\', monospace">OPEN REPO -&gt;</text>
</svg>
'''


def generate_project_cards() -> None:
    data = fetch_github_data()
    repos_by_name = {r["name"]: r for r in data.get("repos", [])}

    specs = [
        {
            "filename": "project-cyberfusion.svg",
            "repo": "cyber",
            "code": "MOD-01",
            "domain": "AI CYBERSECURITY & FORENSICS",
            "title": "CyberFusion Platform",
            "description": "AI-powered cybersecurity investigation & digital forensics platform for threat analysis and evidence integrity.",
            "tech": ["TypeScript", "Python", "FastAPI", "React", "Supabase"],
            "concepts": "Digital Forensics · ML Threat Detection · Chain-of-Custody",
            "features": [
                "Evidence integrity verification & private storage vault",
                "Lazy-loaded ML threat modules + automated PDF reports",
            ],
            "primary_lang": "TypeScript / Python",
            "pushed_fallback": "2026-11-04",
            "accent": "emerald",
        },
        {
            "filename": "project-miniredis.svg",
            "repo": "mini-redis-java",
            "code": "MOD-02",
            "domain": "SYSTEMS & IN-MEMORY DATABASE",
            "title": "MiniRedis Java",
            "description": "Production-grade in-memory database built from scratch in Java 21 implementing RESP2, TTL & AOF persistence.",
            "tech": ["Java 21", "RESP2", "TCP/NIO", "AOF", "JUnit"],
            "concepts": "Concurrency · Binary Protocol Parsing · Crash Recovery",
            "features": [
                "Native Socket/NIO server with Strings, Lists, Sets & Hashes",
                "Deterministic TTL cleaner, MULTI/EXEC & constant-time AUTH",
            ],
            "primary_lang": "Java",
            "pushed_fallback": "2026-10-25",
            "accent": "cyan",
        },
        {
            "filename": "project-portfolio.svg",
            "repo": "rajath-portfolio",
            "code": "MOD-03",
            "domain": "FULL-STACK & MOTION UI",
            "title": "Personal Developer Portfolio",
            "description": "Cinematic full-stack portfolio featuring fluid hover mask identity reveals, Next.js 15 & Express REST API.",
            "tech": ["Next.js 15", "React 19", "TypeScript", "Express", "PostgreSQL"],
            "concepts": "App Router · JWT httpOnly Auth · Zod & Helmet Security",
            "features": [
                "Velocity-reactive spotlight identity mask & Framer Motion",
                "Rate-limited Express backend with Supabase PostgreSQL",
            ],
            "primary_lang": "TypeScript",
            "pushed_fallback": "2026-10-13",
            "accent": "emerald",
        },
        {
            "filename": "project-solasafe.svg",
            "repo": "solasafe",
            "code": "MOD-04",
            "domain": "AI SECURITY & WEB3",
            "title": "SolSafe Wallet Assistant",
            "description": "Autonomous pre-signing Solana wallet assistant using transaction simulation and plain-English AI explanations.",
            "tech": ["Next.js 15", "TypeScript", "Gemini 2.5", "Solana"],
            "concepts": "Pre-Sign Simulation · Deterministic Checks · Risk Explainability",
            "features": [
                "Detects blind-signing drains & rent depletion pre-approval",
                "Live Vercel deployment on Solana Devnet with Gemini AI",
            ],
            "primary_lang": "TypeScript",
            "pushed_fallback": "2026-11-07",
            "accent": "cyan",
        },
        {
            "filename": "project-novabrowser.svg",
            "repo": "nova-browser",
            "code": "MOD-05",
            "domain": "PRIVACY & DESKTOP ARCHITECTURE",
            "title": "NOVA Privacy Browser",
            "description": "Privacy-focused desktop browser engineered from scratch with Electron, React 19, and Ghostery ad/tracker blocking.",
            "tech": ["Electron", "TypeScript", "React 19", "Vite", "Ghostery"],
            "concepts": "Strict TypeScript · Network Filtering · Local-First Privacy",
            "features": [
                "In-memory EasyList/EasyPrivacy & cosmetic CSS filtering",
                "Zero application telemetry with 56 passing automated tests",
            ],
            "primary_lang": "TypeScript",
            "pushed_fallback": "2026-10-25",
            "accent": "emerald",
        },
        {
            "filename": "project-bhuvirakshan.svg",
            "repo": "Bhuvirakshan",
            "code": "MOD-06",
            "domain": "GEOSPATIAL AI & COMPUTER VISION",
            "title": "Bhuvirakshan Guardian",
            "description": "Autonomous geospatial AI fusing Sentinel-1/2 imagery, acoustic sensors, and YOLOv8 to protect forests & rivers.",
            "tech": ["Python 3.11", "PyTorch", "YOLOv8", "FastAPI", "Docker"],
            "concepts": "Siamese U-Net · Multi-Modal Fusion · Edge ONNX Inference",
            "features": [
                "Detects illegal sand mining, tree felling & night intrusion",
                "Explainable daily patrol risk rankings via FastAPI + Docker",
            ],
            "primary_lang": "Python",
            "pushed_fallback": "2026-10-26",
            "accent": "cyan",
        },
        {
            "filename": "project-taskbuddy.svg",
            "repo": "Task-Management-Application",
            "code": "MOD-07",
            "domain": "REAL-TIME DISTRIBUTED WEB",
            "title": "TaskBuddy Command Platform",
            "description": "Real-time tactical task management platform with Socket.IO multi-client synchronization and PostgreSQL 16.",
            "tech": ["TypeScript", "React 18", "Node.js", "Socket.IO", "PostgreSQL"],
            "concepts": "WebSockets · Role-Based Access Control · Cookie Isolation",
            "features": [
                "Instant bi-directional state sync across connected clients",
                "Parameterized PostgreSQL queries with admin/user clearance",
            ],
            "primary_lang": "TypeScript",
            "pushed_fallback": "2026-10-31",
            "accent": "emerald",
        },
        {
            "filename": "project-mechverse.svg",
            "repo": "Mechverse",
            "code": "MOD-08",
            "domain": "3D SIMULATION & DIAGNOSTICS",
            "title": "Mechverse Simulator",
            "description": "Modular automotive engineering simulator modeling vehicle assembly, electrical networks & 4-stroke thermodynamics.",
            "tech": ["JavaScript", "C++", "Unreal", "HTML5/CSS"],
            "concepts": "Physics Simulation · Circuit Modeling · Component Diagnostics",
            "features": [
                "Component-level assembly, fastener clamping & fault tracing",
                "Interactive electrical network & thermodynamics diagnostics",
            ],
            "primary_lang": "JavaScript / C++",
            "pushed_fallback": "2026-10-26",
            "accent": "cyan",
        },
    ]

    for spec in specs:
        svg = build_project_card_svg(spec, repos_by_name.get(spec["repo"]))
        out_path = PROJECTS_DIR / spec["filename"]
        out_path.write_text(svg, encoding="utf-8")
        print(f"[SVG] Saved {out_path.relative_to(PROJECTS_DIR.parent.parent)}")


def generate_project_radar() -> None:
    """Create Engineering Project Radar SVG derived from verified public repository counts."""
    W, H = 880, 340
    # Verified public repository domain mapping (each repo verified on GitHub)
    axes = [
        ("Full-Stack Web", 8, "Blogspace, E-Commerce, TaskBuddy, HackHub, Portfolio..."),
        ("Backend & APIs", 4, "MiniRedis Java, SmartMart API, Gym_backend, student-API"),
        ("AI & ML Systems", 4, "Bhuvirakshan, SolSafe, CyberFusion, Orchestrate Agent"),
        ("Cyber & Privacy", 3, "CyberFusion, NOVA Browser, SolSafe"),
        ("Systems & Sim", 3, "MiniRedis Java, Mechverse, NOVA Browser"),
        ("Core SWE / Python", 3, "Cognifyz Internship (95 tests), Bhuvirakshan, Orchestrate"),
    ]
    max_val = 8.0
    cx, cy = 220, 180
    R = 108
    n = len(axes)

    # Grid rings
    rings_svg = []
    for ring_f in (0.25, 0.5, 0.75, 1.0):
        pts = []
        for idx in range(n):
            ang = -math.pi / 2 + idx * (2 * math.pi / n)
            r_cur = R * ring_f
            pts.append(f"{cx + r_cur * math.cos(ang):.1f},{cy + r_cur * math.sin(ang):.1f}")
        rings_svg.append(
            f'<polygon points="{" ".join(pts)}" fill="none" stroke="{HEX["border"]}" stroke-width="1"/>'
        )

    # Axes spokes & labels
    spokes_svg = []
    poly_pts = []
    dots_svg = []
    for idx, (label, val, _) in enumerate(axes):
        ang = -math.pi / 2 + idx * (2 * math.pi / n)
        ex = cx + R * math.cos(ang)
        ey = cy + R * math.sin(ang)
        spokes_svg.append(f'<line x1="{cx}" y1="{cy}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="{HEX["border"]}" stroke-width="1"/>')

        lx = cx + (R + 24) * math.cos(ang)
        ly = cy + (R + 20) * math.sin(ang)
        anchor = "middle"
        if math.cos(ang) > 0.25:
            anchor = "start"
        elif math.cos(ang) < -0.25:
            anchor = "end"
        spokes_svg.append(
            f'<text x="{lx:.1f}" y="{ly + 4:.1f}" text-anchor="{anchor}" fill="{HEX["text_pri"]}" font-size="10.5" font-weight="bold" font-family="Consolas, \'DejaVu Sans Mono\', monospace">{_esc(label)} ({val})</text>'
        )

        vr = R * (val / max_val)
        vx = cx + vr * math.cos(ang)
        vy = cy + vr * math.sin(ang)
        poly_pts.append(f"{vx:.1f},{vy:.1f}")
        dots_svg.append(f'<circle cx="{vx:.1f}" cy="{vy:.1f}" r="4.5" fill="{HEX["emerald"]}" stroke="{HEX["bg"]}" stroke-width="1.5"/>')

    # Right side breakdown bars
    bars_svg = []
    bx0 = 465
    for idx, (label, val, repos_desc) in enumerate(axes):
        by = 78 + idx * 40
        bar_w = 290
        fill_w = int(bar_w * (val / max_val))
        col = HEX["emerald"] if idx % 2 == 0 else HEX["cyan"]
        bars_svg.append(
            f'<text x="{bx0}" y="{by}" fill="{HEX["text_pri"]}" font-size="11" font-weight="bold" font-family="Consolas, \'DejaVu Sans Mono\', monospace">{_esc(label)}</text>'
            f'<text x="{bx0 + 380}" y="{by}" text-anchor="end" fill="{col}" font-size="11" font-weight="bold" font-family="Consolas, \'DejaVu Sans Mono\', monospace">{val} repos</text>'
            f'<rect x="{bx0}" y="{by + 6}" width="{bar_w}" height="8" rx="4" fill="{HEX["bg_elev"]}" stroke="{HEX["border"]}" stroke-width="1"/>'
            f'<rect x="{bx0}" y="{by + 6}" width="{fill_w}" height="8" rx="4" fill="{col}"/>'
            f'<text x="{bx0}" y="{by + 26}" fill="{HEX["text_muted"]}" font-size="9.5" font-family="Consolas, \'DejaVu Sans Mono\', monospace">{_esc(repos_desc)}</text>'
        )

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Engineering Project Radar">
  <rect width="{W}" height="{H}" rx="10" fill="{HEX["bg"]}"/>
  <rect x="4" y="4" width="{W - 8}" height="{H - 8}" rx="9" fill="{HEX["bg_sec"]}" stroke="{HEX["border"]}" stroke-width="1.5"/>
  <text x="24" y="30" fill="{HEX["cyan"]}" font-size="12" font-weight="bold" font-family="Consolas, \'DejaVu Sans Mono\', monospace">PROJECT_RADAR // VERIFIED REPOSITORY DOMAIN FOOTPRINT</text>
  <text x="{W - 24}" y="30" text-anchor="end" fill="{HEX["text_muted"]}" font-size="10.5" font-family="Consolas, \'DejaVu Sans Mono\', monospace">METRIC: PUBLIC REPOSITORY COUNT (NO SYNTHETIC %)</text>
  <line x1="20" y1="42" x2="{W - 20}" y2="42" stroke="{HEX["border"]}" stroke-width="1"/>

  {"".join(rings_svg)}
  {"".join(spokes_svg)}
  <polygon points="{" ".join(poly_pts)}" fill="{HEX["cyan"]}" fill-opacity="0.18" stroke="{HEX["emerald"]}" stroke-width="2"/>
  {"".join(dots_svg)}

  <line x1="440" y1="58" x2="440" y2="{H - 22}" stroke="{HEX["border"]}" stroke-width="1" stroke-dasharray="4 4"/>
  {"".join(bars_svg)}
</svg>
'''
    out = STATS_DIR / "project-radar.svg"
    out.write_text(svg, encoding="utf-8")
    print(f"[SVG] Saved {out.relative_to(PROJECTS_DIR.parent.parent)}")


if __name__ == "__main__":
    generate_project_cards()
    generate_project_radar()
