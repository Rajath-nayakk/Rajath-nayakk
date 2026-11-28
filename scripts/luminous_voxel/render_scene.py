"""
Blender Batch Frame Renderer + Crisp Telemetry/Typography HUD Compositor.

Reads swarm_cache.npz inside a single persistent Blender 5.2 process, updates
per-frame VOXEL_SYSTEM attributes + HumanBustRotationRoot 360-degree turntable +
holographic scan ring, renders clean raw PNGs (`raw_XXXX.png`), and composites crisp
ENGINEER.OS typography, telemetry & radial technical reticle into `frame_XXXX.png`.

Supports `--preview-only` mode to render key diagnostic milestone frames first for
rapid visual inspection before committing to the full 264-frame production render.
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .config import PipelineConfig
from .validate_mesh import find_blender


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Resolve crisp sans/mono typography installed on Windows."""
    candidates = (
        ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/consolab.ttf"]
        if bold
        else ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/consola.ttf", "C:/Windows/Fonts/arial.ttf"]
    )
    for fp in candidates:
        if Path(fp).exists():
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()


def _load_mono(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        ["C:/Windows/Fonts/consolab.ttf", "C:/Windows/Fonts/lucon.ttf"]
        if bold
        else ["C:/Windows/Fonts/consola.ttf", "C:/Windows/Fonts/lucon.ttf"]
    )
    for fp in candidates:
        if Path(fp).exists():
            return ImageFont.truetype(fp, size)
    return _load_font(size, bold=bold)


def composite_hud_frame(
    raw_png: Path,
    out_png: Path,
    frame_idx: int,
    locked_ratio: float,
    rot_deg: float,
    scan_z: float,
    cfg: PipelineConfig,
) -> None:
    """Apply clean technical HUD grid accents, optical telemetry, and Phase F identity reveal."""
    im = Image.open(raw_png).convert("RGBA")
    w, h = im.size  # 1040 x 520

    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # 1. Subtle technical framing reticle & minimal border accents (graphite + thin cyan brackets)
    fade_in = min(1.0, frame_idx / 10.0)
    alpha_grid = int(42 * fade_in)
    alpha_frame = int(125 * fade_in)

    # Outer sleek corner brackets
    b_col = (0, 216, 255, alpha_frame)
    m, bl = 18, 22
    for (cx, cy, sx, sy) in [(m, m, 1, 1), (w - m, m, -1, 1), (m, h - m, 1, -1), (w - m, h - m, -1, -1)]:
        draw.line([(cx, cy), (cx + sx * bl, cy)], fill=b_col, width=2)
        draw.line([(cx, cy), (cx, cy + sy * bl)], fill=b_col, width=2)

    # Subtle radial telemetry arc around right-column header zone in early phases
    # Right panel coordinate anchor: x0 = 548 .. 995 (cleanly clear of bust silhouette at x~140..480)
    rx = 548
    f_mono_sm = _load_mono(13, bold=False)
    f_mono_md = _load_mono(15, bold=True)
    f_title = _load_font(44, bold=True)
    f_sub = _load_font(17, bold=True)
    f_tags = _load_mono(14, bold=False)
    f_badge = _load_mono(14, bold=True)

    # Top-left tiny technical header tag
    if frame_idx >= 3:
        hdr_a = int(195 * min(1.0, (frame_idx - 3) / 10.0))
        draw.text((34, 28), "ENGINEER.OS // V7.0", font=f_mono_sm, fill=(0, 255, 166, hdr_a))
        draw.text((34, 46), "3D VOLUMETRIC RECONSTRUCTION NODE", font=f_mono_sm, fill=(130, 175, 200, int(hdr_a * 0.72)))

    # 2. Phases A-E Telemetry readout on right side (fades out cleanly as Phase F typographic identity locks in)
    if frame_idx < cfg.reveal_end:
        if frame_idx < cfg.rotate_end:
            telem_alpha = int(215 * min(1.0, frame_idx / 12.0))
        else:
            # Fade out transient telemetry smoothly across frames 216..230 so final reveal is spotless
            telem_alpha = int(215 * max(0.0, 1.0 - (frame_idx - cfg.rotate_end) / 14.0))

        if telem_alpha > 4:
            # Subtle dark glass backing behind HUD so flying sparks never reduce legibility
            draw.rounded_rectangle([rx - 14, 102, 998, 308], radius=8, fill=(7, 11, 16, int(telem_alpha * 0.68)), outline=(0, 216, 255, int(telem_alpha * 0.25)), width=1)
            draw.text((rx, 118), "ENGINEER.OS", font=f_mono_md, fill=(0, 255, 166, telem_alpha))
            draw.text((rx, 140), "VOLUMETRIC IDENTITY SYNTHESIS", font=f_mono_sm, fill=(185, 220, 240, telem_alpha))
            draw.line([(rx, 166), (985, 166)], fill=(0, 216, 255, int(telem_alpha * 0.45)), width=1)

            if frame_idx < cfg.init_end:
                status = "INITIALIZING LUMINOUS SWARM MATRIX..."
            elif frame_idx < cfg.storm_end:
                status = "COHERENT BOIDS VORTEX CONVERGENCE"
            elif frame_idx < cfg.lock_end:
                status = "VOLUMETRIC RECONSTRUCTION IN PROGRESS"
            elif frame_idx < cfg.rotate_end:
                status = "360-DEGREE GEOMETRIC VERIFICATION"
            else:
                status = "IDENTITY LOCKED // SYSTEM ONLINE"

            draw.text((rx, 184), f"STATUS : {status}", font=f_mono_sm, fill=(225, 245, 255, telem_alpha))
            pct = int(round(locked_ratio * 100.0))
            draw.text((rx, 210), f"FABRICATION PROGRESS : {pct:3d}%", font=f_mono_sm, fill=(0, 216, 255, telem_alpha))

            # Clean sleek progress bar
            bar_x, bar_y, bar_w, bar_h = rx, 234, 390, 8
            draw.rectangle([bar_x, bar_y, bar_x + bar_w, bar_y + bar_h], outline=(0, 216, 255, int(telem_alpha * 0.6)), width=1)
            fill_w = int(bar_w * np.clip(locked_ratio, 0.0, 1.0))
            if fill_w > 2:
                draw.rectangle([bar_x + 1, bar_y + 1, bar_x + fill_w - 1, bar_y + bar_h - 1], fill=(0, 255, 166, telem_alpha))

            draw.text((rx, 260), f"TURNTABLE AZIMUTH    : {rot_deg:5.1f} deg", font=f_mono_sm, fill=(160, 205, 225, telem_alpha))
            draw.text((rx, 282), f"ACTIVE MICROVOXELS   : {cfg.target_voxels + 2033:,}+ UNITS", font=f_mono_sm, fill=(160, 205, 225, telem_alpha))

    # 3. Phase F (frames 216..263) Dramatic Progressive Identity Reveal -> Permanent Crisp Still Frame
    if frame_idx >= cfg.rotate_end:
        p = (frame_idx - cfg.rotate_end) / float(max(cfg.total_frames - 1 - cfg.rotate_end, 1))
        # Settle completely by p = 0.72 (frame ~250) so last ~14 frames are rock-solid still!
        a_name = int(255 * min(1.0, p / 0.25))
        a_sub = int(255 * np.clip((p - 0.14) / 0.24, 0.0, 1.0))
        a_tags = int(255 * np.clip((p - 0.28) / 0.24, 0.0, 1.0))
        a_badge = int(255 * np.clip((p - 0.42) / 0.26, 0.0, 1.0))

        # Subtle vertical emerald/cyan accent bar framing identity block
        bar_h_cur = int(196 * min(1.0, p / 0.35))
        draw.rectangle([rx - 18, 146, rx - 14, 146 + bar_h_cur], fill=(0, 255, 166, max(a_name, 40)))

        if a_name > 0:
            draw.text((rx, 142), "RAJATH NAYAK", font=f_title, fill=(242, 248, 255, a_name))
        if a_sub > 0:
            draw.text((rx, 204), "COMPUTER SCIENCE ENGINEERING STUDENT", font=f_sub, fill=(124, 232, 255, a_sub))
        if a_tags > 0:
            draw.line([(rx, 236), (rx + int(410 * min(1.0, (p - 0.24) / 0.26)), 236)], fill=(0, 216, 255, int(a_tags * 0.65)), width=2)
            draw.text((rx, 252), "AI  ·  SOFTWARE  ·  SYSTEMS  ·  CYBERSECURITY", font=f_tags, fill=(205, 228, 242, a_tags))
        if a_badge > 0:
            pill_box = [rx, 294, rx + 266, 326]
            draw.rounded_rectangle(pill_box, radius=5, fill=(0, 42, 40, int(a_badge * 0.78)), outline=(0, 255, 166, a_badge), width=1)
            # Glowing emerald status dot
            draw.ellipse([rx + 14, 305, rx + 24, 315], fill=(0, 255, 166, a_badge))
            draw.text((rx + 34, 302), "ENGINEER.OS // SYSTEM ONLINE", font=f_badge, fill=(224, 255, 244, a_badge))

    composed = Image.alpha_composite(im, overlay).convert("RGB")
    composed.save(out_png, format="PNG", optimize=True)


def render_frames_pipeline(cfg: PipelineConfig, preview_frames: list[int] | None = None) -> list[Path]:
    """Run headless Blender to render requested frames, then apply PIL HUD compositing."""
    cfg.ensure_dirs()
    swarm_npz = cfg.work_dir / "swarm_cache.npz"
    mesh_npz = cfg.root_dir / "assets" / "identity" / "human_bust_meshes.npz"
    raw_dir = cfg.work_dir / "raw_frames"
    final_dir = cfg.work_dir / "frames"
    raw_dir.mkdir(parents=True, exist_ok=True)
    final_dir.mkdir(parents=True, exist_ok=True)

    if preview_frames is None:
        target_frames = list(range(cfg.total_frames))
    else:
        target_frames = sorted(set(preview_frames))

    # Determine which raw frames aren't rendered yet (resumable!)
    missing = [f for f in target_frames if not (raw_dir / f"raw_{f:04d}.png").exists()]
    if missing:
        req_json = cfg.work_dir / "render_frames_req.json"
        req_json.write_text(
            json.dumps({
                "frames": missing,
                "swarm_npz": str(swarm_npz),
                "mesh_npz": str(mesh_npz),
                "blend_path": str(cfg.blend_path),
                "raw_dir": str(raw_dir),
                "lock_end": cfg.lock_end,
                "rotate_end": cfg.rotate_end,
                "storm_end": cfg.storm_end,
                "assembly_end": cfg.assembly_end,
            }),
            encoding="utf-8",
        )
        worker_py = cfg.work_dir / "_blender_render_worker.py"
        worker_py.write_text(_BLENDER_WORKER_CODE, encoding="utf-8")

        blender = find_blender()
        env_dir = str(cfg.root_dir)
        subprocess.run(
            [blender, "-b", "--python", str(worker_py), "--", env_dir, str(req_json)],
            check=True,
        )

    # Composite crisp HUD & typography onto requested frames
    sdata = np.load(swarm_npz, allow_pickle=False)
    lock_frame = sdata["lock_frame"]
    scan_z_arr = sdata["scan_z"]
    from .animate_turntable import rotation_degrees_display

    out_paths: list[Path] = []
    for f in target_frames:
        # In Phase F (>= rotate_end), the 3D scene is stationary at 0 deg; reuse raw_rotate_end
        # so EEVEE TAA noise never causes shimmering or GIF size bloat during typography reveal.
        src_f = cfg.rotate_end if (f >= cfg.rotate_end and (raw_dir / f"raw_{cfg.rotate_end:04d}.png").exists()) else f
        raw_p = raw_dir / f"raw_{src_f:04d}.png"
        out_p = final_dir / f"frame_{f:04d}.png"
        # Lock final identity still cleanly from frame reveal_end - 12 onward
        locked_ratio = float(np.mean(f >= lock_frame))
        rot_deg = rotation_degrees_display(f, lock_end=cfg.lock_end, rotate_end=cfg.rotate_end)
        composite_hud_frame(raw_p, out_p, f, locked_ratio, rot_deg, float(scan_z_arr[f]), cfg)
        out_paths.append(out_p)

    print(f"[RENDER] Completed {len(out_paths)} frames in {final_dir}")
    return out_paths


_BLENDER_WORKER_CODE = r'''
import json, math, os, sys
import bpy, numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
repo_root, req_path = argv[0], argv[1]
if repo_root not in sys.path:
    sys.path.insert(0, repo_root)

req = json.loads(open(req_path, "r", encoding="utf-8").read())
frames = req["frames"]
swarm_npz = req["swarm_npz"]
mesh_npz = req["mesh_npz"]
blend_path = req["blend_path"]
raw_dir = req["raw_dir"]
lock_end = int(req["lock_end"])
rotate_end = int(req["rotate_end"])
storm_end = int(req["storm_end"])
assembly_end = int(req["assembly_end"])

from pathlib import Path
from scripts.luminous_voxel.build_blender_scene import build_master_scene
from scripts.luminous_voxel.animate_fabrication import update_voxel_cloud_frame
from scripts.luminous_voxel.animate_turntable import turntable_angle_rad

sdata = np.load(swarm_npz, allow_pickle=False)
pos_all = sdata["pos"]
rot_all = sdata["rot"]
scale_all = sdata["scale"]
emit_all = sdata["emit"]
cmix_all = sdata["color_mix"]
target_col = sdata["target_col"]
energy_cols = sdata["energy_cols"]
scan_z_all = sdata["scan_z"]

n_voxels = pos_all.shape[1]
handles = build_master_scene(
    voxel_count=n_voxels,
    blend_save_path=Path(blend_path),
    mesh_npz_path=Path(mesh_npz),
)
root = handles["root"]
cloud_mesh = handles["cloud_obj"].data
scan_ring = handles["scan_ring"]
mat_scan = handles["mat_scan"]
scan_fac_val = mat_scan.node_tree.nodes["Value"].outputs[0]

scene = bpy.context.scene

for idx, f in enumerate(frames):
    # Scale voxels slightly fuller (1.60x radius) so solid bust has zero pinhole gaps while keeping crisp cubic facets
    update_voxel_cloud_frame(
        cloud_mesh,
        pos_all[f],
        rot_all[f],
        scale_all[f] * 1.60,
        emit_all[f],
        cmix_all[f],
        target_col,
        energy_cols,
    )
    root.rotation_euler = (0.0, 0.0, turntable_angle_rad(f, lock_end=lock_end, rotate_end=rotate_end))

    # Holographic Scan Beam height & visibility during Phase C (storm_end .. lock_end)
    scan_ring.location = (0.0, 0.0, float(scan_z_all[f]))
    if storm_end <= f <= assembly_end + 10:
        scan_fac_val.default_value = 0.62
    else:
        scan_fac_val.default_value = 0.0

    scene.render.filepath = os.path.join(raw_dir, f"raw_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    if idx % 20 == 0 or idx == len(frames) - 1:
        print(f"[BLENDER] Rendered {idx + 1}/{len(frames)} (frame {f})", flush=True)
'''


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview-only", action="store_true", help="Render key diagnostic milestone frames only")
    parser.add_argument("--frames", nargs="*", type=int, default=None, help="Explicit frame indices to render")
    args = parser.parse_args()

    cfg = PipelineConfig()
    if args.frames:
        f_list = args.frames
    elif args.preview_only:
        # Key milestones: init(10), storm(42), mid-assembly(94), lock(144), 90deg(162), 180deg(180), 270deg(198), final(263)
        f_list = [10, 42, 94, 144, 162, 180, 198, 263]
    else:
        f_list = None
    render_frames_pipeline(cfg, preview_frames=f_list)
