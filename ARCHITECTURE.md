# RAJATH / ENGINEERING LAB — System Architecture

Automated data-collection, vector diagram generation, single-play hero synthesis, and quality-gate verification pipeline for **github.com/Rajath-nayakk**.

## Repository Structure

```text
data/engineering-lab/
  ├── repositories.json        # Live GitHub REST repository metadata & language bytes
  ├── contributions.json       # Verified GitHub contribution calendar (GraphQL / HTML fallback)
  └── project-evidence.json    # Executed test counts, live deployment URLs & verified screenshots

scripts/
  ├── generate_global_identity_hero.py # Dual-theme single-play Global Identity Hero GIFs & PNGs
scripts/engineering_lab/
  ├── collect_repositories.py  # Rate-limit-aware GitHub REST + snapshot-preserving collector
  ├── collect_contributions.py # GraphQL ContributionCalendar + public HTML fallback collector
  ├── validate_project_data.py # Schema validation & reproduced MiniRedis CLI evidence image
  ├── generate_hero.py         # Dual-theme single-play RN silicon core GIFs & PNGs
  ├── generate_projects.py     # Dual-theme flagship architecture SVGs
  ├── generate_architecture.py # Systems in Motion signal-flow GIFs & PNGs
  ├── generate_contribution_city.py # Logarithmic isometric Contribution City SVGs with month axis
  ├── generate_knowledge_graph.py   # Manifest-verified stack->repo->domain graph SVGs
  ├── generate_analytics.py    # Live engineering activity & chronological timeline SVGs
  ├── generate_readme.py       # Dual-theme README.md & ARCHITECTURE.md generator
  └── validate_profile.py      # XML, single-play GIF, asset ref, placeholder & secret checks
```
