"""
Single-Play GIF, Static Fallback PNG, and MP4 Preview Encoder.

Produces:
  1. assets/animations/luminous-voxel-identity-3d.gif
     - Crisp 720x360 (or 760x380) 2:1 widescreen master optimized cleanly < 4.85 MB
       for guaranteed inline GitHub Camo CDN playback
     - Adaptive-cadence ffconcat timing spanning ~19.0s total duration
     - Temporal near-black fog-glow stabilization (protects dark #070B10 backdrop)
     - STRICTLY NON-LOOPING (`-loop -1` -> zero NETSCAPE2.0 and zero ANIMEXTS1.0 blocks)
     - Permanently rests on the final static identity reveal frame
  2. assets/animations/luminous-voxel-identity-3d-static.png
     - Full 1040x520 full-color static fallback from final settled frame
  3. assets/previews/luminous-voxel-preview.mp4
     - Full 1040x520 H.264 verification video
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image

from .config import PipelineConfig


def _build_adaptive_schedule(cfg: PipelineConfig) -> list[tuple[int, int]]:
    """
    Build variable-cadence frame schedule across all 6 animation phases:
      - Phase A-B (0..47):   cinematic swarm launch/vortex buildup (~5 fps)
      - Phase C-D (48..143): volumetric scan construction & settling (~7.5 fps)
      - Phase E   (144..215): smooth 360-degree turntable rotation (~7.5 fps, 36 angles)
      - Phase F   (216..263): smooth typographic reveal -> permanently frozen final still
    """
    schedule: list[tuple[int, int]] = []
    for f in range(0, 48, 3):
        schedule.append((f, 220))
    for f in range(48, 144, 2):
        schedule.append((f, 150))
    for f in range(144, 216, 2):
        schedule.append((f, 160))
    for f in range(216, 252, 4):
        schedule.append((f, 220))
    schedule.append((cfg.total_frames - 1, 400))
    return schedule


def encode_animations(cfg: PipelineConfig, target_max_mb: float = 4.85) -> dict[str, Path]:
    """Encode non-looping GIF (< target_max_mb), static fallback PNG, and MP4 preview."""
    cfg.ensure_dirs()
    frames_dir = cfg.work_dir / "frames"
    pattern = str(frames_dir / "frame_%04d.png")
    last_frame = frames_dir / f"frame_{cfg.total_frames - 1:04d}.png"
    if not last_frame.exists():
        raise FileNotFoundError(f"Missing final rendered frame: {last_frame}")

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()

    # 1. Full-res 1040x520 static fallback PNG directly from final settled frame
    im_final = Image.open(last_frame).convert("RGB")
    im_final.save(cfg.output_static_png, format="PNG", optimize=True)

    # 2. Full-res 1040x520 MP4 verification video
    subprocess.run(
        [
            ffmpeg, "-y",
            "-framerate", str(cfg.fps),
            "-i", pattern,
            "-c:v", "libx264",
            "-pix_fmt", "yuv420p",
            "-crf", "17",
            "-movflags", "+faststart",
            str(cfg.output_mp4_preview),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.STDOUT,
    )

    # 3. Single-play animated GIF (< 4.85 MB GitHub Camo budget)
    schedule = _build_adaptive_schedule(cfg)

    def _encode_variant(gif_w: int, gif_h: int, max_colors: int, snap_bg: int, snap_face: int) -> float:
        opt_dir = cfg.work_dir / "gif_frames"
        opt_dir.mkdir(exist_ok=True)
        concat_txt = cfg.work_dir / "gif_concat.txt"
        lines = ["ffconcat version 1.0"]

        prev = None
        bg_rgb = np.array([7, 11, 16], dtype=np.int16)
        for oi, (fi, dur_ms) in enumerate(schedule):
            arr = np.asarray(
                Image.open(frames_dir / f"frame_{fi:04d}.png").convert("RGB").resize((gif_w, gif_h), Image.Resampling.LANCZOS),
                dtype=np.int16,
            )
            arr[np.max(arr, axis=2) < 20] = bg_rgb
            if prev is not None and fi < 252:
                diff = np.max(np.abs(arr - prev), axis=2)
                face_roi = np.zeros((gif_h, gif_w), dtype=bool)
                face_roi[int(gif_h * 0.05) : int(gif_h * 0.48), int(gif_w * 0.23) : int(gif_w * 0.48)] = True
                keep_prev = np.where(face_roi, diff <= snap_face, diff <= snap_bg)
                arr[keep_prev] = prev[keep_prev]
            prev = arr.copy()
            fp = opt_dir / f"g_{oi:04d}.png"
            Image.fromarray(arr.astype(np.uint8)).save(fp, format="PNG")
            lines.append(f"file 'gif_frames/g_{oi:04d}.png'")
            lines.append(f"duration {dur_ms / 1000.0:.3f}")
        # Final line lets ffconcat honor final frame duration cleanly (delta cost ~0 bytes)
        lines.append(f"file 'gif_frames/g_{len(schedule) - 1:04d}.png'")
        concat_txt.write_text("\n".join(lines), encoding="utf-8")

        palette_png = cfg.work_dir / "global_palette.png"
        subprocess.run(
            [
                ffmpeg, "-y",
                "-f", "concat", "-safe", "0", "-i", str(concat_txt),
                "-vf", f"palettegen=max_colors={max_colors}:stats_mode=diff:reserve_transparent=1",
                str(palette_png),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.STDOUT,
        )
        subprocess.run(
            [
                ffmpeg, "-y",
                "-f", "concat", "-safe", "0", "-i", str(concat_txt),
                "-i", str(palette_png),
                "-lavfi", "paletteuse=dither=none:diff_mode=rectangle",
                "-loop", "-1",
                str(cfg.output_gif),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.STDOUT,
        )
        return cfg.output_gif.stat().st_size / (1024 * 1024)

    # Try highest quality crisp presets first and step down only if above target_max_mb
    size_mb = 99.0
    for w, h, cols, sb, sf in [
        (720, 360, 128, 15, 5),
        (720, 360, 108, 16, 6),
        (700, 350, 112, 16, 6),
        (680, 340, 108, 16, 6),
    ]:
        size_mb = _encode_variant(w, h, cols, sb, sf)
        if size_mb <= target_max_mb:
            break

    print(
        f"[ENCODE] GIF={cfg.output_gif.name} ({size_mb:.2f} MB) | "
        f"PNG={cfg.output_static_png.name} ({cfg.output_static_png.stat().st_size / 1024:.0f} KB) | "
        f"MP4={cfg.output_mp4_preview.name} ({cfg.output_mp4_preview.stat().st_size / (1024*1024):.2f} MB)"
    )
    return {
        "gif": cfg.output_gif,
        "static_png": cfg.output_static_png,
        "mp4": cfg.output_mp4_preview,
    }


if __name__ == "__main__":
    encode_animations(PipelineConfig())
