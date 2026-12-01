# Verified examples

These outputs were computed by the shipped Python scripts, copied individually into temporary directories and executed with isolated Python paths. No application package files were available. Scientific libraries were installed in the host Python environment. This models Agensi's documented script delivery; it is not a live marketplace acceptance test.

## Synthetic research and sensitivity

**Prompt:** Use MarketLab Research to generate five synthetic sessions of 60 snapshots with seed 12. Compare the prediction baselines and all three market-making strategies under each fill assumption. Analyze fees 0, 1 and 3 bps and latency 1, 2 and 5 events. Return the exact Markdown report and JSON results. Do not use a live data service.

**Executed inputs:** `synthetic-request.json` → analyze_csv.py; its dataset output → run_research.py; that research output → render_report.py.

**Verified output:** 300 normalized snapshots; sample counts {'test': 45, 'train': 135, 'validation': 45}; selected C 0.1; nine base strategy/fill outcomes; 81 frozen-signal sensitivity outcomes. Dataset SHA-256: `9f762f7327c235e392e715d1ff255acba83ed8e0253e997e5f9cf4cf9424dda6`. Logistic macro F1 0.370781.

The complete computed report is `synthetic-report.md`, research output is `synthetic-research.json`, and all scenario outputs are in `synthetic-sensitivity.json`. Synthetic P&L is not evidence of live profitability.

## User-provided CSV workflow

**Prompt:** Analyze the attached synthetic-fixture.csv as user-provided CSV. Audit it, then produce the same research and fee/latency sensitivity report. Make clear that this test fixture was generated synthetically and is not an independent market dataset.

**Execution:** Supply the actual CSV text as the `csv` field with `source` set to `csv`; pass the resulting normalized dataset to research, then the research result to the renderer. Fixture files are demonstration inputs; scripts never read package-relative files.

**Verified output:** 300 rows, source `csv`, `synthetic:false` (input mode, not an authenticity claim), normalized hash `9f762f7327c235e392e715d1ff255acba83ed8e0253e997e5f9cf4cf9424dda6`. Full output: `csv-report.md`. This fixture came from the synthetic generator, and its provenance remains synthetic even when exercising CSV mode.

## Deterministic exchange

**Prompt:** Simulate a maker selling three units at 100 ticks, then an IOC taker buying two units with a 101-tick limit. Show execution price, remaining book and conservation checks.

**Executed request:** `exchange-request.json` → simulate_exchange.py.

**Verified output:** trade price 100 ticks, quantity 2; remaining ask [{'price': 100, 'quantity': 1}]; cash/inventory totals {'cash_ticks': 0, 'inventory_units': 0}; snapshot round-trip True. Full result: `exchange-output.json`.
