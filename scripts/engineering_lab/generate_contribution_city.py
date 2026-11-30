"""
CONTRIBUTION CITY Generator (`RAJATH / ENGINEERING LAB`).

Generates dual-theme isometric skyline SVGs strictly from live GitHub contributions:
  - 53 weeks x 7 days isometric grid with crisp empty plots for 0-count days
  - Logarithmic building height: math.log1p(count) / math.log1p(max_count)
  - Month axis labels placed along the isometric calendar baseline
  - Restraint-focused footer: actual totals, date range, and "NOT A SKILL SCORE"
"""

from __future__ import annotations

import json
import math
from datetime import datetime
from html import escape
from pathlib import Path
from typing import Any

from . import CONTRIB_DIR, DARK, LIGHT, ensure_lab_dirs
from .collect_contributions import CONTRIB_CACHE_PATH


def project_iso(x: float, y: float, z: float, scale: float = 10.0) -> tuple[float, float]:
    px = (x - y) * math.cos(math.pi / 6.0)
    py = (x + y) * math.sin(math.pi / 6.0) - z
    return px * scale, py * scale


def building_height(count: int, max_count: int) -> float:
    if count <= 0 or max_count <= 0:
        return 0.0
    return math.log1p(count) / math.log1p(max_count)


def _hex_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _rgb_hex(rgb: tuple[int, int, int]) -> str:
    return f"#{rgb[0]:02X}{rgb[1]:02X}{rgb[2]:02X}"


def _mix(c1: str, c2: str, t: float) -> str:
    t = max(0.0, min(1.0, t))
    a, b = _hex_rgb(c1), _hex_rgb(c2)
    return _rgb_hex((
        int(a[0] + (b[0] - a[0]) * t),
        int(a[1] + (b[1] - a[1]) * t),
        int(a[2] + (b[2] - a[2]) * t),
    ))


def _render_city_svg(data: dict[str, Any], theme: dict[str, str], is_dark: bool) -> str:
    weeks: list[list[dict[str, Any]]] = data.get("weeks", [])
    days: list[dict[str, Any]] = data.get("days", [])
    total = int(data.get("total_contributions", 0))
    active_days = int(data.get("active_days", 0))
    peak = data.get("max_single_day", {"date": "", "count": 0})
    max_count = max(1, int(peak.get("count", 1)))
    start_d = data.get("start_date", "")
    end_d = data.get("end_date", "")
    refreshed = str(data.get("collected_at", ""))[:10]

    W, H = 960, 480
    scale = 10.6
    max_h_units = 5.4
    plot_gap = 0.85

    mid_px, mid_py = project_iso(26.5, 3.5, 0.0, scale=scale)
    ox = W * 0.50 - mid_px
    oy = 282.0 - mid_py

    plots: list[tuple[int, int, int]] = []
    month_positions: dict[str, int] = {}
    for wi, wk in enumerate(weeks):
        for di, d in enumerate(wk):
            plots.append((wi, di, int(d.get("count", 0))))
            ds = str(d.get("date", ""))
            if len(ds) >= 7:
                ym = ds[:7]
                if ym not in month_positions:
                    month_positions[ym] = wi
    plots.sort(key=lambda item: (item[0] + item[1], item[0]))

    polys: list[str] = []
    flat_fill = _mix(theme["surface"], theme["secondary"], 0.72)
    flat_stroke = theme["border"]

    for x, y, cnt in plots:
        h_ratio = building_height(cnt, max_count)
        hz = h_ratio * max_h_units
        x0, x1 = x, x + plot_gap
        y0, y1 = y, y + plot_gap

        if cnt <= 0:
            p0 = project_iso(x0, y0, 0.0, scale)
            p1 = project_iso(x1, y0, 0.0, scale)
            p2 = project_iso(x1, y1, 0.0, scale)
            p3 = project_iso(x0, y1, 0.0, scale)
            pts_str = " ".join(f"{ox + px:.1f},{oy + py:.1f}" for px, py in (p0, p1, p2, p3))
            polys.append(f'<polygon points="{pts_str}" fill="{flat_fill}" stroke="{flat_stroke}" stroke-width="0.45"/>')
            continue

        base_top = _mix(theme["accent_blue"], theme["accent_teal"], min(1.0, 0.15 + 0.85 * h_ratio))
        top_col = _mix(base_top, "#FFFFFF" if is_dark else theme["surface"], 0.14 if is_dark else 0.06)
        right_col = _mix(base_top, theme["canvas"], 0.42 if is_dark else 0.25)
        left_col = _mix(base_top, theme["canvas"], 0.62 if is_dark else 0.40)

        b01 = project_iso(x0, y1, 0.0, scale)
        b11 = project_iso(x1, y1, 0.0, scale)
        b10 = project_iso(x1, y0, 0.0, scale)

        t00 = project_iso(x0, y0, hz, scale)
        t10 = project_iso(x1, y0, hz, scale)
        t11 = project_iso(x1, y1, hz, scale)
        t01 = project_iso(x0, y1, hz, scale)

        def fmt(pts):
            return " ".join(f"{ox + px:.1f},{oy + py:.1f}" for px, py in pts)

        polys.append(f'<polygon points="{fmt([t01, t11, b11, b01])}" fill="{left_col}" stroke="{theme["canvas"]}" stroke-width="0.35"/>')
        polys.append(f'<polygon points="{fmt([t11, t10, b10, b11])}" fill="{right_col}" stroke="{theme["canvas"]}" stroke-width="0.35"/>')
        polys.append(f'<polygon points="{fmt([t00, t10, t11, t01])}" fill="{top_col}" stroke="{theme["canvas"]}" stroke-width="0.35"/>')

    # Clean month labels spaced along bottom front axis (y = 8.4) skipping adjacent duplicates
    month_svg: list[str] = []
    last_mx = -999.0
    for ym, wi in sorted(month_positions.items()):
        lbl = datetime.strptime(ym, "%Y-%m").strftime("%b")
        mpx, mpy = project_iso(wi + 0.5, 8.6, 0.0, scale=scale)
        sx, sy = ox + mpx, oy + mpy
        if sx - last_mx >= 34.0:
            month_svg.append(f'<text x="{sx:.1f}" y="{sy:.1f}" text-anchor="middle" font-family="Consolas, monospace" font-size="10.5" fill="{theme["text_muted"]}">{escape(lbl)}</text>')
            last_mx = sx

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="Activity Contribution City">
  <rect x="0.75" y="0.75" width="{W - 1.5}" height="{H - 1.5}" rx="12" fill="{theme['surface']}" stroke="{theme['border']}" stroke-width="1.5"/>
  <text x="28" y="34" font-family="Consolas, monospace" font-size="11.5" font-weight="700" fill="{theme['accent_teal']}">ACTIVITY / CONTRIBUTION CITY</text>
  <text x="{W - 28}" y="34" text-anchor="end" font-family="Consolas, monospace" font-size="11" fill="{theme['text_muted']}">SNAPSHOT · {escape(refreshed)}</text>

  <text x="28" y="76" font-family="Segoe UI, Arial, sans-serif" font-size="30" font-weight="700" fill="{theme['text_primary']}">{total:,} contributions</text>
  <text x="28" y="100" font-family="Consolas, monospace" font-size="11.5" fill="{theme['text_secondary']}">{escape(start_d)} — {escape(end_d)} | {active_days} active days</text>

  {"".join(polys)}
  {"".join(month_svg)}

  <line x1="28" y1="428" x2="{W - 28}" y2="428" stroke="{theme['border']}" stroke-width="1"/>
  <text x="28" y="454" font-family="Consolas, monospace" font-size="11" fill="{theme['text_muted']}">Each plot = one day / Building height = logarithmic contribution count</text>
  <text x="{W - 28}" y="454" text-anchor="end" font-family="Consolas, monospace" font-size="11" font-weight="700" fill="{theme['accent_teal']}">NOT A SKILL SCORE</text>
</svg>'''


def generate_contribution_city() -> dict[str, Path]:
    ensure_lab_dirs()
    data = json.loads(CONTRIB_CACHE_PATH.read_text(encoding="utf-8"))
    out: dict[str, Path] = {}
    for mode, theme, is_dark in [("dark", DARK, True), ("light", LIGHT, False)]:
        p = CONTRIB_DIR / f"contribution-city-{mode}.svg"
        p.write_text(_render_city_svg(data, theme, is_dark=is_dark), encoding="utf-8")
        print(f"[CITY] Wrote {p.name} ({p.stat().st_size / 1024:.1f} KB)")
        out[mode] = p
    return out


if __name__ == "__main__":
    generate_contribution_city()
