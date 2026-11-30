"""
ENGINEERING KNOWLEDGE GRAPH Generator (`RAJATH / ENGINEERING LAB`).

Generates a deterministic, readable, non-tangled dual-theme SVG connecting
verified languages/runtimes -> public repositories -> computer science domains
without fabricating proficiency percentages.
"""

from __future__ import annotations

from html import escape
from pathlib import Path

from . import DARK, KNOWLEDGE_DIR, LIGHT, ensure_lab_dirs


LEFT_TECH = [
    ("java", "Java 21", "Sockets, Threads, AOF"),
    ("python", "Python", "FastAPI, ML, PyTorch"),
    ("ts", "TypeScript / JS", "React, Next.js, Node"),
    ("pg", "PostgreSQL / SQL", "Supabase, SQLite, Schema"),
    ("elec", "Electron / Web3", "IPC, Solana Devnet"),
]

CENTER_PROJECTS = [
    ("mredis", "MiniRedis Java", "Solo · 82 JUnit pass"),
    ("cyber", "CyberFusion", "Team Fork · Forensics"),
    ("nova", "NOVA Browser", "Desktop Privacy"),
    ("solsafe", "SolSafe", "Devnet Wallet Safety"),
    ("bhuvi", "Bhuvirakshan", "Geospatial AI"),
    ("web", "HackHub / TaskBuddy", "Live Full-Stack Apps"),
]

RIGHT_DOMAINS = [
    ("sys", "Systems & DB Internals", "RESP2, TTL, WAL/AOF"),
    ("ai", "Applied AI & Vision", "Siamese U-Net, LLM+Zod"),
    ("sec", "Security & Privacy", "SHA-256, Ed25519, AES-GCM"),
    ("fs", "Backend & Full-Stack", "REST, Socket.IO, SSR"),
]

EDGES_L_C = [
    ("java", "mredis"),
    ("python", "cyber"),
    ("python", "bhuvi"),
    ("ts", "nova"),
    ("ts", "solsafe"),
    ("ts", "web"),
    ("pg", "cyber"),
    ("pg", "web"),
    ("elec", "nova"),
    ("elec", "solsafe"),
]

EDGES_C_R = [
    ("mredis", "sys"),
    ("cyber", "sec"),
    ("cyber", "ai"),
    ("nova", "sec"),
    ("nova", "sys"),
    ("solsafe", "sec"),
    ("solsafe", "ai"),
    ("bhuvi", "ai"),
    ("bhuvi", "fs"),
    ("web", "fs"),
]


def _render_graph(theme: dict[str, str]) -> str:
    W, H = 960, 440
    pos: dict[str, tuple[float, float, float, float]] = {}

    def layout_col(items, x, y0, y1, bw, bh):
        step = (y1 - y0 - bh) / max(len(items) - 1, 1)
        out_svg = []
        for idx, (nid, title, sub) in enumerate(items):
            y = y0 + idx * step
            pos[nid] = (x, y, bw, bh)
            out_svg.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw}" height="{bh}" rx="7" fill="{theme["secondary"]}" stroke="{theme["border"]}" stroke-width="1.2"/>\n'
                f'<text x="{x + bw/2:.1f}" y="{y + 19:.1f}" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="12" font-weight="600" fill="{theme["text_primary"]}">{escape(title)}</text>\n'
                f'<text x="{x + bw/2:.1f}" y="{y + 34:.1f}" text-anchor="middle" font-family="Consolas, monospace" font-size="9.8" fill="{theme["text_secondary"]}">{escape(sub)}</text>'
            )
        return out_svg

    nodes_svg = []
    nodes_svg.extend(layout_col(LEFT_TECH, 36, 78, 396, 178, 46))
    nodes_svg.extend(layout_col(CENTER_PROJECTS, 378, 72, 404, 200, 44))
    nodes_svg.extend(layout_col(RIGHT_DOMAINS, 738, 86, 386, 186, 50))

    edges_svg = []
    for i, (src, dst) in enumerate(EDGES_L_C):
        sx, sy, sw, sh = pos[src]
        dx, dy, dw, dh = pos[dst]
        x1, y1 = sx + sw, sy + sh / 2
        x2, y2 = dx, dy + dh / 2
        mx = (x1 + x2) / 2
        col = theme["accent_blue"] if i % 2 == 0 else theme["accent_teal"]
        edges_svg.append(f'<path d="M {x1:.1f} {y1:.1f} C {mx:.1f} {y1:.1f}, {mx:.1f} {y2:.1f}, {x2:.1f} {y2:.1f}" fill="none" stroke="{col}" stroke-opacity="0.55" stroke-width="1.6"/>')

    for i, (src, dst) in enumerate(EDGES_C_R):
        sx, sy, sw, sh = pos[src]
        dx, dy, dw, dh = pos[dst]
        x1, y1 = sx + sw, sy + sh / 2
        x2, y2 = dx, dy + dh / 2
        mx = (x1 + x2) / 2
        col = theme["accent_teal"] if i % 2 == 0 else theme["accent_blue"]
        edges_svg.append(f'<path d="M {x1:.1f} {y1:.1f} C {mx:.1f} {y1:.1f}, {mx:.1f} {y2:.1f}, {x2:.1f} {y2:.1f}" fill="none" stroke="{col}" stroke-opacity="0.55" stroke-width="1.6"/>')

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="Engineering Knowledge Graph linking verified stack to repositories and domains">
  <rect x="0.75" y="0.75" width="{W - 1.5}" height="{H - 1.5}" rx="12" fill="{theme['surface']}" stroke="{theme['border']}" stroke-width="1.5"/>
  <text x="36" y="34" font-family="Consolas, monospace" font-size="11.5" font-weight="700" fill="{theme['accent_teal']}">ENGINEERING KNOWLEDGE GRAPH // MANIFEST-VERIFIED DEPENDENCY MAP</text>
  <text x="{W - 36}" y="34" text-anchor="end" font-family="Consolas, monospace" font-size="10.5" fill="{theme['text_muted']}">STACK -&gt; REPOSITORIES -&gt; DOMAINS</text>
  <line x1="36" y1="48" x2="{W - 36}" y2="48" stroke="{theme['border']}" stroke-width="1"/>

  <text x="125" y="66" text-anchor="middle" font-family="Consolas, monospace" font-size="10.5" fill="{theme['text_muted']}">LANGUAGES &amp; RUNTIMES</text>
  <text x="478" y="62" text-anchor="middle" font-family="Consolas, monospace" font-size="10.5" fill="{theme['text_muted']}">VERIFIED REPOSITORIES</text>
  <text x="831" y="72" text-anchor="middle" font-family="Consolas, monospace" font-size="10.5" fill="{theme['text_muted']}">CS &amp; ENGINEERING DOMAINS</text>

  {"".join(edges_svg)}
  {"".join(nodes_svg)}

  <text x="36" y="{H - 14}" font-family="Consolas, monospace" font-size="10" fill="{theme['text_muted']}">Connections derived from inspected project manifests and source files (no proficiency percentages claimed).</text>
</svg>'''


def generate_knowledge_graph() -> dict[str, Path]:
    ensure_lab_dirs()
    out: dict[str, Path] = {}
    for mode, theme in [("dark", DARK), ("light", LIGHT)]:
        p = KNOWLEDGE_DIR / f"knowledge-graph-{mode}.svg"
        p.write_text(_render_graph(theme), encoding="utf-8")
        print(f"[GRAPH] Wrote {p.name} ({p.stat().st_size / 1024:.1f} KB)")
        out[mode] = p
    return out


if __name__ == "__main__":
    generate_knowledge_graph()
