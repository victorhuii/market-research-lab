# Input and output schemas

Every runtime reads one UTF-8 JSON object from stdin (maximum 8 MiB) and emits one JSON object on stdout. Duplicate keys, non-finite numbers, unknown top-level keys and invalid types fail. Failures exit 2 and emit a generic JSON error on stderr without reflecting raw cells. Unexpected dependency/runtime failures may instead produce a Python error; they are not successful results. Script stdout contains no progress logs.

## analyze_csv.py

Synthetic request: `{"source":"synthetic","seed":12,"sessions":5,"events":60}`.

CSV request: `{"source":"csv","csv":"session,timestamp,symbol,bid,ask,bid_size,ask_size,trade_price,trade_quantity,trade_side\n..."}`.

Optional `emit_csv` is boolean; true adds a normalized CSV string to the output. Do not omit real input rows or use literal ellipses in a request.

- Seed 0–1,000,000; synthetic sessions 5–20; events per session 40–500; total at most 5,000 snapshots.
- CSV header must exactly match the order shown. One symbol, at least five contiguous chronological sessions with at least 30 rows each, 100–5,000 total rows. All timestamps strictly increase across the file, in relative or epoch milliseconds. No sorting, imputation or session inference is performed.
- Prices are integer ticks, quantities integer units. Numeric cells are parsed as integers, normalized and bounded 0–10^15. Bid and displayed sizes must be positive; ask must exceed bid. `trade_side` is aggressor `buy`, `sell` or `none`; no-trade rows have zero trade price/quantity; traded rows have positive price/quantity.
- Session and symbol identifiers begin with an ASCII letter/digit and otherwise use ASCII letters/digits, underscore, period, colon or hyphen. Lengths: session ≤100, symbol ≤30. Additional note fields, URLs and spreadsheet expressions are not accepted.

Output includes `schema_version`, `source`, `synthetic`, `seed`, `rows`, `audit`, `dataset_sha256`, `summary`, `limitations`, and optionally `csv`. Hashes cover normalized CSV UTF-8 bytes, not original file bytes. `large_gaps` counts intervals exceeding five times the within-session median. Source labels are provenance assertions, not signatures.

## run_research.py

Input is the dataset output above. It also accepts optional `settings`:

```json
{"horizon":5,"fee_bps":1.0,"latency":1,"position_limit":10,"half_spread":1,"tick_value":0.01}
```

Add this as the dataset object's `settings` property, not as a separate stdin record. Horizon 1–20 events; fee 0–100 bps; latency 1–10 events; position limit 1–100 units; half-spread 1–20 ticks; tick value 0.000001–1000 cash units. Booleans do not count as numbers. `seed` remains the dataset seed. Default settings are shown. CSV sessions must leave usable examples after 10 warmup events and the chosen horizon, and training needs at least two movement classes. A valid CSV audit can therefore still fail research eligibility.

Normalized `rows` are required; raw CSV text alone cannot be fed to this step. If present, `dataset_sha256` must match the normalized rows. Carried audit/summary/limitations/CSV fields are ignored; the research audit is recomputed.

Output includes settings, audit/hash, session splits, sample counts, features/labels, validation trials and selected C, full per-class/confusion/calibration metrics, nine strategy/fill outcomes and per-session outcomes. `frames` contains only test snapshots and their frozen signals, including warmup zeros and unlabeled session tails. Redundant per-strategy equity curves are omitted from the packaged output.

## render_report.py

Input is the complete research result. Optional `sensitivity`:

```json
{"fees_bps":[0,1,3],"latencies":[1,2,5]}
```

Add it to the result object. Each list allows 1–4 distinct values in the settings ranges. Default is the 3×3 grid above, producing 81 strategy/fill/scenario outcomes. The baseline is independently replayed and compared to the nine original totals within 0.00001 cash units before scenario generation.

Output: `schema_version`, `dataset_sha256`, `test_frame_sha256`, `frozen_signal_sha256`, `baseline`, `sensitivity` (including rows and `model_retrained:false`), and `markdown`. Save or present the exact `markdown` string; the JSON itself is not a Markdown report. Input/output hashes identify content and do not authenticate market-data origin or protect against intentional edits.

## simulate_exchange.py

Generated flow: `{"seed":12,"count":20}`. Count 1–500; seed 0–1,000,000.

Explicit flow (mutually exclusive with seed/count):

```json
{"commands":[
  {"type":"order","request_id":"r1","order_id":"s1","participant":"maker","side":"sell","price":100,"quantity":3},
  {"type":"order","request_id":"r2","order_id":"b1","participant":"taker","side":"buy","price":101,"quantity":2,"tif":"IOC"}
]}
```

At most 500 commands. Order price/quantity: positive integers ≤1,000,000,000. `tif` defaults to `GTC`; `IOC` cancels unfilled remainder. Cancel requires type/request_id/order_id/participant. Only the owner may cancel. Identifiers use the safe ASCII identifier format above, ≤100 characters. Order IDs cannot be reused, even after filling/canceling. An identical request ID/command returns the previous response without another mutation; a changed command with the same request ID fails the whole CLI request. No partial output is emitted on failure.

Output contains exact commands, command SHA-256, responses, final book/trades/balances, zero-sum cash/inventory checks and `snapshot_round_trip_equal`. Exchange cash is integer **price-ticks × quantity**, unlike research P&L scaled by `tick_value`. Unfunded and self-matching participants are possible: this is matching mechanics, not risk/compliance enforcement.
