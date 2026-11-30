"""
Global Identity Hero Generator — ENGINEERING LAB V2.

Produces a restrained, international corporate-tech opening hero sequence across
Dark and Light themes, starting with a subtle global network initialization and
concluding on a clean passport-inspired identity frame revealing Rajath Nayak's
real, unmodified professional portrait (`assets/identity/professional-portrait.jpg`).

6-Stage Single-Play Timeline (10.0 seconds, zero infinite loop):
  - Stage 1 (0.0 - 1.5s): Dark/light global initialization, world contours & UI label
  - Stage 2 (1.5 - 4.0s): Great-circle arcs & restrained signal pulses across global hubs
  - Stage 3 (4.0 - 5.5s): Clean passport-inspired non-official identity frame emergence
  - Stage 4 (5.5 - 7.5s): Soft optical light-sweep reveal of the unmodified real portrait
  - Stage 5 (7.5 - 9.0s): Editorial identity typography reveal (name, discipline, statement)
  - Stage 6 (9.0 - 10.0s): Settled final hold resting permanently still

Exports:
  - assets/engineering-lab/hero/hero-global-identity-dark.gif
  - assets/engineering-lab/hero/hero-global-identity-light.gif
  - assets/engineering-lab/hero/hero-global-identity-dark.png
  - assets/engineering-lab/hero/hero-global-identity-light.png
"""

from __future__ import annotations

import math
import os
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import cv2
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT_DIR = Path(__file__).resolve().parent.parent
PORTRAIT_PATH = ROOT_DIR / "assets" / "identity" / "professional-portrait.jpg"
HERO_DIR = ROOT_DIR / "assets" / "engineering-lab" / "hero"

DARK_PAL = {
    "canvas": "#090C11",
    "canvas_mid": "#0E141C",
    "panel": "#0D131B",
    "panel_inner": "#131B26",
    "photo_bg_top": "#1A2636",
    "photo_bg_bot": "#101823",
    "border": "#263241",
    "border_strong": "#3B4C61",
    "land_fill": "#192432",
    "land_edge": "#27374A",
    "grid": "#141D28",
    "text_primary": "#F0F4F8",
    "text_secondary": "#A0ACBA",
    "text_muted": "#6D7C8E",
    "accent_teal": "#45C4B6",
    "accent_blue": "#60A5FA",
    "arc_dim": "#264B63",
    "sweep": "#D9F3F0",
}

LIGHT_PAL = {
    "canvas": "#F4F7FA",
    "canvas_mid": "#EDF2F7",
    "panel": "#FFFFFF",
    "panel_inner": "#F8FAFC",
    "photo_bg_top": "#E8EEF5",
    "photo_bg_bot": "#DCE5F0",
    "border": "#CBD5E1",
    "border_strong": "#94A3B8",
    "land_fill": "#DCE4EE",
    "land_edge": "#B8C6D8",
    "grid": "#E6ECF2",
    "text_primary": "#16202A",
    "text_secondary": "#475569",
    "text_muted": "#64748B",
    "accent_teal": "#0F766E",
    "accent_blue": "#2563EB",
    "arc_dim": "#93C5FD",
    "sweep": "#FFFFFF",
}

# Simplified Natural Earth coastline contours (lon, lat) in degrees
CONTINENT_POLYS: list[list[tuple[float, float]]] = [
    # North & Central America
    [(-168, 66), (-162, 60), (-150, 61), (-136, 58), (-125, 49), (-124, 41), (-117, 32), (-110, 23), (-105, 20), (-96, 16), (-88, 14), (-83, 10), (-78, 9), (-80, 11), (-84, 15), (-87, 21), (-90, 21), (-97, 22), (-97, 26), (-90, 29), (-82, 28), (-80, 25), (-81, 31), (-76, 35), (-74, 41), (-70, 42), (-66, 45), (-60, 46), (-53, 47), (-56, 52), (-64, 58), (-78, 53), (-82, 56), (-93, 59), (-94, 65), (-82, 68), (-85, 73), (-110, 74), (-130, 70), (-156, 71), (-166, 68)],
    # Greenland
    [(-52, 60), (-43, 60), (-35, 66), (-22, 71), (-18, 77), (-25, 82), (-52, 82), (-70, 77), (-66, 72), (-54, 68)],
    # South America
    [(-78, 9), (-73, 11), (-62, 10), (-51, 2), (-48, -1), (-35, -6), (-38, -13), (-41, -22), (-48, -26), (-53, -34), (-58, -38), (-64, -42), (-67, -50), (-69, -55), (-74, -53), (-74, -42), (-72, -33), (-71, -18), (-78, -12), (-81, -5), (-78, 2)],
    # UK & Ireland
    [(-6, 50), (-1, 51), (2, 52), (-1, 56), (-3, 59), (-7, 57), (-5, 53)],
    # Eurasia (split cleanly from Africa at Suez so Mediterranean stays crisp)
    [(-9, 37), (-9, 43), (-2, 43), (-4, 48), (2, 51), (8, 54), (9, 57), (5, 61), (14, 68), (28, 71), (42, 67), (58, 69), (73, 73), (104, 77), (135, 72), (168, 66), (174, 62), (160, 56), (156, 51), (142, 54), (135, 44), (129, 35), (126, 37), (122, 40), (118, 39), (122, 37), (120, 31), (121, 25), (114, 22), (108, 21), (109, 12), (104, 10), (100, 13), (104, 2), (99, 6), (98, 14), (96, 17), (90, 22), (84, 19), (80, 13), (78, 8), (74, 15), (72, 21), (68, 23), (62, 25), (56, 26), (50, 29), (56, 24), (59, 22), (53, 16), (45, 13), (43, 13), (38, 21), (34, 29), (33, 31), (36, 36), (27, 37), (26, 40), (23, 38), (19, 40), (14, 45), (16, 40), (12, 42), (8, 44), (4, 43), (1, 41), (-5, 36)],
    # Africa (clean Mediterranean & Red Sea coast)
    [(-6, 35), (0, 36), (10, 37), (12, 33), (20, 32), (32, 31), (34, 27), (41, 15), (51, 11), (48, 4), (40, -5), (40, -16), (35, -24), (28, -33), (18, -34), (14, -22), (12, -8), (9, 4), (2, 6), (-8, 5), (-16, 12), (-17, 15), (-15, 24), (-8, 32)],
    # Madagascar
    [(44, -25), (47, -25), (50, -15), (49, -12), (44, -18)],
    # Japan
    [(130, 32), (132, 34), (137, 35), (141, 38), (141, 42), (145, 44), (141, 45), (139, 39), (135, 35), (130, 34)],
    # SE Asia Maritime (Sumatra / Java / Borneo / Philippines)
    [(95, 5), (99, 2), (105, -6), (114, -8), (114, -7), (106, -5), (98, 2)],
    [(109, 1), (114, 4), (118, 5), (117, -2), (111, -3)],
    [(120, 18), (122, 15), (125, 10), (123, 8), (120, 14)],
    # Australia
    [(114, -22), (122, -17), (131, -12), (136, -12), (137, -15), (142, -11), (146, -18), (153, -26), (150, -37), (141, -38), (136, -35), (129, -32), (121, -34), (115, -34), (113, -26)],
    # New Zealand
    [(167, -46), (173, -42), (178, -37), (174, -35), (172, -41), (166, -45)],
]

HUBS: list[tuple[str, float, float, bool]] = [
    ("SF", -122.4, 37.8, False),
    ("NYC", -74.0, 40.7, False),
    ("SAO", -46.6, -23.5, False),
    ("LON", -0.1, 51.5, False),
    ("FRA", 8.6, 50.1, False),
    ("IXE", 74.8, 12.9, True),   # Mangaluru / Bengaluru engineering origin hub
    ("SIN", 103.8, 1.35, False),
    ("TYO", 139.7, 35.7, False),
    ("SYD", 151.2, -33.9, False),
]

ARC_PAIRS: list[tuple[int, int, float]] = [
    (0, 1, 0.10),  # SF -> NYC
    (1, 3, 0.28),  # NYC -> LON
    (1, 2, 0.42),  # NYC -> SAO
    (3, 4, 0.56),  # LON -> FRA
    (4, 5, 0.78),  # FRA -> IXE/BLR
    (3, 5, 0.92),  # LON -> IXE/BLR
    (5, 6, 1.15),  # IXE/BLR -> SIN
    (6, 7, 1.35),  # SIN -> TYO
    (6, 8, 1.52),  # SIN -> SYD
    (7, 8, 1.70),  # TYO -> SYD
]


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


def _project_lonlat(lon: float, lat: float, x0: float, y0: float, mw: float, mh: float) -> tuple[float, float]:
    """Natural-feeling clipped equirectangular projection (-170..180 lon, -58..78 lat)."""
    u = (lon + 170.0) / 350.0
    v = (78.0 - lat) / 136.0
    return x0 + u * mw, y0 + v * mh


def _great_circle_curve(lon1: float, lat1: float, lon2: float, lat2: float, x0: float, y0: float, mw: float, mh: float, n: int = 56) -> list[tuple[float, float]]:
    """Compute true 3D spherical SLERP arc projected cleanly onto the map."""
    def to_vec(lo: float, la: float) -> np.ndarray:
        rl, rp = math.radians(lo), math.radians(la)
        return np.array([math.cos(rp) * math.cos(rl), math.cos(rp) * math.sin(rl), math.sin(rp)], dtype=np.float64)

    v1, v2 = to_vec(lon1, lat1), to_vec(lon2, lat2)
    dot = float(np.clip(np.dot(v1, v2), -0.9999, 0.9999))
    omega = math.acos(dot)
    pts: list[tuple[float, float]] = []
    for i in range(n):
        t = i / float(n - 1)
        if omega < 1e-4:
            v = v1
        else:
            v = (math.sin((1.0 - t) * omega) * v1 + math.sin(t * omega) * v2) / math.sin(omega)
        la = math.degrees(math.asin(float(np.clip(v[2], -1.0, 1.0))))
        lo = math.degrees(math.atan2(float(v[1]), float(v[0])))
        pts.append(_project_lonlat(lo, la, x0, y0, mw, mh))
    return pts


@lru_cache(maxsize=2)
def _load_studio_portrait(target_w: int, target_h: int, is_dark: bool) -> Image.Image:
    """
    Segment exterior studio background softly and composite the UNMODIFIED
    real photograph onto a dignified studio backdrop matching the theme.
    """
    pal = DARK_PAL if is_dark else LIGHT_PAL
    raw = Image.open(PORTRAIT_PATH).convert("RGB")
    arr = np.asarray(raw, dtype=np.uint8)
    h, w, _ = arr.shape

    max_c = arr.max(axis=2)
    min_c = arr.min(axis=2)
    is_studio_white = ((min_c >= 232) & ((max_c - min_c) <= 16)).astype(np.uint8)

    yy, xx = np.mgrid[0:h, 0:w]
    # Preserve the entire white dress shirt + collar tips cleanly up to 0.538h
    in_shirt_inner = (yy >= int(0.538 * h)) & (xx >= int(0.349 * w)) & (xx <= int(0.676 * w))
    is_studio_white[in_shirt_inner] = 0

    _, labels = cv2.connectedComponents(is_studio_white, connectivity=4)
    border_labels = set(labels[0, :].tolist()) | set(labels[:, 0].tolist()) | set(labels[:, -1].tolist())
    border_labels.discard(0)
    bg_mask = np.isin(labels, list(border_labels))

    near_white_halo = ((min_c >= 216) & ((max_c - min_c) <= 22)) & (~in_shirt_inner)
    bg_dilated = cv2.dilate(bg_mask.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=1) > 0
    bg_mask = bg_mask | (bg_dilated & near_white_halo)

    fg_mask = (~bg_mask).astype(np.float32)
    edge_eroded = cv2.erode(fg_mask, np.ones((3, 3), np.uint8), iterations=1)
    alpha = cv2.GaussianBlur(fg_mask, (3, 3), 0.7)
    alpha[edge_eroded > 0.5] = 1.0
    alpha[bg_mask] = 0.0

    arr_f = arr.astype(np.float32)
    rim = (alpha > 0.01) & (alpha < 0.96) & (~in_shirt_inner)
    arr_f[rim] *= 0.84 if is_dark else 0.96
    rgba = np.dstack([np.clip(arr_f, 0, 255).astype(np.uint8), (alpha * 255).astype(np.uint8)])

    # Scale with clean headroom into target studio frame (bottom aligned cleanly)
    fg_pil = Image.fromarray(rgba, mode="RGBA")
    fit_h = int(target_h * 0.96)
    fit_w = int(round(fit_h * (w / float(h))))
    fg_res = fg_pil.resize((fit_w, fit_h), Image.Resampling.LANCZOS)

    # Studio gradient backdrop inside frame
    by, bx = np.mgrid[0:target_h, 0:target_w]
    dist = np.sqrt(((bx - target_w * 0.5) / (target_w * 0.6)) ** 2 + ((by - target_h * 0.40) / (target_h * 0.55)) ** 2)
    glow = np.clip(1.0 - dist, 0.0, 1.0) ** 1.7
    c_top = np.array(_hex(pal["photo_bg_top"]), dtype=np.float32)
    c_bot = np.array(_hex(pal["photo_bg_bot"]), dtype=np.float32)
    backdrop = c_bot[None, None, :] * (1.0 - glow[:, :, None]) + c_top[None, None, :] * glow[:, :, None]
    frame_im = Image.fromarray(np.clip(backdrop, 0, 255).astype(np.uint8), mode="RGB").convert("RGBA")

    px = (target_w - fit_w) // 2
    py = target_h - fit_h
    frame_im.alpha_composite(fg_res, dest=(px, py))
    return frame_im.convert("RGB")


@lru_cache(maxsize=2)
def _build_map_layer(w: int, h: int, is_dark: bool) -> Image.Image:
    """Pre-render crisp atmospheric background + world map contour dot matrix & graticule."""
    pal = DARK_PAL if is_dark else LIGHT_PAL
    c_can = np.array(_hex(pal["canvas"]), dtype=np.float32)
    c_mid = np.array(_hex(pal["canvas_mid"]), dtype=np.float32)

    yy, xx = np.mgrid[0:h, 0:w]
    rad = np.sqrt(((xx - w * 0.42) / (w * 0.55)) ** 2 + ((yy - h * 0.50) / (h * 0.65)) ** 2)
    g = np.clip(1.0 - rad, 0.0, 1.0) ** 1.5
    bg_arr = c_can[None, None, :] * (1.0 - g[:, :, None]) + c_mid[None, None, :] * g[:, :, None]
    base = Image.fromarray(np.clip(bg_arr, 0, 255).astype(np.uint8), mode="RGB")

    # Map bounds across canvas
    mx0, my0, mw, mh = 110.0, 74.0, w - 220.0, h - 130.0
    draw = ImageDraw.Draw(base)

    # Subtle latitude/longitude grid hairlines
    c_grid = _hex(pal["grid"])
    for lon in range(-150, 181, 30):
        px, _ = _project_lonlat(lon, 0, mx0, my0, mw, mh)
        draw.line([(px, my0), (px, my0 + mh)], fill=c_grid, width=1)
    for lat in (-45, -15, 0, 15, 45, 70):
        _, py = _project_lonlat(0, lat, mx0, my0, mw, mh)
        draw.line([(mx0, py), (mx0 + mw, py)], fill=c_grid, width=1)

    # Landmass raster mask for restrained international dot-matrix fill
    land_mask = Image.new("L", (w, h), 0)
    lm_draw = ImageDraw.Draw(land_mask)
    c_land = _hex(pal["land_fill"])
    c_edge = _hex(pal["land_edge"])
    for poly in CONTINENT_POLYS:
        pts = [_project_lonlat(lo, la, mx0, my0, mw, mh) for lo, la in poly]
        lm_draw.polygon(pts, fill=255)
        draw.polygon(pts, outline=c_edge)

    lm_arr = np.asarray(land_mask)
    for dy in range(int(my0), int(my0 + mh), 16):
        for dx in range(int(mx0), int(mx0 + mw), 16):
            if lm_arr[dy, dx] > 128:
                draw.ellipse([dx - 2, dy - 2, dx + 2, dy + 2], fill=c_land)

    # Outer frame
    draw.rounded_rectangle([16, 16, w - 17, h - 17], radius=24, outline=_hex(pal["border"]), width=2)
    return base


def render_global_hero_frame(t_sec: float, is_dark: bool, w_out: int = 960, h_out: int = 350) -> Image.Image:
    W, H = w_out * 2, h_out * 2  # 1920 x 700 supersampled
    pal = DARK_PAL if is_dark else LIGHT_PAL
    mx0, my0, mw, mh = 110.0, 74.0, W - 220.0, H - 130.0

    im = _build_map_layer(W, H, is_dark).copy().convert("RGBA")
    draw = ImageDraw.Draw(im)

    c_can = _hex(pal["canvas"])
    c_pan = _hex(pal["panel"])
    c_brd = _hex(pal["border"])
    c_brds = _hex(pal["border_strong"])
    c_pri = _hex(pal["text_primary"])
    c_sec = _hex(pal["text_secondary"])
    c_mut = _hex(pal["text_muted"])
    c_teal = _hex(pal["accent_teal"])
    c_blue = _hex(pal["accent_blue"])
    c_arc_dim = _hex(pal["arc_dim"])

    # Dim the global network gracefully after Stage 3 panel arrives while keeping it visibly readable behind/around glass
    panel_t = ease_out_cubic((t_sec - 4.0) / 1.3)
    arc_alpha_scale = 1.0 - 0.38 * panel_t

    # --- Stage 1 (0 - 1.5s): Top header bar & status text ---
    t_init = smoothstep(t_sec / 0.9)
    f_hdr = _load_mono(19, bold=True)
    if t_init > 0.02:
        draw.rounded_rectangle([54, 38, 102, 70], radius=6, outline=(*c_brds, int(210 * t_init)), width=2)
        draw.text((64, 43), "RN", font=_load_mono(18, bold=True), fill=(*c_pri, int(230 * t_init)))
        draw.text((116, 44), "ENGINEERING LAB", font=f_hdr, fill=(*c_sec, int(220 * t_init)))

        if t_sec < 1.5:
            status_lbl = "GLOBAL IDENTITY NETWORK  ·  INITIALIZING"
            scol = c_mut
        elif t_sec < 4.0:
            status_lbl = "GLOBAL IDENTITY NETWORK  ·  SYNCHRONIZING"
            scol = c_teal
        elif t_sec < 7.5:
            status_lbl = "GLOBAL IDENTITY NETWORK  ·  VERIFIED"
            scol = c_teal
        else:
            status_lbl = "GLOBAL IDENTITY NETWORK"
            scol = c_mut
        sb = draw.textbbox((0, 0), status_lbl, font=f_hdr)
        draw.text((W - 56 - (sb[2] - sb[0]), 44), status_lbl, font=f_hdr, fill=(*scol, int(220 * t_init)))

    # --- Stage 2 (1.5 - 4.0s): Global great-circle arcs + hub nodes + restrained orbital ring ---
    # Subtle meridian orbital ring during network synchronization, fading smoothly as card frames
    orbit_t = smoothstep((t_sec - 1.1) / 1.0) * (1.0 - smoothstep((t_sec - 4.1) / 1.1))
    if orbit_t > 0.02:
        ox, oy = _project_lonlat(52.0, 22.0, mx0, my0, mw, mh)
        r_ring = 235
        ang_shift = min(t_sec, 6.0) * 6.0
        for start_deg, span in ((15 + ang_shift, 55), (140 + ang_shift, 48), (245 + ang_shift, 60)):
            al = int(85 * orbit_t)
            draw.arc([ox - r_ring, oy - r_ring, ox + r_ring, oy + r_ring], start=start_deg, end=start_deg + span, fill=(*c_teal, al), width=2)

    # Great-circle connections
    for idx_a, idx_b, delay in ARC_PAIRS:
        arc_prog = ease_out_cubic((t_sec - (1.35 + delay)) / 1.05)
        if arc_prog <= 0.01:
            continue
        _, lo1, la1, _ = HUBS[idx_a]
        _, lo2, la2, _ = HUBS[idx_b]
        pts = _great_circle_curve(lo1, la1, lo2, la2, mx0, my0, mw, mh, n=52)
        end_i = max(2, int(len(pts) * arc_prog))
        seg = pts[:end_i]
        al_line = int(145 * arc_alpha_scale)
        draw.line(seg, fill=(*c_arc_dim, al_line), width=2)

        # Restrained single traveling pulse during active network phase (1.5 - 5.2s), fading out gracefully by 8.8s
        pulse_env = smoothstep((t_sec - (1.4 + delay)) / 0.3) * (1.0 - smoothstep((t_sec - 5.8) / 2.2))
        if arc_prog > 0.25 and pulse_env > 0.02:
            p_phase = ((t_sec - (1.4 + delay)) * 0.42) % 1.0
            pi = min(len(pts) - 1, int(p_phase * (len(pts) - 1)))
            px, py = pts[pi]
            draw.ellipse([px - 5, py - 5, px + 5, py + 5], fill=(*c_teal, int(110 * pulse_env * arc_alpha_scale)))
            draw.ellipse([px - 2.5, py - 2.5, px + 2.5, py + 2.5], fill=(*c_pri, int(200 * pulse_env * arc_alpha_scale)))

    # Hub dots + subtle city codes during Stage 2-3
    f_hub = _load_mono(13, bold=False)
    for idx, (code, lo, la, is_origin) in enumerate(HUBS):
        ht = smoothstep((t_sec - (1.0 + idx * 0.14)) / 0.65)
        if ht <= 0.02:
            continue
        hx, hy = _project_lonlat(lo, la, mx0, my0, mw, mh)
        al_n = int(215 * ht * arc_alpha_scale)
        col_n = c_teal if is_origin else c_blue
        if is_origin:
            draw.ellipse([hx - 14, hy - 14, hx + 14, hy + 14], outline=(*c_teal, int(130 * ht * arc_alpha_scale)), width=2)
        draw.ellipse([hx - 7, hy - 7, hx + 7, hy + 7], fill=(*col_n, int(75 * ht * arc_alpha_scale)))
        draw.ellipse([hx - 3.5, hy - 3.5, hx + 3.5, hy + 3.5], fill=(*col_n, al_n))
        lbl_fade = ht * (1.0 - smoothstep((t_sec - 4.0) / 0.8))
        if lbl_fade > 0.04:
            draw.text((hx + 10, hy - 7), code, font=f_hub, fill=(*c_mut, int(185 * lbl_fade)))

    # --- Stage 3 (4.0 - 5.5s): Clean Passport-Inspired Engineering Identity Panel ---
    if panel_t > 0.01:
        pan_x0, pan_y0, pan_x1, pan_y1 = 86, 108, 1244, 622
        slide_y = int((1.0 - panel_t) * 14)
        px0, py0, px1, py1 = pan_x0, pan_y0 + slide_y, pan_x1, pan_y1 + slide_y

        # Balanced frosted slate panel on left/center-left leaving IXE & APAC global network cleanly visible on right wing
        pan_alpha = int((218 if is_dark else 232) * panel_t)
        draw.rounded_rectangle([px0, py0, px1, py1], radius=18, fill=(*c_pan, pan_alpha), outline=(*c_brd, int(245 * panel_t)), width=2)

        # Architectural corner registration ticks
        tick = 18
        al_t = int(215 * panel_t)
        for cx_t, cy_t, dx, dy in (
            (px0 + 18, py0 + 18, 1, 1),
            (px1 - 18, py0 + 18, -1, 1),
            (px0 + 18, py1 - 18, 1, -1),
            (px1 - 18, py1 - 18, -1, -1),
        ):
            draw.line([(cx_t, cy_t), (cx_t + dx * tick, cy_t)], fill=(*c_teal, al_t), width=2)
            draw.line([(cx_t, cy_t), (cx_t, cy_t + dy * tick)], fill=(*c_teal, al_t), width=2)

        # Portrait Frame Slot (Left, passport-photo proportions 336 x 416)
        fx0, fy0, fw, fh = px0 + 44, py0 + 49, 336, 416
        fx1, fy1 = fx0 + fw, fy0 + fh
        draw.rounded_rectangle([fx0, fy0, fx1, fy1], radius=12, fill=(*_hex(pal["photo_bg_bot"]), pan_alpha), outline=(*c_brds, int(210 * panel_t)), width=2)

        # Guide lines on right side during Stage 3 before Stage 5 typography lands
        guide_fade = panel_t * (1.0 - smoothstep((t_sec - 7.3) / 0.8))
        if guide_fade > 0.02:
            draw.line([(px0 + 422, py0 + 178), (px1 - 54, py0 + 178)], fill=(*c_brd, int(110 * guide_fade)), width=1)
            draw.line([(px0 + 422, py0 + 258), (px1 - 120, py0 + 258)], fill=(*c_brd, int(110 * guide_fade)), width=1)

        # --- Stage 4 (5.5 - 7.5s): Real Photograph Reveal via Optical Light-Sweep Mask ---
        photo_t = smoothstep((t_sec - 5.4) / 1.9)
        if photo_t > 0.01:
            portrait = _load_studio_portrait(fw - 4, fh - 4, is_dark)
            # Soft directional edge-to-center optical sweep mask across portrait
            pw_in, ph_in = portrait.size
            yy_p, xx_p = np.mgrid[0:ph_in, 0:pw_in]
            # Diagonal optical wave from upper-left to bottom-right
            coord = (xx_p / float(pw_in)) * 0.42 + (yy_p / float(ph_in)) * 0.58
            front = photo_t * 1.38 - 0.16
            reveal_mask = np.clip((front - coord) / 0.24, 0.0, 1.0)
            reveal_mask = reveal_mask * reveal_mask * (3.0 - 2.0 * reveal_mask)
            # Final snap at >= 7.5s so 100% crisp full opacity portrait is locked in
            if t_sec >= 7.45:
                reveal_mask[:] = 1.0

            p_rgba = portrait.convert("RGBA")
            p_arr = np.asarray(p_rgba, dtype=np.uint8).copy()
            p_arr[:, :, 3] = (reveal_mask * 255).astype(np.uint8)

            # Rounded corner alpha mask so portrait sits cleanly inside the studio frame
            rc_mask = Image.new("L", (pw_in, ph_in), 0)
            ImageDraw.Draw(rc_mask).rounded_rectangle([0, 0, pw_in - 1, ph_in - 1], radius=10, fill=255)
            p_arr[:, :, 3] = np.minimum(p_arr[:, :, 3], np.asarray(rc_mask, dtype=np.uint8))
            im.alpha_composite(Image.fromarray(p_arr, mode="RGBA"), dest=(fx0 + 2, fy0 + 2))

            # Restrained traveling light-sweep sheen band during 5.45 - 7.35s ONLY
            if 5.45 <= t_sec <= 7.35:
                sw_band = np.exp(-((coord - front + 0.04) ** 2) / (2.0 * (0.042 ** 2)))
                sw_band *= np.sin(math.pi * min(1.0, (t_sec - 5.45) / 1.90))
                sw_arr = np.zeros((ph_in, pw_in, 4), dtype=np.uint8)
                c_sw = _hex(pal["sweep"])
                sw_arr[:, :, 0] = c_sw[0]
                sw_arr[:, :, 1] = c_sw[1]
                sw_arr[:, :, 2] = c_sw[2]
                sw_arr[:, :, 3] = np.minimum((sw_band * 72).astype(np.uint8), np.asarray(rc_mask, dtype=np.uint8))
                im.alpha_composite(Image.fromarray(sw_arr, mode="RGBA"), dest=(fx0 + 2, fy0 + 2))

        # Crisp portrait hairline frame on top
        draw.rounded_rectangle([fx0, fy0, fx1, fy1], radius=12, outline=(*c_brds, int(230 * panel_t)), width=2)

        # --- Stage 5 (7.5 - 9.0s): Identity Typography Reveal ---
        tx = px0 + 422
        f_eyebrow = _load_mono(19, bold=True)
        f_name = _load_sans(68, bold=True)
        f_role = _load_mono(23, bold=True)
        f_tag = _load_sans(30, bold=True)
        f_dom = _load_sans(21, bold=False)
        f_foot = _load_mono(17, bold=True)

        t_ey = smoothstep((t_sec - 7.3) / 0.65)
        t_nm = smoothstep((t_sec - 7.55) / 0.85)
        t_tg = smoothstep((t_sec - 8.0) / 0.75)
        t_ft = smoothstep((t_sec - 8.4) / 0.60)

        if t_ey > 0.02:
            draw.text((tx, py0 + 60), "GLOBAL ENGINEERING PROFILE", font=f_eyebrow, fill=(*c_teal, int(255 * t_ey)))
        if t_nm > 0.02:
            dy_nm = (1.0 - ease_out_cubic(t_nm)) * 8.0
            draw.text((tx, py0 + 102 + dy_nm), "RAJATH NAYAK", font=f_name, fill=(*c_pri, int(255 * t_nm)))
            draw.text((tx, py0 + 190), "COMPUTER SCIENCE ENGINEERING", font=f_role, fill=(*c_blue, int(255 * t_nm)))
            line_w = int((px1 - 54 - tx) * ease_out_cubic(t_nm))
            draw.line([(tx, py0 + 236), (tx + line_w, py0 + 236)], fill=(*c_brd, int(255 * t_nm)), width=2)
        if t_tg > 0.02:
            draw.text((tx, py0 + 274), "Building software beyond the interface.", font=f_tag, fill=(*c_pri, int(255 * t_tg)))
            draw.text((tx, py0 + 332), "Systems  ·  AI  ·  Security  ·  Software Engineering", font=f_dom, fill=(*c_sec, int(255 * t_tg)))
        if t_ft > 0.02:
            draw.ellipse([tx, py0 + 416, tx + 10, py0 + 426], fill=(*c_teal, int(255 * t_ft)))
            draw.text((tx + 22, py0 + 411), "ENGINEERING LAB // ACTIVE", font=f_foot, fill=(*c_mut, int(255 * t_ft)))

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


def generate_global_identity_assets(duration_s: float = 10.0) -> dict[str, Path]:
    HERO_DIR.mkdir(parents=True, exist_ok=True)
    # 85 keyframes over 10.0s: 10fps where kinetic transitions happen, smooth hold at end
    n_frames = 85
    t_secs = [min(duration_s, i * (duration_s / float(n_frames - 1))) for i in range(n_frames)]
    t_secs[-1] = duration_s
    durations = [115] * (n_frames - 1) + [300]

    outputs: dict[str, Path] = {}
    for mode, is_dark in [("dark", True), ("light", False)]:
        frames = [render_global_hero_frame(t, is_dark=is_dark) for t in t_secs]
        png_path = HERO_DIR / f"hero-global-identity-{mode}.png"
        gif_path = HERO_DIR / f"hero-global-identity-{mode}.gif"
        frames[-1].save(png_path, format="PNG", optimize=True)
        _encode_single_play_gif(frames, durations, gif_path)

        raw = gif_path.read_bytes()
        assert b"NETSCAPE2.0" not in raw and b"ANIMEXTS1.0" not in raw, f"Loop block found in {gif_path.name}"
        with Image.open(gif_path) as check_im:
            assert "loop" not in check_im.info
            nf = check_im.n_frames

        print(f"[GLOBAL-HERO] {gif_path.name}: {len(raw)/1024:.1f} KB ({nf}f) | {png_path.name}: {png_path.stat().st_size/1024:.1f} KB")
        outputs[f"gif_{mode}"] = gif_path
        outputs[f"png_{mode}"] = png_path
    return outputs


if __name__ == "__main__":
    if "--keyframes-only" in sys.argv:
        out = Path(r"C:\Users\Rajath Nayak\.gemini\antigravity\brain\499dee26-5691-4d72-b477-1eb225546ab7\scratch")
        out.mkdir(parents=True, exist_ok=True)
        for ts in (0.8, 2.8, 4.8, 6.5, 8.2, 10.0):
            render_global_hero_frame(ts, is_dark=True).save(out / f"gh_dark_{ts:.1f}.png")
        render_global_hero_frame(10.0, is_dark=False).save(out / "gh_light_10.0.png")
        print("Saved keyframe proofs.")
    else:
        generate_global_identity_assets()
