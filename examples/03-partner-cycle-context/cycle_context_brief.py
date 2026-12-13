#!/usr/bin/env python3
"""03. Encrypted Partner Cycle & Recovery Context (dry-run reference pipeline).

Reads simplified synthetic summary fixtures representing locally decrypted
Vaultbeat MCP data (`get_menstrual_cycle`, `get_sleep_nights`, `get_metric`
with `partner=True`) and produces a calm, strictly observational context brief
with explicit data coverage reporting.
(Live Vaultbeat MCP read tools return compact columnar `{columns, rows}` tables.)
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
SAMPLE_DIR = BASE_DIR / "sample_data"


def build_partner_cycle_brief(sample_dir: Path = SAMPLE_DIR) -> dict[str, Any]:
    cycle = json.loads((sample_dir / "partner_cycle_response.json").read_text(encoding="utf-8"))
    recovery = json.loads((sample_dir / "partner_recovery_response.json").read_text(encoding="utf-8"))

    sleep_block = recovery["sleep_nights"]
    nights = sleep_block["nights"]
    recent_slice = nights[:2]
    earlier_slice = nights[2:]
    recent_2_avg_min = (
        round(sum(n["asleep_minutes"] for n in recent_slice) / len(recent_slice), 1)
        if recent_slice
        else None
    )
    earlier_4_avg_min = (
        round(sum(n["asleep_minutes"] for n in earlier_slice) / len(earlier_slice), 1)
        if earlier_slice
        else None
    )
    sleep_delta_min = (
        round(recent_2_avg_min - earlier_4_avg_min, 1)
        if recent_2_avg_min is not None and earlier_4_avg_min is not None
        else None
    )

    rhr = recovery["metrics_14d"]["resting_hr"]
    hrv = recovery["metrics_14d"]["hrv_sdnn"]
    rhr_delta = round(rhr["recent_3d_avg_bpm"] - rhr["baseline_avg_bpm"], 1)
    hrv_delta = round(hrv["recent_3d_avg_ms"] - hrv["baseline_avg_ms"], 1)

    days_until = int(cycle["days_until_predicted_start"])
    planning_notes = []
    if 0 <= days_until <= 3:
        planning_notes.append(
            f"Predicted next period starts in {days_until} days ({cycle['predicted_next_period_start']}); consider low-pressure evening plans and warm comfort-food options."
        )
    if sleep_delta_min is not None and sleep_delta_min <= -30:
        planning_notes.append(
            f"Last {len(recent_slice)} recorded nights averaged {recent_2_avg_min} min vs {earlier_4_avg_min} min across the prior {len(earlier_slice)} recorded nights ({sleep_delta_min:+.1f} min); keep weekend pacing flexible."
        )
    if rhr_delta >= 2.5 or hrv_delta <= -6.0:
        planning_notes.append(
            f"Recent 3-day resting HR shifted {rhr_delta:+.1f} bpm and HRV shifted {hrv_delta:+.1f} ms relative to the 14-day observed baseline."
        )

    mcp_reads = [
        {"tool": "get_menstrual_cycle", "arguments": {"limit": 90, "partner": True}},
        {"tool": "get_sleep_nights", "arguments": {"limit": 7, "partner": True}},
        {
            "tool": "get_metric",
            "arguments": {
                "series": ["resting_hr", "hrv_sdnn"],
                "days": 14,
                "partner": True,
            },
        },
    ]

    return {
        "workflow": "03-partner-cycle-context",
        "mode": "dry_run",
        "as_of_date": cycle["as_of_date"],
        "privacy_boundary": "Decrypted locally via Curve25519 + AES-256-GCM; read-only partner opt-in; cloud relay sees ciphertext only.",
        "coverage": {
            "cycle_history_cycles": cycle["coverage"]["recorded_cycles"],
            "sleep_nights_recorded": f"{sleep_block['recorded_nights']}/{sleep_block['requested_nights']}",
            "missing_sleep_dates": sleep_block["missing_dates"],
            "resting_hr_days_recorded": f"{rhr['days_with_data']}/14",
            "hrv_sdnn_days_recorded": f"{hrv['days_with_data']}/14",
        },
        "observed_summary": {
            "days_until_predicted_period": days_until,
            "predicted_next_period_start": cycle["predicted_next_period_start"],
            "recent_2_nights_sleep_avg_min": recent_2_avg_min,
            "prior_4_nights_sleep_avg_min": earlier_4_avg_min,
            "resting_hr_delta_bpm": rhr_delta,
            "hrv_sdnn_delta_ms": hrv_delta,
        },
        "planning_suggestions": planning_notes,
        "mcp_calls": mcp_reads,
    }


def main() -> None:
    print(json.dumps(build_partner_cycle_brief(), indent=2))


if __name__ == "__main__":
    main()
