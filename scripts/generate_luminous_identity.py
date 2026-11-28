"""
Master Orchestrator for ENGINEER.OS V7 — Production-Grade Volumetric Human Reconstruction
and Luminous Voxel Swarm Engine.

Usage:
    py scripts/generate_luminous_identity.py           # Full pipeline (skip existing if --resume)
    py scripts/generate_luminous_identity.py --clean   # Force rebuild all stages from scratch
    py scripts/generate_luminous_identity.py --test    # Validate GIF & browser single-play only
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.luminous_voxel.config import PipelineConfig
from scripts.luminous_voxel.encode_single_play import encode_animations
from scripts.luminous_voxel.reconstruct_human import reconstruct_volumetric_human
from scripts.luminous_voxel.render_scene import render_frames_pipeline
from scripts.luminous_voxel.swarm_simulation import run_swarm_simulation
from scripts.luminous_voxel.validate_mesh import validate_human_geometry
from scripts.luminous_voxel.validate_output import run_browser_playback_test, validate_gif_binary
from scripts.luminous_voxel.voxelize_mesh import generate_voxel_targets


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate ENGINEER.OS V7 single-play 3D volumetric voxel identity.")
    parser.add_argument("--clean", action="store_true", help="Clear cached frames and rebuild all stages")
    parser.add_argument("--test", action="store_true", help="Run output GIF and browser playback validation only")
    parser.add_argument("--skip-browser", action="store_true", help="Skip Selenium browser playback test")
    args = parser.parse_args()

    cfg = PipelineConfig()
    cfg.ensure_dirs()

    if args.test:
        validate_gif_binary(cfg)
        if not args.skip_browser:
            run_browser_playback_test(cfg)
        return

    if args.clean:
        for sub in ("raw_frames", "frames"):
            p = cfg.work_dir / sub
            if p.exists():
                shutil.rmtree(p)
        cfg.ensure_dirs()

    print("=== [1/6] Reconstructing Volumetric 3D Human Bust ===")
    mesh_npz = reconstruct_volumetric_human(cfg)
    validate_human_geometry(mesh_npz, cfg, render_views=True)

    print("=== [2/6] Generating Adaptive Volumetric Microvoxels ===")
    generate_voxel_targets(cfg)

    print("=== [3/6] Simulating Luminous 3D Boids Swarm ===")
    run_swarm_simulation(cfg)

    print("=== [4/6] Rendering 264-Frame Sequence via Blender 5.2 ===")
    render_frames_pipeline(cfg, preview_frames=None)

    print("=== [5/6] Encoding Non-Looping Single-Play GIF & Static Fallback ===")
    encode_animations(cfg)

    print("=== [6/6] Running Single-Play Binary & Browser Verification ===")
    validate_gif_binary(cfg)
    if not args.skip_browser:
        run_browser_playback_test(cfg)

    print("=== [DONE] ENGINEER.OS V7 Pipeline Completed Successfully ===")


if __name__ == "__main__":
    main()
