"""
Turntable Controller for Phase E (360-degree full sculptural inspection).

Executes an exact, smooth-eased 0.0 -> 2*pi radian (360.0-degree) Z-axis rotation
on HumanBustRotationRoot strictly across frames [lock_end, rotate_end] (frames 144..216),
returning cleanly to 0.0 deg (forward-facing) before Phase F and remaining completely
static thereafter.
"""

from __future__ import annotations

import math


def turntable_angle_rad(frame: int, lock_end: int = 144, rotate_end: int = 216) -> float:
    """Return exact Z-axis turntable angle in radians for any animation frame."""
    if frame <= lock_end:
        return 0.0
    if frame >= rotate_end:
        return 2.0 * math.pi  # Identical orientation to 0.0 rad (forward facing)
    u = (frame - lock_end) / float(rotate_end - lock_end)
    # Smooth quintic ease-in-out for cinematic momentum and gentle lock-stop
    eased = u * u * u * (u * (u * 6.0 - 15.0) + 10.0)
    return 2.0 * math.pi * eased


def rotation_degrees_display(frame: int, lock_end: int = 144, rotate_end: int = 216) -> float:
    """Human-readable rotation telemetry angle in [0.0, 360.0]."""
    return math.degrees(turntable_angle_rad(frame, lock_end=lock_end, rotate_end=rotate_end))
