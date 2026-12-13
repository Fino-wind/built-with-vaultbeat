#!/usr/bin/env python3
"""02. Receipt-to-Protein Nutrition Bridge (dry-run reference pipeline).

Reads a generic spending ledger CSV, filters out non-food rows, maps meals and
protein supplements to structured macros, emits an exact Vaultbeat MCP
`log_food_batch(mode="append", compact=True)` call, and computes the remaining
protein gap on a lifting day.
"""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
SAMPLE_DIR = BASE_DIR / "sample_data"
NUTRITION_CATEGORIES = frozenset({"food", "dining", "supplement", "groceries"})
DEFAULT_TRAINING_DAY_PROTEIN_TARGET_G = 140.0


def build_ledger_protein_plan(
    sample_dir: Path = SAMPLE_DIR,
    training_day_target_g: float = DEFAULT_TRAINING_DAY_PROTEIN_TARGET_G,
) -> dict[str, Any]:
    ledger_path = sample_dir / "ledger_2026-12-10.csv"
    rules_path = sample_dir / "food_macro_rules.json"
    rules: dict[str, dict[str, Any]] = json.loads(rules_path.read_text(encoding="utf-8"))

    by_date_meals: dict[str, list[dict[str, Any]]] = defaultdict(list)
    ignored_rows: list[dict[str, str]] = []
    missing_macro_items: list[str] = []
    totals_by_date: dict[str, dict[str, float]] = defaultdict(
        lambda: {"kcal": 0.0, "proteinGrams": 0.0, "spendUsd": 0.0}
    )

    with ledger_path.open("r", encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            cat = row["category"].strip().lower()
            if cat not in NUTRITION_CATEGORIES:
                ignored_rows.append({
                    "item": row["item"],
                    "category": row["category"],
                    "reason": "non-nutrition expense",
                })
                continue

            item_name = row["item"].strip()
            rule = rules.get(item_name.lower())
            date = row["date"].strip()
            time_hhmm = row["time"].strip()

            food_item: dict[str, Any] = {
                "food": item_name,
                "note": f"Imported from ledger ({row['merchant'].strip()}, ${row['amount_usd'].strip()})",
            }
            meal_name = "snack"
            if rule:
                meal_name = rule["meal"]
                food_item["portion"] = rule["portion"]
                food_item["kcal"] = float(rule["kcal"])
                food_item["proteinGrams"] = float(rule["proteinGrams"])
                food_item["carbGrams"] = float(rule["carbGrams"])
                food_item["fatGrams"] = float(rule["fatGrams"])
                totals_by_date[date]["kcal"] += float(rule["kcal"])
                totals_by_date[date]["proteinGrams"] += float(rule["proteinGrams"])
            else:
                missing_macro_items.append(item_name)
            totals_by_date[date]["spendUsd"] += float(row["amount_usd"])

            by_date_meals[date].append({
                "name": meal_name,
                "timeOfDay": time_hhmm,
                "items": [food_item],
            })

    batch_entries = [
        {"date": date, "meals": meals}
        for date, meals in sorted(by_date_meals.items())
    ]

    protein_gap_report = {}
    for date, stats in sorted(totals_by_date.items()):
        logged_p = round(stats["proteinGrams"], 1)
        gap = round(max(0.0, training_day_target_g - logged_p), 1)
        protein_gap_report[date] = {
            "logged_protein_grams": logged_p,
            "logged_kcal": round(stats["kcal"], 1),
            "food_spend_usd": round(stats["spendUsd"], 2),
            "training_day_target_grams": training_day_target_g,
            "remaining_protein_gap_grams": gap,
            "status": "target_met" if gap == 0 else "below_target",
        }

    dates = sorted(by_date_meals.keys())
    mcp_calls: list[dict[str, Any]] = []
    if dates:
        mcp_calls.append({
            "tool": "get_food_log",
            "arguments": {"since": dates[0], "until": dates[-1], "compact": True},
        })
    mcp_calls.extend([
        {
            "tool": "get_strength_log",
            "arguments": {"limit_days": 2},
        },
        {
            "tool": "log_food_batch",
            "arguments": {
                "entries": batch_entries,
                "mode": "append",
                "compact": True,
            },
        },
    ])

    return {
        "workflow": "02-receipt-to-protein",
        "mode": "dry_run",
        "ignored_non_food_rows": ignored_rows,
        "items_missing_macros": missing_macro_items,
        "protein_summary": protein_gap_report,
        "mcp_calls": mcp_calls,
    }


def main() -> None:
    print(json.dumps(build_ledger_protein_plan(), indent=2))


if __name__ == "__main__":
    main()
