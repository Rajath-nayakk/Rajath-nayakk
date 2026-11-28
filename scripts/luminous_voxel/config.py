"""Central configuration for ENGINEER.OS V7 volumetric human reconstruction and rendering."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class PipelineConfig:
    root_dir: Path = Path(__file__).resolve().parents[2]
    portrait_path: Path = root_dir / "assets" / "identity" / "professional-portrait.jpg"
    landmarks_path: Path = root_dir / "assets" / "identity" / "face_landmarks_478.json"
    blend_path: Path = root_dir / "assets" / "identity" / "luminous_voxel_human.blend"
    previews_dir: Path = root_dir / "assets" / "previews"
    output_gif: Path = root_dir / "assets" / "animations" / "luminous-voxel-identity-3d.gif"
    output_static_png: Path = root_dir / "assets" / "animations" / "luminous-voxel-identity-3d-static.png"
    output_mp4_preview: Path = root_dir / "assets" / "previews" / "luminous-voxel-preview.mp4"
    work_dir: Path = Path(r"C:\Users\Rajath Nayak\.gemini\antigravity\brain\499dee26-5691-4d72-b477-1eb225546ab7\scratch\v7_work")

    # Render dimensions & timing (22.0 seconds total at 12 FPS source -> crisp & GitHub-friendly)
    width: int = 1040
    height: int = 520
    fps: int = 12
    duration_seconds: float = 22.0
    total_frames: int = 264  # 22.0s * 12 fps

    # Phase frame ranges (inclusive start, exclusive end)
    init_end: int = 24          # 00.0 - 02.0s: Platform & camera init
    storm_end: int = 60         # 02.0 - 05.0s: Luminous voxel swarm emergence
    assembly_end: int = 126     # 05.0 - 10.5s: Layer-by-layer 3D printing (0% -> 100%)
    lock_end: int = 144         # 10.5 - 12.0s: Final block lock & natural material settle
    rotate_end: int = 216       # 12.0 - 18.0s: Full 360-degree turntable rotation
    reveal_end: int = 264       # 18.0 - 22.0s: Final identity reveal & permanent freeze

    # Reconstruction & voxelization targets
    target_voxels: int = 12500
    seed: int = 202607

    # ENGINEER.OS Color System (normalized 0..1 sRGB)
    bg_hex: str = "#070B10"
    graphite_hex: str = "#0D141C"
    emerald_hex: str = "#39FF88"
    cyan_hex: str = "#38BDF8"
    ice_white_hex: str = "#E6EDF3"
    muted_hex: str = "#8B949E"
    border_hex: str = "#24323D"

    def ensure_dirs(self) -> None:
        self.previews_dir.mkdir(parents=True, exist_ok=True)
        self.output_gif.parent.mkdir(parents=True, exist_ok=True)
        self.blend_path.parent.mkdir(parents=True, exist_ok=True)
        self.work_dir.mkdir(parents=True, exist_ok=True)
        (self.work_dir / "frames").mkdir(parents=True, exist_ok=True)
