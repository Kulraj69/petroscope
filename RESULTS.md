# PETROSCOPE | Forecast record

[2025 historical replay](research/README.md) · [Weekly predictions](research/2025.csv)

Latest joint EIA week **2026-12-25** · [Machine-readable record](monitoring/outcomes.json) · [Archived issues](runs)

WTI is the weekly average in USD per barrel. Stocks are Cushing ending inventory in million barrels. Lower mean absolute error (MAE) wins.

## Forward results

| Model | Scored | Pending | Wins | Ties | Losses | MAE | Carry-forward MAE |
|---|---:|---:|---:|---:|---:|---:|---:|
| Stocks | 1 | 1 | 0 | 0 | 1 | 0.465 | 0.039 |
| Stocks extended | 1 | 1 | 0 | 0 | 1 | 0.431 | 0.039 |
| WTI | 0 | 2 | 0 | 0 | 0 | — | — |
| WTI adaptive | 0 | 1 | 0 | 0 | 0 | — | — |
| WTI extended | 0 | 2 | 0 | 0 | 0 | — | — |
| WTI geometry | 0 | 2 | 0 | 0 | 0 | — | — |
| WTI lagged daily | 0 | 2 | 0 | 0 | 0 | — | — |
| WTI optical | 0 | 2 | 0 | 0 | 0 | — | — |

## All forecasts

| Target week ending | Model | Issued UTC | Forecast | Carry-forward | Actual | Absolute error | Result |
|---|---|---|---:|---:|---:|---:|---|
| 2027-01-08 | WTI | 2026-12-31 14:46 | 84.382 | 84.580 | — | — | Pending |
| 2027-01-08 | WTI extended | 2026-12-31 14:46 | 84.526 | 84.580 | — | — | Pending |
| 2027-01-08 | WTI geometry | 2026-12-31 14:46 | 84.000 | 84.580 | — | — | Pending |
| 2027-01-08 | WTI optical | 2026-12-31 14:46 | 84.425 | 84.580 | — | — | Pending |
| 2027-01-08 | WTI lagged daily | 2026-12-31 14:47 | 82.420 | 84.580 | — | — | Pending |
| 2027-01-08 | WTI adaptive | 2026-12-31 14:47 | 81.992 | 84.580 | — | — | Pending |
| 2027-01-01 | Stocks | 2026-12-31 14:46 | 25.472 | 25.413 | — | — | Pending |
| 2027-01-01 | Stocks extended | 2026-12-31 14:46 | 25.564 | 25.413 | — | — | Pending |
| 2027-01-01 | WTI | 2026-12-24 13:33 | 81.267 | 80.870 | — | — | Pending |
| 2027-01-01 | WTI extended | 2026-12-24 14:29 | 81.399 | 80.870 | — | — | Pending |
| 2027-01-01 | WTI geometry | 2026-12-24 20:06 | 81.262 | 80.870 | — | — | Pending |
| 2027-01-01 | WTI optical | 2026-12-24 20:06 | 81.178 | 80.870 | — | — | Pending |
| 2027-01-01 | WTI lagged daily | 2026-12-26 21:42 | 84.470 | 80.870 | — | — | Pending |
| 2026-12-25 | Stocks | 2026-12-24 13:33 | 25.878 | 25.452 | 25.413 | 0.465 | Loss |
| 2026-12-25 | Stocks extended | 2026-12-24 14:29 | 25.844 | 25.452 | 25.413 | 0.431 | Loss |

A win means smaller absolute error than carrying the last reported value forward. WTI forecasts issued from Monday of the target week and stock estimates issued from the target Friday (UTC) are marked late and excluded. Pending means the target has no matching EIA row yet. The first value seen in the joint weekly file is frozen even if revised later. This may differ from the initial EIA release.

## Historical replay through 2026-12-25

Revised data, matched dates. These results are separate from the forward record.

| Target | Weeks | Original MAE | Extended MAE | Carry-forward MAE |
|---|---:|---:|---:|---:|
| WTI | 515 | 3.586 | 3.611 | 3.582 |
| Stocks | 517 | 0.935 | 0.940 | 1.122 |
