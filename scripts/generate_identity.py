"""
Generates the cinematic ENGINEER.OS opening identity-reconstruction GIF (and static PNG)
and the animated Digital Engineering Identity Card GIF (and static PNG) using Rajath Nayak's
real GitHub profile photograph.
"""

from __future__ import annotations

from collections import deque
import math
from pathlib import Path

import numpy as np
import requests
from PIL import Image, ImageDraw, ImageFilter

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
    IDENTITY_DIR,
    TEXT_MUTED,
    TEXT_PRI,
    TEXT_SEC,
    draw_corner_brackets,
    draw_tech_grid,
    lerp_color,
    load_mono_font,
    save_optimized_gif,
)

AVATAR_URL = "https://avatars.githubusercontent.com/u/176551307?v=4"
AVATAR_PATH = IDENTITY_DIR / "avatar-original.png"


def ensure_avatar() -> Image.Image:
    """Ensure the real GitHub avatar exists locally and return a crisp portrait-cropped RGB Image."""
    if not AVATAR_PATH.exists():
        r = requests.get(AVATAR_URL, timeout=20)
        r.raise_for_status()
        AVATAR_PATH.write_bytes(r.content)
        im = Image.open(AVATAR_PATH).convert("RGB")
        im.save(AVATAR_PATH, format="PNG", optimize=True)
    im = Image.open(AVATAR_PATH).convert("RGB")
    w, h = im.size
    # Frame cleanly around Rajath's face & upper shoulders while staying faithful to the real photo
    if w >= 400 and h >= 400:
        im = im.crop((45, 22, 415, 392))
    return im


def ease_in_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    if t < 0.5:
        return 4.0 * t * t * t
    return 1.0 - pow(-2.0 * t + 2.0, 3) / 2.0


def ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - pow(1.0 - t, 3)


def generate_identity_reconstruction() -> None:
    """Create identity-reconstruction.gif (~12.4s) and static PNG fallback."""
    W, H = 880, 420
    PORTRAIT_SIZE = 240
    GRID_N = 30  # 30 x 30 = 900 square pixel blocks (8x8 px each)
    BLOCK_SZ = PORTRAIT_SIZE // GRID_N
    PX, PY = 588, 92  # Portrait frame top-left

    avatar_raw = ensure_avatar()
    portrait_hd = avatar_raw.resize((PORTRAIT_SIZE, PORTRAIT_SIZE), Image.Resampling.LANCZOS)
    portrait_arr = np.asarray(portrait_hd, dtype=np.float32)

    # Sample exact RGB colors from the real photograph for each 8x8 block
    block_colors = portrait_arr.reshape(GRID_N, BLOCK_SZ, GRID_N, BLOCK_SZ, 3).mean(axis=(1, 3)).astype(np.uint8)

    rng = np.random.default_rng(42)
    blocks = []
    cx_p, cy_p = PX + PORTRAIT_SIZE / 2.0, PY + PORTRAIT_SIZE / 2.0

    for gy in range(GRID_N):
        for gx in range(GRID_N):
            tx = PX + gx * BLOCK_SZ
            ty = PY + gy * BLOCK_SZ
            dx = (gx - GRID_N / 2.0)
            dy = (gy - GRID_N / 2.0)
            dist = math.hypot(dx, dy) / (GRID_N * 0.72)

            # Scattered starting coordinates across the canvas
            sx = float(rng.integers(24, W - 32))
            sy = float(rng.integers(48, H - 32))
            # Arc perpendicular offset for organic orbital paths
            arc = float(rng.uniform(-55.0, 55.0))
            delay = 0.08 + 0.34 * (1.0 - min(1.0, dist)) + float(rng.uniform(0.0, 0.14))
            duration = 0.42
            col = tuple(int(c) for c in block_colors[gy, gx])
            has_signal = bool(rng.random() < 0.16)
            blocks.append({
                "sx": sx, "sy": sy, "tx": float(tx), "ty": float(ty),
                "arc": arc, "delay": delay, "dur": duration,
                "col": col, "sig": has_signal,
            })

    f_hdr = load_mono_font(12, bold=True)
    f_boot = load_mono_font(13, bold=False)
    f_boot_b = load_mono_font(13, bold=True)
    f_name = load_mono_font(34, bold=True)
    f_role = load_mono_font(16, bold=True)
    f_sub = load_mono_font(12, bold=False)
    f_badge = load_mono_font(12, bold=True)

    boot_lines = [
        ("[OK]", "MOUNT /dev/identity --read-only"),
        ("[OK]", "INIT ENGINEER.OS KERNEL v1.0"),
        ("[OK]", "SAMPLE AVATAR MATRIX [30x30 = 900 BLOCKS]"),
        ("[OK]", "DECODE SOURCE: github.com/Rajath-nayakk"),
        ("[OK]", "VECTOR RECONSTRUCTION: ENGAGED"),
    ]

    frames: list[Image.Image] = []
    durations: list[int] = []

    # Pre-build background grid canvas for fast compositing
    grid_base = Image.new("RGB", (W, H), BG)
    gb_draw = ImageDraw.Draw(grid_base)
    draw_tech_grid(gb_draw, W, H, step=28, color=GRID_LINE, alpha_scale=1.0)
    # Subtle outer HUD border
    gb_draw.rectangle([12, 12, W - 13, H - 13], outline=BORDER, width=1)
    gb_draw.line([(12, 42), (W - 13, 42)], fill=BORDER, width=1)

    def draw_header(draw: ImageDraw.ImageDraw, status_txt: str, status_col: tuple[int, int, int], alpha: float = 1.0) -> None:
        c_title = lerp_color(BG, TEXT_PRI, alpha)
        c_cyan = lerp_color(BG, CYAN, alpha)
        c_stat = lerp_color(BG, status_col, alpha)
        draw.ellipse([24, 23, 32, 31], fill=c_stat)
        draw.text((40, 21), "ENGINEER.OS // IDENTITY RECONSTRUCTION PIPELINE", font=f_hdr, fill=c_title)
        draw.text((W - 220, 21), status_txt, font=f_hdr, fill=c_cyan)

    def draw_portrait_hud(draw: ImageDraw.ImageDraw, alpha: float = 1.0, active_color: tuple[int, int, int] = CYAN) -> None:
        c_bg = lerp_color(BG, BG_SEC, alpha)
        c_bd = lerp_color(BG, BORDER, alpha)
        c_ac = lerp_color(BG, active_color, alpha)
        draw.rectangle([PX - 8, PY - 8, PX + PORTRAIT_SIZE + 8, PY + PORTRAIT_SIZE + 8], fill=c_bg, outline=c_bd, width=1)
        draw_corner_brackets(draw, (PX - 10, PY - 10, PX + PORTRAIT_SIZE + 10, PY + PORTRAIT_SIZE + 10), length=16, color=c_ac, width=2)

    # PHASE 1: Dark screen -> Grid fade-in (10 frames, ~0.8s)
    for i in range(10):
        t = i / 9.0
        img = Image.new("RGB", (W, H), BG)
        draw = ImageDraw.Draw(img)
        draw_tech_grid(draw, W, H, step=28, color=GRID_LINE, alpha_scale=t * 0.9)
        if i >= 4:
            a = (i - 4) / 5.0
            draw.rectangle([12, 12, W - 13, H - 13], outline=lerp_color(BG, BORDER, a), width=1)
            # Center crosshair ping
            r_c = int(16 * (1.0 - a) + 4)
            draw.ellipse([W // 2 - r_c, H // 2 - r_c, W // 2 + r_c, H // 2 + r_c], outline=lerp_color(BG, CYAN, a), width=1)
        frames.append(img)
        durations.append(80)

    # PHASE 2: ENGINEER.OS initializing + terminal boot sequence (22 frames, ~1.8s)
    for i in range(22):
        t = i / 21.0
        img = grid_base.copy()
        draw = ImageDraw.Draw(img)
        draw_header(draw, "SYS_INIT // 0x01", CYAN, alpha=min(1.0, t * 2.2))
        draw_portrait_hud(draw, alpha=min(1.0, max(0.0, (t - 0.15) * 1.8)), active_color=CYAN)

        # Target crosshair inside portrait bay
        if t > 0.25:
            ca = min(1.0, (t - 0.25) * 2.0)
            c_cross = lerp_color(BG_SEC, BORDER, ca)
            draw.line([(PX + PORTRAIT_SIZE // 2, PY + 14), (PX + PORTRAIT_SIZE // 2, PY + PORTRAIT_SIZE - 14)], fill=c_cross, width=1)
            draw.line([(PX + 14, PY + PORTRAIT_SIZE // 2), (PX + PORTRAIT_SIZE - 14, PY + PORTRAIT_SIZE // 2)], fill=c_cross, width=1)
            draw.text((PX + 42, PY + PORTRAIT_SIZE // 2 - 20), "AWAITING PIXEL MATRIX", font=f_sub, fill=lerp_color(BG_SEC, TEXT_MUTED, ca))

        # Boot log lines progressively typed
        shown_lines = min(len(boot_lines), int(t * (len(boot_lines) + 0.8)) + 1)
        for li in range(shown_lines):
            tag, msg = boot_lines[li]
            y_pos = 78 + li * 26
            draw.text((34, y_pos), tag, font=f_boot_b, fill=EMERALD)
            if li == shown_lines - 1 and i < 20:
                sub_len = max(1, int(len(msg) * ((t * (len(boot_lines) + 0.8)) % 1.0 + 0.25)))
                draw.text((76, y_pos), msg[:sub_len] + "_", font=f_boot, fill=TEXT_PRI)
            else:
                draw.text((76, y_pos), msg, font=f_boot, fill=TEXT_PRI)

        frames.append(img)
        durations.append(80)

    # PHASE 3: 900 Pixel blocks scatter & reconstruct photo (64 frames, ~4.8s)
    n_rec = 64
    for i in range(n_rec):
        g_t = i / (n_rec - 1)
        img = grid_base.copy()
        draw = ImageDraw.Draw(img)
        draw_header(draw, f"RECONSTRUCT // {int(g_t * 100):03d}%", CYAN, alpha=1.0)
        draw_portrait_hud(draw, alpha=1.0, active_color=EMERALD if g_t > 0.82 else CYAN)

        # Keep dimmed boot telemetry at top-left
        for li, (tag, msg) in enumerate(boot_lines):
            y_pos = 78 + li * 26
            draw.text((34, y_pos), tag, font=f_boot_b, fill=EMERALD_DIM)
            draw.text((76, y_pos), msg, font=f_boot, fill=TEXT_MUTED)

        # Progress bar below boot lines
        pb_x0, pb_y0, pb_w = 34, 224, 460
        draw.rectangle([pb_x0, pb_y0, pb_x0 + pb_w, pb_y0 + 10], fill=BG_SEC, outline=BORDER, width=1)
        fill_w = max(2, int(pb_w * ease_out_cubic(g_t)))
        draw.rectangle([pb_x0 + 1, pb_y0 + 1, pb_x0 + fill_w - 1, pb_y0 + 9], fill=CYAN if g_t < 0.85 else EMERALD)
        draw.text((pb_x0, pb_y0 + 18), f"NODE CONVERGENCE: {min(900, int(g_t * 920)):03d}/900 BLOCKS", font=f_sub, fill=TEXT_SEC)

        # Draw each pixel block with Bezier arc + trail + electrical tether
        for b in blocks:
            local_t = (g_t - b["delay"]) / b["dur"]
            if local_t <= 0.0:
                # Scattered waiting pulse
                x, y = b["sx"], b["sy"]
                pulse = 0.5 + 0.5 * math.sin(i * 0.4 + b["sx"])
                c_dim = lerp_color(BG, b["col"], 0.45 + 0.25 * pulse)
                draw.rectangle([x, y, x + BLOCK_SZ - 2, y + BLOCK_SZ - 2], fill=c_dim)
            elif local_t >= 1.0:
                # Locked in exact target coordinate
                tx, ty = int(b["tx"]), int(b["ty"])
                col = b["col"]
                if local_t < 1.07:
                    col = lerp_color(col, EMERALD, 0.35)
                draw.rectangle([tx, ty, tx + BLOCK_SZ - 1, ty + BLOCK_SZ - 1], fill=col)
            else:
                e = ease_in_out_cubic(local_t)
                vx = b["tx"] - b["sx"]
                vy = b["ty"] - b["sy"]
                norm = math.hypot(vx, vy) or 1.0
                px_n, py_n = -vy / norm, vx / norm
                offset = math.sin(e * math.pi) * b["arc"]
                x = b["sx"] + vx * e + px_n * offset
                y = b["sy"] + vy * e + py_n * offset

                # Previous position for subtle particle trail
                e_prev = ease_in_out_cubic(max(0.0, local_t - 0.11))
                off_prev = math.sin(e_prev * math.pi) * b["arc"]
                xp = b["sx"] + vx * e_prev + px_n * off_prev
                yp = b["sy"] + vy * e_prev + py_n * off_prev

                if b["sig"]:
                    draw.line([(xp + 3, yp + 3), (x + 3, y + 3)], fill=CYAN_DIM, width=1)
                trail_col = lerp_color(BG, b["col"], 0.35)
                draw.rectangle([xp + 1, yp + 1, xp + BLOCK_SZ - 2, yp + BLOCK_SZ - 2], fill=trail_col)
                draw.rectangle([x, y, x + BLOCK_SZ - 1, y + BLOCK_SZ - 1], fill=b["col"])

        frames.append(img)
        durations.append(75)

    # PHASE 4: Cross-fade to sharp HD original photo + scanning laser + identity typography reveal (30 frames, ~2.4s)
    # Assemble block mosaic image for smooth cross-fade
    mosaic_img = Image.new("RGB", (PORTRAIT_SIZE, PORTRAIT_SIZE), BG)
    m_draw = ImageDraw.Draw(mosaic_img)
    for b in blocks:
        tx = int(b["tx"]) - PX
        ty = int(b["ty"]) - PY
        m_draw.rectangle([tx, ty, tx + BLOCK_SZ - 1, ty + BLOCK_SZ - 1], fill=b["col"])

    name_target = "RAJATH NAYAK"
    role_target = "COMPUTER SCIENCE ENGINEERING"
    inst_target = "Sahyadri College of Engineering & Management, Mangaluru"

    n_rev = 30
    for i in range(n_rev):
        t = i / (n_rev - 1)
        img = grid_base.copy()
        draw = ImageDraw.Draw(img)
        draw_header(draw, "IDENTITY_LOCK // VERIFIED", EMERALD, alpha=1.0)
        draw_portrait_hud(draw, alpha=1.0, active_color=EMERALD)

        # Blend mosaic -> sharp real photograph over first 10 frames
        blend_t = min(1.0, i / 9.0)
        blended_portrait = Image.blend(mosaic_img, portrait_hd, blend_t)
        img.paste(blended_portrait, (PX, PY))

        # Smooth scanning laser effect sweeping down across the photograph
        if i < 22:
            scan_t = i / 21.0
            sy = PY + int(scan_t * (PORTRAIT_SIZE - 4))
            draw.line([(PX, sy), (PX + PORTRAIT_SIZE - 1, sy)], fill=EMERALD, width=2)
            if sy - 2 >= PY:
                draw.line([(PX, sy - 2), (PX + PORTRAIT_SIZE - 1, sy - 2)], fill=CYAN, width=1)
            draw.text((PX + 4, PY + PORTRAIT_SIZE + 18), f"BIOMETRIC_SCAN // {int(scan_t * 100):03d}%", font=f_sub, fill=CYAN)
        else:
            draw.text((PX + 4, PY + PORTRAIT_SIZE + 18), "AVATAR_HASH // VERIFIED_ORIGINAL", font=f_sub, fill=EMERALD)

        # Left identity reveal (replacing old boot log smoothly)
        fade_out = max(0.0, 1.0 - t * 2.5)
        if fade_out > 0.02:
            for li, (tag, msg) in enumerate(boot_lines[:3]):
                y_pos = 78 + li * 22
                draw.text((34, y_pos), f"{tag} {msg}", font=f_sub, fill=lerp_color(BG, TEXT_MUTED, fade_out))

        # Reveal Name
        reveal_name_n = int(min(len(name_target), max(0, (t - 0.10) / 0.35 * len(name_target))))
        if reveal_name_n > 0:
            draw.rectangle([34, 108, 39, 146], fill=EMERALD)
            shown = name_target[:reveal_name_n]
            draw.text((52, 108), shown, font=f_name, fill=TEXT_PRI)

        # Reveal Role
        if t > 0.38:
            rt = min(1.0, (t - 0.38) / 0.30)
            rc = int(rt * len(role_target))
            draw.text((52, 160), role_target[:rc], font=f_role, fill=CYAN)

        # Reveal Institution + Handle
        if t > 0.56:
            ia = min(1.0, (t - 0.56) / 0.25)
            draw.text((52, 192), inst_target, font=f_sub, fill=lerp_color(BG, TEXT_SEC, ia))
            draw.text((52, 214), "GitHub // @Rajath-nayakk   |   Node // SCEM-CSE", font=f_sub, fill=lerp_color(BG, TEXT_MUTED, ia))

        # Reveal SYSTEM ONLINE pill
        if t > 0.72:
            sa = min(1.0, (t - 0.72) / 0.25)
            pill = [52, 260, 266, 294]
            draw.rounded_rectangle(pill, radius=6, fill=lerp_color(BG, BG_SEC, sa), outline=lerp_color(BG, EMERALD, sa), width=2)
            draw.ellipse([68, 272, 78, 282], fill=lerp_color(BG, EMERALD, sa))
            draw.text((88, 270), "SYSTEM ONLINE", font=f_badge, fill=lerp_color(BG, EMERALD, sa))

        frames.append(img)
        durations.append(80)

    # PHASE 5: Hold completed sharp design for ~3.0s with gentle glowing status pulse (15 frames @ 200ms = 3.0s)
    static_final: Image.Image | None = None
    for i in range(15):
        img = grid_base.copy()
        draw = ImageDraw.Draw(img)
        draw_header(draw, "IDENTITY_LOCK // VERIFIED", EMERALD, alpha=1.0)
        draw_portrait_hud(draw, alpha=1.0, active_color=EMERALD)
        img.paste(portrait_hd, (PX, PY))

        draw.text((PX + 4, PY + PORTRAIT_SIZE + 18), "AVATAR_HASH // VERIFIED_ORIGINAL", font=f_sub, fill=EMERALD)

        # Crisp top metadata line
        draw.text((34, 72), "KERNEL // ENGINEER.OS v1.0   |   PORTFOLIO NODE ACTIVE", font=f_sub, fill=TEXT_MUTED)
        draw.rectangle([34, 108, 39, 146], fill=EMERALD)
        draw.text((52, 108), name_target, font=f_name, fill=TEXT_PRI)
        draw.text((52, 160), role_target, font=f_role, fill=CYAN)
        draw.text((52, 192), inst_target, font=f_sub, fill=TEXT_SEC)
        draw.text((52, 214), "GitHub // @Rajath-nayakk   |   Node // SCEM-CSE", font=f_sub, fill=TEXT_MUTED)

        # Subtle slow status glow
        pulse = 0.5 + 0.5 * math.sin(i * (2 * math.pi / 14.0))
        glow_col = lerp_color(EMERALD_DIM, EMERALD, 0.55 + 0.45 * pulse)
        draw.rounded_rectangle([52, 260, 266, 294], radius=6, fill=BG_SEC, outline=glow_col, width=2)
        draw.ellipse([66, 270, 80, 284], fill=lerp_color(BG_SEC, EMERALD, 0.25 + 0.2 * pulse))
        draw.ellipse([68, 272, 78, 282], fill=EMERALD)
        draw.text((88, 270), "SYSTEM ONLINE", font=f_badge, fill=EMERALD)

        # Bottom subtle telemetry footer
        draw.text((52, 338), "MODULES: AI/ML · CYBERSECURITY · SYSTEMS · FULL-STACK", font=f_sub, fill=TEXT_SEC)
        draw.text((52, 358), "STATUS: READY FOR ENGINEERING COLLABORATION", font=f_sub, fill=CYAN)

        if i == 7:
            static_final = img.copy()

        frames.append(img)
        durations.append(200)

    # Save static PNG fallback
    static_path = BANNERS_DIR / "identity-reconstruction-static.png"
    (static_final or frames[-1]).save(static_path, format="PNG", optimize=True)
    print(f"[PNG] Saved {static_path.name}")

    # Save optimized GIF with shared palette for inter-frame delta compression
    save_optimized_gif(
        frames,
        ANIM_DIR / "identity-reconstruction.gif",
        durations_ms=durations,
        colors=256,
        dither=Image.Dither.NONE,
        global_palette=True,
    )


PRO_PORTRAIT_PATH = IDENTITY_DIR / "professional-portrait.jpg"


def load_masked_pro_portrait(size: int = 196) -> Image.Image:
    """Load Rajath's professional portrait segmented onto dark #070B10 graphite with subtle rim depth."""
    if not PRO_PORTRAIT_PATH.exists():
        return ensure_avatar().resize((size, size), Image.Resampling.LANCZOS)

    im = Image.open(PRO_PORTRAIT_PATH).convert("RGB")
    w, h = im.size
    arr = np.asarray(im, dtype=np.float32) / 255.0
    is_white = (arr[:, :, 0] > 0.980) & (arr[:, :, 1] > 0.980) & (arr[:, :, 2] > 0.980)
    bg = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        if is_white[0, x]:
            bg[0, x] = True
            q.append((0, x))
    for y in range(h):
        if is_white[y, 0] and not bg[y, 0]:
            bg[y, 0] = True
            q.append((y, 0))
        if is_white[y, w - 1] and not bg[y, w - 1]:
            bg[y, w - 1] = True
            q.append((y, w - 1))
    while q:
        cy, cx = q.popleft()
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            ny, nx = cy + dy, cx + dx
            if 0 <= ny < h and 0 <= nx < w and not bg[ny, nx] and is_white[ny, nx]:
                bg[ny, nx] = True
                q.append((ny, nx))

    fg_u8 = (~bg).astype(np.uint8) * 255
    alpha = (
        Image.fromarray(fg_u8, mode="L")
        .filter(ImageFilter.MinFilter(5))
        .filter(ImageFilter.MaxFilter(3))
        .filter(ImageFilter.GaussianBlur(radius=0.8))
    )
    rgba = Image.merge("RGBA", (*im.split(), alpha))

    # Fit cleanly inside square bay over dark graphite studio backdrop
    backdrop = Image.new("RGBA", (size, size), (*BG, 255))
    bd_draw = ImageDraw.Draw(backdrop)
    # Subtle radial studio backlight behind shoulders/head
    for r in range(95, 10, -8):
        col = lerp_color(BG, (18, 34, 48), (95 - r) / 95.0 * 0.7)
        bd_draw.ellipse([size // 2 - r, size // 2 - r - 10, size // 2 + r, size // 2 + r - 10], fill=(*col, 255))

    p_h = size - 6
    p_w = int(round(p_h * (w / float(h))))
    scaled = rgba.resize((p_w, p_h), Image.Resampling.LANCZOS)
    backdrop.paste(scaled, ((size - p_w) // 2, size - p_h), scaled)
    return backdrop.convert("RGB")


def generate_digital_identity_card() -> None:
    """Create the upgraded 3D-depth animated Digital Engineering Identity Card GIF and static PNG."""
    W, H = 880, 336
    PHOTO_SZ = 196
    photo = load_masked_pro_portrait(PHOTO_SZ)

    f_hdr = load_mono_font(12, bold=True)
    f_name = load_mono_font(27, bold=True)
    f_lbl = load_mono_font(11, bold=True)
    f_val = load_mono_font(13, bold=False)
    f_val_b = load_mono_font(13, bold=True)
    f_micro = load_mono_font(10, bold=False)

    barcode_pattern = [3, 1, 2, 1, 4, 2, 1, 3, 1, 2, 2, 1, 3, 2, 1, 1, 4, 1, 2, 3, 1, 2, 1, 2, 3, 1, 2, 2]

    n_frames = 44
    frames: list[Image.Image] = []
    static_card: Image.Image | None = None

    for i in range(n_frames):
        t = i / n_frames
        img = Image.new("RGB", (W, H), BG)
        draw = ImageDraw.Draw(img)
        draw_tech_grid(draw, W, H, step=24, color=GRID_LINE, alpha_scale=0.65)

        # Subtle 3D extruded bevel shadow behind main interface card
        draw.rounded_rectangle([24, 22, W - 12, H - 10], radius=10, fill=(4, 7, 11), outline=(22, 33, 44), width=1)
        draw.rounded_rectangle([21, 19, W - 15, H - 13], radius=10, fill=(10, 16, 23), outline=BORDER, width=1)

        # Main foreground interface card
        card = [16, 14, W - 20, H - 18]
        draw.rounded_rectangle(card, radius=10, fill=BG_SEC, outline=BORDER, width=2)

        # Subtle moving highlight sheen sweeping across top edge & card border
        sheen_x = 30 + int(((t * 1.0) % 1.0) * (W - 80))
        draw.line([(max(26, sheen_x - 45), 14), (min(W - 30, sheen_x + 45), 14)], fill=CYAN, width=2)
        draw.line([(max(26, sheen_x - 20), 14), (min(W - 30, sheen_x + 20), 14)], fill=EMERALD, width=2)

        draw_corner_brackets(draw, (16, 14, W - 20, H - 18), length=16, color=CYAN, width=2)

        # Top header bar inside card
        draw.line([(16, 50), (W - 20, 50)], fill=BORDER, width=1)
        pulse = 0.5 + 0.5 * math.sin(t * 2 * math.pi)
        draw.ellipse([34, 28, 42, 36], fill=lerp_color(EMERALD_DIM, EMERALD, 0.5 + 0.5 * pulse))
        draw.text((52, 26), "ENGINEER.OS // DIGITAL ENGINEERING INTERFACE", font=f_hdr, fill=TEXT_PRI)
        draw.text((W - 262, 26), "NODE_ID: RN-2026-SCEM-176", font=f_hdr, fill=CYAN)

        # Left 3D recessed photo bay with professional portrait
        px, py = 40, 74
        draw.rectangle([px - 2, py - 2, px + PHOTO_SZ + 6, py + PHOTO_SZ + 6], fill=(5, 9, 14), outline=BORDER, width=1)
        draw.rectangle([px - 5, py - 5, px + PHOTO_SZ + 3, py + PHOTO_SZ + 3], fill=BG, outline=BORDER, width=1)
        img.paste(photo, (px, py))
        draw_corner_brackets(draw, (px - 6, py - 6, px + PHOTO_SZ + 4, py + PHOTO_SZ + 4), length=12, color=EMERALD, width=2)

        # Dual-axis subtle scanning effect over portrait bay
        scan_y = py + int(((t * 1.0) % 1.0) * (PHOTO_SZ - 2))
        draw.line([(px, scan_y), (px + PHOTO_SZ - 1, scan_y)], fill=CYAN, width=2)
        if scan_y - 2 >= py:
            draw.line([(px, scan_y - 2), (px + PHOTO_SZ - 1, scan_y - 2)], fill=EMERALD_DIM, width=1)
        draw.text((px, py + PHOTO_SZ + 14), "OPTICAL_LOCK: STUDIO_PRO", font=f_micro, fill=EMERALD)

        # Right metadata pane
        rx = 268
        draw.rectangle([rx, 70, rx + 5, 98], fill=EMERALD)
        draw.text((rx + 14, 70), "RAJATH NAYAK", font=f_name, fill=TEXT_PRI)
        draw.text((rx + 14, 104), "@Rajath-nayakk  ·  Computer Science Engineering", font=f_val_b, fill=CYAN)

        rows = [
            ("INSTITUTION", "Sahyadri College of Engineering & Management, Mangaluru"),
            ("DOMAINS", "Systems Engineering · AI & ML · Cybersecurity · Full-Stack"),
            ("STACK CORE", "Python · TypeScript · Java 21 · C/C++ · React/Next.js · FastAPI"),
            ("NODE STATUS", "ONLINE  //  ACTIVE DEVELOPER & SYSTEMS BUILDER"),
        ]
        for idx_r, (lbl, val) in enumerate(rows):
            ry = 138 + idx_r * 28
            draw.text((rx, ry), f"{lbl:<12}", font=f_lbl, fill=TEXT_MUTED)
            col_v = EMERALD if lbl == "NODE STATUS" else TEXT_PRI
            draw.text((rx + 96, ry - 1), val, font=f_val, fill=col_v)

        # Decorative technical barcode + moving highlight sweep at bottom-right
        bx, by = rx, 260
        draw.line([(rx, 248), (W - 42, 248)], fill=BORDER, width=1)
        cur_x = bx
        scan_bar_x = bx + int(t * 360)
        for bi, bw in enumerate(barcode_pattern):
            gap = 2 if bi % 2 == 0 else 3
            dist = abs(cur_x - scan_bar_x)
            bar_col = EMERALD if dist < 18 else (CYAN if dist < 40 else TEXT_SEC)
            draw.rectangle([cur_x, by, cur_x + bw, by + 26], fill=bar_col)
            cur_x += bw + gap

        draw.text((cur_x + 16, by + 2), "0x52 41 4A 41 54 48 // [RN] NODE", font=f_micro, fill=TEXT_SEC)
        draw.text((cur_x + 16, by + 16), "SIMULATED WORKSTATION INTERFACE", font=f_micro, fill=TEXT_MUTED)

        if i == 10:
            static_card = img.copy()

        frames.append(img)

    static_path = IDENTITY_DIR / "digital-identity-card-static.png"
    (static_card or frames[0]).save(static_path, format="PNG", optimize=True)
    print(f"[PNG] Saved {static_path.name}")

    save_optimized_gif(
        frames,
        IDENTITY_DIR / "digital-identity-card.gif",
        durations_ms=110,
        colors=256,
        dither=Image.Dither.NONE,
        global_palette=True,
        delta_tolerance=4,
    )


if __name__ == "__main__":
    generate_identity_reconstruction()
    generate_digital_identity_card()
