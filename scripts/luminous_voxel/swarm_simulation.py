"""
3D Luminous Voxel Swarm Simulation Engine.

Simulates N (~14,000) tiny 3D voxel particles moving through real 3D perspective space
with genuine depth (from behind camera, foreground lateral flanks, overhead vault,
sub-platform core, and deep backdrop):
  - cKDTree spatial neighbor boids (separation, velocity alignment, local cohesion)
  - Tangential vortex orbital currents swirling around the bust centerline
  - Divergence-free 3D sinusoidal curl turbulence fields
  - Staggered wave scheduling (bottom-to-top + center-out) with cubic Bezier/smoothstep
    deceleration into zero-jitter final portrait coordinates
  - Luminous energy progression: bright emerald/cyan/ice-blue/cool-white micro-sparks in
    flight that smoothly settle into authentic portrait colors and settle at rest

Timeline phases (264 frames @ 12 fps = 22.0 seconds, strictly single-play):
  Phase A (0..23,   0.0-2.0s):   Initialization, grid & platform lock-on, initial particle ignition
  Phase B (24..59,  2.0-5.0s):   Swarm storm gathering & multi-angle 3D vortex convergence
  Phase C (60..125, 5.0-10.5s):  Progressive volumetric bust fabrication + laser scan plane sweep
  Phase D (126..143,10.5-12.0s): Final settling, energy damping & crisp forward-facing lock
  Phase E (144..215,12.0-18.0s): Smooth single 360-degree turntable rotation -> returns to 0 deg
  Phase F (216..263,18.0-22.0s): Forward-facing resting identity + progressive typographic reveal -> STILL
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from .config import PipelineConfig


def _curl_noise_3d(pos: np.ndarray, t: float) -> np.ndarray:
    """Analytical divergence-free 3D curl-like swirling vector field."""
    x = pos[:, 0] * 1.45
    y = pos[:, 1] * 1.45
    z = (pos[:, 2] - 0.35) * 1.45
    ph = t * 1.35
    vx = np.sin(y * 1.7 + ph) * np.cos(z * 1.3 - ph * 0.7) + 0.5 * np.cos(z * 2.4 + y * 1.1)
    vy = np.sin(z * 1.6 - ph * 0.9) * np.cos(x * 1.4 + ph * 0.5) + 0.5 * np.cos(x * 2.3 - z * 1.2)
    vz = np.sin(x * 1.5 + ph * 0.8) * np.cos(y * 1.5 - ph * 0.6) + 0.4 * np.sin(y * 2.1 + x * 1.3)
    return np.column_stack([vx, vy, vz]).astype(np.float32)


def _sample_multi_zone_origins(n: int, rng: np.random.Generator) -> np.ndarray:
    """
    Spawn particles across 6 volumetric 3D entry zones around the camera & bust stage
    so every frame exhibits foreground/midground/background parallax and true 3D depth.
    """
    origins = np.zeros((n, 3), dtype=np.float32)
    zone = rng.choice(6, size=n, p=[0.18, 0.24, 0.22, 0.14, 0.10, 0.12])

    # Zone 0: Behind/near camera wings rushing forward into viewport (huge perspective foreground pass!)
    m0 = zone == 0
    if np.any(m0):
        k = int(np.sum(m0))
        origins[m0, 0] = rng.uniform(-1.35, 1.35, k)
        origins[m0, 1] = rng.uniform(-1.85, -0.95, k)
        origins[m0, 2] = rng.uniform(-0.15, 0.95, k)

    # Zone 1: Left & right lateral wings spiraling inward
    m1 = zone == 1
    if np.any(m1):
        k = int(np.sum(m1))
        side = rng.choice([-1.0, 1.0], size=k)
        origins[m1, 0] = side * rng.uniform(0.75, 1.85, k)
        origins[m1, 1] = rng.uniform(-0.85, 0.95, k)
        origins[m1, 2] = rng.uniform(-0.10, 1.05, k)

    # Zone 2: Deep background depth field (+Y behind bust)
    m2 = zone == 2
    if np.any(m2):
        k = int(np.sum(m2))
        origins[m2, 0] = rng.uniform(-1.45, 1.45, k)
        origins[m2, 1] = rng.uniform(0.65, 2.10, k)
        origins[m2, 2] = rng.uniform(-0.05, 1.15, k)

    # Zone 3: Overhead canopy plunging through vortex core
    m3 = zone == 3
    if np.any(m3):
        k = int(np.sum(m3))
        ang = rng.uniform(0, 2 * math.pi, k)
        rad = rng.uniform(0.20, 1.15, k)
        origins[m3, 0] = rad * np.cos(ang)
        origins[m3, 1] = rad * np.sin(ang)
        origins[m3, 2] = rng.uniform(0.95, 1.65, k)

    # Zone 4: Sub-platform emitter core ascending through base ring
    m4 = zone == 4
    if np.any(m4):
        k = int(np.sum(m4))
        ang = rng.uniform(0, 2 * math.pi, k)
        rad = rng.uniform(0.18, 0.72, k)
        origins[m4, 0] = rad * np.cos(ang)
        origins[m4, 1] = rad * np.sin(ang)
        origins[m4, 2] = rng.uniform(-0.55, -0.05, k)

    # Zone 5: Orbital vortex ring around bust mid-level
    m5 = zone == 5
    if np.any(m5):
        k = int(np.sum(m5))
        ang = rng.uniform(0, 2 * math.pi, k)
        rad = rng.uniform(0.55, 1.25, k)
        origins[m5, 0] = rad * np.cos(ang)
        origins[m5, 1] = rad * np.sin(ang)
        origins[m5, 2] = rng.uniform(0.15, 0.75, k)

    return origins


def run_swarm_simulation(cfg: PipelineConfig) -> Path:
    """
    Execute deterministic 3D luminous voxel boids simulation across all 264 frames
    and persist compressed position/rotation/scale/energy/color-blend arrays.
    """
    cfg.ensure_dirs()
    vox_path = cfg.work_dir / "voxel_targets.npz"
    vdata = np.load(vox_path, allow_pickle=False)

    target_pos = vdata["pos"].astype(np.float32)
    target_col = vdata["col"].astype(np.float32)
    target_scale = vdata["scale"].astype(np.float32)
    activation = vdata["activation"].astype(np.float32)

    n = len(target_pos)
    T = cfg.total_frames  # 264
    dt = 1.0 / cfg.fps
    rng = np.random.default_rng(cfg.seed + 101)

    # Assign curated luminous energy palette in flight:
    # luminous emerald (#00FFA6), electric cyan (#00D8FF), ice blue (#7CE8FF), cool white (#E8FBFF)
    palette = np.array([
        [0.00, 1.00, 0.65],  # luminous emerald
        [0.00, 0.85, 1.00],  # electric cyan
        [0.48, 0.91, 1.00],  # ice blue
        [0.91, 0.98, 1.00],  # cool white
    ], dtype=np.float32)
    pal_idx = rng.choice(4, size=n, p=[0.32, 0.36, 0.20, 0.12])
    energy_cols = palette[pal_idx]

    # Per-particle staggered arrival timeline (in frame coordinates):
    # First batch begins launching in Phase A (frame 4..24), bulk storms & arrives in Phase B-C (24..125),
    # all particles lock cleanly by end of Phase C / start of Phase D (frame 134).
    launch_frame = 4.0 + activation * 52.0 + rng.uniform(-3.0, 3.0, size=n).astype(np.float32)
    launch_frame = np.clip(launch_frame, 2.0, 68.0)
    # Lock frame sweeps smoothly bottom-to-top from frame 62 -> 132 so sculpture grows upward during Phase C!
    lock_frame = 64.0 + activation * 68.0 + rng.uniform(-2.0, 2.0, size=n).astype(np.float32)
    lock_frame = np.clip(lock_frame, 62.0, float(cfg.lock_end - 8))  # <= frame 136 (locked well before turntable)

    origins = _sample_multi_zone_origins(n, rng)
    pos = origins.copy()
    vel = rng.normal(0.0, 0.12, size=(n, 3)).astype(np.float32)

    # Initial tangential orbital velocity around vertical axis Z
    r_xy = np.maximum(np.hypot(pos[:, 0], pos[:, 1]), 1e-3)
    tang = np.column_stack([-pos[:, 1] / r_xy, pos[:, 0] / r_xy, rng.uniform(-0.15, 0.25, size=n)]).astype(np.float32)
    vel += tang * rng.uniform(0.45, 0.95, size=(n, 1)).astype(np.float32)

    # Angular velocity & initial random Euler rotation
    rot_vec = rng.uniform(-math.pi, math.pi, size=(n, 3)).astype(np.float32)
    ang_vel = rng.uniform(-4.5, 4.5, size=(n, 3)).astype(np.float32)

    # Pre-allocate compact simulation cache arrays (float16 / uint8 where safe, or float32 ~40MB)
    # 264 frames * 14,500 * 3 float32 = ~45 MB -> write fast uncompressed/compressed NPZ
    out_pos = np.zeros((T, n, 3), dtype=np.float32)
    out_rot = np.zeros((T, n, 3), dtype=np.float32)
    out_scale = np.zeros((T, n), dtype=np.float32)
    out_emit = np.zeros((T, n), dtype=np.float32)        # 0 = zero emission, >0 = luminous glow
    out_color_mix = np.zeros((T, n), dtype=np.float32)   # 0 = luminous energy tint, 1 = authentic portrait color
    out_scan_z = np.zeros(T, dtype=np.float32)

    bust_center = np.array([0.0, 0.0, 0.34], dtype=np.float32)
    z_min, z_max = float(target_pos[:, 2].min()), float(target_pos[:, 2].max())

    # Simulate forward with substeps per frame for ultra-smooth orbital trajectories
    substeps = 2
    sub_dt = dt / substeps

    for f in range(T):
        t_sec = f * dt
        # Compute holographic laser scan plane Z height sweeping bottom -> top across Phase C (60..130)
        if f < cfg.storm_end:
            scan_z = z_min - 0.12
        elif f <= cfg.assembly_end + 8:
            p_scan = (f - cfg.storm_end) / max((cfg.assembly_end + 8) - cfg.storm_end, 1)
            scan_z = z_min - 0.05 + p_scan * (z_max - z_min + 0.14)
        else:
            scan_z = z_max + 0.25
        out_scan_z[f] = scan_z

        # Only run dynamic boids physics up through lock_end (after frame 144, all 100% locked!)
        if f <= cfg.lock_end:
            for _ in range(substeps):
                # Boids neighborhood forces via cKDTree (every substep on active unlocked subset)
                active_fly = (f >= launch_frame) & (f < lock_frame)
                if np.any(active_fly):
                    idx_fly = np.where(active_fly)[0]
                    # Sub-sample neighbor query on active flyers (ultra-fast O(M log M))
                    fly_pos = pos[idx_fly]
                    fly_vel = vel[idx_fly]
                    tree = cKDTree(fly_pos)
                    k_nbr = min(7, len(idx_fly))
                    dists, nbrs = tree.query(fly_pos, k=k_nbr)

                    # Separation (avoid crowding within 0.045m)
                    diff = fly_pos[:, None, :] - fly_pos[nbrs[:, 1:]]
                    d2 = np.sum(diff ** 2, axis=2, keepdims=True) + 1e-5
                    too_close = dists[:, 1:, None] < 0.055
                    f_sep = np.sum(np.where(too_close, diff / d2, 0.0), axis=1) * 0.035

                    # Alignment + gentle cohesion
                    mean_vel = np.mean(fly_vel[nbrs[:, 1:]], axis=1)
                    f_ali = (mean_vel - fly_vel) * 1.15
                    mean_pos = np.mean(fly_pos[nbrs[:, 1:]], axis=1)
                    f_coh = (mean_pos - fly_pos) * 0.45

                    # Vortex tangential orbit around bust centerline + curl turbulence
                    rel_c = fly_pos - bust_center[None, :]
                    rad_c = np.maximum(np.hypot(rel_c[:, 0], rel_c[:, 1]), 0.08)[:, None]
                    vortex_dir = np.column_stack([-rel_c[:, 1], rel_c[:, 0], np.zeros(len(idx_fly), dtype=np.float32)]) / rad_c
                    curl = _curl_noise_3d(fly_pos, t_sec)

                    # Progress in [0..1] from launch -> lock for smooth acceleration -> Bezier homing
                    prog = np.clip((f - launch_frame[idx_fly]) / np.maximum(lock_frame[idx_fly] - launch_frame[idx_fly], 1.0), 0.0, 1.0)
                    # Smooth homing pull grows exponentially in final 45% of flight
                    home_gain = (0.35 + 14.0 * (prog ** 2.6))[:, None]
                    swirl_gain = (1.0 - prog ** 1.8)[:, None]

                    # Seek attraction toward target coordinates
                    to_target = target_pos[idx_fly] - fly_pos
                    f_seek = to_target * home_gain
                    f_turb = (vortex_dir * 0.95 + curl * 0.55 + f_sep + f_ali + f_coh) * swirl_gain

                    acc = f_seek + f_turb
                    # Velocity damping grows smoothly near arrival so particles lock with ZERO overshoot!
                    damp = 0.92 - 0.36 * (prog ** 2.0)
                    fly_vel = fly_vel * damp[:, None] + acc * sub_dt
                    speed = np.linalg.norm(fly_vel, axis=1, keepdims=True)
                    max_spd = 2.6
                    fly_vel = np.where(speed > max_spd, fly_vel * (max_spd / np.maximum(speed, 1e-5)), fly_vel)

                    fly_pos = fly_pos + fly_vel * sub_dt

                    # Final magnetic snap blend in the last 18% before lock_frame -> airtight exact alignment
                    snap_blend = np.clip((prog - 0.80) / 0.20, 0.0, 1.0)
                    snap_s = (snap_blend * snap_blend * (3.0 - 2.0 * snap_blend))[:, None]
                    fly_pos = fly_pos * (1.0 - 0.65 * snap_s) + target_pos[idx_fly] * (0.65 * snap_s)

                    pos[idx_fly] = fly_pos
                    vel[idx_fly] = fly_vel
                    rot_vec[idx_fly] += ang_vel[idx_fly] * sub_dt * (1.0 - snap_s)

                # Particles already past lock_frame are cleanly snapped to target & zero-rotation
                locked = f >= lock_frame
                if np.any(locked):
                    pos[locked] = target_pos[locked]
                    vel[locked] = 0.0
                    rot_vec[locked] *= max(0.0, 1.0 - 0.45)

        else:
            # Phases E & F (frames 145..263): 100% of voxels strictly locked at exact target_pos, rot=0
            pos[:] = target_pos
            rot_vec[:] = 0.0

        # Compute per-particle visibility scale, color mix & emission strength at frame f
        # Before launch: tiny faint sparks slowly waking up around Phase A, growing smoothly on launch
        pre_launch = np.clip((f - (launch_frame - 6.0)) / 10.0, 0.0, 1.0)
        prog_all = np.clip((f - launch_frame) / np.maximum(lock_frame - launch_frame, 1.0), 0.0, 1.0)
        locked_all = f >= lock_frame

        # During flight: delicate glowing micro-sparks (0.28x..0.52x), expanding crisply to 1.0x locked cube
        sc_factor = np.where(
            f < launch_frame,
            0.14 * pre_launch,
            np.where(locked_all, 1.0, 0.28 + 0.42 * (prog_all ** 1.4)),
        )
        # Smooth snap expansion in the last 10% before locking
        snap_grow = np.clip((prog_all - 0.88) / 0.12, 0.0, 1.0)
        sc_factor = np.where(locked_all, 1.0, sc_factor * (1.0 - snap_grow) + 1.0 * snap_grow)
        if f < 8:
            sc_factor *= (f / 8.0)
        out_scale[f] = target_scale * sc_factor

        # Color mix: 0 = luminous cyan/emerald/white energy spark, 1 = authentic portrait PBR color
        # Transitions rapidly into authentic color across the last 25% of approach + lock settle
        cmix = np.where(locked_all, 1.0, np.clip((prog_all - 0.68) / 0.32, 0.0, 1.0))
        cmix = cmix * cmix * (3.0 - 2.0 * cmix)
        out_color_mix[f] = cmix

        # Emission strength: high glowing sparks during swarm storm -> fades smoothly during lock settle,
        # plus brief crisp holographic scan-line shimmer when scan_z passes near voxel height!
        fly_emit = np.where(f < launch_frame, 1.8 * pre_launch, np.where(locked_all, 0.0, 2.8 * (1.0 - cmix) + 0.55))
        # Post-lock exponential settle glow (frames lock_frame .. lock_frame + 10)
        post_settle = np.clip(1.0 - (f - lock_frame) / 10.0, 0.0, 1.0)
        settle_emit = np.where(locked_all, 0.95 * (post_settle ** 2), 0.0)
        # Scan beam highlight band (3.5cm thin luminous cyan sweep across assembled bust in Phase C)
        scan_band = np.exp(-np.square((pos[:, 2] - scan_z) / 0.022)) * np.where(locked_all, 1.15, 0.0)
        # By frame >= lock_end (Phase D end), emission settles completely to 0.0 so resting colors are rich & natural!
        if f >= cfg.lock_end:
            emit_total = np.zeros(n, dtype=np.float32)
        else:
            emit_total = fly_emit + settle_emit + scan_band
        out_emit[f] = emit_total

        out_pos[f] = pos
        out_rot[f] = rot_vec

    cache_path = cfg.work_dir / "swarm_cache.npz"
    np.savez(
        cache_path,
        pos=out_pos,
        rot=out_rot,
        scale=out_scale,
        emit=out_emit,
        color_mix=out_color_mix,
        target_col=target_col,
        energy_cols=energy_cols,
        scan_z=out_scan_z,
        launch_frame=launch_frame,
        lock_frame=lock_frame,
    )
    print(f"[SWARM] Simulated {T} frames x {n} luminous voxels -> {cache_path.name} ({cache_path.stat().st_size / 1e6:.1f} MB)")
    return cache_path


if __name__ == "__main__":
    run_swarm_simulation(PipelineConfig())
