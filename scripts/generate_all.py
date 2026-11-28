"""
Master entrypoint to generate all ENGINEER.OS profile assets cleanly.
Used both locally and in the scheduled GitHub Actions workflow.
"""

from __future__ import annotations

import sys

from common import fetch_github_data
from generate_circuit import generate_contribution_circuit, generate_engineering_circuit
from generate_identity import generate_digital_identity_card, generate_identity_reconstruction
from generate_projects import generate_project_cards, generate_project_radar
from generate_stats import (
    generate_analytics_dashboard,
    generate_system_diagnostics,
    generate_tech_architecture_strip,
    generate_timeline_and_dividers,
    generate_transmission_closing,
)
from generate_terminal import generate_hex_decoder, generate_terminal_boot


def main() -> int:
    refresh = "--refresh" in sys.argv
    dynamic_only = "--dynamic-only" in sys.argv

    print("=== ENGINEER.OS Asset Generation Pipeline ===")
    fetch_github_data(force_refresh=refresh)

    # Dynamic telemetry assets (always updated on schedule)
    generate_contribution_circuit()
    generate_analytics_dashboard()
    generate_system_diagnostics()
    generate_project_cards()
    generate_project_radar()

    if not dynamic_only:
        generate_identity_reconstruction()
        generate_digital_identity_card()
        generate_terminal_boot()
        generate_hex_decoder()
        generate_engineering_circuit()
        generate_timeline_and_dividers()
        generate_tech_architecture_strip()
        generate_transmission_closing()

    print("=== All requested assets generated successfully ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
