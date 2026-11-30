"""
Hero Generator — CINEMATIC PERSONAL PORTRAIT REVEAL (`RN / ENGINEERING LAB`).

Combines Rajath Nayak's real, unaltered professional photograph
(`assets/identity/professional-portrait.jpg`) with a restrained, semiconductor-inspired
8.0-second single-play hero animation across Dark and Light themes:
  - 0.0 - 1.0s : Dark/light graphite background with emerging fine circuit traces
  - 1.0 - 3.0s : ~240 luminous cyan/emerald micro-particles orbit exact portrait silhouette
  - 3.0 - 5.0s : Original portrait emerges smoothly via soft optical light-mask + rim halo
  - 5.0 - 7.0s : Compact RN silicon processor + RAJATH NAYAK identity reveal
  - 7.0 - 8.0s : Gentle final optical rim illumination settling permanently still

Exports strictly non-looping GIFs (`hero-dark.gif`, `hero-light.gif`) and full-color
static fallbacks (`hero-dark.png`, `hero-light.png`). Zero face/body alteration.
"""

from __future__ import annotations

import math
import os
import subprocess
from functools import lru_cache
from pathlib import Path

import cv2
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from . import DARK, HERO_DIR, LIGHT, ROOT_DIR, ensure_lab_dirs

PORTRAIT_PATH = ROOT_DIR / "assets" / "identity" / "professional-portrait.jpg"


def ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def smoothstep(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def _hex(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _lerp(c1: tuple[int, int, int], c2: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )


def _load_sans(size: int, bold: bool = False):
    cands = (
        ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
        if bold
        else ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    )
    for fp in cands:
        if os.path.exists(fp):
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()


def _load_mono(size: int, bold: bool = False):
    cands = (
        ["C:/Windows/Fonts/consolab.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"]
        if bold
        else ["C:/Windows/Fonts/consola.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"]
    )
    for fp in cands:
        if os.path.exists(fp):
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()


@lru_cache(maxsize=2)
def _load_segmented_portrait(target_h: int) -> tuple[Image.Image, np.ndarray, np.ndarray]:
    """
    Segment ONLY the exterior studio white background via border connected components,
    preserving 100% of Rajath's real face, hairstyle, beard, white shirt, suit, and tie.
    Returns (RGBA PIL portrait resized with LANCZOS, normalized silhouette contour pts (N,2)).
    """
    raw = Image.open(PORTRAIT_PATH).convert("RGB")
    arr = np.asarray(raw, dtype=np.uint8)
    h, w, _ = arr.shape

    max_c = arr.max(axis=2)
    min_c = arr.min(axis=2)
    is_studio_white = ((min_c >= 232) & ((max_c - min_c) <= 16)).astype(np.uint8)

    yy, xx = np.mgrid[0:h, 0:w]
    in_shirt_inner = (yy >= int(0.538 * h)) & (xx >= int(0.349 * w)) & (xx <= int(0.676 * w))
    is_studio_white[in_shirt_inner] = 0

    _, labels = cv2.connectedComponents(is_studio_white, connectivity=4)
    border_labels = set(labels[0, :].tolist()) | set(labels[:, 0].tolist()) | set(labels[:, -1].tolist())
    border_labels.discard(0)
    bg_mask = np.isin(labels, list(border_labels))

    near_white_halo = ((min_c >= 215) & ((max_c - min_c) <= 24)) & (~in_shirt_inner)
    bg_dilated = cv2.dilate(bg_mask.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=1) > 0
    bg_mask = bg_mask | (bg_dilated & near_white_halo)

    fg_mask = (~bg_mask).astype(np.float32)
    edge_eroded = cv2.erode(fg_mask, np.ones((3, 3), np.uint8), iterations=1)
    alpha = cv2.GaussianBlur(fg_mask, (3, 3), 0.7)
    alpha[edge_eroded > 0.5] = 1.0
    alpha[bg_mask] = 0.0

    # Gentle despill only on 1px outer matte rim so dark canvas displays clean hair/suit edge
    arr_f = arr.astype(np.float32)
    rim = (alpha > 0.01) & (alpha < 0.96) & (~in_shirt_inner)
    arr_f[rim] *= 0.72

    target_w = int(round(w * (target_h / float(h))))
    rgba = Image.fromarray(np.dstack([arr_f.clip(0, 255).astype(np.uint8), (alpha * 255).astype(np.uint8)]), mode="RGBA")
    rgba_res = rgba.resize((target_w, target_h), Image.Resampling.LANCZOS)

    # Extract outer silhouette contour points normalized in [0..1] x [0..1] for particle paths
    fg_u8 = (np.asarray(rgba_res.split()[-1]) > 128).astype(np.uint8)
    contours, _ = cv2.findContours(fg_u8, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    main_cnt = max(contours, key=cv2.contourArea).reshape(-1, 2)
    # Sample ~220 points evenly along portrait silhouette
    idx = np.linspace(0, len(main_cnt) - 1, 220, dtype=int)
    pts_norm = main_cnt[idx].astype(np.float32)
    pts_norm[:, 0] /= float(target_w)
    pts_norm[:, 1] /= float(target_h)
    return rgba_res, pts_norm, np.asarray(rgba_res)


def _poly_len(pts: list[tuple[float, float]]) -> float:
    return sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1))


def _point_on_poly(pts: list[tuple[float, float]], frac: float) -> tuple[float, float]:
    frac = max(0.0, min(1.0, frac))
    tot = _poly_len(pts)
    if tot <= 1e-6:
        return pts[0]
    target = frac * tot
    acc = 0.0
    for i in range(len(pts) - 1):
        seg = math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1])
        if acc + seg >= target:
            u = (target - acc) / max(seg, 1e-6)
            return (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * u, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * u)
        acc += seg
    return pts[-1]


def _draw_partial_poly(draw: ImageDraw.ImageDraw, pts: list[tuple[float, float]], frac: float, col: tuple[int, int, int], width: int) -> None:
    if frac <= 0.005:
        return
    frac = min(1.0, frac)
    tot = _poly_len(pts)
    target = frac * tot
    acc = 0.0
    for i in range(len(pts) - 1):
        p0, p1 = pts[i], pts[i + 1]
        seg = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        if acc + seg <= target:
            draw.line([p0, p1], fill=col, width=width)
            acc += seg
        else:
            u = (target - acc) / max(seg, 1e-6)
            draw.line([p0, (p0[0] + (p1[0] - p0[0]) * u, p0[1] + (p1[1] - p0[1]) * u)], fill=col, width=width)
            break


def _build_right_traces(cx: float, cy: float) -> list[list[tuple[float, float]]]:
    traces: list[list[tuple[float, float]]] = []
    for idx in range(7):
        py = cy - 90 + idx * 30
        knee = cx - 125 - (idx % 3) * 28
        traces.append([(cx - 88, py), (knee, py), (knee - 34, py + (idx - 3) * 14), (cx - 320, py + (idx - 3) * 14)])
    for idx in range(5):
        py = cy - 60 + idx * 30
        traces.append([(cx + 88, py), (cx + 125, py), (cx + 148, py + (idx - 2) * 10), (cx + 178, py + (idx - 2) * 10)])
    return traces


def _build_left_traces(px0: float, py0: float, pw: float, ph: float) -> list[list[tuple[float, float]]]:
    """Subtle horizontal/angled circuit traces emerging around left portrait bay."""
    traces: list[list[tuple[float, float]]] = []
    for idx in range(5):
        y = py0 + 110 + idx * 96
        traces.append([(44.0, y), (px0 - 16, y), (px0 + 14, y - 22)])
        traces.append([(px0 + pw + 30, y - 10), (px0 + pw + 110, y - 10), (px0 + pw + 145, y - 34)])
    return traces


def render_hero_frame(t_sec: float, theme: dict[str, str], is_dark: bool, w_out: int = 960, h_out: int = 350) -> Image.Image:
    """Render 1 frame at exact timestamp t_sec in [0.0 .. 8.0] at 2x resolution then LANCZOS downsample."""
    S = 2
    W, H = w_out * S, h_out * S  # 1920 x 700

    c_canvas = _hex(theme["canvas"])
    c_surface = _hex(theme["surface"])
    c_sec = _hex(theme["secondary"])
    c_brd = _hex(theme["border"])
    c_pri = _hex(theme["text_primary"])
    c_txt_sec = _hex(theme["text_secondary"])
    c_mut = _hex(theme["text_muted"])
    c_teal = _hex(theme["accent_teal"])
    c_blue = _hex(theme["accent_blue"])
    c_em = (16, 185, 129) if is_dark else (13, 148, 136)

    im = Image.new("RGBA", (W, H), (*c_canvas, 255))
    draw = ImageDraw.Draw(im, "RGBA")
    draw.rounded_rectangle([18, 18, W - 18, H - 18], radius=22, fill=(*c_surface, 255), outline=(*c_brd, 255), width=2)

    # Portrait geometry anchored cleanly on left stage (px0..px0+pw, y anchored cleanly inside card bottom)
    port_h = 626
    port_rgba, contour_norm, _ = _load_segmented_portrait(port_h)
    pw, ph = port_rgba.size  # ~492 x 626
    px0 = 88
    py0 = H - 20 - ph  # 54 -> sits cleanly right on bottom inner edge!

    # 0.0 - 1.0s: Fine semiconductor dot grid & traces emerging from darkness
    t_bg = ease_out_cubic(t_sec / 1.0)
    if t_bg > 0.03:
        dot_c = _lerp(c_surface, c_brd, 0.35 * t_bg)
        for gx in range(56, W - 48, 52):
            for gy in range(56, H - 48, 52):
                draw.ellipse([gx - 1.5, gy - 1.5, gx + 1.5, gy + 1.5], fill=(*dot_c, 255))

    # Traces around portrait + right processor
    cx, cy = 1690.0, 326.0
    l_traces = _build_left_traces(px0, py0, pw, ph)
    r_traces = _build_right_traces(cx, cy)
    trace_col = _lerp(c_surface, c_brd, 0.85)
    trace_lit = _lerp(trace_col, c_teal, 0.22 * smoothstep((t_sec - 5.0) / 2.2))

    # Left traces emerge in 0..1.4s
    for i, pts in enumerate(l_traces):
        frac = ease_out_cubic((t_sec - i * 0.04) / 1.1)
        _draw_partial_poly(draw, pts, frac, trace_lit, width=2)
    # Right processor traces emerge gently between 4.2..5.8s
    for i, pts in enumerate(r_traces):
        frac = ease_out_cubic((t_sec - (4.2 + i * 0.05)) / 1.2)
        _draw_partial_poly(draw, pts, frac, trace_lit, width=2)

    # Subtle atmospheric halo behind portrait (fades in smoothly during 2.4..5.2s + 7.0..8.0s rim illumination)
    halo_amt = smoothstep((t_sec - 2.3) / 2.2) + 0.22 * smoothstep((t_sec - 6.8) / 1.0) * (1.0 - 0.5 * smoothstep((t_sec - 7.5) / 0.5))
    if halo_amt > 0.02:
        halo_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        hd = ImageDraw.Draw(halo_layer, "RGBA")
        hcx = px0 + pw // 2
        hcy = py0 + int(ph * 0.36)
        for rad, a, col in [(290, 26, c_blue), (215, 42, c_teal), (145, 48, c_em)]:
            hd.ellipse([hcx - rad, hcy - rad, hcx + rad, hcy + rad], fill=(*col, int(a * min(halo_amt, 1.2))))
        halo_layer = halo_layer.filter(ImageFilter.GaussianBlur(radius=48))
        im = Image.alpha_composite(im, halo_layer)
        draw = ImageDraw.Draw(im, "RGBA")

    # 3.0 - 5.0s: Sophisticated optical light-mask reveal of Rajath's REAL unchanged portrait!
    # Vertical sweep bottom-up + center-radial reveal with soft optical feather
    if t_sec >= 2.8:
        rev_p = smoothstep((t_sec - 2.8) / 2.2)  # 0 at 2.8s -> 1.0 at 5.0s
        # Create reveal mask matching port_rgba size
        yy_p, xx_p = np.mgrid[0:ph, 0:pw].astype(np.float32)
        u_x = (xx_p / pw) - 0.5
        u_y = 1.0 - (yy_p / ph)  # 0 at bottom, 1 at top of head
        # Light wave rises smoothly from chest upward with slight central vertical apex
        wave_edge = rev_p * 1.28 - 0.14 - 0.18 * (u_x ** 2)
        mask_lum = np.clip((wave_edge - u_y) / 0.20, 0.0, 1.0)
        mask_lum = mask_lum * mask_lum * (3.0 - 2.0 * mask_lum)
        if rev_p >= 0.999:
            mask_lum.fill(1.0)

        p_arr = np.asarray(port_rgba, dtype=np.float32).copy()
        orig_alpha = p_arr[:, :, 3]
        new_alpha = orig_alpha * mask_lum
        p_arr[:, :, 3] = new_alpha

        # Subtle luminous optical rim glow strictly along active scan transition band during 2.8..5.2s
        if rev_p < 0.995:
            band = np.exp(-np.square((u_y - wave_edge) / 0.045)) * (orig_alpha > 40) * (1.0 - rev_p * 0.65)
            # Tint ONLY optical transition band (never alter revealed original photographic pixels)
            tint = np.array([c_teal[0], c_teal[1], c_teal[2]], dtype=np.float32)
            p_arr[:, :, :3] = np.clip(p_arr[:, :, :3] * (1.0 - 0.45 * band[:, :, None]) + tint[None, None, :] * (0.75 * band[:, :, None]), 0, 255)

        revealed_port = Image.fromarray(p_arr.astype(np.uint8), mode="RGBA")
        im.alpha_composite(revealed_port, dest=(px0, py0))
        draw = ImageDraw.Draw(im, "RGBA")

    # 1.0 - 7.4s: Hundreds (~240) of tiny luminous cyan & emerald particles flowing cleanly around portrait silhouette
    if 0.9 <= t_sec <= 7.5:
        # Envelope rises smoothly 1.0->1.6s, peaks through 1..5s around silhouette, fades cleanly 5.5->7.4s
        p_env = smoothstep((t_sec - 0.9) / 0.7) * (1.0 - smoothstep((t_sec - 5.4) / 2.0))
        if p_env > 0.01:
            rng = np.random.default_rng(202611)
            n_pts = 240
            c_idx = rng.integers(0, len(contour_norm), size=n_pts)
            spd = rng.uniform(0.06, 0.16, size=n_pts)
            rad_off = rng.uniform(-14.0, 42.0, size=n_pts)
            ph0 = rng.uniform(0.0, 2 * math.pi, size=n_pts)
            p_sizes = rng.uniform(2.0, 4.8, size=n_pts)
            p_cols = [c_teal if (k % 3 == 0) else (c_em if k % 3 == 1 else c_blue) for k in range(n_pts)]

            part_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            pdraw = ImageDraw.Draw(part_layer, "RGBA")
            for k in range(n_pts):
                slide = int((c_idx[k] + t_sec * spd[k] * len(contour_norm)) % len(contour_norm))
                nx, ny = contour_norm[slide]
                # Outward normal drift + gentle sinusoidal float
                dx_out = (nx - 0.5) * rad_off[k] + 8.0 * math.sin(t_sec * 1.9 + ph0[k])
                dy_out = (ny - 0.45) * rad_off[k] + 6.0 * math.cos(t_sec * 1.6 + ph0[k])
                sx = px0 + nx * pw + dx_out
                sy = py0 + ny * ph + dy_out
                # Subtle particle wake trail behind orbital direction
                prev_slide = int((slide - 3) % len(contour_norm))
                pnx, pny = contour_norm[prev_slide]
                psx = px0 + pnx * pw + dx_out
                psy = py0 + pny * ph + dy_out
                a_cur = int(215 * p_env * (0.55 + 0.45 * math.sin(t_sec * 3.1 + k)))
                col_k = p_cols[k]
                pdraw.line([(psx, psy), (sx, sy)], fill=(*col_k, int(a_cur * 0.42)), width=2)
                r = p_sizes[k]
                pdraw.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(*col_k, a_cur))
            im = Image.alpha_composite(im, part_layer)
            draw = ImageDraw.Draw(im, "RGBA")

    # 5.0 - 7.0s: Compact RN Semiconductor Processor Core assembling cleanly on the right
    t_proc = ease_out_cubic((t_sec - 4.8) / 1.4)
    if t_proc > 0.02:
        # Subtle backing substrate & IC pins
        sub_c = _lerp(c_surface, c_sec, t_proc)
        draw.rounded_rectangle([cx - 88, cy - 82, cx + 80, cy + 96], radius=16, fill=(*sub_c, 255), outline=(*_lerp(c_surface, c_brd, t_proc), 255), width=2)
        pin_c = _lerp(c_surface, c_txt_sec, 0.65 * t_proc)
        for dx in range(-64, 65, 16):
            draw.rectangle([cx + dx - 2, cy - 108, cx + dx + 2, cy - 88], fill=(*pin_c, 255))
            draw.rectangle([cx + dx - 2, cy + 88, cx + dx + 2, cy + 108], fill=(*pin_c, 255))
        for dy in range(-64, 65, 16):
            draw.rectangle([cx - 100, cy + dy - 2, cx - 84, cy + dy + 2], fill=(*pin_c, 255))
            draw.rectangle([cx + 84, cy + dy - 2, cx + 100, cy + dy + 2], fill=(*pin_c, 255))

        fin_glow = smoothstep((t_sec - 6.8) / 0.9)
        die_out = _lerp(c_brd, c_teal, 0.50 * t_proc + 0.40 * fin_glow)
        draw.rounded_rectangle([cx - 84, cy - 88, cx + 84, cy + 80], radius=14, fill=(*c_surface, 255), outline=(*die_out, 255), width=3)
        draw.rounded_rectangle([cx - 70, cy - 74, cx + 70, cy + 66], radius=10, fill=(*c_canvas, 255), outline=(*_lerp(c_brd, c_teal, 0.25 * fin_glow), 255), width=2)

        f_rn = _load_sans(56, bold=True)
        tb = draw.textbbox((0, 0), "RN", font=f_rn)
        draw.text((cx - (tb[2] - tb[0]) / 2, cy - (tb[3] - tb[1]) / 2 - 18), "RN", font=f_rn, fill=(*_lerp(c_canvas, c_pri, t_proc), 255))
        f_cs = _load_mono(15, bold=True)
        tbc = draw.textbbox((0, 0), "CORE / 01", font=f_cs)
        draw.text((cx - (tbc[2] - tbc[0]) / 2, cy + 28), "CORE / 01", font=f_cs, fill=(*_lerp(c_canvas, c_teal, t_proc), 255))

    # 5.2 - 7.8s: Right-side Clean Editorial Typography Reveal
    lx = 668
    f_eyebrow = _load_mono(22, bold=True)
    f_name = _load_sans(76, bold=True)
    f_role = _load_mono(24, bold=True)
    f_tag = _load_sans(31, bold=True)
    f_dom = _load_sans(23, bold=False)
    f_foot = _load_mono(20, bold=True)

    t_ey = smoothstep((t_sec - 4.8) / 0.9)
    t_nm = smoothstep((t_sec - 5.2) / 1.0)
    t_tg = smoothstep((t_sec - 5.8) / 1.0)
    t_ft = smoothstep((t_sec - 6.4) / 0.9)

    if t_ey > 0.02:
        draw.text((lx, 108), "RN / ENGINEERING LAB", font=f_eyebrow, fill=(*_lerp(c_surface, c_teal, t_ey), 255))
    if t_nm > 0.02:
        dy = (1.0 - ease_out_cubic(t_nm)) * 10.0
        draw.text((lx, 152 + dy), "RAJATH NAYAK", font=f_name, fill=(*_lerp(c_surface, c_pri, t_nm), 255))
        draw.text((lx, 248), "COMPUTER SCIENCE ENGINEERING", font=f_role, fill=(*_lerp(c_surface, c_blue, t_nm), 255))
        draw.line([(lx, 294), (lx + int(830 * ease_out_cubic(t_nm)), 294)], fill=(*c_brd, 255), width=2)
    if t_tg > 0.02:
        draw.text((lx, 336), "Building software beyond the interface.", font=f_tag, fill=(*_lerp(c_surface, c_pri, t_tg), 255))
        draw.text((lx, 398), "Systems  ·  Applied AI  ·  Security  ·  Software", font=f_dom, fill=(*_lerp(c_surface, c_txt_sec, t_tg), 255))
    if t_ft > 0.02:
        draw.text((lx, H - 102), "DESIGN  ·  IMPLEMENT  ·  VERIFY", font=f_foot, fill=(*_lerp(c_surface, c_teal, t_ft), 255))

    return im.convert("RGB").resize((w_out, h_out), Image.Resampling.LANCZOS)


def _encode_single_play_gif(frames: list[Image.Image], durations_ms: list[int], out_gif: Path) -> None:
    tmp_dir = out_gif.parent / f"_tmp_{out_gif.stem}"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    concat_txt = tmp_dir / "concat.txt"
    lines = ["ffconcat version 1.0"]
    for idx, (frm, dur) in enumerate(zip(frames, durations_ms)):
        fp = tmp_dir / f"f_{idx:04d}.png"
        frm.save(fp, format="PNG")
        lines.append(f"file 'f_{idx:04d}.png'")
        lines.append(f"duration {dur / 1000.0:.3f}")
    lines.append(f"file 'f_{len(frames) - 1:04d}.png'")
    concat_txt.write_text("\n".join(lines), encoding="utf-8")

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    pal = tmp_dir / "pal.png"
    subprocess.run(
        [ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt),
         "-vf", "palettegen=max_colors=240:stats_mode=full:reserve_transparent=1", str(pal)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT,
    )
    subprocess.run(
        [ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-i", str(pal),
         "-lavfi", "paletteuse=dither=bayer:bayer_scale=3:diff_mode=rectangle", "-loop", "-1", str(out_gif)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT,
    )
    for p in tmp_dir.iterdir():
        p.unlink()
    tmp_dir.rmdir()


def generate_hero_assets(duration_s: float = 8.0, fps: int = 10) -> dict[str, Path]:
    ensure_lab_dirs()
    n_frames = int(round(duration_s * fps))  # 80 frames over 8.0s
    t_secs = [min(duration_s, i / float(fps)) for i in range(n_frames)]
    t_secs[-1] = duration_s
    durations = [int(round(1000.0 / fps)) for _ in range(n_frames)]
    durations[-1] = 280

    outputs: dict[str, Path] = {}
    for mode, theme, is_dark in [("dark", DARK, True), ("light", LIGHT, False)]:
        frames = [render_hero_frame(t, theme, is_dark=is_dark) for t in t_secs]
        png_path = HERO_DIR / f"hero-{mode}.png"
        gif_path = HERO_DIR / f"hero-{mode}.gif"
        frames[-1].save(png_path, format="PNG", optimize=True)
        _encode_single_play_gif(frames, durations, gif_path)

        raw = gif_path.read_bytes()
        assert b"NETSCAPE2.0" not in raw and b"ANIMEXTS1.0" not in raw, f"Loop extension leaked into {gif_path.name}"
        with Image.open(gif_path) as check_im:
            assert "loop" not in check_im.info
            nf = check_im.n_frames

        print(f"[HERO] {gif_path.name}: {len(raw)/1024:.1f} KB ({nf}f) | {png_path.name}: {png_path.stat().st_size/1024:.1f} KB")
        outputs[f"gif_{mode}"] = gif_path
        outputs[f"png_{mode}"] = png_path
    return outputs


if __name__ == "__main__":
    generate_hero_assets()
