# Built with Vaultbeat

Real autonomous AI agent workflows built on [Vaultbeat](https://vaultbeat.app) and [`vaultbeat-apple-health`](https://github.com/Fino-wind/vaultbeat-apple-health), the end-to-end encrypted Apple Health MCP server.

Interactive web walkthrough: **[vaultbeat.app/showcase](https://vaultbeat.app/showcase)** · Claude setup guide: **[vaultbeat.app/connect/claude](https://vaultbeat.app/connect/claude)**

## Live synthetic dry-run previews

### 1. Nightly Dream Health Logger (`examples/01-nightly-dream-logger`)

Reads synthetic daily chat transcripts and message digests (`Alex & Sam`), decrypts existing Vaultbeat state locally (`Curve25519 + AES-256-GCM`, zero server plaintext), skips already-logged duplicates, and emits exact idempotent `vaultbeat-apple-health@0.9.4` writes (`update_symptom`, `log_state_of_mind`, `log_food_append`, `log_strength_append`, `log_note_append`).

![Terminal dry-run of 01-nightly-dream-logger turning synthetic Alex and Sam daily chat logs into six idempotent Vaultbeat MCP 0.9.4 tool calls with local E2EE decryption and zero server plaintext](assets/demo-nightly-dream-logger.png)

### 2. Receipt-to-Protein Nutrition Bridge (`examples/02-receipt-to-protein`)

Filters non-food rows (`Subway Fare`, `USB-C Cable`) out of a personal spending CSV, maps meals to structured macros, emits a batched `log_food_batch(mode="append", compact=True)` call, and flags the remaining `8.0g` training-day protein gap against Apple Health workouts (`get_strength_log`).

![Terminal dry-run of 02-receipt-to-protein filtering non-food ledger expenses, batching four meals via log_food_batch, and computing the remaining 8.0g training-day protein gap against Apple Health workouts](assets/demo-receipt-to-protein.png)

> Try both pipelines (plus encrypted partner cycle context) locally in 60 seconds with `python3 scripts/run_all_demos.py`, explore the web walkthrough at [vaultbeat.app/showcase](https://vaultbeat.app/showcase), or connect Claude in 2 minutes at [vaultbeat.app/connect/claude](https://vaultbeat.app/connect/claude).

```
iPhone (HealthKit + E2EE) ──▶ Ciphertext-Only Relay ──▶ Local MCP Server (Your Key)
                                                               │
         ┌─────────────────────────┬───────────────────────────┼───────────────────────────┐
         ▼                         ▼                           ▼                           ▼
  01 Nightly Dream Logger   02 Receipt-to-Protein      03 Partner Cycle Context    Your Own Agent
  Chat logs + messages ->   Expense ledger CSV ->      Encrypted partner cycle +   Claude Code, Cursor,
  symptoms, mood, lifts,    meal calories & protein    sleep & HRV -> calm daily   Codex, Pi, Hermes,
  food, daily notes         + training-day gap check   planning context            OpenClaw
```

## Why these workflows exist

Most Apple Health connectors are read-only or require uploading plaintext health records to a third-party cloud. Those two limits block the highest-value personal agent workflows:

1. **Zero manual data entry:** Nobody enjoys opening a tracking app five times a day to log a mild headache, a gym session, a mood dip, and three meals. With bidirectional MCP writes, your agent extracts those facts from conversations and receipts you already have.
2. **True zero-knowledge privacy:** Linking daily chat logs, personal spending ledgers, symptoms, and a partner's menstrual cycle requires an architecture where decryption happens strictly on your own hardware. Vaultbeat seals every blob on iPhone with Curve25519 + AES-256-GCM; the relay server only sees ciphertext.
3. **Observational honesty:** Every workflow below follows Vaultbeat's core data contract: never guess missing quantities, check existing records before writing so retries stay idempotent, and state coverage before drawing conclusions.

## Workflows

| # | Workflow | What it reads | Vaultbeat MCP tools used | Directory |
|---|---|---|---|---|
| 01 | **Nightly Dream Health Logger** | Local AI chat logs (`.jsonl`) + daily message digest | `get_symptoms`, `get_food_log`, `get_strength_log`, `log_symptom`, `update_symptom`, `log_state_of_mind`, `log_strength_append`, `log_food_append`, `log_note_append` | [`examples/01-nightly-dream-logger`](examples/01-nightly-dream-logger) |
| 02 | **Receipt-to-Protein Bridge** | Personal spending ledger CSV (`ledger.csv`) + macro rules | `get_food_log`, `get_strength_log`, `log_food_append`, `log_food_batch` | [`examples/02-receipt-to-protein`](examples/02-receipt-to-protein) |
| 03 | **Encrypted Partner Cycle Context** | Opt-in E2EE partner HealthKit data (`partner=True`) | `get_menstrual_cycle`, `get_sleep_nights`, `get_metric` | [`examples/03-partner-cycle-context`](examples/03-partner-cycle-context) |

## 60-second sandbox quickstart (zero dependencies, zero subscription required)

Every workflow ships with 100% synthetic sample data and runs locally with Python 3.11+ standard library only:

```bash
git clone https://github.com/Fino-wind/built-with-vaultbeat.git
cd built-with-vaultbeat
python3 scripts/run_all_demos.py
```

The runner executes all three pipelines in dry-run mode against synthetic sample inputs and prints the exact JSON-RPC tool calls ready for a live `vaultbeat-apple-health` MCP server.

Run the schema and idempotency test suite:

```bash
pytest
```

## Connect to your live Vaultbeat MCP server

1. Install [Vaultbeat on the App Store](https://apps.apple.com/app/id6759241985) on your iPhone.
2. Pair your computer locally:
   ```bash
   uvx vaultbeat-apple-health@latest bind
   ```
3. Register the MCP server in Claude Code (or see [vaultbeat.app/mcp](https://vaultbeat.app/mcp) for Cursor, Windsurf, Codex, Claude Desktop, Hermes, and OpenClaw):
   ```bash
   claude mcp add vaultbeat-health -- uvx vaultbeat-apple-health@latest serve --transport stdio
   ```
4. Copy any `PROMPT.md` from `examples/*/` into your agent's skill or nightly cron runner.

## Privacy note

All names, chat logs, receipts, cycle records, and metrics inside `sample_data/` are 100% synthetic fixtures created for demonstration and testing.

## Contributing

Built a workflow on Vaultbeat? Open a pull request adding a new folder under `examples/` with synthetic sample data, a `PROMPT.md`, and a dry-run test.

## License

MIT. See [LICENSE](LICENSE).
