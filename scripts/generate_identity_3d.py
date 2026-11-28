"""
Orchestrates the ENGINEER.OS V2 Cinematic 3D Identity Fabrication banner:
  1. Verifies Blender 5.x installation and runs scripts/blender_scene_3d.py
     to render 185 real 3D EEVEE frames (~2,320 beveled voxel cubes, metallic
     platform, holographic laser plane, wireframe blueprint, 3D camera orbit).
  2. Composites crisp technical HUD typography, progress indicator (0% -> 100%),
     and the Stage 5 high-resolution studio transition of Rajath Nayak's real
     professional portrait (assets/identity/professional-portrait.jpg).
  3. Exports optimized GitHub-compatible assets:
       - assets/animations/identity-fabrication-3d.gif
       - assets/animations/identity-fabrication-3d-static.png
"""

from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
import tempfile
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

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
    IDENTITY_DIR,
    ROOT_DIR,
    TEXT_MUTED,
    TEXT_PRI,
    TEXT_SEC,
    draw_corner_brackets,
    lerp_color,
    load_mono_font,
    save_optimized_gif,
)

PORTRAIT_PATH = IDENTITY_DIR / "professional-portrait.jpg"
OUT_GIF = ANIM_DIR / "identity-fabrication-3d.gif"
OUT_STATIC = ANIM_DIR / "identity-fabrication-3d-static.png"
BLEND_PATH = IDENTITY_DIR / "identity_fabrication_3d.blend"
BLENDER_SCRIPT = ROOT_DIR / "scripts" / "blender_scene_3d.py"


def find_blender_executable() -> str:
    """Locate Blender executable on Windows or Linux."""
    env_bin = os.environ.get("BLENDER_BIN")
    if env_bin and os.path.exists(env_bin):
        return env_bin
    which = shutil.which("blender")
    if which:
        return which
    candidates = [
        r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe",
        r"C:\Program Files\Blender Foundation\Blender 5.1\blender.exe",
        r"C:\Program Files\Blender Foundation\Blender 5.0\blender.exe",
        r"C:\Program Files\Blender Foundation\Blender 4.3\blender.exe",
        r"C:\Program Files\Blender Foundation\Blender 4.2\blender.exe",
        "/usr/bin/blender",
        "/snap/bin/blender",
    ]
    for cand in candidates:
        if os.path.exists(cand):
            return cand
    raise FileNotFoundError("Blender executable not found. Install Blender or set BLENDER_BIN.")


def prepare_masked_hires_portrait(
    target_w: int = 1080,
    target_h: int = 540,
    bbox: dict[str, float] | None = None,
) -> tuple[Image.Image, Image.Image]:
    """
    Create a crisp, studio-lit RGBA cutout of Rajath's real professional portrait
    aligned cleanly to the exact Stage 5 3D voxel silhouette on the 1080x540 canvas.
    Returns (rgba_overlay, mask_alpha).
    """
    im = Image.open(PORTRAIT_PATH).convert("RGB")
    w, h = im.size
    arr = np.asarray(im, dtype=np.float32) / 255.0

    # Flood-fill pure studio white (>= 0.980) from borders, then morphological open + rim defringe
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

    # Morphological opening (MinFilter 5 -> MaxFilter 3) clears all isolated JPEG specks & white rim
    fg_u8 = (~bg).astype(np.uint8) * 255
    alpha_img = (
        Image.fromarray(fg_u8, mode="L")
        .filter(ImageFilter.MinFilter(5))
        .filter(ImageFilter.MaxFilter(3))
        .filter(ImageFilter.GaussianBlur(radius=0.9))
    )
    rgba = Image.merge("RGBA", (*im.split(), alpha_img))

    if bbox:
        p_w = max(10, int(round(bbox["x1"] - bbox["x0"])))
        p_h = max(10, int(round(bbox["y1"] - bbox["y0"])))
        px = int(round(bbox["x0"]))
        py = int(round(bbox["y0"]))
    else:
        p_h = 374
        p_w = int(round(p_h * (w / float(h))))
        px = 678 - p_w // 2
        py = 96

    rgba_resized = rgba.resize((p_w, p_h), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (target_w, target_h), (0, 0, 0, 0))
    canvas.paste(rgba_resized, (px, py), rgba_resized)
    return canvas, canvas.getchannel("A")


def composite_hud_and_export(frames_dir: Path) -> None:
    """Overlay crisp technical HUD, fabrication progress, and Stage 5 studio reveal; export GIF & PNG."""
    frame_paths = sorted(frames_dir.glob("frame_*.png"))
    if not frame_paths:
        raise RuntimeError(f"No rendered frames found in {frames_dir}")

    bbox_path = frames_dir / "bbox.json"
    bbox = json.loads(bbox_path.read_text(encoding="utf-8")) if bbox_path.exists() else None

    W, H = 840, 420
    hires_rgba, _ = prepare_masked_hires_portrait(W, H, bbox=bbox)

    f_sys = load_mono_font(11, bold=True)
    f_sub = load_mono_font(11, bold=False)
    f_prog = load_mono_font(18, bold=True)
    f_name = load_mono_font(30, bold=True)
    f_role = load_mono_font(14, bold=True)
    f_spec = load_mono_font(11, bold=False)
    f_badge = load_mono_font(11, bold=True)
    f_micro = load_mono_font(10, bold=False)

    out_frames: list[Image.Image] = []
    durations: list[int] = []
    static_hero: Image.Image | None = None

    for idx, fp in enumerate(frame_paths):
        raw_img = Image.open(fp).convert("RGB")
        if raw_img.size != (W, H):
            raw_img = raw_img.resize((W, H), Image.Resampling.LANCZOS)

        # Stage 5 cross-fade into sharp studio portrait (82..86) and back to 3D voxels (97..99)
        if 82 <= idx < 100:
            if idx < 86:
                blend_a = (idx - 82) / 4.0
            elif idx >= 97:
                blend_a = (99 - idx) / 2.5
            else:
                blend_a = 1.0
            base_rgba = raw_img.convert("RGBA")
            overlay = hires_rgba.copy()
            r, g, b, a = overlay.split()
            a = a.point(lambda v: int(v * blend_a))
            overlay = Image.merge("RGBA", (r, g, b, a))
            raw_img = Image.alpha_composite(base_rgba, overlay).convert("RGB")

        img = raw_img
        d = ImageDraw.Draw(img)

        d.rectangle([12, 10, W - 13, H - 11], outline=BORDER, width=1)
        draw_corner_brackets(d, (12, 10, W - 13, H - 11), length=14, color=CYAN if idx < 82 else EMERALD, width=2)
        d.text((28, 20), "ENGINEER.OS // IDENTITY FABRICATION SYSTEM", font=f_sys, fill=CYAN)

        if idx < 12:
            t1 = idx / 11.0
            status_txt = "INITIALIZING..."[: max(4, int(15 * t1) + 4)]
            d.text((W - 175, 20), "STAGE 01 // INIT", font=f_micro, fill=TEXT_SEC)
            d.text((34, 142), "ENGINEER.OS", font=f_name, fill=TEXT_PRI)
            d.text((34, 188), "IDENTITY FABRICATION SYSTEM", font=f_role, fill=CYAN)
            d.text((34, 216), status_txt, font=f_sub, fill=EMERALD)
            dur = 120
        elif idx < 28:
            d.text((W - 175, 20), "STAGE 02 // STREAM", font=f_micro, fill=CYAN)
            d.text((34, 158), "VOXEL STREAM ACTIVE", font=f_role, fill=TEXT_PRI)
            d.text((34, 184), "INJECTING 2,634 3D CUBES", font=f_sub, fill=CYAN)
            d.text((34, 208), "CALIBRATING FABRICATION VECTOR", font=f_micro, fill=TEXT_SEC)
            dur = 110
        elif idx < 66:
            pct = int(round(((idx - 28) / 37.0) * 100))
            if pct < 30:
                layer_name = "SUIT & SHOULDERS"
            elif pct < 48:
                layer_name = "WHITE SHIRT & BLUE TIE"
            elif pct < 68:
                layer_name = "NECK, JAW & BEARD"
            elif pct < 85:
                layer_name = "FACIAL STRUCTURE & EYES"
            else:
                layer_name = "SCULPTED HAIR & CROWN"

            d.text((W - 175, 20), "STAGE 03 // PRINT", font=f_micro, fill=EMERALD)
            d.text((34, 138), "FABRICATION PROGRESS", font=f_sub, fill=TEXT_SEC)
            d.text((34, 160), f"{pct:3d}%", font=f_prog, fill=EMERALD if pct > 85 else CYAN)

            bx0, by0, bw = 34, 188, 250
            d.rectangle([bx0, by0, bx0 + bw, by0 + 9], fill=BG_SEC, outline=BORDER, width=1)
            fw = max(2, int(bw * (pct / 100.0)))
            d.rectangle([bx0 + 1, by0 + 1, bx0 + fw - 1, by0 + 8], fill=EMERALD if pct > 85 else CYAN)

            d.text((34, 212), f"LAYER: {layer_name}", font=f_micro, fill=TEXT_PRI)
            d.text((34, 232), "LASER PLANE: ACTIVE", font=f_micro, fill=CYAN)
            dur = 105
        elif idx < 82:
            d.text((W - 175, 20), "STAGE 04 // DEPTH", font=f_micro, fill=EMERALD)
            d.text((34, 145), "FABRICATION PROGRESS: 100%", font=f_sub, fill=EMERALD)
            d.text((34, 172), "3D TOPOLOGY LOCKED", font=f_role, fill=TEXT_PRI)
            d.text((34, 198), "VERIFYING VOLUMETRIC RELIEF...", font=f_micro, fill=CYAN)
            dur = 110
        elif idx < 100:
            d.text((W - 175, 20), "STAGE 05 // LOCKED", font=f_micro, fill=EMERALD)
            name_str = "RAJATH NAYAK"
            role_str = "COMPUTER SCIENCE ENGINEERING"
            spec_str = "AI • SOFTWARE • SYSTEMS • CYBERSECURITY"
            stat_str = "ENGINEER.OS // SYSTEM ONLINE"

            n_len = len(name_str) if idx >= 86 else max(1, int(((idx - 82) / 4.0) * len(name_str)))
            d.rectangle([32, 104, 38, 140], fill=EMERALD)
            d.text((48, 104), name_str[:n_len], font=f_name, fill=TEXT_PRI)

            if idx >= 84:
                r_len = len(role_str) if idx >= 88 else max(1, int(((idx - 84) / 4.0) * len(role_str)))
                d.text((48, 154), role_str[:r_len], font=f_role, fill=CYAN)

            if idx >= 86:
                s_len = len(spec_str) if idx >= 89 else max(1, int(((idx - 86) / 3.0) * len(spec_str)))
                d.text((48, 180), spec_str[:s_len], font=f_spec, fill=TEXT_SEC)

            if idx >= 88:
                pulse = 0.5 + 0.5 * math.sin((idx - 88) * 0.65)
                bd_col = lerp_color(EMERALD_DIM, EMERALD, 0.55 + 0.45 * pulse)
                d.rounded_rectangle([48, 218, 308, 252], radius=6, fill=BG_SEC, outline=bd_col, width=2)
                d.ellipse([62, 230, 72, 240], fill=EMERALD)
                d.text((80, 229), stat_str, font=f_badge, fill=EMERALD)
                d.text((48, 268), "SAHYADRI COLLEGE OF ENGINEERING & MANAGEMENT", font=f_micro, fill=TEXT_SEC)

            if idx == 92:
                static_hero = img.copy()

            # Hold steady crisp frames for ~5.5s total Stage 5 duration
            dur = 400 if 88 <= idx <= 96 else 120
        else:
            d.text((W - 175, 20), "STAGE 06 // RESET", font=f_micro, fill=CYAN)
            fade = max(0.0, 1.0 - (idx - 100) / 7.0)
            if fade > 0.05:
                d.text((48, 104), "RAJATH NAYAK", font=f_name, fill=lerp_color(BG, TEXT_PRI, fade))
                d.text((48, 154), "DISASSEMBLING VOXEL MATRIX...", font=f_sub, fill=lerp_color(BG, CYAN, fade))
            dur = 110

        out_frames.append(img)
        durations.append(dur)

    total_ms = sum(durations)
    print(f"[TIMING] {len(out_frames)} frames, total duration = {total_ms / 1000.0:.2f}s")

    (static_hero or out_frames[92]).save(OUT_STATIC, format="PNG", optimize=True)
    print(f"[PNG] Saved {OUT_STATIC.relative_to(ROOT_DIR)}")

    for ncols, tol in ((144, 13), (128, 14), (112, 14), (96, 14)):
        save_optimized_gif(
            out_frames,
            OUT_GIF,
            durations_ms=durations,
            colors=ncols,
            dither=Image.Dither.NONE,
            global_palette=True,
            delta_tolerance=tol,
        )
        size_mb = OUT_GIF.stat().st_size / (1024.0 * 1024.0)
        if size_mb <= 4.75:
            print(f"[OK] Final GIF size: {size_mb:.2f} MB (colors={ncols}, tol={tol}, GitHub compatible!)")
            break


def main() -> int:
    if not PORTRAIT_PATH.exists():
        raise FileNotFoundError(f"Missing portrait at {PORTRAIT_PATH}")

    blender_bin = find_blender_executable()
    print(f"[BLENDER] Using {blender_bin}")

    with tempfile.TemporaryDirectory(prefix="eng_os_3d_") as tmp_dir:
        frames_dir = Path(tmp_dir)
        cmd = [
            blender_bin,
            "-b",
            "--python",
            str(BLENDER_SCRIPT),
            "--",
            str(PORTRAIT_PATH),
            str(frames_dir),
            str(BLEND_PATH),
        ]
        print("[RUN]", " ".join(cmd))
        proc = subprocess.run(cmd, check=True)
        if proc.returncode != 0:
            return proc.returncode

        composite_hud_and_export(frames_dir)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
