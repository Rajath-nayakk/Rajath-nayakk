"""
Per-Frame Geometry Nodes Instancing & Fabrication Updater for Blender 5.2.

Updates the VOXEL_SYSTEM point-cloud object coordinates and instancer attributes
(`inst_base_col`, `inst_emit_col`, `inst_emit_str`, `inst_scale`, `inst_rot`)
directly from swarm_cache.npz for each animation frame.
"""

from __future__ import annotations

import numpy as np


def srgb_to_linear(c: np.ndarray) -> np.ndarray:
    """Convert sRGB [0..1] colors cleanly to scene linear light space."""
    return np.power(np.clip(c, 0.0, 1.0), 2.2).astype(np.float32)


def update_voxel_cloud_frame(
    mesh,
    pos: np.ndarray,
    rot: np.ndarray,
    scale: np.ndarray,
    emit: np.ndarray,
    color_mix: np.ndarray,
    target_col: np.ndarray,
    energy_cols: np.ndarray,
) -> None:
    """Write frame f swarm kinematics & dual-state colors into Blender point-cloud attributes."""
    mesh.vertices.foreach_set("co", pos.ravel())

    # Blend flight energy tint -> natural portrait color
    mix_col = energy_cols * (1.0 - color_mix[:, None]) + target_col * color_mix[:, None]
    base_lin = srgb_to_linear(mix_col)
    emit_lin = srgb_to_linear(energy_cols)

    rgba_base = np.column_stack([base_lin, np.ones(len(pos), dtype=np.float32)])
    rgba_emit = np.column_stack([emit_lin, np.ones(len(pos), dtype=np.float32)])
    # Isotropic vector scale (1.58x cell radius packs cubes seamlessly with subtle crisp bevel grooves)
    vec_scale = np.column_stack([scale, scale, scale]).astype(np.float32)

    mesh.attributes["inst_base_col"].data.foreach_set("color", rgba_base.ravel())
    mesh.attributes["inst_emit_col"].data.foreach_set("color", rgba_emit.ravel())
    mesh.attributes["inst_emit_str"].data.foreach_set("value", emit.astype(np.float32))
    mesh.attributes["inst_scale"].data.foreach_set("vector", vec_scale.ravel())
    mesh.attributes["inst_rot"].data.foreach_set("vector", rot.astype(np.float32).ravel())
    mesh.update()
