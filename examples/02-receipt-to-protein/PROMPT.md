# Receipt-to-Protein Sync Prompt

Use this prompt whenever you want your agent to convert personal food receipts or ledger entries into Vaultbeat nutrition logs and check your training-day protein target.

```markdown
Sync food and supplement expenses from my local ledger for {{DATE}} into Vaultbeat.

## Step 1: Inspect today's existing Vaultbeat logs
Call:
1. `get_food_log(since="{{DATE}}", until="{{DATE}}", compact=true)`
2. `get_strength_log(limit_days=2)`

## Step 2: Filter nutrition entries from the ledger
- Include ONLY food, dining, groceries eaten today, and protein supplements.
- Ignore transit, utilities, gear, subscriptions, and bulk groceries not consumed yet.
- Skip any meal already present in `get_food_log`.

## Step 3: Write with append-only safety
- Call `log_food_append` (single day) or `log_food_batch(..., mode="append", compact=true)` (multi-day).
- Populate `kcal`, `proteinGrams`, `carbGrams`, and `fatGrams` when known or clearly estimated from standard portions; note uncertainty in the item `note` rather than fabricating precision.

## Step 4: Training-day protein check
- If `get_strength_log` shows a lifting session on {{DATE}}, compare logged total protein against my training-day target (e.g., 140g) and report only the observed total and remaining gap.
```
