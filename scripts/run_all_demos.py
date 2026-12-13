#!/usr/bin/env python3
"""Run all Built-with-Vaultbeat synthetic dry-run workflows in one command."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]


def _load_module(rel_path: str, name: str):
    path = REPO_ROOT / rel_path
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run_all() -> list[dict[str, Any]]:
    m1 = _load_module("examples/01-nightly-dream-logger/dream_extract.py", "dream_extract")
    m2 = _load_module("examples/02-receipt-to-protein/ledger_protein_sync.py", "ledger_protein_sync")
    m3 = _load_module("examples/03-partner-cycle-context/cycle_context_brief.py", "cycle_context_brief")
    return [
        m1.build_dream_plan(),
        m2.build_ledger_protein_plan(),
        m3.build_partner_cycle_brief(),
    ]


def main() -> None:
    results = run_all()
    print("=" * 72)
    print("Built with Vaultbeat — Synthetic Dry-Run Sandbox (zero external deps)")
    print("=" * 72)
    for res in results:
        print(f"\n>>> {res['workflow']} ({len(res['mcp_calls'])} Vaultbeat MCP calls)")
        if "skipped_duplicates" in res:
            print(f"    Skipped duplicates: {len(res['skipped_duplicates'])}")
        if "ignored_non_food_rows" in res:
            print(f"    Ignored non-food ledger rows: {len(res['ignored_non_food_rows'])}")
        if "protein_summary" in res:
            for d, s in res["protein_summary"].items():
                print(
                    f"    Protein summary ({d}): {s['logged_protein_grams']}g / "
                    f"{s['training_day_target_grams']}g target "
                    f"(gap {s['remaining_protein_gap_grams']}g, {s['logged_kcal']} kcal)"
                )
        if "coverage" in res:
            cov = res["coverage"]
            print(
                f"    Coverage: sleep {cov['sleep_nights_recorded']}, "
                f"RHR {cov['resting_hr_days_recorded']}, "
                f"HRV {cov['hrv_sdnn_days_recorded']}, "
                f"cycles {cov['cycle_history_cycles']}"
            )
        print(json.dumps(res["mcp_calls"], indent=2))


if __name__ == "__main__":
    main()
