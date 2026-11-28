"""
Blender 5.2 Scene Builder for ENGINEER.OS V7.

Constructs the complete 3D studio environment, Geometry Nodes VOXEL_SYSTEM instancer,
HumanBustRotationRoot hierarchy, architectural dark-graphite fabrication platform,
radial technical rings, optical scan ring, 3-point + rim studio lighting, and widescreen
2:1 camera framing, saving a reproducible master blend file.
"""

from __future__ import annotations

import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector

from .config import PipelineConfig
from .create_materials import build_scan_beam_material, build_solid_material, build_voxel_material


def _make_beveled_microcube(name: str = "VoxelPrototype", mat=None) -> bpy.types.Object:
    """Create unit beveled microcube prototype (half-extent 1.0, scaled per instance)."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.14, segments=1, affect="EDGES")
    bm.to_mesh(mesh)
    bm.free()
    mesh.polygons.foreach_set("use_smooth", [False] * len(mesh.polygons))
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if mat is not None:
        obj.data.materials.append(mat)
    # Keep prototype off-stage (Geometry Nodes instances it directly)
    obj.hide_viewport = True
    obj.hide_render = True
    return obj


def _build_voxel_geonodes_modifier(cloud_obj: bpy.types.Object, proto_obj: bpy.types.Object, mat) -> None:
    """Attach Blender 5.2 Geometry Nodes graph instancing beveled cubes with per-instance attributes."""
    mod = cloud_obj.modifiers.new("VoxelInstancer", "NODES")
    ng = bpy.data.node_groups.new("GN_LuminousVoxelSwarm", "GeometryNodeTree")
    mod.node_group = ng

    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    n_in = ng.nodes.new("NodeGroupInput")
    n_out = ng.nodes.new("NodeGroupOutput")
    n_obj = ng.nodes.new("GeometryNodeObjectInfo")
    n_obj.inputs["Object"].default_value = proto_obj

    n_inst = ng.nodes.new("GeometryNodeInstanceOnPoints")
    n_real_rot = ng.nodes.new("GeometryNodeInputNamedAttribute")
    n_real_rot.data_type = "FLOAT_VECTOR"
    n_real_rot.inputs["Name"].default_value = "inst_rot"

    n_real_sc = ng.nodes.new("GeometryNodeInputNamedAttribute")
    n_real_sc.data_type = "FLOAT_VECTOR"
    n_real_sc.inputs["Name"].default_value = "inst_scale"

    # Store base_col, emit_col, emit_str on INSTANCE domain so ShaderNodeAttribute(INSTANCER) reads them!
    s_base = ng.nodes.new("GeometryNodeStoreNamedAttribute")
    s_base.domain = "INSTANCE"
    s_base.data_type = "FLOAT_COLOR"
    s_base.inputs["Name"].default_value = "inst_base_col"
    in_base = ng.nodes.new("GeometryNodeInputNamedAttribute")
    in_base.data_type = "FLOAT_COLOR"
    in_base.inputs["Name"].default_value = "inst_base_col"

    s_ecol = ng.nodes.new("GeometryNodeStoreNamedAttribute")
    s_ecol.domain = "INSTANCE"
    s_ecol.data_type = "FLOAT_COLOR"
    s_ecol.inputs["Name"].default_value = "inst_emit_col"
    in_ecol = ng.nodes.new("GeometryNodeInputNamedAttribute")
    in_ecol.data_type = "FLOAT_COLOR"
    in_ecol.inputs["Name"].default_value = "inst_emit_col"

    s_estr = ng.nodes.new("GeometryNodeStoreNamedAttribute")
    s_estr.domain = "INSTANCE"
    s_estr.data_type = "FLOAT"
    s_estr.inputs["Name"].default_value = "inst_emit_str"
    in_estr = ng.nodes.new("GeometryNodeInputNamedAttribute")
    in_estr.data_type = "FLOAT"
    in_estr.inputs["Name"].default_value = "inst_emit_str"

    n_set_mat = ng.nodes.new("GeometryNodeSetMaterial")
    n_set_mat.inputs["Material"].default_value = mat

    ng.links.new(n_in.outputs["Geometry"], n_inst.inputs["Points"])
    ng.links.new(n_obj.outputs["Geometry"], n_inst.inputs["Instance"])
    ng.links.new(n_real_rot.outputs["Attribute"], n_inst.inputs["Rotation"])
    ng.links.new(n_real_sc.outputs["Attribute"], n_inst.inputs["Scale"])

    ng.links.new(n_inst.outputs["Instances"], s_base.inputs["Geometry"])
    ng.links.new(in_base.outputs["Attribute"], s_base.inputs["Value"])

    ng.links.new(s_base.outputs["Geometry"], s_ecol.inputs["Geometry"])
    ng.links.new(in_ecol.outputs["Attribute"], s_ecol.inputs["Value"])

    ng.links.new(s_ecol.outputs["Geometry"], s_estr.inputs["Geometry"])
    ng.links.new(in_estr.outputs["Attribute"], s_estr.inputs["Value"])

    ng.links.new(s_estr.outputs["Geometry"], n_set_mat.inputs["Geometry"])
    ng.links.new(n_set_mat.outputs["Geometry"], n_out.inputs["Geometry"])


def build_master_scene(
    voxel_count: int,
    blend_save_path: Path | None = None,
    mesh_npz_path: Path | None = None,
) -> dict:
    """Create the full ENGINEER.OS V7 Blender scene and return key scene object handles."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    # World environment (#070B10 deep obsidian-graphite studio)
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.005, 0.009, 0.016, 1.0)
    bg.inputs["Strength"].default_value = 0.72

    # 1. Turntable root object centered cleanly at X=0, Y=0
    root = bpy.data.objects.new("HumanBustRotationRoot", None)
    bpy.context.collection.objects.link(root)

    # Optional hidden anatomical reference meshes saved inside .blend for audit completeness
    if mesh_npz_path is not None and mesh_npz_path.exists():
        mdata = np.load(mesh_npz_path, allow_pickle=False)
        ref_col = bpy.data.collections.new("HUMAN_GEOMETRY")
        bpy.context.collection.children.link(ref_col)
        for name in [str(r) for r in mdata["region_names"]]:
            m = bpy.data.meshes.new(f"Ref_{name}")
            m.from_pydata(mdata[f"{name}_verts"].tolist(), [], mdata[f"{name}_faces"].tolist())
            m.update()
            o = bpy.data.objects.new(name, m)
            ref_col.objects.link(o)
            o.parent = root
            o.hide_viewport = True
            o.hide_render = True

    # 2. Architectural Fabrication Platform & Concentric Calibration Rings (zero specular wash)
    mat_plat = build_solid_material("Mat_PlatformDark", (0.008, 0.013, 0.022), metallic=0.10, roughness=0.92)
    mat_plat.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.05
    mat_ring_cyan = build_solid_material("Mat_RingCyan", (0.0, 0.72, 0.90), metallic=0.2, roughness=0.2, emit_rgb=(0.0, 0.85, 1.0), emit_strength=2.1)
    mat_ring_em = build_solid_material("Mat_RingEmerald", (0.0, 0.95, 0.58), metallic=0.2, roughness=0.2, emit_rgb=(0.0, 1.0, 0.65), emit_strength=1.6)
    mat_floor = build_solid_material("Mat_FloorObsidian", (0.004, 0.006, 0.011), metallic=0.0, roughness=1.0)
    mat_floor.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.0

    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.33, depth=0.036, location=(0.0, 0.0, -0.008))
    plat = bpy.context.active_object
    plat.name = "FabricationPlatform"
    plat.data.materials.append(mat_plat)

    bpy.ops.mesh.primitive_torus_add(major_segments=72, minor_segments=12, major_radius=0.330, minor_radius=0.0032, location=(0.0, 0.0, 0.011))
    ring1 = bpy.context.active_object
    ring1.name = "CalibrationRing_Inner"
    ring1.data.materials.append(mat_ring_cyan)

    bpy.ops.mesh.primitive_torus_add(major_segments=72, minor_segments=12, major_radius=0.405, minor_radius=0.0022, location=(0.0, 0.0, -0.018))
    ring2 = bpy.context.active_object
    ring2.name = "CalibrationRing_Outer"
    ring2.data.materials.append(mat_ring_em)

    bpy.ops.mesh.primitive_cylinder_add(vertices=72, radius=0.52, depth=0.012, location=(0.0, 0.0, -0.028))
    floor = bpy.context.active_object
    floor.name = "StageFloor"
    floor.data.materials.append(mat_floor)

    # 3. Holographic Optical Laser Scan Ring sweeping vertically during Phase C
    mat_scan = build_scan_beam_material("Mat_ScanBeam")
    bpy.ops.mesh.primitive_torus_add(major_segments=72, minor_segments=10, major_radius=0.295, minor_radius=0.0028, location=(0.0, 0.0, -0.10))
    scan_ring = bpy.context.active_object
    scan_ring.name = "HolographicScanRing"
    scan_ring.data.materials.append(mat_scan)

    # 4. VOXEL_SYSTEM Point Cloud + Geometry Nodes Instancer
    mat_voxel = build_voxel_material("Mat_LuminousVoxel")
    proto = _make_beveled_microcube("VoxelPrototype", mat_voxel)

    cloud_mesh = bpy.data.meshes.new("VoxelCloudMesh")
    cloud_mesh.from_pydata([[0.0, 0.0, 0.0]] * voxel_count, [], [])
    cloud_mesh.attributes.new("inst_base_col", "FLOAT_COLOR", "POINT")
    cloud_mesh.attributes.new("inst_emit_col", "FLOAT_COLOR", "POINT")
    cloud_mesh.attributes.new("inst_emit_str", "FLOAT", "POINT")
    cloud_mesh.attributes.new("inst_scale", "FLOAT_VECTOR", "POINT")
    cloud_mesh.attributes.new("inst_rot", "FLOAT_VECTOR", "POINT")
    cloud_mesh.update()

    cloud_obj = bpy.data.objects.new("VOXEL_SYSTEM", cloud_mesh)
    bpy.context.collection.objects.link(cloud_obj)
    cloud_obj.parent = root
    _build_voxel_geonodes_modifier(cloud_obj, proto, mat_voxel)

    # 5. Cinematic 3-Point + Technical Rim Lighting
    lights = [
        # Key warm studio light from front-left slightly above eye level
        ("KeyLight", (-1.15, -1.95, 1.15), 76.0, (1.0, 0.97, 0.94), 1.6),
        # Cool cyan fill from front-right sculpting facial planes
        ("FillLight", (1.35, -1.55, 0.55), 36.0, (0.68, 0.90, 1.0), 1.8),
        # Crisp emerald-cyan rim backlight separating hair, ears, shoulders from dark backdrop
        ("RimLight_Emerald", (0.55, 1.55, 1.10), 82.0, (0.28, 1.0, 0.72), 1.2),
        # Rear-left subtle ice-blue fill so 180-deg rear rotation reads cleanly in full 3D!
        ("RearSoftFill", (-0.85, 1.75, 0.72), 48.0, (0.72, 0.88, 1.0), 1.5),
    ]
    for nm, loc, eng, col, sz in lights:
        bpy.ops.object.light_add(type="AREA", location=loc)
        lt = bpy.context.active_object
        lt.name = nm
        lt.data.energy = eng
        lt.data.color = col
        lt.data.size = sz
        lt.rotation_euler = (Vector((0.0, 0.0, 0.35)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    # 6. Widescreen 1040x520 (2:1) Hero Camera Framing:
    # Bust stands prominently at center-left (~34% width) leaving clean dark space on right (~50%-95%) for HUD & Identity!
    cam_target = bpy.data.objects.new("CameraTarget", None)
    cam_target.location = (0.23, 0.0, 0.345)
    bpy.context.collection.objects.link(cam_target)

    bpy.ops.object.camera_add(location=(0.23, -2.55, 0.44))
    cam = bpy.context.active_object
    cam.name = "HeroCamera"
    cam.data.lens = 55.0
    cam.data.clip_start = 0.05
    cam.data.clip_end = 50.0
    trk = cam.constraints.new("TRACK_TO")
    trk.target = cam_target
    trk.track_axis = "TRACK_NEGATIVE_Z"
    trk.up_axis = "UP_Y"

    scene.camera = cam
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1040
    scene.render.resolution_y = 520
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.eevee.taa_render_samples = 24
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0

    # Enable subtle bloom in EEVEE if available or compositor glare for clean luminous glow
    scene.use_nodes = True
    try:
        cnt = scene.node_tree if hasattr(scene, "node_tree") and scene.node_tree else None
        if cnt is not None:
            cnt.nodes.clear()
            rl = cnt.nodes.new("CompositorNodeRLayers")
            glare = cnt.nodes.new("CompositorNodeGlare")
            glare.glare_type = "FOG_GLOW"
            glare.quality = "MEDIUM"
            glare.threshold = 1.15
            glare.size = 7
            comp = cnt.nodes.new("CompositorNodeComposite")
            cnt.links.new(rl.outputs["Image"], glare.inputs["Image"])
            cnt.links.new(glare.outputs["Image"], comp.inputs["Image"])
    except Exception:
        # Blender 5.2 compositor API may use compositing_node_group; raw EEVEE still renders cleanly
        scene.use_nodes = False

    if blend_save_path is not None:
        blend_save_path.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_save_path))

    return {
        "root": root,
        "cloud_obj": cloud_obj,
        "scan_ring": scan_ring,
        "mat_scan": mat_scan,
        "mat_ring_cyan": mat_ring_cyan,
        "mat_ring_em": mat_ring_em,
        "cam": cam,
    }
