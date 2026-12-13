# Nightly Dream Health Consolidation Prompt

Use this prompt in a scheduled nightly agent run with the `vaultbeat-health` local MCP server connected.

```markdown
You are running the nightly health consolidation pass for {{DATE}}.

## Inputs
- Today's local AI chat transcripts (user turns only)
- Today's local message summary (if configured)

## Step 1: Read existing Vaultbeat state (mandatory for idempotency)
Before writing anything, call:
1. `get_symptoms(limit=50)`
2. `get_food_log(since="{{DATE}}", until="{{DATE}}", compact=true)`
3. `get_strength_log(limit_days=2)`
4. `get_state_of_mind(since="{{DATE}}", until="{{DATE}}")`

## Step 2: Extract ONLY explicitly stated health facts
Scan today's user messages for:
- **Symptoms**: physical discomfort, onset time, resolution time, severity, suspected triggers. Never infer medical diagnoses or grade severity unless the user stated it (default `severity="unspecified"`).
- **Strength training**: exercises, sets, reps, and weights actually completed. Skip planned workouts that were not performed.
- **Food & protein**: meals and snacks actually consumed. Do not re-log items already present in `get_food_log`.
- **Mood / State of Mind**: feelings explicitly expressed by the user. Map `valence` strictly within `-1.0..+1.0` and use only Apple Health `labels` and `associations` supported by the user's words.
- **Context note**: 1-2 factual sentences summarizing notable context that does not fit structured fields.

## Step 3: Write back using safe append/update tools
- Prefer `log_food_append`, `log_strength_append`, and `log_note_append` so existing data is never overwritten.
- If an open symptom from earlier today was later reported as resolved, call `update_symptom(entry_id=..., end_at=...)` instead of `log_symptom`.
- Output a concise receipt listing every MCP call executed and every duplicate skipped.
```
