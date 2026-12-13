# 03. Encrypted Partner Cycle & Recovery Context

Give your personal AI agent thoughtful, privacy-preserving awareness of your partner's cycle phase and sleep recovery, strictly using opt-in end-to-end encrypted data that never sits in plaintext on any cloud server.

## Privacy & consent boundaries

- **Single-user first, partner sharing optional:** Partner sharing is opt-in and controlled per category on the partner's own iPhone.
- **Cycle stays OFF by default:** `get_menstrual_cycle(partner=True)` returns data only if your partner explicitly turned on Cycle sharing, Partner AI access, and the Cycle partner-AI sub-toggle on their iPhone. Turning off Cycle sharing or Partner AI access purges cloud partner envelopes immediately (turning off only the Cycle partner-AI sub-toggle stops future partner-AI sealing).
- **Strictly read-only across people:** Every Vaultbeat write tool is scoped solely to the account that paired this machine; your agent can never write into a partner's account.
- **Observational, never surveillance or medical advice:** Report only observed dates, sleep duration, and baseline shifts, and state coverage clearly if recent nights are missing.

## How it works

1. Call `get_menstrual_cycle(limit=90, partner=True)`.
2. Call `get_sleep_nights(limit=7, partner=True)`.
3. Call `get_metric(series=["resting_hr", "hrv_sdnn"], days=14, partner=True)`.
4. Synthesize a calm, factual context card for meal planning, energy pacing, and everyday care.

## Run the synthetic dry-run

```bash
python3 examples/03-partner-cycle-context/cycle_context_brief.py
```

## Use with your live agent

Copy [`PROMPT.md`](PROMPT.md) into your personal assistant when planning dinner, weekend travel, or checking in on a busy week.
