# 02. Receipt-to-Protein Nutrition Bridge

Connect any personal expense ledger or spending CSV to Vaultbeat so food purchases automatically populate meal calories and protein grams, then compare your daily protein against lifting days.

## How it works

1. **Read personal spending rows** from a local CSV export (`ledger_2026-12-10.csv` or any CLI finance tool outputting CSV/JSON).
2. **Filter strictly to nutrition rows:** Transit, rent, electronics, and non-food purchases are ignored deterministically.
3. **Map items to macros locally** using an editable JSON rule table (`food_macro_rules.json`) or your local AI agent's estimate.
4. **Emit `log_food_batch(mode="append", compact=True)`** so multiple days or receipts sync safely without deleting existing entries.
5. **Pair with `get_strength_log`** to compute your remaining protein gap on training days (for example, 140g target on a lifting day vs logged intake).

## Run the synthetic dry-run

```bash
python3 examples/02-receipt-to-protein/ledger_protein_sync.py
```

Look at what happens in the dry-run:
- Subway fare (`$2.90`, category `transit`) and USB-C cable (`$14.00`, category `gear`) are **ignored**.
- Four food/protein receipts across `2026-12-10` map cleanly into a single safe `log_food_batch(mode="append")` payload totaling **132g protein / 1,640 kcal**.
- The script computes the exact training-day protein gap (`8g remaining` against a `140g` goal).

## Use with your live agent

Copy [`PROMPT.md`](PROMPT.md) into your daily or evening agent prompt alongside your finance CLI/CSV reader and the `vaultbeat-health` MCP server.
