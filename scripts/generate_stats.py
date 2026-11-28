"""
Generates live GitHub developer analytics SVG, simulated system diagnostics SVG,
technical career timeline SVG, animated circuit divider SVG, categorized tech
architecture GIF, and the closing transmission GIF.
"""

from __future__ import annotations

import html
import math

from PIL import Image, ImageDraw

from common import (
    ANIM_DIR,
    BANNERS_DIR,
    BG,
    BG_ELEV,
    BG_SEC,
    BORDER,
    CYAN,
    CYAN_DIM,
    EMERALD,
    EMERALD_DIM,
    GRID_LINE,
    HEX,
    STATS_DIR,
    TEXT_MUTED,
    TEXT_PRI,
    TEXT_SEC,
    draw_corner_brackets,
    draw_tech_grid,
    fetch_github_data,
    lerp_color,
    load_mono_font,
    save_optimized_gif,
)


def _esc(s: str) -> str:
    return html.escape(str(s), quote=True)


def generate_analytics_dashboard() -> None:
    """Create assets/stats/analytics-dashboard.svg from verified GitHub telemetry."""
    data = fetch_github_data()
    W, H = 880, 365

    total_repos = data["total_repos"]
    orig_repos = data["original_repos_count"]
    forks_cnt = data["forked_repos_count"]
    contribs = data["contributions"]["total_last_year"]
    active_days = data["contributions"]["active_days"]
    longest_streak = data["contributions"]["longest_streak"]
    prs = data["pull_requests"]
    issues = data["issues"]
    stars = data["total_stars"]
    lang_counts = data.get("language_repo_counts", {})
    recent = data.get("recent_repos", [])[:5]

    peak_cnt = data["contributions"].get("peak_day", {}).get("count", 0)
    pr_sub_parts = []
    if stars > 0:
        pr_sub_parts.append(f"Stars: {stars}")
    if issues > 0:
        pr_sub_parts.append(f"Issues: {issues}")
    pr_sub = " · ".join(pr_sub_parts) if pr_sub_parts else f"{len(lang_counts)} Active Languages"

    # Top metric tiles (avoid prominently displaying zero-value metrics)
    tiles = [
        ("PUBLIC REPOS", f"{total_repos}", f"{orig_repos} Original · {forks_cnt} Forked", HEX["cyan"]),
        ("12M CONTRIBUTIONS", f"{contribs:,}", f"{active_days} Active Days", HEX["emerald"]),
        ("LONGEST STREAK", f"{longest_streak}d", f"Peak: {peak_cnt:,} ops/day" if peak_cnt else "Last 12 Months Window", HEX["cyan"]),
        ("PULL REQUESTS", f"{prs}", pr_sub, HEX["emerald"]),
    ]
    tiles_svg = []
    tw = 198
    for idx, (lbl, val, sub, col) in enumerate(tiles):
        tx = 22 + idx * (tw + 14)
        tiles_svg.append(
            f'<rect x="{tx}" y="58" width="{tw}" height="74" rx="7" fill="{HEX["bg_elev"]}" stroke="{HEX["border"]}" stroke-width="1"/>'
            f'<rect x="{tx}" y="58" width="4" height="74" rx="2" fill="{col}"/>'
            f'<text x="{tx + 14}" y="78" fill="{HEX["text_muted"]}" font-size="10" font-weight="bold" font-family="Consolas, \'DejaVu Sans Mono\', monospace">{_esc(lbl)}</text>'
            f'<text x="{tx + 14}" y="106" fill="{HEX["text_pri"]}" font-size="22" font-weight="bold" font-family="Consolas, \'DejaVu Sans Mono\', monospace">{_esc(val)}</text>'
            f'<text x="{tx + 14}" y="123" fill="{HEX["text_sec"]}" font-size="9.5" font-family="Consolas, \'DejaVu Sans Mono\', monospace">{_esc(sub)}</text>'
        )

    # Language breakdown by verified repository count (no fake percentages)
    lang_colors = {
        "TypeScript": "#38BDF8",
        "JavaScript": "#F59E0B",
        "Python": "#39FF88",
        "Java": "#FB7185",
        "PHP": "#A78BFA",
        "HTML": "#94A3B8",
    }
    total_lang_repos = max(1, sum(lang_counts.values()))
    langs_svg = []
    ly0 = 176
    for idx, (lang, cnt) in enumerate(list(lang_counts.items())[:6]):
        y = ly0 + idx * 27
        bar_max = 220
        bw = max(8, int(bar_max * (cnt / total_lang_repos)))
        lcol = lang_colors.get(lang, HEX["cyan"])
        langs_svg.append(
            f'<text x="24" y="{y}" fill="{HEX["text_pri"]}" font-size="11" font-family="Consolas, \'DejaVu Sans Mono\', monospace">{_esc(lang)}</text>'
            f'<rect x="122" y="{y - 10}" width="{bar_max}" height="10" rx="4" fill="{HEX["bg_elev"]}" stroke="{HEX["border"]}" stroke-width="1"/>'
            f'<rect x="122" y="{y - 10}" width="{bw}" height="10" rx="4" fill="{lcol}"/>'
            f'<text x="352" y="{y}" fill="{HEX["text_sec"]}" font-size="10.5" font-family="Consolas, \'DejaVu Sans Mono\', monospace">{cnt} repo{"s" if cnt != 1 else ""}</text>'
        )

    # Recent repository activity feed
    recent_svg = []
    ry0 = 176
    for idx, rp in enumerate(recent):
        y = ry0 + idx * 32
        rname = rp["name"]
        if len(rname) > 28:
            rname = rname[:27] + "…"
        rlang = rp.get("language") or "Multi/Docs"
        rdate = rp.get("pushed_at") or "—"
        tag = "FORK" if rp.get("fork") else "SRC"
        tcol = HEX["text_muted"] if rp.get("fork") else HEX["emerald"]
        recent_svg.append(
            f'<rect x="446" y="{y - 12}" width="412" height="26" rx="4" fill="{HEX["bg_elev"]}" stroke="{HEX["border"]}" stroke-width="1"/>'
            f'<text x="456" y="{y + 5}" fill="{tcol}" font-size="9.5" font-weight="bold" font-family="Consolas, \'DejaVu Sans Mono\', monospace">[{tag}]</text>'
            f'<text x="498" y="{y + 5}" fill="{HEX["text_pri"]}" font-size="10.5" font-family="Consolas, \'DejaVu Sans Mono\', monospace">{_esc(rname)}</text>'
            f'<text x="735" y="{y + 5}" fill="{HEX["cyan"]}" font-size="10" font-family="Consolas, \'DejaVu Sans Mono\', monospace">{_esc(rlang)}</text>'
            f'<text x="848" y="{y + 5}" text-anchor="end" fill="{HEX["text_muted"]}" font-size="9.5" font-family="Consolas, \'DejaVu Sans Mono\', monospace">{_esc(rdate)}</text>'
        )

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Live Developer Analytics Dashboard">
  <rect width="{W}" height="{H}" rx="10" fill="{HEX["bg"]}"/>
  <rect x="4" y="4" width="{W - 8}" height="{H - 8}" rx="9" fill="{HEX["bg_sec"]}" stroke="{HEX["border"]}" stroke-width="1.5"/>
  <circle cx="26" cy="25" r="4.5" fill="{HEX["emerald"]}">
    <animate attributeName="opacity" values="1;0.35;1" dur="2.4s" repeatCount="indefinite"/>
  </circle>
  <text x="40" y="29" fill="{HEX["text_pri"]}" font-size="12" font-weight="bold" font-family="Consolas, \'DejaVu Sans Mono\', monospace">DEVELOPER_ANALYTICS // VERIFIED GITHUB TELEMETRY</text>
  <text x="{W - 24}" y="29" text-anchor="end" fill="{HEX["cyan"]}" font-size="10.5" font-family="Consolas, \'DejaVu Sans Mono\', monospace">@Rajath-nayakk · AUTO-SYNCED</text>
  <line x1="20" y1="42" x2="{W - 20}" y2="42" stroke="{HEX["border"]}" stroke-width="1"/>

  {"".join(tiles_svg)}

  <text x="24" y="156" fill="{HEX["cyan"]}" font-size="11" font-weight="bold" font-family="Consolas, \'DejaVu Sans Mono\', monospace">PRIMARY REPOSITORY LANGUAGES (BY REPO COUNT)</text>
  {"".join(langs_svg)}

  <line x1="428" y1="146" x2="428" y2="{H - 20}" stroke="{HEX["border"]}" stroke-width="1" stroke-dasharray="4 4"/>
  <text x="446" y="156" fill="{HEX["cyan"]}" font-size="11" font-weight="bold" font-family="Consolas, \'DejaVu Sans Mono\', monospace">RECENT REPOSITORY ACTIVITY</text>
  {"".join(recent_svg)}

  <text x="24" y="{H - 16}" fill="{HEX["text_muted"]}" font-size="9.5" font-family="Consolas, \'DejaVu Sans Mono\', monospace">All counts sourced directly from GitHub public profile &amp; contribution graph ({_esc(data["contributions"]["start_date"])} .. {_esc(data["contributions"]["end_date"])}).</text>
</svg>
'''
    out = STATS_DIR / "analytics-dashboard.svg"
    out.write_text(svg, encoding="utf-8")
    print(f"[SVG] Saved {out.relative_to(STATS_DIR.parent.parent)}")


def generate_system_diagnostics() -> None:
    """Create simulated system diagnostics panel with central [RN] silicon processor."""
    data = fetch_github_data()
    W, H = 880, 240
    contribs = data["contributions"]["total_last_year"]
    orig = data["original_repos_count"]

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="ENGINEER.OS System Diagnostics and RN Processor">
  <rect width="{W}" height="{H}" rx="10" fill="{HEX["bg"]}"/>
  <rect x="4" y="4" width="{W - 8}" height="{H - 8}" rx="9" fill="{HEX["bg_sec"]}" stroke="{HEX["border"]}" stroke-width="1.5"/>
  <text x="24" y="29" fill="{HEX["cyan"]}" font-size="12" font-weight="bold" font-family="Consolas, \'DejaVu Sans Mono\', monospace">SYS_DIAGNOSTICS // [RN] SILICON CORE &amp; KERNEL HEALTH</text>
  <text x="{W - 24}" y="29" text-anchor="end" fill="{HEX["emerald"]}" font-size="10.5" font-weight="bold" font-family="Consolas, \'DejaVu Sans Mono\', monospace">MODE: NOMINAL · SIMULATED TELEMETRY</text>
  <line x1="20" y1="42" x2="{W - 20}" y2="42" stroke="{HEX["border"]}" stroke-width="1"/>

  <!-- Left: [RN] Digital Processor Die -->
  <g transform="translate(46, 62)">
    <!-- PCB pins -->
    <line x1="22" y1="-10" x2="22" y2="140" stroke="{HEX["text_muted"]}" stroke-width="2" stroke-dasharray="4 6"/>
    <line x1="50" y1="-10" x2="50" y2="140" stroke="{HEX["text_muted"]}" stroke-width="2" stroke-dasharray="4 6"/>
    <line x1="78" y1="-10" x2="78" y2="140" stroke="{HEX["text_muted"]}" stroke-width="2" stroke-dasharray="4 6"/>
    <line x1="106" y1="-10" x2="106" y2="140" stroke="{HEX["text_muted"]}" stroke-width="2" stroke-dasharray="4 6"/>
    <line x1="-10" y1="26" x2="140" y2="26" stroke="{HEX["text_muted"]}" stroke-width="2" stroke-dasharray="4 6"/>
    <line x1="-10" y1="65" x2="140" y2="65" stroke="{HEX["text_muted"]}" stroke-width="2" stroke-dasharray="4 6"/>
    <line x1="-10" y1="104" x2="140" y2="104" stroke="{HEX["text_muted"]}" stroke-width="2" stroke-dasharray="4 6"/>

    <rect x="0" y="0" width="130" height="130" rx="10" fill="{HEX["bg_elev"]}" stroke="{HEX["cyan"]}" stroke-width="2"/>
    <rect x="14" y="14" width="102" height="102" rx="6" fill="{HEX["bg"]}" stroke="{HEX["emerald"]}" stroke-width="1.5">
      <animate attributeName="stroke-opacity" values="0.45;1;0.45" dur="2.8s" repeatCount="indefinite"/>
    </rect>
    <text x="65" y="70" text-anchor="middle" fill="{HEX["text_pri"]}" font-size="34" font-weight="bold" font-family="Consolas, \'DejaVu Sans Mono\', monospace">RN</text>
    <text x="65" y="96" text-anchor="middle" fill="{HEX["emerald"]}" font-size="9.5" font-weight="bold" font-family="Consolas, \'DejaVu Sans Mono\', monospace">CORE_ID: 0x176</text>
  </g>

  <!-- Center Diagnostics Readout -->
  <g font-family="Consolas, \'DejaVu Sans Mono\', monospace" font-size="11">
    <text x="224" y="76" fill="{HEX["text_muted"]}">KERNEL_BUILD</text>
    <text x="355" y="76" fill="{HEX["text_pri"]}">ENGINEER.OS v1.0 (CSE-SCEM)</text>

    <text x="224" y="102" fill="{HEX["text_muted"]}">NODE_ORIGIN</text>
    <text x="355" y="102" fill="{HEX["cyan"]}">Mangaluru, Karnataka, IN</text>

    <text x="224" y="128" fill="{HEX["text_muted"]}">ACTIVE_BUILD</text>
    <text x="355" y="128" fill="{HEX["text_pri"]}">{orig} Original Repos · {contribs:,} Contribs/12M</text>

    <text x="224" y="154" fill="{HEX["text_muted"]}">SECURITY_BUS</text>
    <text x="355" y="154" fill="{HEX["emerald"]}">ZERO_SECRETS · MINIMAL_ACTION_PERMS</text>

    <text x="224" y="180" fill="{HEX["text_muted"]}">RUNTIME_STATE</text>
    <text x="355" y="180" fill="{HEX["emerald"]}" font-weight="bold">[OK] ALL SYSTEMS NOMINAL</text>
  </g>

  <!-- Right Telemetry Pulse Monitor -->
  <rect x="640" y="60" width="218" height="148" rx="8" fill="{HEX["bg"]}" stroke="{HEX["border"]}" stroke-width="1"/>
  <text x="654" y="80" fill="{HEX["cyan"]}" font-size="10.5" font-weight="bold" font-family="Consolas, \'DejaVu Sans Mono\', monospace">SYSTEM HEARTBEAT</text>
  <polyline points="654,126 678,126 688,108 698,144 708,96 718,136 728,126 758,126 768,112 778,140 788,126 844,126"
            fill="none" stroke="{HEX["emerald"]}" stroke-width="2" stroke-linejoin="round"/>
  <circle cx="844" cy="126" r="3.5" fill="{HEX["emerald"]}">
    <animate attributeName="opacity" values="1;0.3;1" dur="1.8s" repeatCount="indefinite"/>
  </circle>
  <text x="654" y="170" fill="{HEX["text_sec"]}" font-size="10" font-family="Consolas, \'DejaVu Sans Mono\', monospace">FOCUS: SYSTEMS + AI + SEC</text>
  <text x="654" y="190" fill="{HEX["text_muted"]}" font-size="10" font-family="Consolas, \'DejaVu Sans Mono\', monospace">STATUS: ONLINE // READY</text>
</svg>
'''
    out = STATS_DIR / "system-diagnostics.svg"
    out.write_text(svg, encoding="utf-8")
    print(f"[SVG] Saved {out.relative_to(STATS_DIR.parent.parent)}")


def generate_timeline_and_dividers() -> None:
    """Create engineering-timeline.svg, section-divider-circuit.svg, about-terminal-header.svg, stats-telemetry-header.svg, and git-branching.svg."""
    W, H = 880, 252
    milestones = [
        ("2024 Q3", "GITHUB INITIALIZATION", "Joined GitHub & SCEM CSE", ("Foundations in C, C++,", "HTML & Git"), HEX["cyan"]),
        ("2025", "CORE CS & WEB", "Algorithms & Full-Stack", ("Java, JavaScript, REST APIs", "& Portfolio v1"), HEX["emerald"]),
        ("2026 Q1-Q3", "PLATFORM ENGINEERING", "MERN, PHP PDO & Real-Time", ("Blogspace, NovaTech Gear,", "TaskBuddy & Mechverse"), HEX["cyan"]),
        ("2026 Q4", "SYSTEMS, AI & SECURITY", "Production Architecture", ("MiniRedis Java, CyberFusion,", "SolSafe, NOVA & Bhuvirakshan"), HEX["emerald"]),
    ]

    nodes_svg = []
    xs = [115, 330, 545, 760]
    for idx, (yr, tag, title, desc_lines, col) in enumerate(milestones):
        x = xs[idx]
        nodes_svg.append(
            f'<rect x="{x - 95}" y="128" width="190" height="76" rx="6" fill="{HEX["bg"]}" stroke="{HEX["border"]}" stroke-width="1"/>'
            f'<line x1="{x}" y1="106" x2="{x}" y2="128" stroke="{col}" stroke-width="1.5"/>'
            f'<circle cx="{x}" cy="100" r="9" fill="{HEX["bg"]}" stroke="{col}" stroke-width="2.5"/>'
            f'<circle cx="{x}" cy="100" r="3.5" fill="{col}">'
            f'  <animate attributeName="r" values="3;5;3" dur="2.6s" begin="{idx * 0.5}s" repeatCount="indefinite"/>'
            f'</circle>'
            f'<text x="{x}" y="68" text-anchor="middle" fill="{col}" font-size="11.5" font-weight="bold" font-family="Consolas, \'DejaVu Sans Mono\', monospace">{_esc(yr)}</text>'
            f'<text x="{x}" y="82" text-anchor="middle" fill="{HEX["text_muted"]}" font-size="9" font-family="Consolas, \'DejaVu Sans Mono\', monospace">{_esc(tag)}</text>'
            f'<text x="{x}" y="147" text-anchor="middle" fill="{HEX["text_pri"]}" font-size="11" font-weight="bold" font-family="Consolas, \'DejaVu Sans Mono\', monospace">{_esc(title)}</text>'
            f'<text x="{x}" y="166" text-anchor="middle" fill="{HEX["text_sec"]}" font-size="9.5" font-family="Consolas, \'DejaVu Sans Mono\', monospace">{_esc(desc_lines[0])}</text>'
            f'<text x="{x}" y="180" text-anchor="middle" fill="{HEX["text_sec"]}" font-size="9.5" font-family="Consolas, \'DejaVu Sans Mono\', monospace">{_esc(desc_lines[1])}</text>'
        )

    timeline_svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Technical Career and Learning Timeline">
  <rect width="{W}" height="{H}" rx="10" fill="{HEX["bg"]}"/>
  <rect x="6" y="6" width="{W - 10}" height="{H - 10}" rx="9" fill="#04070B" stroke="#16212C" stroke-width="1"/>
  <rect x="3" y="3" width="{W - 10}" height="{H - 10}" rx="9" fill="{HEX["bg_sec"]}" stroke="{HEX["border"]}" stroke-width="1.5"/>
  <text x="24" y="29" fill="{HEX["cyan"]}" font-size="12" font-weight="bold" font-family="Consolas, \'DejaVu Sans Mono\', monospace">ENGINEERING_ROADMAP // PROGRESSION LOG</text>
  <text x="{W - 24}" y="29" text-anchor="end" fill="{HEX["text_muted"]}" font-size="10.5" font-family="Consolas, \'DejaVu Sans Mono\', monospace">B.E. COMPUTER SCIENCE · SCEM MANGALURU</text>
  <line x1="20" y1="42" x2="{W - 20}" y2="42" stroke="{HEX["border"]}" stroke-width="1"/>

  <line x1="65" y1="100" x2="{W - 65}" y2="100" stroke="{HEX["border"]}" stroke-width="3"/>
  <line x1="65" y1="100" x2="{W - 65}" y2="100" stroke="{HEX["cyan_dim"]}" stroke-width="1.5" stroke-dasharray="6 6"/>
  <circle cx="65" cy="100" r="3.5" fill="{HEX["emerald"]}">
    <animate attributeName="cx" values="65;{W - 65}" dur="4.8s" repeatCount="indefinite"/>
  </circle>
  {"".join(nodes_svg)}
  <text x="24" y="{H - 16}" fill="{HEX["text_muted"]}" font-size="9.5" font-family="Consolas, \'DejaVu Sans Mono\', monospace">Continuous progression from foundational systems programming to multi-modal AI &amp; full-stack security engineering.</text>
</svg>
'''
    t_out = BANNERS_DIR / "engineering-timeline.svg"
    t_out.write_text(timeline_svg, encoding="utf-8")
    print(f"[SVG] Saved {t_out.relative_to(BANNERS_DIR.parent.parent)}")

    # Animated circuit-board section divider
    div_svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="880" height="28" viewBox="0 0 880 28" role="img" aria-label="Circuit Divider">
  <rect width="880" height="28" fill="none"/>
  <polyline points="10,14 260,14 276,6 604,6 620,14 870,14" fill="none" stroke="{HEX["border"]}" stroke-width="1.5"/>
  <polyline points="180,22 288,22 300,14 580,14 592,22 700,22" fill="none" stroke="{HEX["cyan_dim"]}" stroke-width="1.2"/>
  <circle cx="260" cy="14" r="3" fill="{HEX["cyan"]}"/>
  <circle cx="440" cy="6" r="3.5" fill="{HEX["emerald"]}"/>
  <circle cx="620" cy="14" r="3" fill="{HEX["cyan"]}"/>
  <circle cx="10" cy="14" r="2.5" fill="{HEX["emerald"]}">
    <animate attributeName="cx" values="10;870" dur="4.2s" repeatCount="indefinite"/>
  </circle>
</svg>
'''
    d_out = BANNERS_DIR / "section-divider-circuit.svg"
    d_out.write_text(div_svg, encoding="utf-8")
    print(f"[SVG] Saved {d_out.relative_to(BANNERS_DIR.parent.parent)}")

    # Developer terminal frame header for About Me section (with subtle binary data stream & blinking cursor)
    about_hdr_svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="880" height="62" viewBox="0 0 880 62" role="img" aria-label="Developer Profile Terminal Header">
  <rect width="880" height="62" rx="8" fill="{HEX["bg"]}"/>
  <rect x="2" y="2" width="876" height="58" rx="7" fill="{HEX["bg_sec"]}" stroke="{HEX["border"]}" stroke-width="1.5"/>
  <circle cx="22" cy="20" r="4" fill="#5F6E7D"/>
  <circle cx="38" cy="20" r="4" fill="{HEX["cyan_dim"]}"/>
  <circle cx="54" cy="20" r="4" fill="{HEX["emerald"]}"/>
  <text x="74" y="24" fill="{HEX["text_pri"]}" font-size="11.5" font-weight="bold" font-family="Consolas, \'DejaVu Sans Mono\', monospace">rajath@engineer-os:~/about-me — cat engineering_bio.md</text>
  <text x="860" y="24" text-anchor="end" fill="{HEX["cyan"]}" font-size="10" font-family="Consolas, \'DejaVu Sans Mono\', monospace">BIN_STREAM: 01010010 01001110</text>
  <line x1="16" y1="34" x2="864" y2="34" stroke="{HEX["border"]}" stroke-width="1"/>
  <text x="20" y="50" fill="{HEX["emerald"]}" font-size="11" font-weight="bold" font-family="Consolas, \'DejaVu Sans Mono\', monospace">$ ./inspect_profile --verified</text>
  <rect x="234" y="40" width="7" height="12" fill="{HEX["emerald"]}">
    <animate attributeName="opacity" values="1;0;1" dur="1.1s" repeatCount="indefinite"/>
  </rect>
  <text x="860" y="50" text-anchor="end" fill="{HEX["text_muted"]}" font-size="9.5" font-family="Consolas, \'DejaVu Sans Mono\', monospace">SCEM MANGALURU · B.E. CSE · NODE ACTIVE</text>
</svg>
'''
    a_out = BANNERS_DIR / "about-terminal-header.svg"
    a_out.write_text(about_hdr_svg, encoding="utf-8")
    print(f"[SVG] Saved {a_out.relative_to(BANNERS_DIR.parent.parent)}")

    # Animated Git branching topology SVG
    git_svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="880" height="148" viewBox="0 0 880 148" role="img" aria-label="Animated Git Branching Topology">
  <rect width="880" height="148" rx="10" fill="{HEX["bg"]}"/>
  <rect x="4" y="4" width="872" height="140" rx="9" fill="{HEX["bg_sec"]}" stroke="{HEX["border"]}" stroke-width="1.5"/>
  <text x="24" y="28" fill="{HEX["cyan"]}" font-size="11.5" font-weight="bold" font-family="Consolas, \'DejaVu Sans Mono\', monospace">GIT_BRANCH_GRAPH // REPOSITORY EVOLUTION</text>
  <text x="856" y="28" text-anchor="end" fill="{HEX["emerald"]}" font-size="10" font-family="Consolas, \'DejaVu Sans Mono\', monospace">HEAD -&gt; main</text>
  <line x1="20" y1="38" x2="860" y2="38" stroke="{HEX["border"]}" stroke-width="1"/>

  <!-- Main branch rail -->
  <line x1="54" y1="74" x2="826" y2="74" stroke="{HEX["emerald"]}" stroke-width="2.5"/>
  <!-- Feature branches -->
  <path d="M 160 74 C 190 74, 195 52, 230 52 L 420 52 C 455 52, 460 74, 490 74" fill="none" stroke="{HEX["cyan"]}" stroke-width="2"/>
  <path d="M 300 74 C 330 74, 335 104, 370 104 L 620 104 C 655 104, 660 74, 690 74" fill="none" stroke="{HEX["cyan"]}" stroke-width="2"/>

  <!-- Animated commit pulse traveling main branch -->
  <circle cx="54" cy="74" r="3.5" fill="{HEX["text_pri"]}" stroke="{HEX["emerald"]}" stroke-width="1.5">
    <animate attributeName="cx" values="54;826" dur="4.0s" repeatCount="indefinite"/>
  </circle>
  <circle cx="230" cy="52" r="3" fill="{HEX["text_pri"]}" stroke="{HEX["cyan"]}" stroke-width="1.5">
    <animate attributeName="cx" values="230;420" dur="2.8s" repeatCount="indefinite"/>
  </circle>

  <!-- Commit nodes -->
  <circle cx="80" cy="74" r="5" fill="{HEX["emerald"]}" stroke="{HEX["bg"]}" stroke-width="1.5"/>
  <text x="80" y="94" text-anchor="middle" fill="{HEX["text_muted"]}" font-size="9" font-family="Consolas, \'DejaVu Sans Mono\', monospace">init</text>

  <circle cx="160" cy="74" r="5" fill="{HEX["emerald"]}" stroke="{HEX["bg"]}" stroke-width="1.5"/>
  <circle cx="265" cy="52" r="4.5" fill="{HEX["cyan"]}" stroke="{HEX["bg"]}" stroke-width="1.5"/>
  <text x="325" y="46" text-anchor="middle" fill="{HEX["cyan"]}" font-size="9" font-family="Consolas, \'DejaVu Sans Mono\', monospace">feat/cyberfusion + miniredis</text>
  <circle cx="385" cy="52" r="4.5" fill="{HEX["cyan"]}" stroke="{HEX["bg"]}" stroke-width="1.5"/>

  <circle cx="490" cy="74" r="5.5" fill="{HEX["emerald"]}" stroke="{HEX["bg"]}" stroke-width="1.5"/>
  <text x="490" y="92" text-anchor="middle" fill="{HEX["text_sec"]}" font-size="9" font-family="Consolas, \'DejaVu Sans Mono\', monospace">merge: systems</text>

  <circle cx="430" cy="104" r="4.5" fill="{HEX["cyan"]}" stroke="{HEX["bg"]}" stroke-width="1.5"/>
  <circle cx="555" cy="104" r="4.5" fill="{HEX["cyan"]}" stroke="{HEX["bg"]}" stroke-width="1.5"/>
  <text x="492" y="124" text-anchor="middle" fill="{HEX["cyan"]}" font-size="9" font-family="Consolas, \'DejaVu Sans Mono\', monospace">feat/engineer-os-3d-fabrication</text>

  <circle cx="690" cy="74" r="5.5" fill="{HEX["emerald"]}" stroke="{HEX["bg"]}" stroke-width="1.5"/>
  <circle cx="804" cy="74" r="6" fill="{HEX["emerald"]}" stroke="{HEX["text_pri"]}" stroke-width="1.5"/>
  <text x="804" y="94" text-anchor="middle" fill="{HEX["emerald"]}" font-size="9.5" font-weight="bold" font-family="Consolas, \'DejaVu Sans Mono\', monospace">main (live)</text>
</svg>
'''
    g_out = BANNERS_DIR / "git-branching.svg"
    g_out.write_text(git_svg, encoding="utf-8")
    print(f"[SVG] Saved {g_out.relative_to(BANNERS_DIR.parent.parent)}")

    # Technical header frame for preserved external GitHub Stats cards
    stats_hdr_svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="880" height="44" viewBox="0 0 880 44" role="img" aria-label="External GitHub Telemetry Cards Header">
  <rect width="880" height="44" rx="8" fill="{HEX["bg"]}"/>
  <rect x="2" y="2" width="876" height="40" rx="7" fill="{HEX["bg_sec"]}" stroke="{HEX["border"]}" stroke-width="1.5"/>
  <circle cx="22" cy="22" r="4" fill="{HEX["emerald"]}">
    <animate attributeName="opacity" values="1;0.35;1" dur="2.2s" repeatCount="indefinite"/>
  </circle>
  <text x="36" y="26" fill="{HEX["cyan"]}" font-size="11.5" font-weight="bold" font-family="Consolas, \'DejaVu Sans Mono\', monospace">EXTERNAL_TELEMETRY_MODULES // LIVE GITHUB STATS &amp; STREAK</text>
  <text x="858" y="26" text-anchor="end" fill="{HEX["text_muted"]}" font-size="10" font-family="Consolas, \'DejaVu Sans Mono\', monospace">PRESERVED LIVE CARDS</text>
</svg>
'''
    s_out = BANNERS_DIR / "stats-telemetry-header.svg"
    s_out.write_text(stats_hdr_svg, encoding="utf-8")
    print(f"[SVG] Saved {s_out.relative_to(BANNERS_DIR.parent.parent)}")


def generate_tech_architecture_strip() -> None:
    """Create processor-interconnect technology architecture diagram (tech-architecture-strip.gif)."""
    W, H = 880, 360
    f_hdr = load_mono_font(12, bold=True)
    f_cat = load_mono_font(11, bold=True)
    f_item = load_mono_font(10, bold=False)
    f_cpu = load_mono_font(13, bold=True)

    categories = [
        ("LANGUAGES", ["C", "C++", "Java 21", "Python", "TypeScript", "JavaScript", "PHP 8", "SQL"], CYAN),
        ("FRONTEND", ["React 19", "Next.js 15", "Tailwind CSS", "Framer Motion", "HTML5/CSS3", "Vite", "Electron"], EMERALD),
        ("BACKEND", ["FastAPI", "Node.js", "Express.js", "REST APIs", "Socket.IO", "RESP2/TCP", "PDO MVC"], CYAN),
        ("DATABASES", ["PostgreSQL", "Supabase", "MySQL/MariaDB", "MongoDB", "Redis", "In-Memory AOF"], EMERALD),
        ("AI & ML", ["PyTorch", "YOLOv8", "NumPy", "Pandas", "Gemini API", "ONNX", "Siamese U-Net"], CYAN),
        ("CLOUD & DEVOPS", ["AWS", "Azure", "Docker", "Vercel", "Render", "GitHub Actions", "Apache"], EMERALD),
        ("DEV TOOLS", ["Git", "Linux/Bash", "VS Code", "Postman", "JUnit/Pytest", "Jira", "Blender"], CYAN),
    ]

    base = Image.new("RGB", (W, H), BG)
    bd = ImageDraw.Draw(base)
    draw_tech_grid(bd, W, H, step=24, color=GRID_LINE, alpha_scale=0.55)
    bd.rounded_rectangle([12, 12, W - 12, H - 12], radius=10, fill=BG_SEC, outline=BORDER, width=1)
    bd.text((28, 22), "PROCESSOR_TECH_ARCHITECTURE // INTERCONNECTED STACK MATRIX", font=f_hdr, fill=CYAN)
    bd.text((W - 220, 22), "7 TIER BUS -> [RN] CORE", font=f_item, fill=TEXT_SEC)
    bd.line([(24, 44), (W - 24, 44)], fill=BORDER, width=1)

    # Vertical interconnect backbone linking all 7 subsystem tiers into [RN] STACK_BUS
    bus_x = 188
    bd.line([(bus_x, 68), (bus_x, 314)], fill=CYAN_DIM, width=3)
    # Right-side [RN] Stack Core Processor block placed in clear space (rows 4-6 right)
    cpu_box = (728, 188, 856, 276)
    bd.rounded_rectangle([cpu_box[0] + 4, cpu_box[1] + 4, cpu_box[2] + 4, cpu_box[3] + 4], radius=8, fill=(4, 7, 11), outline=(22, 33, 44), width=1)
    bd.rounded_rectangle(cpu_box, radius=8, fill=BG_ELEV, outline=CYAN, width=2)
    bd.text((792 - bd.textlength("[RN]", font=f_cpu) / 2, 210), "[RN]", font=f_cpu, fill=TEXT_PRI)
    bd.text((792 - bd.textlength("STACK_BUS", font=f_item) / 2, 234), "STACK_BUS", font=f_item, fill=EMERALD)

    # Top bus rail feeding [RN] core
    bd.line([(bus_x, 68), (792, 68), (792, cpu_box[1])], fill=EMERALD_DIM, width=2)

    row_y0 = 76
    row_h = 38
    pill_specs = []
    for r_idx, (cat, items, accent) in enumerate(categories):
        y = row_y0 + r_idx * row_h
        bd.rounded_rectangle([26, y, 160, y + 26], radius=4, fill=BG_ELEV, outline=BORDER, width=1)
        bd.text((36, y + 7), cat, font=f_cat, fill=accent)
        line_end = cpu_box[0] if 188 <= y + 13 <= 276 else W - 26
        bd.line([(160, y + 13), (line_end, y + 13)], fill=CYAN_DIM if accent == CYAN else EMERALD_DIM, width=2)
        bd.ellipse([bus_x - 3, y + 10, bus_x + 3, y + 16], fill=accent)

        px = 204
        max_x = (cpu_box[0] - 16) if (188 <= y + 13 <= 276) else (W - 28)
        for item in items:
            iw = int(bd.textlength(item, font=f_item)) + 16
            if px + iw > max_x:
                break
            pill_specs.append((px, y + 2, px + iw, y + 24, item))
            px += iw + 7

    n_frames = 36
    frames: list[Image.Image] = []
    for i in range(n_frames):
        t = i / n_frames
        img = base.copy()
        d = ImageDraw.Draw(img)
        vy = 314 - int(t * (314 - 68))
        d.ellipse([bus_x - 4, vy - 4, bus_x + 4, vy + 4], fill=TEXT_PRI, outline=EMERALD, width=1)
        bx = bus_x + int(((t * 2.0) % 1.0) * (792 - bus_x))
        d.ellipse([bx - 3, 65, bx + 3, 71], fill=EMERALD)

        for r_idx, (_, _, accent) in enumerate(categories):
            y = row_y0 + r_idx * row_h + 13
            line_end = cpu_box[0] if 188 <= y <= 276 else W - 26
            sig_x = 164 + int(((t + r_idx * 0.13) % 1.0) * (line_end - 170))
            d.ellipse([sig_x - 3, y - 3, sig_x + 3, y + 3], fill=TEXT_PRI, outline=accent, width=1)
            d.ellipse([30, y - 2, 34, y + 2], fill=accent)
        for x0, y0, x1, y1, item in pill_specs:
            d.rounded_rectangle([x0, y0, x1, y1], radius=4, fill=BG, outline=BORDER, width=1)
            d.text((x0 + 8, y0 + 6), item, font=f_item, fill=TEXT_PRI)
        frames.append(img)

    save_optimized_gif(frames, ANIM_DIR / "tech-architecture-strip.gif", durations_ms=110, colors=96, global_palette=True, delta_tolerance=4)


def generate_transmission_closing() -> None:
    """Create cinematic closing transmission GIF (processor standby, fading signals, blinking cursor)."""
    W, H = 880, 236
    f_hdr = load_mono_font(12, bold=True)
    f_main = load_mono_font(24, bold=True)
    f_sub = load_mono_font(14, bold=True)
    f_tag = load_mono_font(13, bold=False)
    f_micro = load_mono_font(10, bold=False)

    n_frames = 44
    frames: list[Image.Image] = []
    durations: list[int] = []

    for i in range(n_frames):
        t = i / (n_frames - 1)
        img = Image.new("RGB", (W, H), BG)
        d = ImageDraw.Draw(img)
        draw_tech_grid(d, W, H, step=24, color=GRID_LINE, alpha_scale=0.55)
        d.rounded_rectangle([14, 12, W - 14, H - 12], radius=10, fill=BG_SEC, outline=BORDER, width=2)
        draw_corner_brackets(d, (14, 12, W - 14, H - 12), length=16, color=lerp_color(EMERALD, CYAN_DIM, t * 0.6), width=2)

        # Mini [RN] Processor on left powering down smoothly (ACTIVE -> STANDBY)
        pwr = max(0.25, 1.0 - t * 0.75)
        cpu_col = lerp_color(BORDER, CYAN, pwr)
        d.rounded_rectangle([42, 66, 128, 152], radius=8, fill=BG_ELEV, outline=cpu_col, width=2)
        d.text((85 - d.textlength("RN", font=f_main) / 2, 86), "RN", font=f_main, fill=lerp_color(TEXT_SEC, TEXT_PRI, pwr))
        pwr_lbl = "ACTIVE" if i < 16 else ("DECAY" if i < 28 else "STANDBY")
        d.text((85 - d.textlength(pwr_lbl, font=f_micro) / 2, 126), pwr_lbl, font=f_micro, fill=lerp_color(TEXT_MUTED, EMERALD, pwr))

        # Fading signal trace from [RN] processor across panel
        sig_col = lerp_color(BG_SEC, CYAN, max(0.12, 1.0 - t * 0.85))
        d.line([(128, 109), (220, 109)], fill=sig_col, width=2)
        if i < 32:
            px = 130 + int(((i / 31.0) * 86))
            d.ellipse([px - 3, 106, px + 3, 112], fill=sig_col)

        d.text((34, 26), "NODE // RAJATH-NAYAKK  ·  ENGINEER.OS v3.0", font=f_hdr, fill=TEXT_MUTED)
        d.text((W - 190, 26), f"PWR_RAIL: {int(pwr * 100):03d}%", font=f_micro, fill=cpu_col)

        # Preserved closing message centered cleanly to the right of the mini CPU
        cx_msg = 505
        t1 = "END OF TRANSMISSION"
        tw1 = d.textlength(t1, font=f_main)
        d.text((cx_msg - tw1 / 2, 58), t1, font=f_main, fill=TEXT_PRI)

        pulse = 0.5 + 0.5 * math.sin(i * 0.4)
        dot_col = lerp_color(EMERALD_DIM, EMERALD, 0.45 + 0.55 * pulse)
        t2 = "SYSTEM STATUS: ONLINE"
        tw2 = d.textlength(t2, font=f_sub)
        tx2 = cx_msg - tw2 / 2 + 8
        d.ellipse([tx2 - 20, 105, tx2 - 10, 115], fill=dot_col)
        d.text((tx2, 102), t2, font=f_sub, fill=EMERALD)

        t3 = "Always learning. Always building."
        tw3 = d.textlength(t3, font=f_tag)
        d.text((cx_msg - tw3 / 2, 134), t3, font=f_tag, fill=CYAN)

        # Final blinking terminal cursor line
        prompt = "$ _session_standby "
        pw = d.textlength(prompt, font=f_micro)
        px_start = cx_msg - (pw + 8) / 2
        d.text((px_start, 166), prompt, font=f_micro, fill=TEXT_SEC)
        if (i % 4) < 2:
            d.rectangle([px_start + pw + 2, 166, px_start + pw + 9, 177], fill=EMERALD)

        # Fading carrier waveform along bottom
        amp = max(0.5, 4.5 * (1.0 - t * 0.85))
        wave_col = lerp_color(BG_SEC, EMERALD_DIM, max(0.25, 1.0 - t * 0.7))
        wave_pts = []
        for wx in range(44, W - 44, 12):
            wy = 198 + int(math.sin(wx * 0.045 + i * 0.35) * amp)
            wave_pts.append((wx, wy))
        d.line(wave_pts, fill=wave_col, width=1)

        frames.append(img)
        durations.append(120)

    save_optimized_gif(frames, ANIM_DIR / "transmission.gif", durations_ms=durations, colors=96, global_palette=True, delta_tolerance=4)


if __name__ == "__main__":
    generate_analytics_dashboard()
    generate_system_diagnostics()
    generate_timeline_and_dividers()
    generate_tech_architecture_strip()
    generate_transmission_closing()
