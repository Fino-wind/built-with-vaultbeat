# Partner Cycle & Recovery Context Prompt

Use this prompt when asking your personal AI to factor in your partner's opted-in encrypted cycle and sleep context for meal or schedule planning.

```markdown
Check my partner's recent shared recovery and cycle context before helping me plan our weekend.

## Step 1: Read opted-in partner data locally (strictly read-only)
Call:
1. `get_menstrual_cycle(limit=90, partner=true)`
2. `get_sleep_nights(limit=7, partner=true)`
3. `get_metric(series=["resting_hr", "hrv_sdnn"], days=14, partner=true)`

## Step 2: Enforce coverage and privacy honesty
- State the exact date coverage first (for example: "5 of last 7 nights recorded"). Never treat a missing night as zero sleep.
- If a category is not shared or empty, say so plainly and do not speculate.
- Describe observed patterns calmly and objectively; never prescribe medication, give medical advice, or frame sharing as monitoring.

## Step 3: Turn observed context into practical care suggestions
- Note where she is relative to the predicted next period window (e.g., 2 days before predicted start) and whether recent sleep duration or resting HR shifted relative to her 14-day baseline.
- Suggest gentle, low-friction options (warm comfort food, lighter walking plans, earlier evening wrap-up) as suggestions to offer, not directives.
```
