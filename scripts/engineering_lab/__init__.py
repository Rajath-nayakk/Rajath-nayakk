"""RAJATH / ENGINEERING LAB — Shared Paths, Design Tokens & Schema Constants."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

USERNAME = "Rajath-nayakk"
PROFILE_NAME = "Rajath Nayak"
ROOT_DIR = Path(__file__).resolve().parent.parent.parent

DATA_DIR = ROOT_DIR / "data" / "engineering-lab"
LAB_ASSETS = ROOT_DIR / "assets" / "engineering-lab"
HERO_DIR = LAB_ASSETS / "hero"
PROJECTS_DIR = LAB_ASSETS / "projects"
ARCH_DIR = LAB_ASSETS / "architecture"
CONTRIB_DIR = LAB_ASSETS / "contributions"
KNOWLEDGE_DIR = LAB_ASSETS / "knowledge"
ANALYTICS_DIR = LAB_ASSETS / "analytics"
PREVIEWS_DIR = LAB_ASSETS / "previews"

TESTS_DIR = ROOT_DIR / "tests"

# Design System Palette (Sections 04 & 05)
DARK = {
    "canvas": "#0A0D12",
    "surface": "#10151C",
    "secondary": "#151C24",
    "border": "#28323D",
    "text_primary": "#F0F4F8",
    "text_secondary": "#A0ACBA",
    "text_muted": "#758292",
    "accent_teal": "#5EEAD4",
    "accent_blue": "#60A5FA",
}

LIGHT = {
    "canvas": "#F6F8FA",
    "surface": "#FFFFFF",
    "secondary": "#F0F3F6",
    "border": "#D0D7DE",
    "text_primary": "#17212B",
    "text_secondary": "#475569",
    "text_muted": "#64748B",
    "accent_teal": "#0F766E",
    "accent_blue": "#2563EB",
}


def ensure_lab_dirs() -> None:
    """Ensure all Engineering Lab data and asset directories exist."""
    for d in (
        DATA_DIR,
        HERO_DIR,
        PROJECTS_DIR,
        ARCH_DIR,
        CONTRIB_DIR,
        KNOWLEDGE_DIR,
        ANALYTICS_DIR,
        PREVIEWS_DIR,
        TESTS_DIR,
    ):
        d.mkdir(parents=True, exist_ok=True)
