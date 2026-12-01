# MarketLab research report

USER-PROVIDED CSV — NOT INDEPENDENTLY VERIFIED

Offline simulation only. No actual orders were placed. These results do not establish real-world profitability.

Dataset SHA-256: 9f762f7327c235e392e715d1ff255acba83ed8e0253e997e5f9cf4cf9424dda6
Normalized snapshots: 300. Split sample counts: {'test': 45, 'train': 135, 'validation': 45}.
Train: ['session-01', 'session-02', 'session-03']; validation: ['session-04']; test: ['session-05'].

## Prediction evaluation

Entire sessions are chronological and disjoint. Features are causal; labels stay inside each session. Scaling is fitted on training sessions only. C is selected on validation log loss from 0.1, 1 and 10. The chosen model remains fitted to training data. Test evaluation is held out within this run; repeated exploration on these sessions is not a fresh holdout.

| Model | Macro F1 | Log loss | Brier | Calibration error |
| --- | ---: | ---: | ---: | ---: |
| majority | 0.238095 | 0.964105 | 0.585276 | 0.128019 |
| imbalance | 0.317593 | 1.349728 | 0.791889 | 0.237778 |
| logistic | 0.370781 | 1.120877 | 0.655877 | 0.080269 |

Validation-selected C: 0.1.

## Strategy comparison

Fee: 1.0 bps; latency: 1 events; position limit: 10; tick value: 0.01 cash units.
P&L and drawdown are cash units, not returns on invested capital. Prediction quality and simulated execution outcomes answer different questions.

| Strategy | Fill | Net P&L | Drawdown | Fills | Max inventory | Fees |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| fixed | touch | 0.002509 | 0.339367 | 43 | 8 | 0.427491 |
| fixed | through | -0.198643 | 0.279707 | 23 | 5 | 0.228643 |
| fixed | queue | -0.198529 | 0.219763 | 25 | 5 | 0.248529 |
| inventory | touch | -0.167600 | 0.329421 | 41 | 6 | 0.407600 |
| inventory | through | -0.198643 | 0.279707 | 23 | 5 | 0.228643 |
| inventory | queue | -0.198529 | 0.219763 | 25 | 5 | 0.248529 |
| signal | touch | -0.217766 | 0.238199 | 38 | 6 | 0.377766 |
| signal | through | -0.178946 | 0.219308 | 18 | 4 | 0.178946 |
| signal | queue | -0.218932 | 0.369883 | 18 | 6 | 0.178932 |

## Execution sensitivity

The following scenarios reuse the same frozen test signals and snapshots. Models are not retrained. Compare strategies under the same fill assumption; no profitable strategy or best scenario is selected. This is exploratory sensitivity analysis on the existing test sessions, not an independent validation.

| Fee bps | Latency events | Strategy | Fill | Net P&L | Drawdown | Fills |
| ---: | ---: | --- | --- | ---: | ---: | ---: |
| 0 | 1 | fixed | touch | 0.430000 | 0.230000 | 43 |
| 0 | 1 | fixed | through | 0.030000 | 0.230000 | 23 |
| 0 | 1 | fixed | queue | 0.050000 | 0.180000 | 25 |
| 0 | 1 | inventory | touch | 0.240000 | 0.230000 | 41 |
| 0 | 1 | inventory | through | 0.030000 | 0.230000 | 23 |
| 0 | 1 | inventory | queue | 0.050000 | 0.180000 | 25 |
| 0 | 1 | signal | touch | 0.160000 | 0.160000 | 38 |
| 0 | 1 | signal | through | 0.000000 | 0.130000 | 18 |
| 0 | 1 | signal | queue | -0.040000 | 0.350000 | 18 |
| 0 | 2 | fixed | touch | 0.210000 | 0.460000 | 38 |
| 0 | 2 | fixed | through | 0.100000 | 0.220000 | 23 |
| 0 | 2 | fixed | queue | -0.100000 | 0.250000 | 23 |
| 0 | 2 | inventory | touch | 0.060000 | 0.430000 | 36 |
| 0 | 2 | inventory | through | 0.090000 | 0.220000 | 23 |
| 0 | 2 | inventory | queue | -0.100000 | 0.250000 | 23 |
| 0 | 2 | signal | touch | 0.100000 | 0.280000 | 38 |
| 0 | 2 | signal | through | -0.130000 | 0.200000 | 18 |
| 0 | 2 | signal | queue | -0.080000 | 0.230000 | 19 |
| 0 | 5 | fixed | touch | -0.030000 | 0.470000 | 36 |
| 0 | 5 | fixed | through | 0.110000 | 0.390000 | 31 |
| 0 | 5 | fixed | queue | -0.010000 | 0.410000 | 21 |
| 0 | 5 | inventory | touch | -0.080000 | 0.450000 | 36 |
| 0 | 5 | inventory | through | -0.090000 | 0.380000 | 31 |
| 0 | 5 | inventory | queue | -0.140000 | 0.410000 | 20 |
| 0 | 5 | signal | touch | -0.010000 | 0.420000 | 36 |
| 0 | 5 | signal | through | -0.110000 | 0.300000 | 29 |
| 0 | 5 | signal | queue | -0.050000 | 0.380000 | 20 |
| 1 | 1 | fixed | touch | 0.002509 | 0.339367 | 43 |
| 1 | 1 | fixed | through | -0.198643 | 0.279707 | 23 |
| 1 | 1 | fixed | queue | -0.198529 | 0.219763 | 25 |
| 1 | 1 | inventory | touch | -0.167600 | 0.329421 | 41 |
| 1 | 1 | inventory | through | -0.198643 | 0.279707 | 23 |
| 1 | 1 | inventory | queue | -0.198529 | 0.219763 | 25 |
| 1 | 1 | signal | touch | -0.217766 | 0.238199 | 38 |
| 1 | 1 | signal | through | -0.178946 | 0.219308 | 18 |
| 1 | 1 | signal | queue | -0.218932 | 0.369883 | 18 |
| 1 | 2 | fixed | touch | -0.167785 | 0.569173 | 38 |
| 1 | 2 | fixed | through | -0.128658 | 0.289467 | 23 |
| 1 | 2 | fixed | queue | -0.328648 | 0.338709 | 23 |
| 1 | 2 | inventory | touch | -0.297906 | 0.519286 | 36 |
| 1 | 2 | inventory | through | -0.138659 | 0.289467 | 23 |
| 1 | 2 | inventory | queue | -0.328648 | 0.338709 | 23 |
| 1 | 2 | signal | touch | -0.277776 | 0.389163 | 38 |
| 1 | 2 | signal | through | -0.308943 | 0.329003 | 18 |
| 1 | 2 | signal | queue | -0.268874 | 0.278935 | 19 |
| 1 | 5 | fixed | touch | -0.387899 | 0.579042 | 36 |
| 1 | 5 | fixed | through | -0.198207 | 0.519174 | 31 |
| 1 | 5 | fixed | queue | -0.218769 | 0.469513 | 21 |
| 1 | 5 | inventory | touch | -0.437910 | 0.559044 | 36 |
| 1 | 5 | inventory | through | -0.398213 | 0.499229 | 31 |
| 1 | 5 | inventory | queue | -0.338828 | 0.469513 | 20 |
| 1 | 5 | signal | touch | -0.367913 | 0.529047 | 36 |
| 1 | 5 | signal | through | -0.398329 | 0.419237 | 29 |
| 1 | 5 | signal | queue | -0.248829 | 0.439516 | 20 |
| 3 | 1 | fixed | touch | -0.852473 | 0.873370 | 43 |
| 3 | 1 | fixed | through | -0.655929 | 0.655929 | 23 |
| 3 | 1 | fixed | queue | -0.695587 | 0.695587 | 25 |
| 3 | 1 | inventory | touch | -0.982800 | 0.982800 | 41 |
| 3 | 1 | inventory | through | -0.655929 | 0.655929 | 23 |
| 3 | 1 | inventory | queue | -0.695587 | 0.695587 | 25 |
| 3 | 1 | signal | touch | -0.973298 | 0.973298 | 38 |
| 3 | 1 | signal | through | -0.536838 | 0.536838 | 18 |
| 3 | 1 | signal | queue | -0.576796 | 0.576796 | 18 |
| 3 | 2 | fixed | touch | -0.923355 | 0.964237 | 38 |
| 3 | 2 | fixed | through | -0.585974 | 0.586154 | 23 |
| 3 | 2 | fixed | queue | -0.785944 | 0.785944 | 23 |
| 3 | 2 | inventory | touch | -1.013718 | 1.013718 | 36 |
| 3 | 2 | inventory | through | -0.595977 | 0.596157 | 23 |
| 3 | 2 | inventory | queue | -0.785944 | 0.785944 | 23 |
| 3 | 2 | signal | touch | -1.033328 | 1.033328 | 38 |
| 3 | 2 | signal | through | -0.666829 | 0.667009 | 18 |
| 3 | 2 | signal | queue | -0.646622 | 0.646622 | 19 |
| 3 | 5 | fixed | touch | -1.103697 | 1.103697 | 36 |
| 3 | 5 | fixed | through | -0.814621 | 0.975476 | 31 |
| 3 | 5 | fixed | queue | -0.636307 | 0.676820 | 21 |
| 3 | 5 | inventory | touch | -1.153730 | 1.153730 | 36 |
| 3 | 5 | inventory | through | -1.014639 | 1.015488 | 31 |
| 3 | 5 | inventory | queue | -0.736484 | 0.736484 | 20 |
| 3 | 5 | signal | touch | -1.083739 | 1.083739 | 36 |
| 3 | 5 | signal | through | -0.974987 | 0.974987 | 29 |
| 3 | 5 | signal | queue | -0.646487 | 0.646487 | 20 |

## Limitations

- Synthetic imbalance persistence is designed into the generator. Predictive results on synthetic data are not a market discovery.
- Imported snapshots and trade-side labels are not independently authenticated. Users must have rights to their input data.
- Touch is optimistic; through requires strictly better observed trade prices; queue additionally requires trade quantity above decision-time displayed depth. None reconstructs true queue position.
- Quotes are cancel/replaced each activation, one unit per side. Latency is measured in events, not measured network delay.
- Inventory is marked at each session’s final midpoint and then reset, with no liquidation cost. Own impact, funding, capital, margin, outages and partial queue depletion are omitted.
- Signals are zero for each session’s 10-event warmup. Prediction scoring excludes events without future labels; replay includes them. Markouts clip at session end.
- No annualized returns, independent-row significance, live trading readiness or real-world profitability claim is made.
- Floating-point research accounting is approximate; the separate matching engine uses exact integer ticks and quantities.
