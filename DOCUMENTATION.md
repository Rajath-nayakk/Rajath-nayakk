# ENGINEER.OS — Architecture & Asset Pipeline Documentation

This repository powers the GitHub profile README for **Rajath Nayak** (`@Rajath-nayakk`), engineered as **ENGINEER.OS** while preserving 100% of the original `README.md` (backed up at `backup/original-README.md`).

## Directory Layout

```text
Rajath-nayakk/
├── README.md                                  # Integrated ENGINEER.OS + preserved original profile
├── backup/
│   └── original-README.md                     # Exact backup of original README.md
├── assets/
│   ├── animations/
│   │   ├── identity-fabrication-3d.gif        # 16s Blender 3D voxel fabrication of real portrait
│   │   ├── identity-fabrication-3d-static.png # Static PNG fallback for 3D fabrication hero
│   │   ├── identity-reconstruction.gif        # V1 pixel-block reconstruction archive
│   │   ├── terminal-boot.gif                  # Developer shell boot & telemetry sequence
│   │   ├── engineering-circuit.gif            # Symmetrical 11-domain processor architecture
│   │   ├── contribution-circuit.gif           # Real GitHub contribution PCB visualization
│   │   ├── tech-architecture-strip.gif        # Categorized technology stack bus
│   │   ├── hex-decoder.gif                    # Hexadecimal-to-ASCII identity decoder
│   │   └── transmission.gif                   # Closing transmission banner
│   ├── banners/
│   │   ├── identity-reconstruction-static.png # Static PNG fallback for hero animation
│   │   ├── engineering-timeline.svg           # Academic & engineering timeline
│   │   └── section-divider-circuit.svg        # Animated PCB section divider
│   ├── identity/
│   │   ├── professional-portrait.jpg          # Studio portrait source for 3D voxel fabrication
│   │   ├── identity_fabrication_3d.blend      # Editable Blender 5.2 3D fabrication scene
│   │   ├── avatar-original.png                # Downloaded GitHub avatar (460x460)
│   │   ├── digital-identity-card.gif          # Animated engineering credential card
│   │   └── digital-identity-card-static.png   # Static PNG fallback for identity card
│   ├── projects/
│   │   └── project-*.svg                      # 8 custom ENGINEER.OS project cards
│   └── stats/
│       ├── analytics-dashboard.svg            # Live GitHub developer analytics
│       ├── system-diagnostics.svg             # Simulated diagnostics & [RN] silicon core
│       ├── project-radar.svg                  # Verified repository domain radar
│       └── github-data.json                   # Cached verified GitHub telemetry
├── scripts/
│   ├── common.py                              # Palette, font loader, GIF optimizer, GitHub fetcher
│   ├── generate_identity.py                   # V1 reconstruction & digital identity card
│   ├── generate_identity_3d.py                # V2 Blender 3D voxel fabrication orchestrator
│   ├── blender_scene_3d.py                    # Blender 5.2 Geometry Nodes & EEVEE 3D scene
│   ├── generate_terminal.py                   # Developer terminal & hex decoder GIFs
│   ├── generate_circuit.py                    # Ecosystem PCB & contribution circuit board
│   ├── generate_projects.py                   # Verified project SVG cards & radar chart
│   ├── generate_stats.py                      # Analytics dashboard, diagnostics, timeline, closing
│   └── generate_all.py                        # Master orchestrator
├── .github/
│   └── workflows/
│       └── update-profile.yml                 # Scheduled daily telemetry refresh workflow
├── requirements.txt
└── DOCUMENTATION.md
```

## Design System (`#070B10` Dark Technical Workstation)

- **Primary Canvas:** `#070B10`
- **Secondary Surface:** `#0D141C`
- **Elevated Surface:** `#101924`
- **Emerald Accent:** `#39FF88`
- **Cyan Accent:** `#38BDF8`
- **Primary Text:** `#E6EDF3`
- **Secondary Text:** `#8B949E`
- **Borders & Grid:** `#24323D` / `#101A24`

## Regenerating Assets Locally

```bash
pip install -r requirements.txt
python scripts/generate_all.py --refresh
```

To regenerate only the live GitHub telemetry assets (used by GitHub Actions):

```bash
python scripts/generate_all.py --refresh --dynamic-only
```

## GitHub Actions Automation

`.github/workflows/update-profile.yml` runs daily at `02:30 UTC` (and via `workflow_dispatch`) with minimal `contents: write` permissions, using the built-in `GITHUB_TOKEN` without exposing credentials.
