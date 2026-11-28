"""
Generates the animated ENGINEER.OS developer terminal GIF (terminal-boot.gif)
and the animated hexadecimal-to-name decoding strip (hex-decoder.gif).
"""

from __future__ import annotations

import math

import numpy as np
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
    lerp_color,
    load_mono_font,
    save_optimized_gif,
)


def generate_terminal_boot() -> None:
    """Create assets/animations/terminal-boot.gif (~10.5 seconds)."""
    W, H = 880, 390
    f_title = load_mono_font(12, bold=True)
    f_term = load_mono_font(14, bold=False)
    f_term_b = load_mono_font(14, bold=True)
    f_small = load_mono_font(11, bold=False)

    # Scripted terminal timeline entries: (type, text, color)
    boot_msgs = [
        ("ENGINEER.OS v1.0", CYAN),
        ("Initializing developer environment...", TEXT_SEC),
        ("Loading engineering modules...", TEXT_SEC),
        ("Establishing GitHub connection...", TEXT_SEC),
        ("Loading project architecture...", TEXT_SEC),
        ("Identity reconstruction complete.", EMERALD),
    ]

    # Pre-build crisp terminal chrome frame
    chrome = Image.new("RGB", (W, H), BG)
    cd = ImageDraw.Draw(chrome)
    draw_tech_grid(cd, W, H, step=28, color=GRID_LINE, alpha_scale=0.55)
    cd.rounded_rectangle([16, 14, W - 16, H - 14], radius=10, fill=BG_SEC, outline=BORDER, width=2)
    cd.rounded_rectangle([16, 14, W - 16, 48], radius=10, fill=BG_ELEV, outline=BORDER, width=1)
    cd.rectangle([17, 36, W - 17, 48], fill=BG_ELEV)
    cd.line([(16, 48), (W - 16, 48)], fill=BORDER, width=1)

    # Subtle status indicators in titlebar
    cd.ellipse([34, 26, 44, 36], fill=(95, 110, 125))
    cd.ellipse([52, 26, 62, 36], fill=CYAN_DIM)
    cd.ellipse([70, 26, 80, 36], fill=EMERALD)
    cd.text((98, 25), "rajath@engineer-os:~  —  developer-shell", font=f_title, fill=TEXT_PRI)
    cd.text((W - 168, 25), "SESSION // LOCAL", font=f_small, fill=TEXT_MUTED)
    draw_corner_brackets(cd, (16, 14, W - 16, H - 14), length=14, color=CYAN_DIM, width=1)

    frames: list[Image.Image] = []
    durations: list[int] = []

    def render_state(
        shown_boot: int,
        boot_progress: float,
        cmd1_typed: str,
        show_out1: bool,
        cmd2_typed: str,
        show_out2: bool,
        cmd3_typed: str,
        show_out3: bool,
        cursor_pos: tuple[int, int] | None,
        cursor_on: bool,
        status_glow: float = 1.0,
    ) -> Image.Image:
        img = chrome.copy()
        d = ImageDraw.Draw(img)
        x_pad = 36
        y = 64
        lh = 21

        # Boot sequence lines
        for idx in range(shown_boot):
            txt, col = boot_msgs[idx]
            if idx == 0:
                d.text((x_pad, y), txt, font=f_term_b, fill=col)
            else:
                prefix = "[OK] " if (idx < shown_boot - 1 or boot_progress >= 1.0) else "[..] "
                p_col = EMERALD if prefix == "[OK] " else CYAN
                d.text((x_pad, y), prefix, font=f_term_b, fill=p_col)
                d.text((x_pad + 44, y), txt, font=f_term, fill=col)
            y += lh

        y += 6

        # Command 1: $ whoami
        if cmd1_typed is not None:
            d.text((x_pad, y), "$ ", font=f_term_b, fill=EMERALD)
            d.text((x_pad + 18, y), cmd1_typed, font=f_term_b, fill=TEXT_PRI)
            if cursor_pos == (1, 0) and cursor_on:
                cx = x_pad + 18 + len(cmd1_typed) * 8 + 2
                d.rectangle([cx, y + 2, cx + 8, y + 16], fill=EMERALD)
            y += lh
        if show_out1:
            d.text((x_pad + 18, y), "Rajath Nayak", font=f_term_b, fill=CYAN)
            y += lh + 4

        # Command 2: $ cat engineering_profile
        if cmd2_typed is not None:
            d.text((x_pad, y), "$ ", font=f_term_b, fill=EMERALD)
            d.text((x_pad + 18, y), cmd2_typed, font=f_term_b, fill=TEXT_PRI)
            if cursor_pos == (2, 0) and cursor_on:
                cx = x_pad + 18 + len(cmd2_typed) * 8 + 2
                d.rectangle([cx, y + 2, cx + 8, y + 16], fill=EMERALD)
            y += lh
        if show_out2:
            for prof_line in (
                "Computer Science Engineering Student",
                "Software Development | AI & ML",
                "Cybersecurity | Systems Engineering",
            ):
                d.text((x_pad + 18, y), prof_line, font=f_term, fill=TEXT_PRI)
                y += lh
            y += 4

        # Command 3: $ systemctl status developer
        if cmd3_typed is not None:
            d.text((x_pad, y), "$ ", font=f_term_b, fill=EMERALD)
            d.text((x_pad + 18, y), cmd3_typed, font=f_term_b, fill=TEXT_PRI)
            if cursor_pos == (3, 0) and cursor_on:
                cx = x_pad + 18 + len(cmd3_typed) * 8 + 2
                d.rectangle([cx, y + 2, cx + 8, y + 16], fill=EMERALD)
            y += lh
        if show_out3:
            dot_c = lerp_color(EMERALD_DIM, EMERALD, 0.55 + 0.45 * status_glow)
            d.ellipse([x_pad + 18, y + 4, x_pad + 27, y + 13], fill=dot_c)
            d.text((x_pad + 34, y), "STATUS: ONLINE", font=f_term_b, fill=EMERALD)
            y += lh + 4
            d.text((x_pad, y), "$ ", font=f_term_b, fill=EMERALD)
            if cursor_pos == (4, 0) and cursor_on:
                d.rectangle([x_pad + 18, y + 2, x_pad + 26, y + 16], fill=EMERALD)

        return img

    # 1. Boot sequence (~2.2s)
    for b_idx in range(1, len(boot_msgs) + 1):
        frames.append(render_state(b_idx, 0.5, None, False, None, False, None, False, None, False))
        durations.append(160)
        frames.append(render_state(b_idx, 1.0, None, False, None, False, None, False, None, False))
        durations.append(180)

    # 2. Type "$ whoami"
    cmd1 = "whoami"
    for k in range(len(cmd1) + 1):
        frames.append(render_state(6, 1.0, cmd1[:k], False, None, False, None, False, (1, 0), True))
        durations.append(85)
    frames.append(render_state(6, 1.0, cmd1, True, None, False, None, False, None, False))
    durations.append(420)

    # 3. Type "$ cat engineering_profile"
    cmd2 = "cat engineering_profile"
    for k in range(0, len(cmd2) + 1, 2):
        frames.append(render_state(6, 1.0, cmd1, True, cmd2[:k], False, None, False, (2, 0), True))
        durations.append(80)
    frames.append(render_state(6, 1.0, cmd1, True, cmd2, False, None, False, (2, 0), True))
    durations.append(120)
    frames.append(render_state(6, 1.0, cmd1, True, cmd2, True, None, False, None, False))
    durations.append(550)

    # 4. Type "$ systemctl status developer"
    cmd3 = "systemctl status developer"
    for k in range(0, len(cmd3) + 1, 2):
        frames.append(render_state(6, 1.0, cmd1, True, cmd2, True, cmd3[:k], False, (3, 0), True))
        durations.append(80)
    frames.append(render_state(6, 1.0, cmd1, True, cmd2, True, cmd3, False, (3, 0), True))
    durations.append(140)

    # 5. Hold final STATUS: ONLINE state with calm blinking cursor (~4.0s)
    for h_i in range(20):
        glow = 0.5 + 0.5 * math.sin(h_i * 0.4)
        cursor_on = (h_i % 4) < 2
        frames.append(render_state(6, 1.0, cmd1, True, cmd2, True, cmd3, True, (4, 0), cursor_on, glow))
        durations.append(200)

    save_optimized_gif(frames, ANIM_DIR / "terminal-boot.gif", durations_ms=durations, colors=128)


def generate_hex_decoder() -> None:
    """Create assets/animations/hex-decoder.gif (~4.8s loop) with hex-to-name decode + ASCII pulse."""
    W, H = 880, 118
    f_hdr = load_mono_font(11, bold=True)
    f_hex = load_mono_font(13, bold=False)
    f_dec = load_mono_font(22, bold=True)
    f_ascii = load_mono_font(11, bold=False)

    target = "RAJATH NAYAK // ENGINEER.OS"
    hex_chars = "0123456789ABCDEF"
    rng = np.random.default_rng(7)
    ascii_waves = [
        "[::..::..::..::..]",
        "[.::..::..::..::.]",
        "[..::..::..::..::]",
        "[.:..::..::..::..]",
    ]

    n_frames = 44
    frames: list[Image.Image] = []
    durations: list[int] = []

    for i in range(n_frames):
        img = Image.new("RGB", (W, H), BG)
        d = ImageDraw.Draw(img)
        draw_tech_grid(d, W, H, step=22, color=GRID_LINE, alpha_scale=0.5)
        d.rounded_rectangle([12, 10, W - 12, H - 10], radius=8, fill=BG_SEC, outline=BORDER, width=1)
        draw_corner_brackets(d, (12, 10, W - 12, H - 10), length=10, color=CYAN, width=1)

        # Header telemetry + subtle binary data stream
        d.text((28, 20), "HEX_STREAM // UTF-8 IDENTITY DECODER", font=f_hdr, fill=CYAN)
        bin_bits = "".join(str((idx + i) % 2) for idx in range(16))
        d.text((400, 20), f"BIN: {bin_bits[:8]} {bin_bits[8:]}", font=f_ascii, fill=TEXT_MUTED)
        wave = ascii_waves[i % len(ascii_waves)]
        d.text((W - 180, 20), f"SIG {wave}", font=f_ascii, fill=EMERALD)

        # Hex bytes row
        hex_bytes = " ".join(f"{ord(c):02X}" for c in target[:18])
        d.text((28, 42), f"RAW: {hex_bytes} ...", font=f_hex, fill=TEXT_MUTED)

        # Sequential decode (frames 0..24 decode, frames 25..43 hold locked)
        locked_count = len(target) if i >= 24 else int((i / 24.0) * (len(target) + 1))
        x_cur = 28
        for idx, ch in enumerate(target):
            if idx < locked_count:
                col = EMERALD if idx >= len("RAJATH NAYAK // ") else TEXT_PRI
                d.text((x_cur, 68), ch, font=f_dec, fill=col)
            elif idx == locked_count and i < 24:
                scr = hex_chars[int(rng.integers(0, 16))]
                d.text((x_cur, 68), scr, font=f_dec, fill=CYAN)
            else:
                scr = hex_chars[(idx + i * 3) % 16]
                d.text((x_cur, 68), scr, font=f_dec, fill=TEXT_MUTED)
            x_cur += 14

        if i >= 24:
            d.text((W - 148, 76), "[LOCKED]", font=f_hdr, fill=EMERALD)
        else:
            d.text((W - 148, 76), "[DECODING]", font=f_hdr, fill=CYAN)

        frames.append(img)
        durations.append(110)

    save_optimized_gif(frames, ANIM_DIR / "hex-decoder.gif", durations_ms=durations, colors=96)


if __name__ == "__main__":
    generate_terminal_boot()
    generate_hex_decoder()
