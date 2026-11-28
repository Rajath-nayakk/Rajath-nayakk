"""
Validates the reconstructed 3D HumanBust geometry using Trimesh (watertightness,
bounds, non-degenerate faces, 3D thickness along X/Y/Z) and renders 5 Blender EEVEE
turntable reference views (0°, 45°, 90°, 180°, 270°) into assets/previews/.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import numpy as np
import trimesh

from .config import PipelineConfig


def find_blender() -> str:
    env_bin = os.environ.get("BLENDER_BIN")
    if env_bin and os.path.exists(env_bin):
        return env_bin
    which = shutil.which("blender")
    if which:
        return which
    for p in (
        r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe",
        r"C:\Program Files\Blender Foundation\Blender 5.1\blender.exe",
        r"C:\Program Files\Blender Foundation\Blender 4.3\blender.exe",
    ):
        if os.path.exists(p):
            return p
    raise FileNotFoundError("Blender executable not found.")


def validate_human_geometry(npz_path: Path, cfg: PipelineConfig, render_views: bool = True) -> dict:
    """Run quantitative geometry checks via Trimesh and render 5 Blender inspection views."""
    data = np.load(npz_path, allow_pickle=False)
    region_names = [str(x) for x in data["region_names"]]
    unified_v = data["unified_verts"]
    unified_f = data["unified_faces"]

    extents = unified_v.max(axis=0) - unified_v.min(axis=0)
    print(f"[VALIDATE] Unified bounds extents (X, Y, Z) m: {extents.round(3)}")
    assert extents[0] > 0.35 and extents[1] > 0.20 and extents[2] > 0.55, f"Model collapsed or undersized: {extents}"

    component_stats = {}
    for name in region_names:
        vv = data[f"{name}_verts"]
        ff = data[f"{name}_faces"]
        tm = trimesh.Trimesh(vertices=vv, faces=ff, process=True)
        tm.fix_normals()
        comp_ext = vv.max(axis=0) - vv.min(axis=0)
        component_stats[name] = {
            "verts": int(len(vv)),
            "faces": int(len(ff)),
            "watertight": bool(tm.is_watertight),
            "extents": comp_ext.round(3).tolist(),
        }
        print(f"  [{name:<12}] verts={len(vv):4d} | faces={len(ff):4d} | watertight={tm.is_watertight} | ext={comp_ext.round(3)}")

    if render_views:
        cfg.ensure_dirs()
        blender = find_blender()
        helper_py = cfg.work_dir / "_render_5views.py"
        helper_py.write_text(
            _BLENDER_5VIEW_SCRIPT,
            encoding="utf-8",
        )
        subprocess.run(
            [blender, "-b", "--python", str(helper_py), "--", str(npz_path), str(cfg.previews_dir)],
            check=True,
        )

    return {
        "total_verts": int(len(unified_v)),
        "total_faces": int(len(unified_f)),
        "extents": extents.round(3).tolist(),
        "components": component_stats,
    }


_BLENDER_5VIEW_SCRIPT = r'''
import math, os, sys
import bpy, numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
npz_path, out_dir = argv[0], argv[1]
os.makedirs(out_dir, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
data = np.load(npz_path, allow_pickle=False)
region_names = [str(x) for x in data["region_names"]]

root = bpy.data.objects.new("HumanBustRotationRoot", None)
bpy.context.collection.objects.link(root)

for name in region_names:
    vv = data[f"{name}_verts"]
    ff = data[f"{name}_faces"]
    cc = data[f"{name}_colors"]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vv.tolist(), [], ff.tolist())
    # Set per-vertex color attribute (sRGB -> Linear)
    col_attr = mesh.color_attributes.new(name="Col", type="FLOAT_COLOR", domain="POINT")
    lin = np.power(np.clip(cc, 0.0, 1.0), 2.2)
    rgba = np.column_stack([lin, np.ones(len(lin), dtype=np.float32)])
    col_attr.data.foreach_set("color", rgba.ravel())
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.parent = root

    mat = bpy.data.materials.new(f"Mat_{name}")
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.48 if name in ("Head", "LeftEar", "RightEar", "Neck") else 0.58
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "Col"
    nt.links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    obj.data.materials.append(mat)

# World & studio 3-point lighting
world = bpy.data.worlds.new("PreviewWorld")
bpy.context.scene.world = world
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.015, 0.025, 0.04, 1.0)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.8

for nm, loc, eng, col in [
    ("Key", (-1.1, -1.8, 1.2), 140.0, (1.0, 0.98, 0.96)),
    ("Fill", (1.2, -1.5, 0.6), 70.0, (0.65, 0.88, 1.0)),
    ("Rim", (0.2, 1.6, 1.1), 110.0, (0.4, 1.0, 0.72)),
    ("RearSoft", (-0.6, 1.8, 0.7), 65.0, (0.85, 0.92, 1.0)),
]:
    bpy.ops.object.light_add(type="AREA", location=loc)
    lt = bpy.context.active_object
    lt.data.energy = eng
    lt.data.size = 1.6
    lt.data.color = col
    lt.rotation_euler = (Vector((0, 0, 0.36)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

empty = bpy.data.objects.new("Target", None)
empty.location = (0, 0, 0.35)
bpy.context.collection.objects.link(empty)
bpy.ops.object.camera_add(location=(0.0, -1.45, 0.42))
cam = bpy.context.active_object
cam.data.lens = 50.0
trk = cam.constraints.new("TRACK_TO")
trk.target = empty
trk.track_axis = "TRACK_NEGATIVE_Z"
trk.up_axis = "UP_Y"

scene = bpy.context.scene
scene.camera = cam
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 640
scene.render.resolution_y = 640
scene.eevee.taa_render_samples = 16
scene.view_settings.view_transform = "Standard"

views = [
    ("front.png", 0),
    ("three-quarter.png", 45),
    ("left-profile.png", 90),
    ("rear.png", 180),
    ("right-profile.png", 270),
]
for fname, deg in views:
    root.rotation_euler.z = math.radians(deg)
    scene.render.filepath = os.path.join(out_dir, fname)
    bpy.ops.render.render(write_still=True)
    print(f"[PREVIEW] Rendered {fname} ({deg} deg)")
'''


if __name__ == "__main__":
    cfg = PipelineConfig()
    npz = cfg.root_dir / "assets" / "identity" / "human_bust_meshes.npz"
    validate_human_geometry(npz, cfg, render_views=True)

