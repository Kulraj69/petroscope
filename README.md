# PETROSCOPE

A local research dashboard for one question. Can changes in floating-roof tank levels improve estimates of Cushing crude stocks and, eventually, WTI prices?

## Run locally

Use Python 3.11 or 3.12 from the repository root. No key or GPU required for the included history.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest
python -m uvicorn app:app
```

Open http://127.0.0.1:8000 and switch between Stocks and WTI. Download /report for every forecast and outcome. /docs describes the API. For an optional network refresh install xlrd with python -m pip install xlrd and run python refresh.py. It replaces weekly.csv after checking dates and completeness. Archive the previous version first to retain revisions. No scheduled jobs run by default.

## First experiment

625 consecutive Fridays from 2015-01-02 to 2026-12-18. Data from the US Energy Information Administration, [WTI weekly spot averages](https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?n=PET&s=RWTC&f=W) in dollars per barrel and [Cushing ending stocks excluding SPR](https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?n=PET&s=W_EPC0_SAX_YCUOK_MBBL&f=W) in thousands of barrels, converted to millions in the API.

| Target relative to last joint observation | Scored | Model MAE | Last value MAE |
|---|---:|---:|---:|
| Stocks +1 week, million bbl |516|0.936|1.124|
| WTI +2 weeks, USD/bbl |514|3.590|3.586|

The stock model reduced mean absolute error by 16.8%. The WTI model failed to improve on persistence. Neither used satellite data. These are revised-history results. Publication delays, holidays and revisions can change real-time performance. No trading profitability is implied.

Each Friday label t denotes the last joint observation, assumed known by the end of the following Thursday. This leaves a near-term stock estimate and a subsequent full price week. Fit separate ridge regressions on one- and four-week differences of both series. Forecast the change from t, using only training outcomes through t, minimum 104 examples, rolling cap 260, training-only standardization and penalty 25. Missing outcomes stay unscored. The dashboard shows up to 52 forecasts and full-history scores.

## Imagery workflow

1. Browse recent Sentinel-2 metadata via Earth Search at /scenes. Use thumbnails for context only. The network endpoints for scenes and workbook refresh have not been verified end to end here.
2. Obtain licensed, orthorectified, near-nadir imagery with measured ground sampling distance and acquisition sun angles. Use known external floating roofs. Exclude fixed roofs, clouds, off-axis shadows and occlusions.
3. Load an original-scale PNG or JPEG in the ruler. Enter actual calibration, click inner rim then shadow edge along the shadow direction. Repeat to reset. Gap equals pixel length times metres per pixel times tangent of solar elevation. A 20 px shadow at 0.5 m/px and 45 degrees implies a 10 m gap. For a 20 m tank that gives 50% geometric fill. Roof offsets, dead volume and viewing geometry require field calibration. The three-pixel filter is only a sanity check.
4. For a consistent set of tanks, divide summed estimated volume by summed capacity. Save one row per available observation in local panel.csv with headers **available,fill**. Use ISO publication dates and fractions from 0 to 1. Use the date when all inputs and processing were actually available. Do not backdate to acquisition. Keep raw imagery outside Git.
5. Reload to fit additional panel models. Each origin accepts the most recent release from Friday through the following Thursday (t through t+6 inclusive). Missing weeks are skipped. Require 104 usable training rows. Compare common target dates in /report, since dashboard averages may cover different samples. No panel is bundled.

## Eight-week build plan

| Week | Deliverable | Acceptance test |
|---|---|---|
| 1 | Reproduce baseline and archive weekly releases with UTC retrieval time, official release time and checksum | Replay holiday weeks without using unpublished inputs |
| 2 | Map 30 Cushing tanks in GeoJSON with stable IDs, roof type, dimensions and sources | Two reviewers agree on usable roofs and exclude uncertain dimensions |
| 3 | Obtain paired high-resolution dates and label shadow endpoints independently | Report disagreement, cloud rejection and volume uncertainty for a one-pixel shift |
| 4 | Automate rim detection with OpenCV and sample shadows along solar azimuth | Evaluate on unseen tanks and dates against manual labels. Reject low-confidence images |
| 5 | Build capacity-weighted weekly panel and experiment with orbit-matched Sentinel-1 changes | Track coverage and sensor drift. If history is insufficient, collect forward observations and keep baseline active |
| 6 | Replay stocks using identical dates and training windows with and without imagery | Reserve final 52 eligible weeks. Require lower MAE and a block-bootstrap improvement interval above zero |
| 7 | Feed only out-of-sample inventory surprises to WTI models. Test weather and freight separately | Compare with persistence and price-only models on matching dates. Report failures and interval coverage |
| 8 | Schedule ingestion, store immutable predictions and outcomes in SQLite, publish a read-only dashboard behind authentication | Simulate feed outages, mark stale inputs, prevent duplicate forecasts and retain rollback snapshots |

Start with the public data and CPU models. Before buying imagery, verify archive depth, redistribution rights, usable roof count and cost per valid observation. If roof measurement fails, retain the inventory baseline and test regional radar changes separately. Expand to other hubs only after a second independent evaluation.
