"""Automated verification tests for RAJATH / ENGINEERING LAB generators and quality gates."""

from __future__ import annotations

import math

from scripts.engineering_lab.generate_contribution_city import building_height, project_iso
from scripts.engineering_lab.generate_hero import ease_out_cubic, smoothstep
from scripts.engineering_lab.validate_profile import validate_all


def test_easing_bounds():
    assert ease_out_cubic(0.0) == 0.0
    assert ease_out_cubic(1.0) == 1.0
    assert smoothstep(0.0) == 0.0
    assert smoothstep(0.5) == 0.5
    assert smoothstep(1.0) == 1.0


def test_isometric_and_log_height():
    px, py = project_iso(10, 10, 0, scale=10)
    assert abs(px) < 1e-6
    assert abs(py - 100.0) < 1e-6
    assert building_height(0, 50) == 0.0
    assert abs(building_height(50, 50) - 1.0) < 1e-9
    assert 0.0 < building_height(5, 50) < building_height(25, 50)


def test_profile_quality_gates():
    res = validate_all()
    assert res["svg_count"] >= 14
    assert res["readme_asset_refs"] >= 12
    assert res["hero_dark_kb"] <= 2048
    assert res["hero_light_kb"] <= 2048
