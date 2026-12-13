# 01. Nightly Dream Health Logger

Turn the conversations you already have during the day into structured, encrypted health records without opening a tracking form.

## How it works

At the end of each day (via a nightly cron job or your agent's consolidation loop):

1. **Read local context:** Scan today's local AI coding/assistant chat logs (`.jsonl`) and optional message digests.
2. **Read existing Vaultbeat state first:** Call `get_symptoms`, `get_food_log`, and `get_strength_log` for today so retries never duplicate meals, sets, or symptoms.
3. **Emit safe, idempotent writes:**
   - New symptom -> `log_symptom` (using only facts explicitly stated; never invent severity or triggers).
   - Existing open symptom that resolved -> `update_symptom` with `end_at` instead of creating a duplicate entry.
   - Expressed mood -> `log_state_of_mind` using Apple Health valence (`-1.0` to `+1.0`), official feeling labels, and associations.
   - Gym sets mentioned in chat -> `log_strength_append` (append-only, never wipes earlier exercises).
   - Meals mentioned in chat -> `log_food_append` (append-only, skips items already logged today).
   - High-level daily context -> `log_note_append`.

## Run the synthetic dry-run

```bash
python3 examples/01-nightly-dream-logger/dream_extract.py
```

Look closely at the output:
- `"Greek yogurt cup"` is **skipped** because `existing_vaultbeat_state.json` already contains it under breakfast.
- `"headache"` emits **`update_symptom`** (adding `end_at`) rather than duplicating an open headache logged earlier in the afternoon.
- Incline Dumbbell Press, dinner/lunch items, mood (`drained`, `stressed`), and a factual summary note are emitted as exact Vaultbeat MCP calls.

## Use with your live agent

Copy [`PROMPT.md`](PROMPT.md) into your nightly agent runner (Claude Code, Codex, Cursor, Pi, Hermes, or OpenClaw) with `vaultbeat-health` MCP attached.
