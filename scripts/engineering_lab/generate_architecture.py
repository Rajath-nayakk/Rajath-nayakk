"""
SYSTEMS IN MOTION Generator (`RAJATH / ENGINEERING LAB`).

Generates dual-theme animated architecture signal-flow visualizations
(`systems-in-motion-dark.gif` / `systems-in-motion-light.gif` + static `.png` fallbacks)
cycling cleanly across four verified architectures with moving signal packets:
  1. MiniRedis Java   — TCP Request -> RESP2 Parser -> Dispatcher -> ConcurrentMap & AOF
  2. CyberFusion      — Evidence Upload -> Case Mgmt -> SHA-256/Ed25519 -> ML Analysis -> Report
  3. NOVA Browser     — Browser UI -> Main Process -> Request Filter / Threat Check / Vault
  4. SolSafe          — Intent -> VersionedTx -> Devnet Simulation -> Deterministic Risk -> Sign Gate
"""

from __future__ import annotations

import math
import os
import subprocess
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

from . import ARCH_DIR, DARK, LIGHT, ensure_lab_dirs


def _hex(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _lerp(c1: tuple[int, int, int], c2: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


def _load_sans(size: int, bold: bool = False):
    cands = ["C:/Windows/Fonts/segoeuib.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"] if bold else ["C:/Windows/Fonts/segoeui.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    for p in cands:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _load_mono(size: int, bold: bool = False):
    cands = ["C:/Windows/Fonts/consolab.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"] if bold else ["C:/Windows/Fonts/consola.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"]
    for p in cands:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


PIPELINES = [
    {
        "tag": "SYSTEM 01 / 04 · MINIREDIS JAVA",
        "title": "TCP Request Parsing, In-Memory Store & AOF Durability",
        "nodes": [
            ("TCP Client", "RESP2 Socket"),
            ("RespParser", "Byte Stream"),
            ("Dispatcher", "MULTI / EXEC"),
            ("ConcurrentMap", "TTL + CRUD"),
            ("AofManager", "fsync Replay"),
        ],
    },
    {
        "tag": "SYSTEM 02 / 04 · CYBERFUSION (TEAM PROJECT)",
        "title": "Forensics Case Pipeline & Cryptographic Integrity Chain",
        "nodes": [
            ("Evidence", "File Input"),
            ("Case Store", "PostgreSQL"),
            ("Integrity", "SHA-256 + Ed25519"),
            ("ML Analysis", "FastAPI"),
            ("Audit Report", "Verified PDF"),
        ],
    },
    {
        "tag": "SYSTEM 03 / 04 · NOVA BROWSER",
        "title": "Desktop Main Process Isolation & Encrypted Local Storage",
        "nodes": [
            ("React 19 UI", "Tab Shell"),
            ("Main Process", "IPC Router"),
            ("Filter Engine", "Ghostery Shield"),
            ("Threat Check", "Offline DB"),
            ("Local Vault", "AES-256-GCM"),
        ],
    },
    {
        "tag": "SYSTEM 04 / 04 · SOLSAFE (DEVNET)",
        "title": "Pre-Signing Simulation, Deterministic Risk Rules & Explanation",
        "nodes": [
            ("Intent Prompt", "Zod Schema"),
            ("Tx Builder", "VersionedTx"),
            ("Devnet RPC", "simulateTx"),
            ("Risk Engine", "Deterministic"),
            ("AI Explainer", "Sign Gate"),
        ],
    },
]


def _render_frame(sys_idx: int, phase_u: float, theme: dict[str, str], w: int = 880, h: int = 270) -> Image.Image:
    S = 2
    W, H = w * S, h * S
    c_bg = _hex(theme["canvas"])
    c_surf = _hex(theme["surface"])
    c_sec = _hex(theme["secondary"])
    c_brd = _hex(theme["border"])
    c_pri = _hex(theme["text_primary"])
    c_txt_s = _hex(theme["text_secondary"])
    c_mut = _hex(theme["text_muted"])
    c_teal = _hex(theme["accent_teal"])
    c_blue = _hex(theme["accent_blue"])

    spec = PIPELINES[sys_idx]
    im = Image.new("RGB", (W, H), c_bg)
    draw = ImageDraw.Draw(im)
    draw.rounded_rectangle([18, 18, W - 18, H - 18], radius=20, fill=c_surf, outline=c_brd, width=2)

    f_tag = _load_mono(22, bold=True)
    f_title = _load_sans(32, bold=True)
    f_node_t = _load_sans(24, bold=True)
    f_node_s = _load_mono(19, bold=False)
    f_foot = _load_mono(19, bold=False)

    draw.text((54, 46), spec["tag"], font=f_tag, fill=c_teal)
    draw.text((54, 82), spec["title"], font=f_title, fill=c_pri)
    draw.line([(54, 140), (W - 54, 140)], fill=c_brd, width=2)

    # Progress tabs top-right
    for k in range(len(PIPELINES)):
        px = W - 210 + k * 42
        col = c_teal if k == sys_idx else c_brd
        draw.rounded_rectangle([px, 54, px + 30, 64], radius=4, fill=col)

    # 5 horizontally aligned nodes with crisp data edges + active moving signal packet
    nodes = spec["nodes"]
    n_cnt = len(nodes)
    box_w, box_h = 264, 114
    gap = 64
    start_x = (W - (n_cnt * box_w + (n_cnt - 1) * gap)) // 2
    y0 = 224
    ym = y0 + box_h // 2

    # Continuous horizontal rail spans node 0..4 edges
    rail_x0 = start_x + box_w // 2
    rail_x1 = start_x + (n_cnt - 1) * (box_w + gap) + box_w // 2
    sig_x = rail_x0 + (rail_x1 - rail_x0) * max(0.0, min(1.0, phase_u))

    for i in range(n_cnt - 1):
        ax1 = start_x + i * (box_w + gap) + box_w
        ax2 = ax1 + gap
        draw.line([(ax1, ym), (ax2, ym)], fill=c_brd, width=4)
        # Arrowhead
        draw.polygon([(ax2 - 12, ym - 8), (ax2 - 2, ym), (ax2 - 12, ym + 8)], fill=c_teal if sig_x >= ax1 else c_mut)
        # Draw glowing packet if inside gap
        if ax1 <= sig_x <= ax2:
            draw.ellipse([sig_x - 11, ym - 11, sig_x + 11, ym + 11], fill=_lerp(c_surf, c_teal, 0.38))
            draw.ellipse([sig_x - 6, ym - 6, sig_x + 6, ym + 6], fill=c_teal)

    for i, (ntitle, nsub) in enumerate(nodes):
        nx = start_x + i * (box_w + gap)
        ncx = nx + box_w / 2.0
        dist = abs(sig_x - ncx) / (box_w * 0.72)
        act = max(0.0, 1.0 - dist)
        ac = c_teal if (i % 2 == 0) else c_blue
        out_col = _lerp(c_brd, ac, 0.35 + 0.65 * act)
        fill_col = _lerp(c_sec, _lerp(c_sec, ac, 0.14), act)
        draw.rounded_rectangle([nx, y0, nx + box_w, y0 + box_h], radius=14, fill=fill_col, outline=out_col, width=3)
        tb1 = draw.textbbox((0, 0), ntitle, font=f_node_t)
        draw.text((nx + (box_w - (tb1[2] - tb1[0])) / 2, y0 + 24), ntitle, font=f_node_t, fill=c_pri)
        tb2 = draw.textbbox((0, 0), nsub, font=f_node_s)
        draw.text((nx + (box_w - (tb2[2] - tb2[0])) / 2, y0 + 66), nsub, font=f_node_s, fill=_lerp(c_txt_s, ac, act * 0.5))

    # Footer telemetry line
    pct = int(round(phase_u * 100))
    draw.text((54, H - 72), "SIGNAL FLOW  ·  DATA PACKET PROPAGATION ACROSS VERIFIED REPOSITORY SUBSYSTEMS", font=f_foot, fill=c_mut)
    draw.text((W - 210, H - 72), f"STAGE: {pct:3d}%", font=f_foot, fill=c_blue)

    return im.resize((w, h), Image.Resampling.LANCZOS)


def generate_architecture_assets() -> dict[str, Path]:
    ensure_lab_dirs()
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    outputs: dict[str, Path] = {}

    # 18 frames per system * 4 systems = 72 frames @ 8fps (~9.0s smooth loop for architectural motion)
    per_sys = 18
    for mode, theme in [("dark", DARK), ("light", LIGHT)]:
        frames: list[Image.Image] = []
        for s_idx in range(len(PIPELINES)):
            for k in range(per_sys):
                u = k / float(per_sys - 1)
                frames.append(_render_frame(s_idx, u, theme))

        png_path = ARCH_DIR / f"systems-in-motion-{mode}.png"
        gif_path = ARCH_DIR / f"systems-in-motion-{mode}.gif"
        frames[8].save(png_path, format="PNG", optimize=True)

        tmp_d = ARCH_DIR / f"_tmp_{mode}"
        tmp_d.mkdir(exist_ok=True)
        for idx, f in enumerate(frames):
            f.save(tmp_d / f"s_{idx:04d}.png", format="PNG")
        pat = str(tmp_d / "s_%04d.png")
        pal = tmp_d / "pal.png"
        subprocess.run([ffmpeg, "-y", "-framerate", "8", "-i", pat, "-vf", "palettegen=max_colors=96:stats_mode=diff:reserve_transparent=1", str(pal)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
        subprocess.run([ffmpeg, "-y", "-framerate", "8", "-i", pat, "-i", str(pal), "-lavfi", "paletteuse=dither=none:diff_mode=rectangle", str(gif_path)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
        for p in tmp_d.iterdir():
            p.unlink()
        tmp_d.rmdir()

        print(f"[ARCH] {gif_path.name}: {gif_path.stat().st_size / 1024:.1f} KB ({len(frames)}f) | {png_path.name}")
        outputs[f"gif_{mode}"] = gif_path
        outputs[f"png_{mode}"] = png_path

    return outputs


if __name__ == "__main__":
    generate_architecture_assets()
