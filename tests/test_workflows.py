"""Schema, idempotency, and privacy tests for Built with Vaultbeat examples."""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

# Published Vaultbeat MCP 0.9.4 tool parameter contract (strict PyPI 0.9.4 schema).
ALLOWED_TOOLS: dict[str, set[str]] = {
    "get_symptoms": {"limit", "partner", "fresh"},
    "get_food_log": {"limit", "limit_days", "fresh", "since", "until", "compact"},
    "get_strength_log": {"limit", "limit_days", "fresh"},
    "get_state_of_mind": {"limit", "since", "until", "partner", "fresh"},
    "get_menstrual_cycle": {"limit", "partner", "fresh"},
    "get_sleep_nights": {"limit", "since", "partner", "fresh"},
    "get_metric": {"series", "days", "aggregation", "granularity", "partner", "fresh", "since", "until"},
    "log_symptom": {
        "symptom_type", "severity", "onset_at", "end_at", "date",
        "display_name", "body_location", "triggers", "note",
    },
    "update_symptom": {
        "entry_id", "severity", "end_at", "onset_at", "date",
        "symptom_type", "display_name", "body_location", "triggers", "note",
    },
    "log_state_of_mind": {
        "valence", "labels", "associations", "kind", "logged_at", "date", "note",
    },
    "log_strength_append": {"date", "exercises"},
    "log_food_append": {"date", "meals", "compact"},
    "log_food_batch": {"entries", "mode", "compact"},
    "log_note_append": {"text", "kind", "date", "partner"},
}

APPLE_STATE_OF_MIND_LABELS = {
    "amazed", "amused", "angry", "annoyed", "anxious", "ashamed", "brave", "calm",
    "confident", "content", "disappointed", "discouraged", "disgusted", "drained",
    "embarrassed", "excited", "frustrated", "grateful", "guilty", "happy", "hopeful",
    "hopeless", "indifferent", "irritated", "jealous", "joyful", "lonely", "overwhelmed",
    "passionate", "peaceful", "proud", "relieved", "sad", "satisfied", "scared",
    "stressed", "surprised", "worried",
}

APPLE_STATE_OF_MIND_ASSOCIATIONS = {
    "community", "current_events", "currentEvents", "dating", "education", "family", "fitness",
    "friends", "health", "hobbies", "identity", "money", "partner", "self_care", "selfCare",
    "spirituality", "tasks", "travel", "weather", "work",
}

VALID_SERIES = {
    "sleep_minutes", "resting_hr", "hrv_sdnn", "steps", "active_energy",
    "weight_kg", "water_liters", "wrist_temp", "vo2max",
}


def _load(rel: str, name: str):
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / rel)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _assert_mcp_calls_valid(calls: list[dict]) -> None:
    assert len(calls) > 0
    for call in calls:
        tool = call["tool"]
        args = call["arguments"]
        assert tool in ALLOWED_TOOLS, f"Unexpected or unpublished tool: {tool}"
        unknown = set(args.keys()) - ALLOWED_TOOLS[tool]
        assert not unknown, f"{tool} got unknown params: {unknown}"

        if tool == "log_state_of_mind":
            assert -1.0 <= args["valence"] <= 1.0
            for lbl in args.get("labels", []):
                assert lbl in APPLE_STATE_OF_MIND_LABELS, f"Invalid label: {lbl}"
            for assoc in args.get("associations", []):
                assert assoc in APPLE_STATE_OF_MIND_ASSOCIATIONS, f"Invalid association: {assoc}"

        if tool == "log_symptom":
            assert args.get("severity", "unspecified") in {"mild", "moderate", "severe", "unspecified"}

        if tool == "get_metric":
            series = args["series"]
            series_list = [series] if isinstance(series, str) else series
            for s in series_list:
                assert s in VALID_SERIES, f"Invalid metric series: {s}"


def test_nightly_dream_logger_idempotency_and_schema() -> None:
    mod = _load("examples/01-nightly-dream-logger/dream_extract.py", "dream_extract")
    plan = mod.build_dream_plan()
    _assert_mcp_calls_valid(plan["mcp_calls"])

    tools_called = [c["tool"] for c in plan["mcp_calls"]]
    # Existing open headache must be updated, not re-created
    assert "update_symptom" in tools_called
    assert "log_symptom" not in tools_called
    assert any("Greek yogurt cup" in s for s in plan["skipped_duplicates"])
    assert "log_state_of_mind" in tools_called
    assert "log_strength_append" in tools_called
    assert "log_food_append" in tools_called
    assert "log_note_append" in tools_called

    # Ensure already-logged breakfast item was not duplicated into log_food_append
    food_call = next(c for c in plan["mcp_calls"] if c["tool"] == "log_food_append")
    logged_names = {
        item["food"].lower()
        for meal in food_call["arguments"]["meals"]
        for item in meal["items"]
    }
    assert "greek yogurt cup" not in logged_names
    assert "grilled chicken rice bowl" in logged_names
    assert "salmon avocado bowl" in logged_names


def test_receipt_to_protein_filtering_and_math() -> None:
    mod = _load("examples/02-receipt-to-protein/ledger_protein_sync.py", "ledger_protein_sync")
    plan = mod.build_ledger_protein_plan()
    _assert_mcp_calls_valid(plan["mcp_calls"])

    ignored = {row["item"] for row in plan["ignored_non_food_rows"]}
    assert "Subway Fare" in ignored
    assert "USB-C Cable" in ignored

    day = plan["protein_summary"]["2026-12-10"]
    assert day["logged_protein_grams"] == 132.0
    assert day["logged_kcal"] == 1640.0
    assert day["remaining_protein_gap_grams"] == 8.0
    assert day["status"] == "below_target"


def test_partner_cycle_context_coverage_and_readonly() -> None:
    mod = _load("examples/03-partner-cycle-context/cycle_context_brief.py", "cycle_context_brief")
    brief = mod.build_partner_cycle_brief()
    _assert_mcp_calls_valid(brief["mcp_calls"])

    # Strictly read-only across partner boundary
    for call in brief["mcp_calls"]:
        assert call["tool"].startswith("get_")
        assert call["arguments"].get("partner") is True

    assert brief["coverage"]["sleep_nights_recorded"] == "6/7"
    assert brief["coverage"]["missing_sleep_dates"] == ["2026-12-06"]
    assert brief["observed_summary"]["days_until_predicted_period"] == 2
    assert len(brief["planning_suggestions"]) >= 2


def test_run_all_demos_runner() -> None:
    runner = _load("scripts/run_all_demos.py", "run_all_demos")
    results = runner.run_all()
    assert len(results) == 3
    for res in results:
        _assert_mcp_calls_valid(res["mcp_calls"])


BINARY_ASSET_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".ico"}


def test_public_repo_sanitized_no_cjk_or_secrets() -> None:
    cjk_re = re.compile(r"[\u4e00-\u9fff]")
    pem_marker = "BEGIN " + "PRIVATE KEY"
    secret_re = re.compile(rf"(sk-[A-Za-z0-9]{{20,}}|ghp_[A-Za-z0-9]{{20,}}|{pem_marker})")
    skip_dirs = {".git", "__pycache__", ".pytest_cache", ".venv"}
    for path in REPO_ROOT.rglob("*"):
        if not path.is_file() or any(part in skip_dirs for part in path.parts):
            continue
        if path.suffix.lower() in BINARY_ASSET_SUFFIXES:
            continue
        text = path.read_text(encoding="utf-8")
        assert not cjk_re.search(text), f"CJK character found in public showcase file: {path}"
        assert not secret_re.search(text), f"Possible secret found in: {path}"


def test_readme_visual_demo_assets_exist_and_are_valid_png() -> None:
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert "https://vaultbeat.app/showcase" in readme
    assert "https://vaultbeat.app/connect/claude" in readme

    for rel_asset in (
        "assets/demo-nightly-dream-logger.png",
        "assets/demo-receipt-to-protein.png",
    ):
        assert rel_asset in readme, f"README missing visual demo reference: {rel_asset}"
        asset_path = REPO_ROOT / rel_asset
        assert asset_path.is_file(), f"Missing visual demo asset: {asset_path}"
        header = asset_path.read_bytes()[:24]
        assert header[:8] == b"\x89PNG\r\n\x1a\n", f"Invalid PNG header: {asset_path}"
        width = int.from_bytes(header[16:20], "big")
        height = int.from_bytes(header[20:24], "big")
        assert width == 1200, f"Expected 1200px wide PNG, got {width}px for {asset_path}"
        assert height >= 400, f"Unexpected PNG height {height}px for {asset_path}"


def test_nightly_dream_logger_creates_new_symptom_when_none_open(tmp_path: Path) -> None:
    src = REPO_ROOT / "examples/01-nightly-dream-logger/sample_data"
    for f in src.iterdir():
        (tmp_path / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")
    (tmp_path / "existing_vaultbeat_state.json").write_text(
        '{"date": "2026-12-10", "existing_food_items": [], "open_symptoms": [], "existing_exercises": []}',
        encoding="utf-8",
    )
    mod = _load("examples/01-nightly-dream-logger/dream_extract.py", "dream_extract")
    plan = mod.build_dream_plan(tmp_path)
    _assert_mcp_calls_valid(plan["mcp_calls"])
    tools_called = [c["tool"] for c in plan["mcp_calls"]]
    assert "log_symptom" in tools_called
    assert "update_symptom" not in tools_called
    sym_call = next(c for c in plan["mcp_calls"] if c["tool"] == "log_symptom")
    assert sym_call["arguments"]["end_at"] == "2026-12-10T17:10:00-05:00"
