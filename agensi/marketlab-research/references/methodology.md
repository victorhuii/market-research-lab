# Research interpretation

The runtime reuses the repository's seeded generator, validator, price-time engine, participant generator, causal feature extraction, chronological split, scaled logistic model selection and separate quote replay. The implementation provenance lists exact source-file hashes. Runtime scripts are flattened copies plus bounded adapters; no repository import or hosted backend is needed.

## Prediction

Within each session, features use the current snapshot and prior events: spread, depth imbalance, one/five-event midpoint changes, ten-event volatility and signed trade quantity. Labels are the sign of midpoint change over the requested horizon. Windows never cross sessions. Sessions split approximately 60% training, 20% validation and 20% test in input order; training/validation labels are additionally purged at the next boundary.

A smoothed training class-frequency baseline, fixed imbalance heuristic and standardized regularized logistic regression are compared. Three C values (0.1, 1, 10) are trained on training sessions; validation log loss chooses one. It is not refitted on validation data. Final predictive evaluation uses labeled test examples. Macro F1, log loss, multiclass Brier, five-bin confidence calibration error, confusion matrices and class metrics are descriptive measures, not independent-trade significance tests.

The default synthetic generator deliberately contains persistent imbalance. This checks causal plumbing, not economic discovery. Temporal overlap between labels makes row-independent significance claims inappropriate. Repeated manual experiments consume the same holdout and become exploratory.

## Execution

The quote replay is separate from the matching engine and does not feed simulated orders into the historical book. Fixed, inventory-skewed and signal/inventory-skewed quotes are decided at event t minus latency. Inventory used to decide a quote is the decision-time inventory. Each activation replaces the prior quote; each side can fill one unit per event within the position limit.

Touch uses correctly sided observed trades at or beyond a quote; strict-through requires price strictly beyond it. The queue proxy adds trade quantity greater than all displayed same-side decision-time depth. This is a crude scenario, not exact queue reconstruction or a guarantee that a trade could have filled. Fees apply to fill notional, not to starting capital. Each session ends with midpoint marking and inventory reset, without paying liquidation costs.

The report renderer replays the base case to cross-check its implementation against emitted research totals. Fee/latency scenarios reuse fixed forecasts and test snapshots; fitting/model selection is not repeated. Different latency can change path-dependent holdings and fills, so no monotonic latency-performance relationship is assumed. At fixed latency/strategy/fill, fees change cash accounting but not fills in this model.

## Reproducibility and costs

Record the normalized dataset hash, seed, dependency versions, model settings, split IDs and frozen-signal hash. With identical inputs and the pinned local environment, JSON outputs are deterministic; library/BLAS/platform differences can slightly alter floating-point fitting. Fixed CPU thread settings can be supplied by an existing approved session; scripts do not inspect environment variables. No runtime install, external API call or cloud resource is used.

One request is limited to 5,000 snapshots and a maximum 4×4 fee/latency grid. The grid produces at most 144 strategy/fill outcomes; the default produces 81. This is a bounded local research tool, not a low-latency or live trading service. Original durable journaling, HTTP UI and live data adapters are intentionally excluded from this distribution.
