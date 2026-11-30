"""
Flagship Project Architecture Diagram Generator (Dual-Theme Clean Vector SVGs).

Generates crisp dark and light semantic architecture diagrams derived directly from
verified repository internals for all four flagship projects:
  1. MiniRedis Java (`miniredis-arch-dark.svg` / `miniredis-arch-light.svg`)
  2. CyberFusion (`cyberfusion-arch-dark.svg` / `cyberfusion-arch-light.svg`)
  3. NOVA Browser (`novabrowser-arch-dark.svg` / `novabrowser-arch-light.svg`)
  4. SolSafe (`solsafe-arch-dark.svg` / `solsafe-arch-light.svg`)
"""

from __future__ import annotations

from html import escape
from pathlib import Path

from . import DARK, LIGHT, PROJECTS_DIR, ensure_lab_dirs


def _node(x: int, y: int, w: int, h: int, title: str, sub: str, theme: dict[str, str], accent: str | None = None) -> str:
    stroke = accent or theme["border"]
    title_col = theme["text_primary"]
    sub_col = theme["text_secondary"]
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="7" fill="{theme["secondary"]}" stroke="{stroke}" stroke-width="1.3"/>\n'
        f'<text x="{x + w/2}" y="{y + 22}" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="12.5" font-weight="600" fill="{title_col}">{escape(title)}</text>\n'
        f'<text x="{x + w/2}" y="{y + 39}" text-anchor="middle" font-family="Consolas, monospace" font-size="10.2" fill="{sub_col}">{escape(sub)}</text>'
    )


def _arrow(x1: float, y1: float, x2: float, y2: float, col: str) -> str:
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{col}" stroke-width="1.6" marker-end="url(#arr)"/>'


def _svg_wrap(w: int, h: int, theme: dict[str, str], header: str, tag: str, body: str) -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="{escape(header)}">
  <defs>
    <marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="{theme['accent_teal']}"/>
    </marker>
  </defs>
  <rect x="0.75" y="0.75" width="{w - 1.5}" height="{h - 1.5}" rx="10" fill="{theme['surface']}" stroke="{theme['border']}" stroke-width="1.5"/>
  <text x="20" y="28" font-family="Consolas, monospace" font-size="11" font-weight="700" fill="{theme['accent_teal']}">{escape(tag)}</text>
  <text x="{w - 20}" y="28" text-anchor="end" font-family="Segoe UI, Arial, sans-serif" font-size="12" font-weight="600" fill="{theme['text_secondary']}">{escape(header)}</text>
  <line x1="20" y1="39" x2="{w - 20}" y2="39" stroke="{theme['border']}" stroke-width="1"/>
  {body}
</svg>'''


def _build_miniredis(theme: dict[str, str]) -> str:
    w, h = 760, 260
    t, b = theme["accent_teal"], theme["accent_blue"]
    parts = [
        _node(24, 62, 130, 52, "Redis CLI", "TCP Client", theme, b),
        _node(190, 62, 146, 52, "TCP Server", "SO_REUSEADDR Pool", theme, t),
        _node(372, 62, 162, 52, "RESP2 Parser", "Streaming Decoder", theme, b),
        _node(570, 62, 164, 52, "Dispatcher", "MULTI / AUTH / EXEC", theme, t),
        _arrow(154, 88, 187, 88, t),
        _arrow(336, 88, 369, 88, t),
        _arrow(534, 88, 567, 88, t),
        # Fan down to storage / TTL / AOF
        _node(110, 174, 172, 54, "Concurrent Store", "String/List/Set/Hash", theme, t),
        _node(304, 174, 162, 54, "TTL Engine", "Passive + Active Purge", theme, b),
        _node(488, 174, 186, 54, "AOF Persistence", "fsync + Crash Replay", theme, t),
        f'<path d="M 652 114 L 652 142 L 196 142 L 196 171" fill="none" stroke="{t}" stroke-width="1.5" marker-end="url(#arr)"/>',
        f'<path d="M 385 142 L 385 171" fill="none" stroke="{t}" stroke-width="1.5" marker-end="url(#arr)"/>',
        f'<path d="M 581 142 L 581 171" fill="none" stroke="{t}" stroke-width="1.5" marker-end="url(#arr)"/>',
    ]
    return _svg_wrap(w, h, theme, "MiniRedis Java — Request & Persistence Pipeline", "SYSTEMS // JAVA 21", "\n  ".join(parts))


def _build_cyberfusion(theme: dict[str, str]) -> str:
    w, h = 760, 220
    t, b = theme["accent_teal"], theme["accent_blue"]
    boxes = [
        (22, 74, 114, 56, "Evidence Input", "Upload Stream"),
        (164, 74, 120, 56, "Case Workspace", "Access Control"),
        (312, 74, 146, 56, "Integrity Chain", "SHA-256 + Ed25519"),
        (486, 74, 130, 56, "Analysis Core", "FastAPI + ML"),
        (644, 74, 96, 56, "Audit Report", "PDF + Logs"),
    ]
    parts = []
    for idx, (x, y, bw, bh, title, sub) in enumerate(boxes):
        parts.append(_node(x, y, bw, bh, title, sub, theme, t if idx % 2 == 0 else b))
        if idx < len(boxes) - 1:
            nx = boxes[idx + 1][0]
            parts.append(_arrow(x + bw, y + 28, nx - 3, y + 28, t))
    parts.append(
        f'<text x="24" y="182" font-family="Consolas, monospace" font-size="11" fill="{theme["text_muted"]}">'
        f'Scope note: Collaborative / forked project (upstream Pavan-2005-K/cyber) with Supabase PostgreSQL &amp; audit trails.</text>'
    )
    return _svg_wrap(w, h, theme, "CyberFusion — Evidence & Integrity Workflow", "SECURITY // TEAM PROJECT", "\n  ".join(parts))


def _build_novabrowser(theme: dict[str, str]) -> str:
    w, h = 760, 250
    t, b = theme["accent_teal"], theme["accent_blue"]
    parts = [
        _node(250, 54, 260, 48, "Browser Interface (React 19)", "Multi-Profile Tabs & Controls", theme, b),
        _node(230, 118, 300, 46, "Electron Main Process", "IPC Gate & Partition Coordinator", theme, t),
        _arrow(380, 102, 380, 115, t),
        _node(24, 186, 166, 48, "Session Isolation", "RAM Incognito Partitions", theme, b),
        _node(206, 186, 166, 48, "Request Filtering", "@ghostery/adblocker", theme, t),
        _node(388, 186, 166, 48, "Offline Sentinel", "Local threats.json Check", theme, b),
        _node(570, 186, 166, 48, "Encrypted Vault", "AES-256-GCM + PBKDF2", theme, t),
        f'<path d="M 380 164 L 380 175 M 107 175 L 653 175 M 107 175 L 107 183 M 289 175 L 289 183 M 471 175 L 471 183 M 653 175 L 653 183" fill="none" stroke="{t}" stroke-width="1.5"/>',
    ]
    return _svg_wrap(w, h, theme, "NOVA Browser — Main Process Isolation Architecture", "PRIVACY // ELECTRON", "\n  ".join(parts))


def _build_solsafe(theme: dict[str, str]) -> str:
    w, h = 760, 220
    t, b = theme["accent_teal"], theme["accent_blue"]
    boxes = [
        (20, 74, 114, 56, "English Intent", "Prompt + Book"),
        (160, 74, 114, 56, "Tx Builder", "VersionedTx"),
        (300, 74, 116, 56, "Simulation", "Devnet RPC"),
        (442, 74, 134, 56, "Risk Engine", "Deterministic"),
        (602, 74, 138, 56, "AI + Sign Gate", "Plain English"),
    ]
    parts = []
    for idx, (x, y, bw, bh, title, sub) in enumerate(boxes):
        parts.append(_node(x, y, bw, bh, title, sub, theme, t if idx % 2 == 0 else b))
        if idx < len(boxes) - 1:
            nx = boxes[idx + 1][0]
            parts.append(_arrow(x + bw, y + 28, nx - 3, y + 28, t))
    parts.append(
        f'<text x="24" y="182" font-family="Consolas, monospace" font-size="11" fill="{theme["text_muted"]}">'
        f'Scope note: Solana Devnet prototype — critical safety rules evaluated deterministically before confirmation.</text>'
    )
    return _svg_wrap(w, h, theme, "SolSafe — Pre-Signing Simulation Pipeline (Devnet)", "WEB3 SAFETY // TYPESCRIPT", "\n  ".join(parts))


def generate_project_svgs() -> list[Path]:
    ensure_lab_dirs()
    builders = {
        "miniredis-arch": _build_miniredis,
        "cyberfusion-arch": _build_cyberfusion,
        "novabrowser-arch": _build_novabrowser,
        "solsafe-arch": _build_solsafe,
    }
    written: list[Path] = []
    for slug, fn in builders.items():
        for mode, theme in [("dark", DARK), ("light", LIGHT)]:
            p = PROJECTS_DIR / f"{slug}-{mode}.svg"
            p.write_text(fn(theme), encoding="utf-8")
            written.append(p)
    print(f"[PROJECTS] Generated {len(written)} dual-theme flagship architecture SVGs.")
    return written


if __name__ == "__main__":
    generate_project_svgs()
