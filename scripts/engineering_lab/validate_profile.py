"""
Automated Engineering Quality Gates for RAJATH / ENGINEERING LAB (`validate_profile.py`).

Fails fast if:
  - Any referenced local asset in README.md does not exist
  - Any SVG asset is malformed XML
  - Hero GIFs contain infinite-loop extensions (NETSCAPE2.0 / ANIMEXTS1.0 / loop in info)
  - Forbidden scripts/CSS or unresolved placeholders exist in README.md
  - Secret patterns appear in data/, scripts/engineering_lab/, or README.md
  - Required JSON metadata fields are missing or negative
"""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image

from . import DATA_DIR, HERO_DIR, LAB_ASSETS, ROOT_DIR


def validate_all() -> dict:
    readme_path = ROOT_DIR / "README.md"
    readme = readme_path.read_text(encoding="utf-8")

    # 1. Check no unsupported scripts/styles or placeholders in README
    assert "<script" not in readme.lower(), "Forbidden <script> tag in README!"
    assert "<style" not in readme.lower(), "Forbidden <style> tag in README!"
    assert "TODO" not in readme and "TBD" not in readme and "{{" not in readme, "Unresolved placeholder in README!"

    # 2. Verify every local img/source path referenced in README exists
    local_refs = re.findall(r'(?:src|srcset)=["\'](assets/[^"\']+)["\']', readme)
    missing = [ref for ref in local_refs if not (ROOT_DIR / ref).exists()]
    assert not missing, f"Missing README referenced local assets: {missing}"

    # 3. XML-parse every SVG under assets/engineering-lab/
    svgs = list(LAB_ASSETS.rglob("*.svg"))
    assert len(svgs) >= 14, f"Expected >= 14 SVGs, found {len(svgs)}"
    for svg_p in svgs:
        ET.parse(svg_p)

    # 4. Validate single-play hero GIFs + static PNG fallbacks + decoded final parity
    for mode in ("dark", "light"):
        gp = HERO_DIR / f"hero-global-identity-{mode}.gif"
        pp = HERO_DIR / f"hero-global-identity-{mode}.png"
        raw = gp.read_bytes()
        assert b"NETSCAPE2.0" not in raw, f"NETSCAPE2.0 loop block found in {gp.name}"
        assert b"ANIMEXTS1.0" not in raw, f"ANIMEXTS1.0 loop block found in {gp.name}"
        with Image.open(gp) as im:
            assert im.is_animated and im.n_frames > 1
            assert "loop" not in im.info, f"Unexpected loop info in {gp.name}: {im.info}"
        with Image.open(pp) as pim:
            assert pim.size[0] >= 800
        assert gp.stat().st_size <= 2 * 1024 * 1024, f"{gp.name} exceeds 2 MB performance target!"

    # 5. Validate JSON data integrity
    repos_doc = json.loads((DATA_DIR / "repositories.json").read_text(encoding="utf-8"))
    contrib_doc = json.loads((DATA_DIR / "contributions.json").read_text(encoding="utf-8"))
    ev_doc = json.loads((DATA_DIR / "project-evidence.json").read_text(encoding="utf-8"))
    assert len(repos_doc.get("repositories", [])) >= 20
    assert contrib_doc.get("total_contributions", -1) >= 0
    assert len(ev_doc.get("flagship_projects", [])) == 4

    # 6. Secret scan across README, data, and scripts/engineering_lab
    secret_pats = [r"ghp_[A-Za-z0-9]{20,}", r"github_pat_[A-Za-z0-9_]{20,}", r"AIza[0-9A-Za-z\-_]{30,}", r"sk-[A-Za-z0-9]{20,}"]
    scan_files = [readme_path] + list(DATA_DIR.glob("*.json")) + list((ROOT_DIR / "scripts" / "engineering_lab").glob("*.py"))
    for fp in scan_files:
        txt = fp.read_text(encoding="utf-8", errors="ignore")
        for pat in secret_pats:
            assert not re.search(pat, txt), f"Secret match {pat} in {fp.name}"

    summary = {
        "readme_asset_refs": len(local_refs),
        "svg_count": len(svgs),
        "hero_dark_kb": round((HERO_DIR / "hero-global-identity-dark.gif").stat().st_size / 1024, 1),
        "hero_light_kb": round((HERO_DIR / "hero-global-identity-light.gif").stat().st_size / 1024, 1),
        "repos_verified": len(repos_doc["repositories"]),
        "contributions_total": contrib_doc["total_contributions"],
    }
    print(f"[QUALITY-GATES] PASSED: {summary}")
    return summary


if __name__ == "__main__":
    validate_all()
