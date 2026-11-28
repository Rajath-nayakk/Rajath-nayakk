"""
Generates the animated ENGINEER.OS Ecosystem Circuit Diagram (engineering-circuit.gif)
and the animated Real-Data GitHub Contribution Circuit Board (contribution-circuit.gif).
"""

from __future__ import annotations

import math

from PIL import Image, ImageDraw

from common import (
    ANIM_DIR,
    BG,
    BG_ELEV,
    BG_SEC,
    BORDER,
    CYAN,
    CYAN_DIM,
    EMERALD,
    EMERALD_DIM,
    GRID_LINE,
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


def _polyline_point(pts: list[tuple[float, float]], t: float) -> tuple[float, float]:
    """Interpolate a point at normalized parameter t in [0, 1] along a polyline."""
    t = max(0.0, min(1.0, t))
    segs = []
    total = 0.0
    for a, b in zip(pts[:-1], pts[1:]):
        d = math.hypot(b[0] - a[0], b[1] - a[1])
        segs.append((a, b, d))
        total += d
    if total <= 0:
        return pts[0]
    target = t * total
    acc = 0.0
    for a, b, d in segs:
        if acc + d >= target or d == 0:
            lt = (target - acc) / d if d > 0 else 0.0
            return (a[0] + (b[0] - a[0]) * lt, a[1] + (b[1] - a[1]) * lt)
        acc += d
    return pts[-1]


def generate_engineering_circuit() -> None:
    """Create symmetrical animated engineering ecosystem PCB (engineering-circuit.gif)."""
    W, H = 880, 470
    cx, cy = W // 2, 260

    f_hdr = load_mono_font(12, bold=True)
    f_cpu = load_mono_font(16, bold=True)
    f_sub = load_mono_font(10, bold=False)
    f_node = load_mono_font(12, bold=True)

    # 11 verified engineering domains arranged symmetrically around ENGINEER.OS CPU
    left_domains = [
        "Artificial Intelligence",
        "Machine Learning",
        "Cybersecurity",
        "Digital Forensics",
        "Software Engineering",
    ]
    right_domains = [
        "Backend Development",
        "Frontend Development",
        "Database Management",
        "Cloud Computing",
        "Distributed Systems",
    ]
    top_domain = "Data Structures & Algorithms"

    box_w, box_h = 212, 38
    left_x = 34
    right_x = W - 34 - box_w
    y_positions = [108, 174, 240, 306, 372]

    # CPU geometry
    cpu_w, cpu_h = 166, 126
    cpu_box = (cx - cpu_w // 2, cy - cpu_h // 2, cx + cpu_w // 2, cy + cpu_h // 2)

    # Top domain box
    top_w, top_h = 264, 38
    top_box = (cx - top_w // 2, 56, cx + top_w // 2, 56 + top_h)

    # Build PCB trace routes: (polyline_points, color, phase_offset, label_box, label_text)
    routes = []
    # Top trace
    routes.append((
        [(cx, top_box[3]), (cx, cpu_box[1])],
        EMERALD,
        0.0,
        top_box,
        top_domain,
    ))

    # Left 5 traces
    for idx, name in enumerate(left_domains):
        by = y_positions[idx]
        lbox = (left_x, by, left_x + box_w, by + box_h)
        start_pt = (left_x + box_w, by + box_h // 2)
        pin_y = cpu_box[1] + 22 + idx * 20
        mid_x1 = left_x + box_w + 38 + (2 - abs(idx - 2)) * 12
        end_pt = (cpu_box[0], pin_y)
        pts = [start_pt, (mid_x1, start_pt[1]), (mid_x1, pin_y), end_pt]
        col = CYAN if idx % 2 == 0 else EMERALD
        routes.append((pts, col, idx * 0.17, lbox, name))

    # Right 5 traces (mirrored symmetrically)
    for idx, name in enumerate(right_domains):
        by = y_positions[idx]
        rbox = (right_x, by, right_x + box_w, by + box_h)
        start_pt = (right_x, by + box_h // 2)
        pin_y = cpu_box[1] + 22 + idx * 20
        mid_x1 = right_x - 38 - (2 - abs(idx - 2)) * 12
        end_pt = (cpu_box[2], pin_y)
        pts = [start_pt, (mid_x1, start_pt[1]), (mid_x1, pin_y), end_pt]
        col = EMERALD if idx % 2 == 0 else CYAN
        routes.append((pts, col, 0.1 + idx * 0.17, rbox, name))

    # Pre-render static PCB layer
    base = Image.new("RGB", (W, H), BG)
    bd = ImageDraw.Draw(base)
    draw_tech_grid(bd, W, H, step=24, color=GRID_LINE, alpha_scale=0.65)
    bd.rounded_rectangle([12, 12, W - 12, H - 12], radius=10, fill=BG, outline=BORDER, width=1)
    bd.text((28, 22), "ENGINEER.OS // SYSTEMS & DOMAIN ECOSYSTEM BUS", font=f_hdr, fill=CYAN)
    bd.text((W - 210, 22), "11 CORE DOMAINS LINKED", font=f_sub, fill=TEXT_SEC)

    # Draw static PCB traces, shadow vias, and 3D-beveled domain cards
    for pts, col, _, lbox, name in routes:
        trace_col = CYAN_DIM if col == CYAN else EMERALD_DIM
        bd.line(pts, fill=trace_col, width=2)
        for p in pts[1:-1]:
            bd.ellipse([p[0] - 3, p[1] - 3, p[0] + 3, p[1] + 3], fill=BG_SEC, outline=trace_col, width=1)
        # Subtle 3D drop bevel behind domain card
        bd.rounded_rectangle([lbox[0] + 3, lbox[1] + 3, lbox[2] + 3, lbox[3] + 3], radius=6, fill=(4, 7, 11), outline=(22, 33, 44), width=1)
        bd.rounded_rectangle(lbox, radius=6, fill=BG_SEC, outline=BORDER, width=1)
        # Pin solder pad
        if lbox == top_box:
            bd.ellipse([cx - 3, lbox[3] - 3, cx + 3, lbox[3] + 3], fill=col)
        elif lbox[0] < cx:
            bd.ellipse([lbox[2] - 3, (lbox[1] + lbox[3]) // 2 - 3, lbox[2] + 3, (lbox[1] + lbox[3]) // 2 + 3], fill=col)
        else:
            bd.ellipse([lbox[0] - 3, (lbox[1] + lbox[3]) // 2 - 3, lbox[0] + 3, (lbox[1] + lbox[3]) // 2 + 3], fill=col)

        tw = bd.textlength(name, font=f_node)
        tx = lbox[0] + ((lbox[2] - lbox[0]) - tw) / 2
        ty = lbox[1] + 12
        bd.text((tx, ty), name, font=f_node, fill=TEXT_PRI)

    # Central CPU 3D extruded housing + gold/steel pins
    bd.rounded_rectangle([cpu_box[0] + 6, cpu_box[1] + 6, cpu_box[2] + 6, cpu_box[3] + 6], radius=10, fill=(4, 7, 11), outline=(22, 33, 44), width=1)
    for p_i in range(5):
        py = cpu_box[1] + 22 + p_i * 20
        bd.rectangle([cpu_box[0] - 7, py - 2, cpu_box[0], py + 2], fill=TEXT_SEC)
        bd.rectangle([cpu_box[2], py - 2, cpu_box[2] + 7, py + 2], fill=TEXT_SEC)
    for p_i in range(4):
        px = cpu_box[0] + 28 + p_i * 36
        bd.rectangle([px - 2, cpu_box[1] - 7, px + 2, cpu_box[1]], fill=TEXT_SEC)
        bd.rectangle([px - 2, cpu_box[3], px + 2, cpu_box[3] + 7], fill=TEXT_SEC)

    bd.rounded_rectangle(cpu_box, radius=10, fill=BG_ELEV, outline=CYAN, width=2)
    draw_corner_brackets(bd, (cpu_box[0] - 6, cpu_box[1] - 6, cpu_box[2] + 6, cpu_box[3] + 6), length=12, color=EMERALD, width=2)

    bd.text((28, H - 30), "ARCH: SYMMETRIC_BUS // 11-DOMAIN BI-DIRECTIONAL TELEMETRY", font=f_sub, fill=TEXT_MUTED)
    bd.text((W - 210, H - 30), "CORE: ENGINEER.OS [RN]", font=f_sub, fill=EMERALD)

    n_frames = 44
    frames: list[Image.Image] = []
    for i in range(n_frames):
        t = i / n_frames
        img = base.copy()
        d = ImageDraw.Draw(img)

        for pts, col, phase, _, _ in routes:
            tf = (t + phase) % 1.0
            px, py = _polyline_point(pts, tf)
            px_t, py_t = _polyline_point(pts, max(0.0, tf - 0.08))
            d.line([(px_t, py_t), (px, py)], fill=col, width=2)
            d.ellipse([px - 4, py - 4, px + 4, py + 4], fill=TEXT_PRI, outline=col, width=1)

            tr = 1.0 - ((t + phase + 0.5) % 1.0)
            rx, ry = _polyline_point(pts, tr)
            d.ellipse([rx - 2, ry - 2, rx + 2, ry + 2], fill=col)

        pulse = 0.5 + 0.5 * math.sin(t * 2 * math.pi)
        die_col = lerp_color(CYAN_DIM, EMERALD, 0.35 + 0.65 * pulse)
        d.rounded_rectangle([cx - 64, cy - 38, cx + 64, cy + 38], radius=6, fill=BG_SEC, outline=die_col, width=2)
        tw_c = d.textlength("ENGINEER.OS", font=f_cpu)
        d.text((cx - tw_c / 2, cy - 22), "ENGINEER.OS", font=f_cpu, fill=TEXT_PRI)
        tw_s = d.textlength("[RN] CORE CPU", font=f_sub)
        d.text((cx - tw_s / 2, cy + 2), "[RN] CORE CPU", font=f_sub, fill=EMERALD)
        d.ellipse([cx - 4, cy + 20, cx + 4, cy + 28], fill=lerp_color(EMERALD_DIM, EMERALD, pulse))

        frames.append(img)

    save_optimized_gif(frames, ANIM_DIR / "engineering-circuit.gif", durations_ms=110, colors=128, global_palette=True, delta_tolerance=4)


def generate_contribution_circuit() -> None:
    """Create real-data animated GitHub contribution circuit board (contribution-circuit.gif)."""
    data = fetch_github_data()
    c_info = data["contributions"]
    days = c_info["days"]
    total = c_info["total_last_year"]
    active_days = c_info["active_days"]
    longest_streak = c_info["longest_streak"]
    start_date = c_info["start_date"]
    end_date = c_info["end_date"]

    W, H = 880, 380
    f_hdr = load_mono_font(12, bold=True)
    f_sub = load_mono_font(11, bold=False)
    f_cpu = load_mono_font(13, bold=True)

    cols = 53
    rows = 7
    cell_sz = 11
    gap = 4
    grid_w = cols * (cell_sz + gap) - gap
    gx0 = (W - grid_w) // 2
    gy0 = 66

    level_colors = {
        0: (17, 26, 36),
        1: (16, 78, 54),
        2: (24, 138, 86),
        3: (40, 200, 114),
        4: EMERALD,
    }

    cells = []
    active_cols = set()
    for idx, d_rec in enumerate(days[: cols * rows]):
        col = idx // rows
        row = idx % rows
        x = gx0 + col * (cell_sz + gap)
        y = gy0 + row * (cell_sz + gap)
        lvl = int(d_rec.get("level", 0))
        cnt = int(d_rec.get("count", 0))
        cells.append((x, y, col, row, lvl, cnt))
        if lvl >= 2:
            active_cols.add(col)

    cpu_cx, cpu_cy = W // 2, 290
    cpu_box = (cpu_cx - 154, cpu_cy - 38, cpu_cx + 154, cpu_cy + 38)

    sorted_act = sorted(active_cols)
    if sorted_act:
        step = max(1, len(sorted_act) // 12)
        wired_cols = sorted_act[::step][:12]
    else:
        wired_cols = [10, 20, 30, 40]

    trace_routes = []
    grid_bottom_y = gy0 + rows * (cell_sz + gap) - gap
    for wi, wc in enumerate(wired_cols):
        tx = gx0 + wc * (cell_sz + gap) + cell_sz // 2
        bus_y = grid_bottom_y + 20 + (wi % 4) * 7
        target_x = cpu_box[0] + 22 + wi * 24
        pts = [(tx, grid_bottom_y + 2), (tx, bus_y), (target_x, bus_y), (target_x, cpu_box[1])]
        trace_routes.append((pts, CYAN if wi % 2 == 0 else EMERALD, wi * 0.13))

    # Also add lateral side data buses feeding CPU left & right pins
    trace_routes.append(([(gx0 - 14, gy0 + 48), (64, gy0 + 48), (64, cpu_cy), (cpu_box[0], cpu_cy)], CYAN, 0.25))
    trace_routes.append(([(gx0 + grid_w + 14, gy0 + 48), (W - 64, gy0 + 48), (W - 64, cpu_cy), (cpu_box[2], cpu_cy)], EMERALD, 0.75))

    base = Image.new("RGB", (W, H), BG)
    bd = ImageDraw.Draw(base)
    draw_tech_grid(bd, W, H, step=24, color=GRID_LINE, alpha_scale=0.55)
    bd.rounded_rectangle([12, 12, W - 12, H - 12], radius=10, fill=BG, outline=BORDER, width=1)
    bd.text((28, 22), "CONTRIBUTION_CIRCUIT // REAL GITHUB TELEMETRY PCB", font=f_hdr, fill=CYAN)
    bd.text((W - 260, 22), f"WINDOW: {start_date} -> {end_date}", font=f_sub, fill=TEXT_SEC)

    # 3D beveled matrix backplane
    bd.rounded_rectangle([gx0 - 11, gy0 - 9, gx0 + grid_w + 17, grid_bottom_y + 15], radius=8, fill=(4, 7, 11), outline=(22, 33, 44), width=1)
    bd.rounded_rectangle([gx0 - 14, gy0 - 12, gx0 + grid_w + 14, grid_bottom_y + 12], radius=8, fill=BG_SEC, outline=BORDER, width=1)

    for pts, col, _ in trace_routes:
        bd.line(pts, fill=CYAN_DIM if col == CYAN else EMERALD_DIM, width=2)
        for p in pts[1:-1]:
            bd.ellipse([p[0] - 2, p[1] - 2, p[0] + 2, p[1] + 2], fill=BORDER)

    for x, y, _, _, lvl, _ in cells:
        c = level_colors.get(lvl, level_colors[0])
        bd.rounded_rectangle([x, y, x + cell_sz, y + cell_sz], radius=2, fill=c, outline=(12, 18, 26))
        if lvl >= 3:
            bd.point((x + 3, y + 3), fill=TEXT_PRI)

    bd.text((28, H - 28), f"TOTAL: {total:,} CONTRIBUTIONS  |  ACTIVE_DAYS: {active_days}  |  LONGEST_STREAK: {longest_streak}d", font=f_sub, fill=TEXT_PRI)
    bd.text((W - 180, H - 28), "SOURCE: GITHUB LIVE", font=f_sub, fill=EMERALD)

    n_frames = 48
    frames: list[Image.Image] = []
    for i in range(n_frames):
        t = i / n_frames
        img = base.copy()
        d = ImageDraw.Draw(img)

        scan_x = gx0 + int(t * grid_w)
        d.line([(scan_x, gy0 - 6), (scan_x, grid_bottom_y + 6)], fill=CYAN, width=1)

        for x, y, _, _, lvl, _ in cells:
            if lvl > 0 and abs((x + cell_sz // 2) - scan_x) < 16:
                c_hi = lerp_color(level_colors[lvl], CYAN if lvl < 3 else TEXT_PRI, 0.5)
                d.rounded_rectangle([x, y, x + cell_sz, y + cell_sz], radius=2, fill=c_hi)

        for pts, col, phase in trace_routes:
            pt = (t * 2.0 + phase) % 1.0
            px, py = _polyline_point(pts, pt)
            px_t, py_t = _polyline_point(pts, max(0.0, pt - 0.08))
            d.line([(px_t, py_t), (px, py)], fill=col, width=2)
            d.ellipse([px - 3, py - 3, px + 3, py + 3], fill=TEXT_PRI, outline=col, width=1)

        pulse = 0.5 + 0.5 * math.sin(t * 4 * math.pi)
        core_bd = lerp_color(CYAN, EMERALD, pulse)
        d.rounded_rectangle([cpu_box[0] + 4, cpu_box[1] + 4, cpu_box[2] + 4, cpu_box[3] + 4], radius=8, fill=(4, 7, 11), outline=(22, 33, 44), width=1)
        d.rounded_rectangle(cpu_box, radius=8, fill=BG_ELEV, outline=core_bd, width=2)
        draw_corner_brackets(d, (cpu_box[0] - 5, cpu_box[1] - 5, cpu_box[2] + 5, cpu_box[3] + 5), length=10, color=EMERALD, width=2)

        t1 = f"CONTRIB_CORE // {total:,} OPS"
        tw1 = d.textlength(t1, font=f_cpu)
        d.text((cpu_cx - tw1 / 2, cpu_cy - 22), t1, font=f_cpu, fill=TEXT_PRI)
        t2 = f"ACTIVE: {active_days}d  ·  PEAK: {c_info['peak_day'].get('count', 0):,}  ·  STREAK: {longest_streak}d"
        tw2 = d.textlength(t2, font=f_sub)
        d.text((cpu_cx - tw2 / 2, cpu_cy - 2), t2, font=f_sub, fill=EMERALD)

        # Animated processor load activity bar inside CONTRIB_CORE
        bar_w = 220
        bx0 = cpu_cx - bar_w // 2
        d.rectangle([bx0, cpu_cy + 18, bx0 + bar_w, cpu_cy + 24], fill=BG, outline=BORDER, width=1)
        act_w = int((0.55 + 0.35 * pulse) * bar_w)
        d.rectangle([bx0 + 1, cpu_cy + 19, bx0 + act_w, cpu_cy + 23], fill=core_bd)

        frames.append(img)

    save_optimized_gif(frames, ANIM_DIR / "contribution-circuit.gif", durations_ms=115, colors=128, global_palette=True, delta_tolerance=4)


if __name__ == "__main__":
    generate_engineering_circuit()
    generate_contribution_circuit()
