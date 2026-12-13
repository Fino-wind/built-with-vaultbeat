#!/usr/bin/env python3
"""01. Nightly Dream Health Logger (dry-run reference pipeline).

Reads synthetic local AI chat transcripts + a daily message digest, compares
against existing Vaultbeat state for idempotency, and builds exact Vaultbeat
MCP 0.9.4 write tool calls using Python standard library only.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
SAMPLE_DIR = BASE_DIR / "sample_data"

EXERCISE_SET_RE = re.compile(r"(\d+(?:\.\d+)?)\s*kg\s*x\s*(\d+)", re.IGNORECASE)
PROTEIN_RE = re.compile(r"(\d+)\s*g\s*protein", re.IGNORECASE)
KCAL_RE = re.compile(r"(\d+)\s*kcal", re.IGNORECASE)
MSG_TS_RE = re.compile(r"^\[(\d{4}-\d{2}-\d{2})\s+(\d{2}:\d{2})\s+([+-]\d{2}:\d{2})\]")


def load_inputs(sample_dir: Path = SAMPLE_DIR) -> tuple[list[dict[str, Any]], list[str], dict[str, Any]]:
    chat_path = sample_dir / "ai_chat_2026-12-10.jsonl"
    msg_path = sample_dir / "messages_2026-12-10.txt"
    state_path = sample_dir / "existing_vaultbeat_state.json"

    chats = [
        json.loads(line)
        for line in chat_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    messages = [
        line.strip()
        for line in msg_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    existing_state = json.loads(state_path.read_text(encoding="utf-8"))
    return chats, messages, existing_state


def _extract_macros(text: str) -> dict[str, float]:
    out: dict[str, float] = {}
    if pm := PROTEIN_RE.search(text):
        out["proteinGrams"] = float(pm.group(1))
    if km := KCAL_RE.search(text):
        out["kcal"] = float(km.group(1))
    return out


def build_dream_plan(sample_dir: Path = SAMPLE_DIR) -> dict[str, Any]:
    """Generate an idempotent list of Vaultbeat MCP calls from daily logs."""
    chats, messages, state = load_inputs(sample_dir)
    date = state["date"]
    existing_foods = {item["food"].strip().lower() for item in state.get("existing_food_items", [])}
    open_symptoms = {s["symptom_type"]: s for s in state.get("open_symptoms", []) if not s.get("end_at")}
    existing_exercises = {e.strip().lower() for e in state.get("existing_exercises", [])}

    mcp_calls: list[dict[str, Any]] = []
    skipped: list[str] = []
    meals_to_append: list[dict[str, Any]] = []
    exercises_to_append: list[dict[str, Any]] = []
    summary_facts: list[str] = []
    staged_symptoms: dict[str, dict[str, Any]] = {}

    # 1. Scan AI chat turns (user messages only)
    for turn in chats:
        if turn.get("role") != "user":
            continue
        text = turn["text"]
        low = text.lower()
        ts = turn["timestamp"]
        time_hhmm = ts[11:16]

        # Food mentions
        if "greek yogurt cup" in low:
            if "greek yogurt cup" in existing_foods:
                skipped.append("food: 'Greek yogurt cup' already logged in Vaultbeat")
            else:
                meals_to_append.append({
                    "name": "breakfast",
                    "timeOfDay": time_hhmm,
                    "items": [{"food": "Greek yogurt cup", "portion": "1 cup"}],
                })

        if "grilled chicken rice bowl" in low:
            if "grilled chicken rice bowl" in existing_foods:
                skipped.append("food: 'Grilled chicken rice bowl' already logged")
            else:
                item: dict[str, Any] = {
                    "food": "Grilled chicken rice bowl",
                    "portion": "1 bowl",
                    **_extract_macros(text),
                }
                meals_to_append.append({"name": "lunch", "timeOfDay": time_hhmm, "items": [item]})

        if "whey isolate shake" in low:
            if "whey isolate shake" in existing_foods:
                skipped.append("food: 'Whey isolate shake' already logged")
            else:
                item = {
                    "food": "Whey isolate shake",
                    "portion": "1 scoop",
                    **_extract_macros(text),
                }
                meals_to_append.append({"name": "snack", "timeOfDay": time_hhmm, "items": [item]})

        # Strength sets
        if "incline dumbbell press" in low:
            for ex_name, segment in [
                ("Incline Dumbbell Press", text.split("Lat Pulldown")[0]),
                ("Lat Pulldown", text.split("Lat Pulldown")[1] if "Lat Pulldown" in text else ""),
            ]:
                if not segment or ex_name.lower() in existing_exercises:
                    continue
                sets = [
                    {"weightKg": float(w), "reps": int(r)}
                    for w, r in EXERCISE_SET_RE.findall(segment)
                ]
                if sets:
                    exercises_to_append.append({"name": ex_name, "sets": sets})

        # Symptoms (idempotent against already-open episodes)
        if "headache" in low:
            if "headache" in open_symptoms:
                skipped.append(
                    f"symptom: open 'headache' ({open_symptoms['headache']['entry_id']}) already recorded; skipping duplicate log_symptom"
                )
            else:
                call = {
                    "tool": "log_symptom",
                    "arguments": {
                        "symptom_type": "headache",
                        "severity": "mild",
                        "onset_at": ts,
                        "triggers": ["dehydration"],
                        "note": "Reported mild headache during afternoon work session.",
                    },
                }
                mcp_calls.append(call)
                staged_symptoms["headache"] = call

        # State of Mind entries (strictly Apple Health labels & associations)
        if "drained" in low and "stressed" in low:
            mcp_calls.append({
                "tool": "log_state_of_mind",
                "arguments": {
                    "valence": -0.35,
                    "labels": ["drained", "stressed"],
                    "associations": ["work"],
                    "kind": "momentaryEmotion",
                    "logged_at": ts,
                    "note": "Afternoon dip after three hours of debugging.",
                },
            })
        if "calm" in low and "relieved" in low:
            mcp_calls.append({
                "tool": "log_state_of_mind",
                "arguments": {
                    "valence": 0.6,
                    "labels": ["calm", "relieved"],
                    "associations": ["work", "fitness"],
                    "kind": "momentaryEmotion",
                    "logged_at": ts,
                    "note": "Post-workout calm after shipping release.",
                },
            })

    # 2. Scan local message digest (symptom resolution + dinner)
    for line in messages:
        low = line.lower()
        ts_match = MSG_TS_RE.match(line)
        msg_iso = (
            f"{ts_match.group(1)}T{ts_match.group(2)}:00{ts_match.group(3)}"
            if ts_match
            else f"{date}T17:10:00-05:00"
        )
        msg_hhmm = ts_match.group(2) if ts_match else "19:20"

        if "headache finally cleared" in low:
            if "headache" in open_symptoms:
                entry_id = open_symptoms["headache"]["entry_id"]
                mcp_calls.append({
                    "tool": "update_symptom",
                    "arguments": {
                        "entry_id": entry_id,
                        "end_at": msg_iso,
                        "note": "Cleared after hydrating and walking outside.",
                    },
                })
                summary_facts.append(f"Afternoon mild headache resolved at {msg_hhmm} after hydrating.")
            elif "headache" in staged_symptoms:
                staged_symptoms["headache"]["arguments"]["end_at"] = msg_iso
                summary_facts.append(f"Afternoon mild headache resolved at {msg_hhmm} after hydrating.")

        if "salmon avocado bowl" in low:
            if "salmon avocado bowl" in existing_foods:
                skipped.append("food: 'Salmon avocado bowl' already logged")
            else:
                meals_to_append.append({
                    "name": "dinner",
                    "timeOfDay": msg_hhmm,
                    "items": [
                        {
                            "food": "Salmon avocado bowl",
                            "portion": "1 bowl",
                            **_extract_macros(line),
                        }
                    ],
                })

    # 3. Emit safe append calls for meals, strength, and note
    if meals_to_append:
        mcp_calls.append({
            "tool": "log_food_append",
            "arguments": {
                "date": date,
                "meals": meals_to_append,
                "compact": True,
            },
        })
        total_p = sum(
            item.get("proteinGrams", 0)
            for meal in meals_to_append
            for item in meal["items"]
        )
        summary_facts.append(f"Appended {len(meals_to_append)} meals ({int(total_p)}g protein).")

    if exercises_to_append:
        mcp_calls.append({
            "tool": "log_strength_append",
            "arguments": {
                "date": date,
                "exercises": exercises_to_append,
            },
        })
        summary_facts.append(f"Logged {len(exercises_to_append)} upper-body exercises.")

    if summary_facts:
        mcp_calls.append({
            "tool": "log_note_append",
            "arguments": {
                "date": date,
                "kind": "general",
                "text": "Nightly dream consolidation: " + " ".join(summary_facts),
            },
        })

    return {
        "workflow": "01-nightly-dream-logger",
        "date": date,
        "mode": "dry_run",
        "skipped_duplicates": skipped,
        "mcp_calls": mcp_calls,
    }


def main() -> None:
    plan = build_dream_plan()
    print(json.dumps(plan, indent=2))


if __name__ == "__main__":
    main()
