"""
Blender 5.2 LTS headless 3D scene builder and renderer for ENGINEER.OS V2.
Constructs a ~2,300-cube 3D beveled voxel sculpture from assets/identity/professional-portrait.jpg,
places it on a dark metallic CNC fabrication platform with holographic laser plane,
wireframe blueprint placeholders, floating 3D particles, and 3-point studio lighting,
and renders the 6-stage animation frames via EEVEE.

Run via:
  blender -b --python scripts/blender_scene_3d.py -- <portrait_path> <frames_dir> <blend_out>
"""

from __future__ import annotations

import json
import math
import os
import sys
from collections import deque

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Euler, Vector


def _parse_args() -> tuple[str, str, str]:
    argv = sys.argv
    if "--" in argv:
        idx = argv.index("--")
        args = argv[idx + 1 :]
    else:
        args = []
    portrait = args[0] if len(args) > 0 else "assets/identity/professional-portrait.jpg"
    out_dir = args[1] if len(args) > 1 else "scratch_3d_frames"
    blend_out = args[2] if len(args) > 2 else "assets/identity/identity_fabrication_3d.blend"
    return portrait, out_dir, blend_out


def load_portrait_voxels(portrait_path: str, cols: int = 58, rows: int = 74):
    """Segment foreground from studio white background and compute 3D voxel positions, colors, and depth relief."""
    img = bpy.data.images.load(os.path.abspath(portrait_path))
    w, h = img.size
    # Blender image.pixels is bottom-up RGBA float32 in [0, 1]
    raw = np.array(img.pixels[:], dtype=np.float32).reshape((h, w, 4))
    # Flip vertically so row 0 is TOP of portrait, row h-1 is BOTTOM
    rgb = np.flipud(raw[:, :, :3])

    # Flood-fill pure studio white (>= 0.980) from borders, then clean isolated JPEG specks via opening
    is_white = (rgb[:, :, 0] > 0.980) & (rgb[:, :, 1] > 0.980) & (rgb[:, :, 2] > 0.980)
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

    fg = ~bg
    # Remove isolated 1-2px JPEG specks in studio backdrop while preserving hair/shirt/suit
    fg_pad = np.pad(fg, 1, mode="edge")
    nbrs = sum(fg_pad[1 + dy : 1 + dy + h, 1 + dx : 1 + dx + w].astype(np.int8) for dy in (-1, 0, 1) for dx in (-1, 0, 1))
    fg = fg & (nbrs >= 5)
    # Portrait physical dimensions in Blender meters (standing on Z=0.05 platform surface)
    total_h = 2.55
    total_w = total_h * (w / float(h))
    dx_cell = total_w / cols
    dz_cell = total_h / rows
    center_x = 0.72  # Right-center framing so left HUD panel stays clean & readable
    base_z = 0.06

    rng = np.random.default_rng(2026)
    targets = []
    colors = []
    norm_zs = []
    voxel_size = min(dx_cell, dz_cell) * 0.94

    for r in range(rows):
        y0, y1 = int(r * h / rows), int((r + 1) * h / rows)
        for c in range(cols):
            x0, x1 = int(c * w / cols), int((c + 1) * w / cols)
            patch_fg = fg[y0:y1, x0:x1]
            if patch_fg.mean() <= 0.45:
                continue
            patch_rgb = rgb[y0:y1, x0:x1][patch_fg]
            mean_srgb = patch_rgb.mean(axis=0)
            # sRGB -> Linear for Blender color attribute
            lin_rgb = np.power(np.clip(mean_srgb, 0.0, 1.0), 2.2)

            # World X and Z (remember r=0 is top -> highest Z)
            nx_norm = (c + 0.5) / cols - 0.5  # -0.5 .. +0.5
            nz_norm = 1.0 - (r + 0.5) / rows  # 0.0 (bottom) .. 1.0 (top)
            wx = center_x + nx_norm * total_w
            wz = base_z + nz_norm * total_h

            # Realistic 3D sculpted depth relief matching voxel reference:
            # Hair & upper crown protrude; face center slightly forward; suit proud over shirt; micro-relief
            lum = float(mean_srgb.mean())
            is_hair = (nz_norm > 0.74) and (lum < 0.25)
            is_shirt = (nz_norm < 0.42) and (lum > 0.75) and (abs(nx_norm) < 0.16)
            is_tie = (nz_norm < 0.36) and (abs(nx_norm) < 0.08) and (mean_srgb[2] > mean_srgb[0] + 0.08)

            radial = math.hypot(nx_norm * 1.5, (nz_norm - 0.58) * 1.3)
            base_relief = -0.09 * max(0.0, 1.0 - radial)
            if is_hair:
                wy = -0.07 - float(rng.uniform(0.0, 0.085))
            elif is_tie:
                wy = -0.09 - float(rng.uniform(0.0, 0.015))
            elif is_shirt:
                wy = -0.015 - float(rng.uniform(0.0, 0.01))
            elif nz_norm < 0.42:
                # Suit jacket lapels & shoulders
                wy = -0.055 - float(rng.uniform(0.0, 0.025))
            else:
                wy = base_relief - float(rng.uniform(0.0, 0.022))

            targets.append([wx, wy, wz])
            colors.append([float(lin_rgb[0]), float(lin_rgb[1]), float(lin_rgb[2]), 1.0])
            norm_zs.append(nz_norm)

    return (
        np.array(targets, dtype=np.float32),
        np.array(colors, dtype=np.float32),
        np.array(norm_zs, dtype=np.float32),
        float(voxel_size),
        center_x,
        base_z,
        total_h,
        total_w,
    )


def make_emissive_mat(name: str, color: tuple[float, float, float], strength: float) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1.0)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def make_metal_mat(name: str, color: tuple[float, float, float], metallic: float = 0.85, roughness: float = 0.28) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_voxel_system(n_pts: int, voxel_size: float, colors: np.ndarray):
    """Create beveled unit cube + Geometry Nodes instancer driven by per-point attributes."""
    # Unit beveled cube
    bpy.ops.mesh.primitive_cube_add(size=voxel_size)
    cube = bpy.context.active_object
    cube.name = "UnitVoxelCube"
    bev = cube.modifiers.new("Bevel", "BEVEL")
    bev.width = voxel_size * 0.12
    bev.segments = 2
    bev.limit_method = "NONE"

    v_mat = bpy.data.materials.new("VoxelInstMat")
    nt = v_mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.36
    bsdf.inputs["Metallic"].default_value = 0.08
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "v_col"
    attr.attribute_type = "INSTANCER"
    nt.links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    cube.data.materials.append(v_mat)
    cube.hide_render = True
    cube.hide_viewport = True

    # Point cloud object
    mesh = bpy.data.meshes.new("VoxelCloudMesh")
    mesh.from_pydata([(0.0, 0.0, 0.0)] * n_pts, [], [])
    cloud = bpy.data.objects.new("VoxelCloud", mesh)
    bpy.context.collection.objects.link(cloud)

    a_col = cloud.data.attributes.new("v_col", "FLOAT_COLOR", "POINT")
    a_col.data.foreach_set("color", colors.ravel())
    a_rot = cloud.data.attributes.new("v_rot", "FLOAT_VECTOR", "POINT")
    a_scl = cloud.data.attributes.new("v_scale", "FLOAT", "POINT")

    mod = cloud.modifiers.new("VoxelGN", "NODES")
    gn = bpy.data.node_groups.new("VoxelGNGroup", "GeometryNodeTree")
    mod.node_group = gn
    gn.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    gn.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    ni = gn.nodes.new("NodeGroupInput")
    no = gn.nodes.new("NodeGroupOutput")
    oi = gn.nodes.new("GeometryNodeObjectInfo")
    oi.inputs["Object"].default_value = cube
    inst = gn.nodes.new("GeometryNodeInstanceOnPoints")
    n_rot = gn.nodes.new("GeometryNodeInputNamedAttribute")
    n_rot.data_type = "FLOAT_VECTOR"
    n_rot.inputs["Name"].default_value = "v_rot"
    n_scl = gn.nodes.new("GeometryNodeInputNamedAttribute")
    n_scl.data_type = "FLOAT"
    n_scl.inputs["Name"].default_value = "v_scale"

    gn.links.new(ni.outputs["Geometry"], inst.inputs["Points"])
    gn.links.new(oi.outputs["Geometry"], inst.inputs["Instance"])
    gn.links.new(n_rot.outputs["Attribute"], inst.inputs["Rotation"])
    gn.links.new(n_scl.outputs["Attribute"], inst.inputs["Scale"])
    gn.links.new(inst.outputs["Instances"], no.inputs["Geometry"])

    # Secondary holographic wireframe cloud for unfinished layers
    bpy.ops.mesh.primitive_cube_add(size=voxel_size * 0.52)
    h_cube = bpy.context.active_object
    h_cube.name = "HoloWireCube"
    h_mat = make_emissive_mat("HoloWireMat", (0.08, 0.65, 1.0), 1.6)
    h_cube.data.materials.append(h_mat)
    h_cube.hide_render = True
    h_cube.hide_viewport = True

    h_mesh = bpy.data.meshes.new("HoloCloudMesh")
    h_mesh.from_pydata([(0.0, 0.0, 0.0)] * n_pts, [], [])
    h_cloud = bpy.data.objects.new("HoloCloud", h_mesh)
    bpy.context.collection.objects.link(h_cloud)
    h_cloud.data.attributes.new("h_scale", "FLOAT", "POINT")

    h_mod = h_cloud.modifiers.new("HoloGN", "NODES")
    h_gn = bpy.data.node_groups.new("HoloGNGroup", "GeometryNodeTree")
    h_mod.node_group = h_gn
    h_gn.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    h_gn.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    hni = h_gn.nodes.new("NodeGroupInput")
    hno = h_gn.nodes.new("NodeGroupOutput")
    hoi = h_gn.nodes.new("GeometryNodeObjectInfo")
    hoi.inputs["Object"].default_value = h_cube
    hinst = h_gn.nodes.new("GeometryNodeInstanceOnPoints")
    hscl = h_gn.nodes.new("GeometryNodeInputNamedAttribute")
    hscl.data_type = "FLOAT"
    hscl.inputs["Name"].default_value = "h_scale"

    h_gn.links.new(hni.outputs["Geometry"], hinst.inputs["Points"])
    h_gn.links.new(hoi.outputs["Geometry"], hinst.inputs["Instance"])
    h_gn.links.new(hscl.outputs["Attribute"], hinst.inputs["Scale"])
    h_gn.links.new(hinst.outputs["Instances"], hno.inputs["Geometry"])

    return cloud, a_rot, a_scl, h_cloud


def build_environment(center_x: float, base_z: float, total_w: float):
    """Create dark metallic CNC fabrication platform, grid, laser plane, particles, and 3-point lights."""
    # World: deep graphite #070B10
    world = bpy.data.worlds.new("EngineerOSWorld")
    bpy.context.scene.world = world
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.008, 0.015, 0.025, 1.0)
    bg.inputs["Strength"].default_value = 0.65

    # Floor plane
    bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0.0, 0.0, -0.14))
    floor = bpy.context.active_object
    floor.name = "DarkFloor"
    floor.data.materials.append(make_metal_mat("FloorMat", (0.015, 0.024, 0.036), metallic=0.72, roughness=0.28))

    # Stepped metallic fabrication platform
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=1.55, depth=0.14, location=(center_x, 0.0, -0.07))
    plat1 = bpy.context.active_object
    plat1.name = "PlatformBase"
    plat1.data.materials.append(make_metal_mat("PlatMetal", (0.035, 0.055, 0.082), metallic=0.88, roughness=0.24))

    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=1.22, depth=0.06, location=(center_x, 0.0, 0.02))
    plat2 = bpy.context.active_object
    plat2.name = "PlatformDeck"
    plat2.data.materials.append(make_metal_mat("PlatDeckMetal", (0.025, 0.038, 0.058), metallic=0.9, roughness=0.20))

    # Glowing perimeter torus rings
    cyan_ring_mat = make_emissive_mat("CyanRingMat", (0.14, 0.72, 1.0), 4.0)
    em_ring_mat = make_emissive_mat("EmeraldRingMat", (0.12, 1.0, 0.45), 4.2)

    bpy.ops.mesh.primitive_torus_add(major_radius=1.54, minor_radius=0.014, major_segments=64, location=(center_x, 0.0, 0.002))
    ring_outer = bpy.context.active_object
    ring_outer.data.materials.append(cyan_ring_mat)

    bpy.ops.mesh.primitive_torus_add(major_radius=1.21, minor_radius=0.011, major_segments=64, location=(center_x, 0.0, 0.052))
    ring_inner = bpy.context.active_object
    ring_inner.data.materials.append(em_ring_mat)

    # 4 emitter pylons on platform corners
    pylon_mat = make_metal_mat("PylonMat", (0.05, 0.075, 0.11), metallic=0.9, roughness=0.22)
    for ang_deg in (35, 145, 215, 325):
        rad = math.radians(ang_deg)
        px = center_x + 1.38 * math.cos(rad)
        py = 1.38 * math.sin(rad)
        bpy.ops.mesh.primitive_cube_add(size=0.09, location=(px, py, 0.08))
        p = bpy.context.active_object
        p.scale = (1.0, 1.0, 2.2)
        p.rotation_euler = (0, 0, rad)
        p.data.materials.append(pylon_mat)

        bpy.ops.mesh.primitive_cube_add(size=0.04, location=(px, py, 0.185))
        cap = bpy.context.active_object
        cap.data.materials.append(em_ring_mat)

    # Technical floor grid lines
    grid_mat = make_emissive_mat("FloorGridMat", (0.06, 0.38, 0.56), 1.1)
    for gx in np.linspace(-4.5, 4.5, 13):
        bpy.ops.mesh.primitive_cube_add(size=0.008, location=(float(gx), 0.0, -0.135))
        bar = bpy.context.active_object
        bar.scale = (1.0, 1100.0, 0.4)
        bar.data.materials.append(grid_mat)
    for gy in np.linspace(-4.5, 4.5, 13):
        bpy.ops.mesh.primitive_cube_add(size=0.008, location=(0.0, float(gy), -0.135))
        bar = bpy.context.active_object
        bar.scale = (1100.0, 1.0, 0.4)
        bar.data.materials.append(grid_mat)

    # Horizontal Holographic Laser Fabrication Plane
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(center_x, -0.06, base_z))
    laser_beam = bpy.context.active_object
    laser_beam.name = "LaserBeam"
    laser_beam.scale = (total_w + 0.55, 0.28, 0.012)
    laser_beam.data.materials.append(make_emissive_mat("LaserBeamMat", (0.12, 0.96, 0.72), 9.0))

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(center_x, -0.06, base_z))
    laser_halo = bpy.context.active_object
    laser_halo.name = "LaserHalo"
    laser_halo.scale = (total_w + 0.65, 0.36, 0.048)
    l_mat = bpy.data.materials.new("LaserHaloMat")
    nt = l_mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.14, 0.80, 1.0, 1.0)
    bsdf.inputs["Alpha"].default_value = 0.22
    bsdf.inputs["Emission Color"].default_value = (0.14, 0.80, 1.0, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 3.5
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    laser_halo.data.materials.append(l_mat)

    # Floating 3D atmospheric micro-particles (confined around fabrication stage)
    rng = np.random.default_rng(77)
    p_pts = []
    for _ in range(90):
        p_pts.append((
            float(rng.uniform(-0.20, 2.25)),
            float(rng.uniform(-1.8, 1.8)),
            float(rng.uniform(0.10, 2.8)),
        ))
    p_mesh = bpy.data.meshes.new("DustMesh")
    p_mesh.from_pydata(p_pts, [], [])
    p_obj = bpy.data.objects.new("DustParticles", p_mesh)
    bpy.context.collection.objects.link(p_obj)
    bpy.ops.mesh.primitive_ico_sphere_add(radius=0.0038, subdivisions=1)
    p_sph = bpy.context.active_object
    p_sph.data.materials.append(make_emissive_mat("DustMat", (0.14, 0.58, 0.80), 1.35))
    p_sph.hide_render = True
    p_sph.hide_viewport = True

    pmod = p_obj.modifiers.new("DustGN", "NODES")
    pgn = bpy.data.node_groups.new("DustGNGroup", "GeometryNodeTree")
    pmod.node_group = pgn
    pgn.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    pgn.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    pni = pgn.nodes.new("NodeGroupInput")
    pno = pgn.nodes.new("NodeGroupOutput")
    poi = pgn.nodes.new("GeometryNodeObjectInfo")
    poi.inputs["Object"].default_value = p_sph
    pinst = pgn.nodes.new("GeometryNodeInstanceOnPoints")
    pgn.links.new(pni.outputs["Geometry"], pinst.inputs["Points"])
    pgn.links.new(poi.outputs["Geometry"], pinst.inputs["Instance"])
    pgn.links.new(pinst.outputs["Instances"], pno.inputs["Geometry"])

    # Studio 3-point directional + accent lighting
    def add_area(name, loc, target, energy, size, color=(1.0, 1.0, 1.0)):
        bpy.ops.object.light_add(type="AREA", location=loc)
        lt = bpy.context.active_object
        lt.name = name
        lt.data.energy = energy
        lt.data.size = size
        lt.data.color = color
        direction = Vector(target) - Vector(loc)
        lt.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        return lt

    add_area("KeyLight", (center_x - 2.4, -3.4, 3.2), (center_x, 0.0, 1.4), energy=260.0, size=2.4, color=(1.0, 0.98, 0.96))
    add_area("FillCyan", (center_x + 2.8, -2.6, 1.8), (center_x, 0.0, 1.3), energy=120.0, size=2.2, color=(0.55, 0.85, 1.0))
    add_area("RimEmerald", (center_x - 0.5, 2.2, 2.8), (center_x, 0.0, 1.5), energy=150.0, size=2.0, color=(0.35, 1.0, 0.65))
    add_area("FrontSoft", (center_x, -4.2, 1.4), (center_x, 0.0, 1.4), energy=95.0, size=3.2, color=(0.95, 0.98, 1.0))

    return laser_beam, laser_halo, cyan_ring_mat, em_ring_mat, p_obj, p_pts


def ease_out_cubic(x: np.ndarray | float):
    x = np.clip(x, 0.0, 1.0)
    return 1.0 - np.power(1.0 - x, 3.0)


def ease_in_out_cubic(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 4 * x * x * x if x < 0.5 else 1 - pow(-2 * x + 2, 3) / 2


def main():
    portrait_path, out_dir, blend_out = _parse_args()
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(os.path.dirname(os.path.abspath(blend_out)), exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    targets, colors, norm_zs, voxel_size, cx, base_z, total_h, total_w = load_portrait_voxels(portrait_path)
    n_pts = len(targets)
    print(f"[3D] Loaded {n_pts} beveled foreground voxel cubes (voxel_size={voxel_size:.4f})")

    cloud, a_rot, a_scl, h_cloud = build_voxel_system(n_pts, voxel_size, colors)
    laser_beam, laser_halo, cyan_ring_mat, em_ring_mat, p_obj, p_pts = build_environment(cx, base_z, total_w)

    # Camera setup with Track-To empty (framed so entire CNC platform + full portrait fit cleanly)
    empty = bpy.data.objects.new("CamTarget", None)
    empty.location = (0.08, 0.0, 1.24)
    bpy.context.collection.objects.link(empty)

    cam_data = bpy.data.cameras.new("MainCam")
    cam_data.lens = 35.0
    cam_data.clip_start = 0.05
    cam = bpy.data.objects.new("MainCam", cam_data)
    bpy.context.collection.objects.link(cam)
    trk = cam.constraints.new("TRACK_TO")
    trk.target = empty
    trk.track_axis = "TRACK_NEGATIVE_Z"
    trk.up_axis = "UP_Y"

    scene = bpy.context.scene
    scene.camera = cam
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 840
    scene.render.resolution_y = 420
    scene.render.resolution_percentage = 100
    scene.eevee.taa_render_samples = 12
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "Medium High Contrast"

    # Save editable .blend scene for reproducibility
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(blend_out))
    print(f"[BLEND] Saved editable 3D scene -> {blend_out}")

    # Precompute stochastic 3D flight paths for all 2,300+ cubes
    rng = np.random.default_rng(1337)
    spawn_pos = np.zeros((n_pts, 3), dtype=np.float32)
    mode = rng.integers(0, 3, size=n_pts)
    for i in range(n_pts):
        if mode[i] == 0:  # Behind camera flying past lens!
            spawn_pos[i] = [rng.uniform(-2.6, 3.8), rng.uniform(-7.8, -5.8), rng.uniform(0.2, 3.2)]
        elif mode[i] == 1:  # Left / right / far outer frame edges
            side = -1.0 if rng.random() < 0.5 else 1.0
            spawn_pos[i] = [cx + side * rng.uniform(3.2, 5.2), rng.uniform(-3.0, 2.0), rng.uniform(0.3, 3.6)]
        else:  # High overhead spiral
            ang = rng.uniform(0, 2 * math.pi)
            rad = rng.uniform(1.4, 3.8)
            spawn_pos[i] = [cx + rad * math.cos(ang), rad * math.sin(ang), rng.uniform(3.2, 5.2)]

    swirl_phase = rng.uniform(0, 2 * math.pi, size=n_pts).astype(np.float32)
    swirl_radius = rng.uniform(0.45, 1.75, size=n_pts).astype(np.float32)
    spin_vel = rng.uniform(-7.0, 7.0, size=(n_pts, 3)).astype(np.float32)
    layer_jitter = rng.uniform(-0.04, 0.04, size=n_pts).astype(np.float32)

    exit_pos = spawn_pos.copy()
    exit_pos[:, 0] += rng.uniform(-1.0, 1.0, size=n_pts)

    # Timeline frame layout (114 frames total -> ~16.0s)
    # Stage 1 (Init):         frames 0..11   (12 frames)
    # Stage 2 (Storm):        frames 12..27  (16 frames)
    # Stage 3 (3D Printing):  frames 28..65  (38 frames)  -> laser z: 0% -> 100%
    # Stage 4 (3D Orbit):     frames 66..81  (16 frames)  -> camera orbits +-15 deg to reveal real 3D relief
    # Stage 5 (HiRes Reveal): frames 82..99  (18 frames)  -> transition to sharp photo + 5.5s hold
    # Stage 6 (Loop Out):     frames 100..113 (14 frames) -> reverse disassembly back to darkness
    TOTAL_FRAMES = 114

    p_base = np.array(p_pts, dtype=np.float32)
    h_scl_attr = h_cloud.data.attributes["h_scale"]

    for f in range(TOTAL_FRAMES):
        if f < 12:
            t1 = ease_in_out_cubic(f / 11.0)
            em_pow = 0.15 + 4.0 * t1
            cam.location = (-0.18 + 0.18 * t1, -7.2 + 1.52 * t1, 2.55 - 0.93 * t1)
            empty.location = (0.08, 0.0, 1.22)
            laser_z = base_z + (0.35 * math.sin(t1 * math.pi) if f >= 4 else 0.0)
            laser_vis = f >= 4
        elif f < 28:
            em_pow = 4.2
            cam.location = (0.0, -5.68, 1.62)
            empty.location = (0.08, 0.0, 1.24)
            laser_z = base_z
            laser_vis = True
        elif f < 66:
            t3 = (f - 28) / 37.0
            em_pow = 4.4
            cam.location = (0.0, -5.68, 1.62)
            empty.location = (0.08, 0.0, 1.24)
            laser_z = base_z + total_h * t3
            laser_vis = True
        elif f < 82:
            t4 = (f - 66) / 15.0
            em_pow = 4.8 - 0.6 * t4
            orbit_ang = math.radians(15.0 * math.sin(t4 * 2.0 * math.pi))
            dist = 5.65
            cam.location = (
                cx - 0.64 * math.cos(orbit_ang) + dist * math.sin(orbit_ang),
                -dist * math.cos(orbit_ang),
                1.68 + 0.14 * math.sin(t4 * math.pi),
            )
            empty.location = (0.08 + 0.14 * math.sin(t4 * math.pi), 0.0, 1.26)
            laser_z = base_z + total_h + 0.12
            laser_vis = False
        elif f < 100:
            em_pow = 3.8
            cam.location = (0.0, -5.68, 1.62)
            empty.location = (0.08, 0.0, 1.24)
            laser_z = base_z + total_h + 0.2
            laser_vis = False
        else:
            t6 = ease_in_out_cubic((f - 100) / 13.0)
            em_pow = 3.8 * (1.0 - t6) + 0.15 * t6
            cam.location = (-0.18 * t6, -5.68 - 1.52 * t6, 1.62 + 0.93 * t6)
            empty.location = (0.08, 0.0, 1.24 - 0.02 * t6)
            laser_z = base_z + total_h * (1.0 - t6)
            laser_vis = t6 < 0.85

        cyan_ring_mat.node_tree.nodes["Emission"].inputs["Strength"].default_value = em_pow
        em_ring_mat.node_tree.nodes["Emission"].inputs["Strength"].default_value = em_pow * 1.05
        laser_beam.hide_render = not laser_vis
        laser_halo.hide_render = not laser_vis
        laser_beam.location.z = laser_z
        laser_halo.location.z = laser_z

        # Freeze floating particles during Stage 5 hold (f 88..99)
        dp = p_base.copy()
        pf = 88 if 88 <= f < 100 else f
        dp[:, 2] += 0.07 * np.sin(pf * 0.11 + p_base[:, 0])
        p_obj.data.vertices.foreach_set("co", dp.ravel())
        p_obj.data.update()

        pos = np.zeros((n_pts, 3), dtype=np.float32)
        rot = np.zeros((n_pts, 3), dtype=np.float32)
        scl = np.zeros(n_pts, dtype=np.float32)
        h_scl = np.zeros(n_pts, dtype=np.float32)

        if f < 12:
            pos[:] = spawn_pos
            scl[:] = 0.0
            h_scl[:] = 0.0
        elif f < 28:
            t2 = (f - 12) / 15.0
            e2 = ease_out_cubic(t2)
            ang = swirl_phase + t2 * 3.8
            orbit_pos = np.column_stack([
                cx + swirl_radius * np.cos(ang),
                -0.6 + swirl_radius * 0.65 * np.sin(ang),
                0.35 + norm_zs * (total_h * 0.85) + 0.25 * np.sin(ang * 1.5),
            ]).astype(np.float32)
            pos = spawn_pos * (1.0 - e2) + orbit_pos * e2
            rot = spin_vel * (0.4 + t2 * 1.2)
            scl[:] = np.clip(t2 * 1.8, 0.0, 1.0)
            if t2 > 0.45:
                h_scl[:] = min(1.0, (t2 - 0.45) / 0.55)
        elif f < 66:
            t3 = (f - 28) / 37.0
            local_t = (t3 - (norm_zs * 0.82 + layer_jitter)) / 0.20
            ang = swirl_phase + (1.0 + t3 * 2.2) * 3.0
            orbit_pos = np.column_stack([
                cx + swirl_radius * 0.85 * np.cos(ang),
                -0.5 + swirl_radius * 0.55 * np.sin(ang),
                np.clip(base_z + norm_zs * total_h + 0.18 * np.sin(ang), 0.2, 3.0),
            ]).astype(np.float32)

            e_loc = ease_out_cubic(local_t)
            locked = local_t >= 1.0
            waiting = local_t <= 0.0
            flying = (~locked) & (~waiting)

            pos[waiting] = orbit_pos[waiting]
            rot[waiting] = spin_vel[waiting] * (1.6 + t3 * 1.5)
            scl[waiting] = 0.88

            if np.any(flying):
                ef = e_loc[flying][:, None]
                arc = np.column_stack([
                    np.zeros(flying.sum()),
                    -0.45 * np.sin(local_t[flying] * math.pi),
                    0.22 * np.sin(local_t[flying] * math.pi),
                ]).astype(np.float32)
                pos[flying] = orbit_pos[flying] * (1.0 - ef) + targets[flying] * ef + arc
                rot[flying] = spin_vel[flying] * (1.0 - ef)
                scl[flying] = 0.90 + 0.15 * np.sin(local_t[flying] * math.pi)

            pos[locked] = targets[locked]
            rot[locked] = 0.0
            scl[locked] = 1.0

            h_scl[waiting] = 1.0
            h_scl[flying] = np.clip(1.0 - local_t[flying] * 1.8, 0.0, 1.0)
            h_scl[locked] = 0.0
        elif f < 100:
            pos = targets.copy()
            rot[:] = 0.0
            # Tuck voxel scale gently inside silhouette during Stage 5 hi-res reveal (85..97)
            if 85 <= f <= 96:
                scl[:] = 0.0
            elif 82 <= f < 85:
                scl[:] = 1.0 - (f - 82) / 3.0
            elif 97 <= f < 100:
                scl[:] = (f - 96) / 3.0
            else:
                scl[:] = 1.0
            if 66 <= f < 76:
                pulse_z = (f - 66) / 9.0
                band = np.exp(-np.square((norm_zs - pulse_z) / 0.09))
                scl += 0.12 * band
            h_scl[:] = 0.0
        else:
            t6 = (f - 100) / 13.0
            local_out = np.clip((t6 - (1.0 - norm_zs) * 0.45) / 0.55, 0.0, 1.0)
            e6 = np.power(local_out, 2.2)
            pos = targets * (1.0 - e6[:, None]) + exit_pos * e6[:, None]
            rot = spin_vel * (e6[:, None] * 2.2)
            scl = np.clip(1.0 - e6 * 0.85, 0.0, 1.0)
            h_scl[:] = 0.0

        cloud.data.vertices.foreach_set("co", pos.ravel())
        a_rot.data.foreach_set("vector", rot.ravel())
        a_scl.data.foreach_set("value", scl)
        cloud.data.update()

        h_cloud.data.vertices.foreach_set("co", targets.ravel())
        h_scl_attr.data.foreach_set("value", h_scl)
        h_cloud.data.update()

        scene.render.filepath = os.path.join(out_dir, f"frame_{f:04d}.png")
        bpy.ops.render.render(write_still=True)

        if f == 83:
            bpy.context.view_layer.update()
            corners = [
                Vector((cx - total_w / 2.0, -0.05, base_z)),
                Vector((cx + total_w / 2.0, -0.05, base_z)),
                Vector((cx - total_w / 2.0, -0.05, base_z + total_h)),
                Vector((cx + total_w / 2.0, -0.05, base_z + total_h)),
            ]
            projs = [world_to_camera_view(scene, cam, pt) for pt in corners]
            xs_px = [p.x * 840.0 for p in projs]
            ys_px = [(1.0 - p.y) * 420.0 for p in projs]
            bbox = {
                "x0": float(min(xs_px)),
                "x1": float(max(xs_px)),
                "y0": float(min(ys_px)),
                "y1": float(max(ys_px)),
            }
            with open(os.path.join(out_dir, "bbox.json"), "w", encoding="utf-8") as bf:
                json.dump(bbox, bf)
            print("[3D] Stage 5 screen bbox:", bbox)

    print(f"[3D] Completed rendering {TOTAL_FRAMES} Blender EEVEE frames -> {out_dir}")


if __name__ == "__main__":
    main()
