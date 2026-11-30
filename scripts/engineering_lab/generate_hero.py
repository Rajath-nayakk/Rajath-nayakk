"""
Hero Generator — RN / ENGINEERING LAB (`hero-dark/light.gif` + `.png`).

Semiconductor processor study inspired by precision technical UI:
  - Left column: RN / ENGINEERING LAB, RAJATH NAYAK, COMPUTER SCIENCE ENGINEERING,
    "Building software beyond the interface.", Systems / Applied AI / Security / Software,
    DESIGN · IMPLEMENT · VERIFY
  - Right silicon assembly: multi-pin IC substrate + bevelled RN CORE / 01 die,
    orthogonal/45-deg fanout traces, animated signal pulses traveling into the die
  - Single-play (~6.0 seconds, zero NETSCAPE2.0 / ANIMEXTS1.0 infinite-loop extensions),
    resting permanently on the completed frame.
"""

from __future__ import annotations

import math
import os
import subprocess
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

from . import DARK, HERO_DIR, LIGHT, ensure_lab_dirs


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


def _build_traces(cx: float, cy: float) -> list[list[tuple[float, float]]]:
    """Build asymmetric semiconductor bus traces entering the processor socket."""
    traces: list[list[tuple[float, float]]] = []
    # 10 left-fanout bus traces connecting logic field -> processor pins
    for idx in range(10):
        py = cy - 135 + idx * 30
        knee_x = cx - 180 - (idx % 4) * 34
        end_x = cx - 480
        dy = ((idx - 4.5) * 14)
        traces.append([(cx - 126, py), (knee_x, py), (knee_x - 42, py + dy), (end_x, py + dy)])
    # 6 right edge traces cleanly terminating at silicon rail
    for idx in range(6):
        py = cy - 100 + idx * 40
        traces.append([(cx + 126, py), (cx + 178, py), (cx + 210, py + (idx - 2.5) * 10), (cx + 265, py + (idx - 2.5) * 10)])
    return traces


def render_hero_frame(t_norm: float, theme: dict[str, str], is_dark: bool, w_out: int = 960, h_out: int = 330) -> Image.Image:
    S = 2
    W, H = w_out * S, h_out * S
    c_canvas = _hex(theme["canvas"])
    c_surface = _hex(theme["surface"])
    c_sec = _hex(theme["secondary"])
    c_brd = _hex(theme["border"])
    c_pri = _hex(theme["text_primary"])
    c_txt_sec = _hex(theme["text_secondary"])
    c_mut = _hex(theme["text_muted"])
    c_teal = _hex(theme["accent_teal"])
    c_blue = _hex(theme["accent_blue"])

    im = Image.new("RGB", (W, H), c_canvas)
    draw = ImageDraw.Draw(im)
    draw.rounded_rectangle([18, 18, W - 18, H - 18], radius=22, fill=c_surface, outline=c_brd, width=2)

    cx, cy = 1560.0, 276.0
    traces = _build_traces(cx, cy)

    # 1. Traces emerging cleanly from darkness (0.00 -> 0.34)
    t_trace = ease_out_cubic(t_norm / 0.34)
    t_col = _lerp(c_surface, c_brd, 0.90)
    t_col_lit = _lerp(t_col, c_teal, 0.20 * smoothstep((t_norm - 0.55) / 0.35))
    for i, pts in enumerate(traces):
        stagger = max(0.0, min(1.0, (t_trace - i * 0.012) / 0.78))
        _draw_partial_poly(draw, pts, stagger, t_col_lit, width=2)

    # 2. Signal pulses gliding along bus traces (0.18 -> 0.84)
    if 0.16 <= t_norm <= 0.86:
        env = smoothstep((t_norm - 0.16) / 0.10) * (1.0 - smoothstep((t_norm - 0.72) / 0.14))
        for i, pts in enumerate(traces):
            u = ((t_norm - 0.16) * 2.1 + i * 0.17) % 1.0
            px, py = _point_on_poly(pts, 1.0 - u)
            ac = c_teal if (i % 2 == 0) else c_blue
            draw.ellipse([px - 7, py - 7, px + 7, py + 7], fill=_lerp(c_surface, ac, 0.36 * env))
            draw.ellipse([px - 4, py - 4, px + 4, py + 4], fill=_lerp(t_col_lit, ac, env))

    # 3. Layered metallic IC substrate & socket pin array (0.20 -> 0.60)
    t_pkg = ease_out_cubic((t_norm - 0.20) / 0.40)
    if t_pkg > 0.01:
        sub_col = _lerp(c_surface, c_sec, t_pkg)
        sub_out = _lerp(c_surface, c_brd, t_pkg)
        # Offset backing plate (gives tactile layered hardware depth)
        draw.rounded_rectangle([cx - 128, cy - 118, cx + 114, cy + 138], radius=24, fill=sub_col, outline=sub_out, width=2)

        # Precision top & bottom vertical IC leads
        pin_col = _lerp(c_surface, c_txt_sec, 0.65 * t_pkg)
        for dx in range(-96, 97, 24):
            draw.rectangle([cx + dx - 3, cy - 156, cx + dx + 3, cy - 128], fill=pin_col)
            draw.rectangle([cx + dx - 3, cy + 128, cx + dx + 3, cy + 156], fill=pin_col)
        # Left & right horizontal leads
        for dy in range(-96, 97, 24):
            draw.rectangle([cx - 144, cy + dy - 3, cx - 122, cy + dy + 3], fill=pin_col)
            draw.rectangle([cx + 122, cy + dy - 3, cx + 144, cy + dy + 3], fill=pin_col)

        # Raised silicon package bevel
        glow = smoothstep((t_norm - 0.70) / 0.20)
        core_out = _lerp(sub_out, c_teal, 0.55 * t_pkg + 0.35 * glow)
        draw.rounded_rectangle([cx - 122, cy - 128, cx + 122, cy + 116], radius=22, fill=c_surface, outline=core_out, width=3)
        draw.rounded_rectangle([cx - 102, cy - 108, cx + 102, cy + 96], radius=16, fill=c_canvas, outline=_lerp(c_brd, c_teal, 0.22 * glow), width=2)

    # 4. Central RN Monogram + CORE / 01 + SEMICONDUCTOR STUDY (0.42 -> 0.80)
    t_core = smoothstep((t_norm - 0.40) / 0.34)
    if t_core > 0.01:
        f_rn = _load_sans(86, bold=True)
        tb = draw.textbbox((0, 0), "RN", font=f_rn)
        tw, th = tb[2] - tb[0], tb[3] - tb[1]
        draw.text((cx - tw / 2, cy - th / 2 - 24), "RN", font=f_rn, fill=_lerp(c_canvas, c_pri, t_core))

        f_sub = _load_mono(20, bold=True)
        c_lbl = "CORE / 01"
        tb2 = draw.textbbox((0, 0), c_lbl, font=f_sub)
        draw.text((cx - (tb2[2] - tb2[0]) / 2, cy + 44), c_lbl, font=f_sub, fill=_lerp(c_canvas, c_teal, t_core))

        f_cap = _load_mono(20, bold=False)
        cap = "SEMICONDUCTOR STUDY"
        tbc = draw.textbbox((0, 0), cap, font=f_cap)
        draw.text((cx - (tbc[2] - tbc[0]) / 2, H - 104), cap, font=f_cap, fill=_lerp(c_surface, c_mut, t_core))

    # 5. Clean Left Editorial Typography (matching reference proportions)
    f_eyebrow = _load_mono(24, bold=True)
    f_name = _load_sans(98, bold=True)
    f_role = _load_mono(28, bold=False)
    f_tag = _load_sans(36, bold=True)
    f_dom = _load_sans(26, bold=False)
    f_foot = _load_mono(22, bold=True)

    t1 = smoothstep((t_norm - 0.08) / 0.22)
    t2 = smoothstep((t_norm - 0.24) / 0.24)
    t3 = smoothstep((t_norm - 0.40) / 0.24)
    t4 = smoothstep((t_norm - 0.56) / 0.24)

    lx = 92
    if t1 > 0.02:
        draw.text((lx, 76), "RN / ENGINEERING LAB", font=f_eyebrow, fill=_lerp(c_surface, c_teal, t1))
    if t2 > 0.02:
        dy = (1.0 - ease_out_cubic(t2)) * 10.0
        draw.text((lx, 124 + dy), "RAJATH NAYAK", font=f_name, fill=_lerp(c_surface, c_pri, t2))
        draw.text((lx, 240), "COMPUTER SCIENCE ENGINEERING", font=f_role, fill=_lerp(c_surface, c_txt_sec, t2))
        draw.line([(lx, 294), (lx + int(860 * ease_out_cubic(t2)), 294)], fill=c_brd, width=2)
    if t3 > 0.02:
        draw.text((lx, 336), "Building software beyond the interface.", font=f_tag, fill=_lerp(c_surface, c_pri, t3))
        draw.text((lx, 404), "Systems / Applied AI / Security / Software", font=f_dom, fill=_lerp(c_surface, c_txt_sec, t3))
    if t4 > 0.02:
        draw.text((lx, H - 104), "DESIGN  ·  IMPLEMENT  ·  VERIFY", font=f_foot, fill=_lerp(c_surface, c_teal, t4))

    return im.resize((w_out, h_out), Image.Resampling.LANCZOS)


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
         "-vf", "palettegen=max_colors=128:stats_mode=diff:reserve_transparent=1", str(pal)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT,
    )
    subprocess.run(
        [ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-i", str(pal),
         "-lavfi", "paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle", "-loop", "-1", str(out_gif)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT,
    )
    for p in tmp_dir.iterdir():
        p.unlink()
    tmp_dir.rmdir()


def generate_hero_assets(duration_s: float = 6.0, fps: int = 12) -> dict[str, Path]:
    ensure_lab_dirs()
    n_frames = int(round(duration_s * fps))
    t_vals = [min(1.0, i / float(max(n_frames - 9, 1))) for i in range(n_frames)]
    durations = [int(round(1000.0 / fps)) for _ in range(n_frames)]
    durations[-1] = 280

    outputs: dict[str, Path] = {}
    for mode, theme, is_dark in [("dark", DARK, True), ("light", LIGHT, False)]:
        frames = [render_hero_frame(t, theme, is_dark=is_dark) for t in t_vals]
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
