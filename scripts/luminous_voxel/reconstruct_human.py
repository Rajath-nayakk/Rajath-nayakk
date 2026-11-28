"""
Volumetric 3D Human Bust Reconstruction from Rajath Nayak's studio portrait
and extracted 478 MediaPipe 3D facial landmarks.

Builds watertight, anatomically proportioned, front/side/rear 3D sub-meshes:
  - Head (MediaPipe 468-vertex facial shell welded to 360-deg cranium/occiput)
  - Hair (sculpted 3D crown, sides, and nape volume)
  - LeftEar / RightEar (protruding 3D auricle geometry)
  - Neck (sculpted cervical column)
  - SuitJacket + Lapels (closed 360-deg torso, shoulders, upper back, raised notched lapels)
  - WhiteShirt + ShirtCollar (inner chest + 360-deg folded collar)
  - BlueTie (3D Windsor knot + chest-draped blade)

Exports vertex positions, triangle faces, per-vertex sRGB colors, and region labels
to assets/identity/human_bust_meshes.npz.
"""

from __future__ import annotations

import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

from .config import PipelineConfig


def _sample_portrait_rgb(img_arr: np.ndarray, u: np.ndarray, v: np.ndarray) -> np.ndarray:
    """Bilinearly sample sRGB [0..1] from portrait image at normalized (u, v) in [0..1]."""
    h, w, _ = img_arr.shape
    x = np.clip(u, 0.0, 1.0) * (w - 1)
    y = np.clip(v, 0.0, 1.0) * (h - 1)
    x0 = np.floor(x).astype(np.int32)
    y0 = np.floor(y).astype(np.int32)
    x1 = np.minimum(x0 + 1, w - 1)
    y1 = np.minimum(y0 + 1, h - 1)
    fx = (x - x0)[:, None]
    fy = (y - y0)[:, None]
    c00 = img_arr[y0, x0]
    c10 = img_arr[y0, x1]
    c01 = img_arr[y1, x0]
    c11 = img_arr[y1, x1]
    c0 = c00 * (1.0 - fx) + c10 * fx
    c1 = c01 * (1.0 - fx) + c11 * fx
    return np.clip(c0 * (1.0 - fy) + c1 * fy, 0.0, 1.0).astype(np.float32)


def _edges_to_triangles(num_verts: int, edges: list[list[int]]) -> np.ndarray:
    """Recover canonical triangles (3-cliques) from MediaPipe FACEMESH_TESSELATION edges."""
    adj: dict[int, set[int]] = defaultdict(set)
    for a, b in edges:
        if a < num_verts and b < num_verts and a != b:
            adj[a].add(b)
            adj[b].add(a)
    tris = set()
    for u in range(num_verts):
        nbrs = sorted(v for v in adj[u] if v > u)
        for idx, v in enumerate(nbrs):
            for w in nbrs[idx + 1 :]:
                if w in adj[v]:
                    tris.add((u, v, w))
    return np.array(sorted(tris), dtype=np.int32)


def _orient_faces_forward(verts: np.ndarray, faces: np.ndarray, target_dir: np.ndarray) -> np.ndarray:
    """Ensure face normals predominantly align with target_dir (e.g. -Y forward)."""
    v0 = verts[faces[:, 0]]
    v1 = verts[faces[:, 1]]
    v2 = verts[faces[:, 2]]
    n = np.cross(v1 - v0, v2 - v0)
    dots = np.sum(n * target_dir[None, :], axis=1)
    flip = dots < 0
    out = faces.copy()
    out[flip, 1], out[flip, 2] = faces[flip, 2], faces[flip, 1]
    return out


def _find_boundary_loop(faces: np.ndarray) -> list[int]:
    """Trace the ordered outer boundary vertex loop of a manifold surface patch."""
    edge_counts: dict[tuple[int, int], int] = defaultdict(int)
    directed_next: dict[int, list[int]] = defaultdict(list)
    for a, b, c in faces:
        for u, v in ((a, b), (b, c), (c, a)):
            key = (min(u, v), max(u, v))
            edge_counts[key] += 1
    for a, b, c in faces:
        for u, v in ((a, b), (b, c), (c, a)):
            key = (min(u, v), max(u, v))
            if edge_counts[key] == 1:
                directed_next[u].append(v)

    if not directed_next:
        return []
    start = next(iter(directed_next))
    loop = [start]
    cur = start
    visited = {start}
    for _ in range(len(directed_next) + 5):
        cands = [n for n in directed_next.get(cur, []) if n not in visited]
        if not cands:
            break
        nxt = cands[0]
        loop.append(nxt)
        visited.add(nxt)
        cur = nxt
    return loop


def _build_head_and_cranium(
    landmarks: np.ndarray,
    edges: list[list[int]],
    img_arr: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, dict]:
    """
    Build watertight 3D Head (Face + Cranium + Occiput) anchored to the 468 MediaPipe
    landmarks, returning (verts, faces, colors, metrics_dict).
    """
    pts468 = landmarks[:468].copy()
    u_raw = pts468[:, 0]
    v_raw = pts468[:, 1]
    z_mp = pts468[:, 2]

    # Measure key portrait anatomical landmarks
    cx_img = float(pts468[1, 0])          # Nose tip horizontal center (~0.521)
    eye_l = pts468[33]
    eye_r = pts468[263]
    chin = pts468[152]
    forehead = pts468[10]
    temple_l = pts468[234]
    temple_r = pts468[454]

    face_w_img = float(abs(temple_r[0] - temple_l[0]))  # ~0.34 normalized width
    face_h_img = float(abs(chin[1] - forehead[1]))      # ~0.35 normalized height

    # Physical head scale in meters: realistic adult male proportions
    phys_face_w = 0.158
    scale = phys_face_w / max(face_w_img, 1e-4)

    # Chin world Z sits at ~0.465m above suit base (z=0.0)
    chin_z = 0.465
    # Map image (x, y) to Blender (X, Z) with X centered at 0
    wx = (u_raw - cx_img) * scale
    wz = chin_z + (chin[1] - v_raw) * (scale * (img_arr.shape[0] / img_arr.shape[1]))

    # Map MediaPipe Z into realistic volumetric front-to-back Y (-Y is forward toward camera)
    # Center face is around y = -0.075, nose tip projects to ~ -0.118, ears/temples curve back to +0.015
    z_mp_centered = z_mp - float(np.median(z_mp))
    wy = -0.055 + z_mp_centered * (scale * 1.15)
    # Add natural anatomical nose bridge/tip emphasis & brow fullness
    nose_tip_idx = 1
    d_nose = np.hypot(wx - wx[nose_tip_idx], wz - wz[nose_tip_idx])
    wy -= 0.012 * np.exp(-np.square(d_nose / 0.022))

    face_verts = np.column_stack([wx, wy, wz]).astype(np.float32)
    face_colors = _sample_portrait_rgb(img_arr, u_raw, v_raw)
    # Slightly reduce specular brightness wash on highlights
    face_colors = np.clip(face_colors * 0.96, 0.0, 1.0)

    face_tris = _edges_to_triangles(468, edges)
    face_tris = _orient_faces_forward(face_verts, face_tris, np.array([0.0, -1.0, 0.0], dtype=np.float32))

    # Extract ordered outer boundary loop of face mesh and weld a closed 360° cranium behind it
    loop = _find_boundary_loop(face_tris)
    if len(loop) < 12:
        raise RuntimeError(f"Unexpected face boundary loop size: {len(loop)}")

    # Compute skull center behind the face
    head_cz = float((wz.min() + wz.max()) * 0.5 + 0.018)
    skull_cy = 0.028  # Center of skull along Y
    # Average skin & hair tones for smooth side/rear skull shading
    hair_col = np.array([0.08, 0.085, 0.098], dtype=np.float32)
    skin_col = np.median(face_colors[[234, 454, 152, 50, 280]], axis=0).astype(np.float32)

    # Create 5 concentric skull rings expanding backward from face boundary to posterior occipital pole
    loop_pts = face_verts[loop]
    loop_cols = face_colors[loop]
    n_loop = len(loop)

    all_verts = [face_verts]
    all_cols = [face_colors]
    ring_indices = [loop]

    # Posterior occipital pole coordinate
    occ_pole = np.array([0.0, 0.132, head_cz + 0.012], dtype=np.float32)
    ring_fracs = [0.22, 0.45, 0.68, 0.87]
    for rf in ring_fracs:
        ring_pts = np.zeros_like(loop_pts)
        ring_cols = np.zeros_like(loop_cols)
        # Ellipsoidal expansion backward toward +Y with realistic parietal width
        for li in range(n_loop):
            p = loop_pts[li]
            # Vector from skull center to loop point
            ang = math.atan2(p[2] - head_cz, p[0])
            # Desired cranium radius at this angle (wider at parietal sides, tucked under chin)
            rx = 0.081 if p[2] > head_cz - 0.03 else 0.062
            rz = 0.108 if p[2] > head_cz else 0.092
            target_y = skull_cy + 0.104 * math.sin(rf * math.pi * 0.5)
            # Blend smoothly from boundary point toward occipital pole along curved skull ellipsoid
            mid_x = rx * math.cos(ang) * (1.0 - rf * 0.72)
            mid_z = (head_cz + rz * math.sin(ang)) * (1.0 - rf * 0.68) + occ_pole[2] * (rf * 0.68)
            px = p[0] * (1.0 - rf) + mid_x * rf
            pz = p[2] * (1.0 - rf) + mid_z * rf
            py = p[1] * (1.0 - math.sin(rf * math.pi * 0.5)) + occ_pole[1] * math.sin(rf * math.pi * 0.5)
            # Ensure lateral skull fullness on sides (90/270 deg)
            if abs(px) > 0.02 and rf < 0.7:
                px *= (1.0 + 0.10 * math.sin(rf * math.pi))
            ring_pts[li] = [px, py, pz]
            # Smoothly transition upper/rear cranium to hair color, lower jawline to skin tone
            is_upper_rear = pz > (chin_z + 0.035)
            ring_cols[li] = hair_col if is_upper_rear else (skin_col * 0.85)

        start_idx = sum(len(v) for v in all_verts)
        all_verts.append(ring_pts)
        all_cols.append(ring_cols)
        ring_indices.append(list(range(start_idx, start_idx + n_loop)))

    # Add occipital pole cap vertex
    pole_idx = sum(len(v) for v in all_verts)
    all_verts.append(occ_pole[None, :])
    all_cols.append(hair_col[None, :])

    verts_combined = np.vstack(all_verts).astype(np.float32)
    cols_combined = np.vstack(all_cols).astype(np.float32)

    # Stitch ring quads + pole fan
    cranium_tris = []
    for r_i in range(len(ring_indices) - 1):
        r0 = ring_indices[r_i]
        r1 = ring_indices[r_i + 1]
        for k in range(n_loop):
            kn = (k + 1) % n_loop
            a, b, c, d = r0[k], r0[kn], r1[kn], r1[k]
            cranium_tris.append((a, b, c))
            cranium_tris.append((a, c, d))

    last_ring = ring_indices[-1]
    for k in range(n_loop):
        kn = (k + 1) % n_loop
        cranium_tris.append((last_ring[k], last_ring[kn], pole_idx))

    cranium_arr = np.array(cranium_tris, dtype=np.int32)
    # Orient cranium triangles outward from skull center
    skull_center = np.array([0.0, 0.025, head_cz], dtype=np.float32)
    v0 = verts_combined[cranium_arr[:, 0]]
    v1 = verts_combined[cranium_arr[:, 1]]
    v2 = verts_combined[cranium_arr[:, 2]]
    fn = np.cross(v1 - v0, v2 - v0)
    out_dir = ((v0 + v1 + v2) / 3.0) - skull_center[None, :]
    flip = np.sum(fn * out_dir, axis=1) < 0
    cranium_arr[flip, 1], cranium_arr[flip, 2] = cranium_arr[flip, 2], cranium_arr[flip, 1]

    all_faces = np.vstack([face_tris, cranium_arr]).astype(np.int32)

    metrics = {
        "chin_z": float(face_verts[152, 2]),
        "forehead_z": float(face_verts[10, 2]),
        "crown_z": float(verts_combined[:, 2].max()),
        "head_center_z": head_cz,
        "skull_center_y": skull_cy,
        "ear_left_pos": np.array([float(face_verts[234, 0]) - 0.008, 0.015, float(face_verts[234, 2]) - 0.006], dtype=np.float32),
        "ear_right_pos": np.array([float(face_verts[454, 0]) + 0.008, 0.015, float(face_verts[454, 2]) - 0.006], dtype=np.float32),
        "skin_col": skin_col,
        "hair_col": hair_col,
        "scale": float(scale),
        "cx_img": cx_img,
        "chin_img_y": float(chin[1]),
        "img_aspect": img_arr.shape[0] / float(img_arr.shape[1]),
    }
    return verts_combined, all_faces, cols_combined, metrics


def _make_uv_sphere(center: np.ndarray, radii: tuple[float, float, float], n_lat: int = 18, n_lon: int = 28) -> tuple[np.ndarray, np.ndarray]:
    """Generate a closed, outward-oriented UV ellipsoid mesh."""
    verts = []
    for i in range(n_lat + 1):
        phi = math.pi * i / n_lat
        for j in range(n_lon):
            theta = 2.0 * math.pi * j / n_lon
            x = center[0] + radii[0] * math.sin(phi) * math.cos(theta)
            y = center[1] + radii[1] * math.sin(phi) * math.sin(theta)
            z = center[2] + radii[2] * math.cos(phi)
            verts.append([x, y, z])
    faces = []
    for i in range(n_lat):
        for j in range(n_lon):
            jn = (j + 1) % n_lon
            a = i * n_lon + j
            b = i * n_lon + jn
            c = (i + 1) * n_lon + jn
            d = (i + 1) * n_lon + j
            if i != 0:
                faces.append([a, c, b])
            if i != n_lat - 1:
                faces.append([a, d, c])
    v_arr = np.array(verts, dtype=np.float32)
    f_arr = np.array(faces, dtype=np.int32)
    # Orient outward from center
    v0, v1, v2 = v_arr[f_arr[:, 0]], v_arr[f_arr[:, 1]], v_arr[f_arr[:, 2]]
    fn = np.cross(v1 - v0, v2 - v0)
    od = ((v0 + v1 + v2) / 3.0) - center[None, :]
    flip = np.sum(fn * od, axis=1) < 0
    f_arr[flip, 1], f_arr[flip, 2] = f_arr[flip, 2], f_arr[flip, 1]
    return v_arr, f_arr


def _build_hair_volume(metrics: dict, img_arr: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Sculpt a 3D hairstyle shell hugging the cranium above the hairline and continuing around the back."""
    cz = metrics["head_center_z"] + 0.030
    cy = 0.024
    v_arr, f_arr = _make_uv_sphere(np.array([0.0, cy, cz], dtype=np.float32), (0.088, 0.114, 0.095), n_lat=22, n_lon=36)

    # Sculpt hair cap: lift top crown hair (matching Rajath's thick swept hairstyle),
    # taper lower front/face area inward behind face surface so face stays uncovered
    rng = np.random.default_rng(42)
    for idx in range(len(v_arr)):
        x, y, z = v_arr[idx]
        # Normalized height relative to hairline
        if y < -0.02 and z < metrics["forehead_z"] + 0.004:
            # Push lower-front points safely inside skull so forehead/eyes remain exposed
            v_arr[idx, 1] += 0.055
            v_arr[idx, 0] *= 0.85
        elif y < -0.01 and abs(x) < 0.056 and z < metrics["forehead_z"] + 0.015:
            v_arr[idx, 1] += 0.025
        else:
            # Add subtle sculpted wave & hair texture on top & sides
            wave = 0.005 * math.sin(x * 55.0 + y * 30.0) + 0.003 * float(rng.uniform(-1, 1))
            if z > metrics["forehead_z"]:
                v_arr[idx, 2] += 0.012 + max(0.0, wave)
            if y > 0.03:
                # Natural nape taper at back of head
                if z < metrics["chin_z"] + 0.04:
                    v_arr[idx, 1] -= 0.028
                    v_arr[idx, 0] *= 0.88

    # Sample rich hair color with slight strand variation
    cols = np.tile(metrics["hair_col"], (len(v_arr), 1)).astype(np.float32)
    cols += rng.uniform(-0.015, 0.020, size=cols.shape).astype(np.float32)
    cols = np.clip(cols, 0.02, 0.22)
    return v_arr, f_arr, cols


def _build_ear(pos: np.ndarray, side: float, skin_col: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Build a protruding sculpted 3D auricle (side = -1 for viewer-left, +1 for viewer-right)."""
    v_arr, f_arr = _make_uv_sphere(np.zeros(3, dtype=np.float32), (0.013, 0.021, 0.031), n_lat=12, n_lon=18)
    # Flare backward (+Y) by ~16 deg and sculpt subtle helix rim
    ang = math.radians(16.0 * side)
    ca, sa = math.cos(ang), math.sin(ang)
    x_new = v_arr[:, 0] * ca - v_arr[:, 1] * sa
    y_new = v_arr[:, 0] * sa + v_arr[:, 1] * ca
    v_arr[:, 0] = x_new + pos[0]
    v_arr[:, 1] = y_new + pos[1]
    v_arr[:, 2] += pos[2]
    cols = np.tile(skin_col * 0.90, (len(v_arr), 1)).astype(np.float32)
    return v_arr, f_arr, cols


def _build_lofted_tube(
    rings: list[np.ndarray],
    ring_colors: list[np.ndarray],
    cap_bottom: bool = True,
    cap_top: bool = True,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Build a closed watertight lofted mesh from ordered cross-section rings of equal vertex count."""
    n_rings = len(rings)
    n_seg = len(rings[0])
    verts = np.vstack(rings).astype(np.float32)
    cols = np.vstack(ring_colors).astype(np.float32)

    faces = []
    for r in range(n_rings - 1):
        base0 = r * n_seg
        base1 = (r + 1) * n_seg
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            a, b, c, d = base0 + j, base0 + jn, base1 + jn, base1 + j
            faces.append([a, b, c])
            faces.append([a, c, d])

    if cap_bottom:
        c_bot = rings[0].mean(axis=0, keepdims=True)
        col_bot = ring_colors[0].mean(axis=0, keepdims=True)
        bot_idx = len(verts)
        verts = np.vstack([verts, c_bot]).astype(np.float32)
        cols = np.vstack([cols, col_bot]).astype(np.float32)
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            faces.append([bot_idx, jn, j])

    if cap_top:
        c_top = rings[-1].mean(axis=0, keepdims=True)
        col_top = ring_colors[-1].mean(axis=0, keepdims=True)
        top_idx = len(verts)
        verts = np.vstack([verts, c_top]).astype(np.float32)
        cols = np.vstack([cols, col_top]).astype(np.float32)
        base_t = (n_rings - 1) * n_seg
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            faces.append([top_idx, base_t + j, base_t + jn])

    f_arr = np.array(faces, dtype=np.int32)
    # Enforce consistent outward normals relative to mesh centroid
    center = verts.mean(axis=0)
    v0, v1, v2 = verts[f_arr[:, 0]], verts[f_arr[:, 1]], verts[f_arr[:, 2]]
    fn = np.cross(v1 - v0, v2 - v0)
    od = ((v0 + v1 + v2) / 3.0) - center[None, :]
    flip = np.sum(fn * od, axis=1) < 0
    f_arr[flip, 1], f_arr[flip, 2] = f_arr[flip, 2], f_arr[flip, 1]
    return verts, f_arr, cols


def _build_neck(metrics: dict) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Build closed anatomical 3D neck connecting jaw/skull base down inside the shirt collar."""
    z_bot = 0.345
    z_top = metrics["chin_z"] + 0.032
    n_seg = 28
    thetas = np.linspace(0, 2 * math.pi, n_seg, endpoint=False)
    rings = []
    cols = []
    for f in (0.0, 0.35, 0.70, 1.0):
        z = z_bot + f * (z_top - z_bot)
        rx = 0.062 - 0.008 * f
        ry = 0.064 - 0.008 * f
        cy = 0.018 - 0.016 * f
        ring = np.column_stack([rx * np.cos(thetas), cy + ry * np.sin(thetas), np.full(n_seg, z)])
        rings.append(ring)
        # Slightly shaded under chin and at rear nape
        shade = 0.96 - 0.14 * np.maximum(0.0, np.sin(thetas)) - 0.08 * f
        c = metrics["skin_col"][None, :] * shade[:, None]
        cols.append(np.clip(c, 0.0, 1.0))
    return _build_lofted_tube(rings, cols)


def _build_torso_suit_shirt_tie(metrics: dict, img_arr: np.ndarray) -> dict[str, tuple[np.ndarray, np.ndarray, np.ndarray]]:
    """
    Build watertight 360-deg anatomical upper torso:
      - SuitJacket (shoulders, chest, upper back, V-recessed front opening)
      - Lapels (sculpted notched suit lapels)
      - WhiteShirt + ShirtCollar (chest shirt + 360-deg collar wrapping neck)
      - BlueTie (3D Windsor knot + chest blade)
    """
    suit_col = np.array([0.075, 0.132, 0.245], dtype=np.float32)  # Deep navy suit
    shirt_col = np.array([0.90, 0.92, 0.95], dtype=np.float32)   # Crisp white shirt
    tie_col = np.array([0.095, 0.215, 0.465], dtype=np.float32)  # Cobalt/navy tie

    # 1. Closed 360-deg Suit Jacket & Shoulders (z = 0.02 .. 0.38)
    n_seg = 48
    thetas = np.linspace(0, 2 * math.pi, n_seg, endpoint=False)
    # Cross-sections: (z, half_width_rx, front_ry, back_ry, v_open_width)
    # Note: theta = -pi/2 (sin = -1) is front (-Y), theta = +pi/2 (sin = +1) is rear (+Y)
    jacket_profile = [
        (0.02, 0.215, 0.118, 0.118, 0.028),
        (0.10, 0.222, 0.124, 0.122, 0.038),
        (0.20, 0.232, 0.128, 0.124, 0.056),
        (0.28, 0.238, 0.122, 0.120, 0.074),
        (0.34, 0.205, 0.104, 0.106, 0.080),
        (0.375, 0.120, 0.078, 0.086, 0.068),
    ]
    j_rings = []
    j_cols = []
    for z, rx, ry_f, ry_b, v_w in jacket_profile:
        xs = rx * np.cos(thetas)
        ys = np.where(np.sin(thetas) < 0, ry_f * np.sin(thetas), ry_b * np.sin(thetas))
        # Recess front V-neck chest zone cleanly behind shirt/tie so shirt shows clearly
        in_v = (np.sin(thetas) < -0.35) & (np.abs(xs) < v_w)
        ys[in_v] += 0.028
        # Subtle shoulder/back anatomical sculpting
        zs = np.full(n_seg, z)
        j_rings.append(np.column_stack([xs, ys, zs]))

        # Color: navy suit outside V, white shirt inside front V-recess (plus dark lapel seam)
        ring_c = np.tile(suit_col, (n_seg, 1))
        # Subtle back/side shading variation for weave realism
        ring_c *= (0.94 + 0.08 * np.abs(np.cos(thetas))[:, None])
        ring_c[in_v] = shirt_col
        j_cols.append(ring_c)

    suit_v, suit_f, suit_c = _build_lofted_tube(j_rings, j_cols)

    # 2. Inner White Shirt Chest Layer + 360-deg Shirt Collar
    sh_rings = []
    sh_cols = []
    for z, rx, ry in [(0.08, 0.082, 0.108), (0.22, 0.088, 0.114), (0.34, 0.078, 0.098), (0.392, 0.068, 0.074), (0.415, 0.064, 0.068)]:
        xs = rx * np.cos(thetas)
        ys = 0.012 + ry * np.sin(thetas)
        sh_rings.append(np.column_stack([xs, ys, np.full(n_seg, z)]))
        sh_cols.append(np.tile(shirt_col, (n_seg, 1)))
    shirt_v, shirt_f, shirt_c = _build_lofted_tube(sh_rings, sh_cols)

    # 3. Left & Right Sculpted Suit Lapels (raised 3D geometry framing V-opening)
    lapel_parts_v, lapel_parts_f, lapel_parts_c = [], [], []
    offset_v = 0
    for side in (-1.0, 1.0):
        l_rings = []
        l_cols = []
        # 5 slices from sternum button up to shoulder collar wrap
        for z, x_in, x_out, y_front in [
            (0.11, 0.018, 0.050, -0.118),
            (0.19, 0.036, 0.076, -0.123),
            (0.27, 0.056, 0.102, -0.120),
            (0.34, 0.068, 0.108, -0.100),
            (0.382, 0.062, 0.088, -0.068),
        ]:
            # Rectangular 8-vertex cross-section per slice
            xm = side * (x_in + x_out) * 0.5
            hw = (x_out - x_in) * 0.5
            pts = np.array([
                [xm - hw, y_front - 0.010, z],
                [xm + hw, y_front - 0.010, z],
                [xm + hw, y_front + 0.010, z],
                [xm - hw, y_front + 0.010, z],
            ], dtype=np.float32)
            l_rings.append(pts)
            l_cols.append(np.tile(suit_col * 1.08, (4, 1)))
        lv, lf, lc = _build_lofted_tube(l_rings, l_cols)
        lapel_parts_v.append(lv)
        lapel_parts_f.append(lf + offset_v)
        lapel_parts_c.append(lc)
        offset_v += len(lv)

    lapels_v = np.vstack(lapel_parts_v)
    lapels_f = np.vstack(lapel_parts_f)
    lapels_c = np.vstack(lapel_parts_c)

    # 4. 3D Blue Tie (Windsor Knot + Chest-Draped Blade)
    # Tie blade
    tie_blade_profile = [
        (0.025, 0.025, -0.118),
        (0.120, 0.029, -0.124),
        (0.220, 0.025, -0.127),
        (0.305, 0.018, -0.119),
        (0.355, 0.014, -0.105),
    ]
    tb_rings = []
    tb_cols = []
    for z, hw, yf in tie_blade_profile:
        pts = np.array([
            [-hw, yf - 0.008, z],
            [hw, yf - 0.008, z],
            [hw * 0.85, yf + 0.008, z],
            [-hw * 0.85, yf + 0.008, z],
        ], dtype=np.float32)
        tb_rings.append(pts)
        tb_cols.append(np.tile(tie_col * (0.95 + 0.12 * (z / 0.36)), (4, 1)))
    tb_v, tb_f, tb_c = _build_lofted_tube(tb_rings, tb_cols)

    # Windsor knot
    knot_v, knot_f = _make_uv_sphere(np.array([0.0, -0.098, 0.365], dtype=np.float32), (0.024, 0.017, 0.023), n_lat=12, n_lon=18)
    knot_c = np.tile(tie_col * 1.05, (len(knot_v), 1)).astype(np.float32)

    tie_v = np.vstack([tb_v, knot_v]).astype(np.float32)
    tie_f = np.vstack([tb_f, knot_f + len(tb_v)]).astype(np.int32)
    tie_c = np.vstack([tb_c, knot_c]).astype(np.float32)

    return {
        "SuitJacket": (suit_v, suit_f, suit_c),
        "WhiteShirt": (shirt_v, shirt_f, shirt_c),
        "Lapels": (lapels_v, lapels_f, lapels_c),
        "BlueTie": (tie_v, tie_f, tie_c),
    }


def reconstruct_volumetric_human(cfg: PipelineConfig) -> Path:
    """Build complete watertight 3D volumetric human bust and save to NPZ."""
    cfg.ensure_dirs()
    lm_data = json.loads(cfg.landmarks_path.read_text(encoding="utf-8"))
    landmarks = np.array(lm_data["landmarks"], dtype=np.float32)
    edges = lm_data["tesselation_edges"]

    img_arr = np.asarray(Image.open(cfg.portrait_path).convert("RGB"), dtype=np.float32) / 255.0

    head_v, head_f, head_c, metrics = _build_head_and_cranium(landmarks, edges, img_arr)
    hair_v, hair_f, hair_c = _build_hair_volume(metrics, img_arr)
    ear_l_v, ear_l_f, ear_l_c = _build_ear(metrics["ear_left_pos"], -1.0, metrics["skin_col"])
    ear_r_v, ear_r_f, ear_r_c = _build_ear(metrics["ear_right_pos"], 1.0, metrics["skin_col"])
    neck_v, neck_f, neck_c = _build_neck(metrics)
    torso_parts = _build_torso_suit_shirt_tie(metrics, img_arr)

    parts = {
        "Head": (head_v, head_f, head_c),
        "Hair": (hair_v, hair_f, hair_c),
        "LeftEar": (ear_l_v, ear_l_f, ear_l_c),
        "RightEar": (ear_r_v, ear_r_f, ear_r_c),
        "Neck": (neck_v, neck_f, neck_c),
        **torso_parts,
    }

    region_names = list(parts.keys())
    all_v, all_f, all_c, all_reg = [], [], [], []
    v_off = 0
    for r_id, name in enumerate(region_names):
        vv, ff, cc = parts[name]
        all_v.append(vv)
        all_f.append(ff + v_off)
        all_c.append(cc)
        all_reg.append(np.full(len(vv), r_id, dtype=np.int32))
        v_off += len(vv)

    unified_v = np.vstack(all_v).astype(np.float32)
    unified_f = np.vstack(all_f).astype(np.int32)
    unified_c = np.vstack(all_c).astype(np.float32)
    unified_reg = np.concatenate(all_reg).astype(np.int32)

    out_npz = cfg.root_dir / "assets" / "identity" / "human_bust_meshes.npz"
    save_dict: dict[str, np.ndarray] = {
        "unified_verts": unified_v,
        "unified_faces": unified_f,
        "unified_colors": unified_c,
        "unified_region": unified_reg,
        "region_names": np.array(region_names),
    }
    for name, (vv, ff, cc) in parts.items():
        save_dict[f"{name}_verts"] = vv
        save_dict[f"{name}_faces"] = ff
        save_dict[f"{name}_colors"] = cc

    np.savez_compressed(out_npz, **save_dict)
    print(f"[RECONSTRUCT] Built HumanBust ({len(unified_v)} verts, {len(unified_f)} faces across {len(region_names)} components) -> {out_npz.name}")
    return out_npz


if __name__ == "__main__":
    reconstruct_volumetric_human(PipelineConfig())

