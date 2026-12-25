# PETROSCOPE

Open-source research on weekly crude oil prices, Cushing inventories and optical changes at 741 storage tanks in Cushing, Houston, Rotterdam, Fujairah and Singapore. Compare forecasts with observed outcomes and reproduce the historical experiments on a CPU.
[Satellite volume experiment and backtest](VOLUME.md) · [Weekly comparisons](monitoring/volume_replay.csv)


[Interactive world map](https://petroscope-cushing.kulraj-1343.chatgpt.site) · [Coverage, data license and limitations](GLOBAL.md)

276 footprints carry oil or crude tags. Contents of the other 465 are unknown. The registry is derived from © OpenStreetMap contributors under ODbL 1.0. Natural Earth provides the public-domain map outlines.

[MIT license](LICENSE) · [Contribute](CONTRIBUTING.md) · [Run locally](#run-locally)

The MIT license covers original software and documentation. External data and imagery retain their source terms. Credit the US Energy Information Administration for market data, USDA NAIP via USGS for the aerial reference and Esri World Imagery / Vantor for remotely displayed map tiles. Contains modified Copernicus Sentinel data (2026) via Microsoft Planetary Computer. The optical series measures brightness. The WTI and inventory models use EIA data.


[Rehoboam optical experiment](ATLAS.md) · [Matched observations](monitoring/atlas-optical.json)
**[2025 forecast replay](research/README.md)** · [Weekly predictions](research/2025.csv) · [Training history since 2004](research/training.csv)


**[Forecasts and actual outcomes](RESULTS.md)** · [Frozen scores](monitoring/outcomes.json) · [Weekly drivers](monitoring/signals.csv)

The daily job issues a separate extended model and publishes results in this repository and the Actions summary. Run python run.py, python signals.py, then python scorecard.py locally. Existing issues are preserved. Read the original and extended rows side by side before deciding whether to switch models.

## Additional inputs

The extended regression adds weekly changes in six US EIA series, the Brent minus WTI spread and a rough US flow balance (production plus imports less exports and refinery inputs). The balance excludes statistical adjustments and reserve transfers. Each week uses only observations through its labeled origin. Historical release timing and revisions remain limitations. The original and extended regressions remain EIA-only. Separate experimental models test optical contrast and conditional roof geometry.

| EIA series | Measure | Why track it |
|---|---|---|
| [WCESTUS1](https://www.eia.gov/dnav/pet/hist_xls/WCESTUS1w.xls) | Commercial crude stocks, thousand barrels | Compare Cushing with national storage |
| [WCRFPUS2](https://www.eia.gov/dnav/pet/hist_xls/WCRFPUS2w.xls) | Production, thousand bbl/day | Domestic supply changes |
| [WCRIMUS2](https://www.eia.gov/dnav/pet/hist_xls/WCRIMUS2w.xls) | Imports, thousand bbl/day | Inbound supply |
| [WCREXUS2](https://www.eia.gov/dnav/pet/hist_xls/WCREXUS2w.xls) | Exports, thousand bbl/day | Outbound demand |
| [WCRRIUS2](https://www.eia.gov/dnav/pet/hist_xls/WCRRIUS2w.xls) | Refinery inputs, thousand bbl/day | Crude consumption |
| [WPULEUS3](https://www.eia.gov/dnav/pet/hist_xls/WPULEUS3w.xls) | Refinery utilization, percent | Maintenance or disruption |
| [RBRTE](https://www.eia.gov/dnav/pet/hist_xls/RBRTEw.xls) | Brent, USD/bbl | International price pressure |

Next experiments, in priority order, are front-month versus second-month WTI futures spreads, timestamped pipeline outages and flows around Cushing, Gulf Coast hurricane disruptions, and OPEC+ production surprises. Archive observations at first availability. Test each separately against matched-date persistence and the original model before adding combinations.
## Hosted observatory

[Open the public dashboard](https://petroscope-cushing.kulraj-1343.chatgpt.site) · [Daily collector](https://github.com/Kulraj69/petroscope/actions/workflows/observe.yml)

GitHub Actions checks at 06:27 UTC daily, subject to runner delays. Use Run workflow for a manual refresh. The collector updates EIA history, archives first-issued predictions, checks Esri imagery metadata, and reads Microsoft Planetary Computer Sentinel-2 L2A pixels over 19 manually selected Cushing tank footprints. The legacy Cushing sample remains in monitoring/current.json. The global collector uses monitoring/registry.json and commits separate monitoring/hubs files. The dashboard requests US forecasts and the selected hub on load, on Sync and hourly while visible. The fallback data is explicitly labeled as a saved snapshot.

The WorldView detail layer streams Esri World Imagery tiles for visual reference. The site's center metadata identified Vantor WV02, 0.5 m, 2022-01-24 at launch. This is an archive, with no guaranteed refresh. The reference image is USDA NAIP served by USGS. The collector uses Copernicus Sentinel-2 data at 10 m, selecting up to six recent candidates under 40% tile cloud cover and excluding pixels outside SCL 4 or 5. It requires five valid pixels and 80% coverage per disk. Mean visual RGB is a descriptive indicator affected by illumination, clouds, snow, viewing angles and registration. It cannot establish fill or oil volume. Only EIA series feed the hosted models. Never use brightness as a substitute for calibrated volume.

The dashboard source is in dashboard/. Build with python bundle.py then bash scripts/build.sh and node scripts/validate-artifact.mjs from that directory. The public dashboard reads the public monitoring files without credentials. It labels saved data when a feed fails. The Python API below remains available for local experiments on properly licensed, calibrated images.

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

Open http://127.0.0.1:8000 and switch between Stocks and WTI. Download /report for every forecast and outcome. /docs describes the API. For an optional network refresh install xlrd with python -m pip install xlrd and run python refresh.py. It replaces weekly.csv after checking dates and completeness. Archive the previous version first to retain revisions. The API alone does not launch the collector.

## Run the complete pipeline

With Docker Compose, run `docker compose up --build -d` and visit http://localhost:8000. The collector refreshes on startup and every 24 hours while running. Inspect it with `docker compose logs collector`. Stop with `docker compose down`. Both services use this checkout as storage. Run only one collector. The local Python equivalent is `python run.py --daily` alongside the API in a separate terminal. For one update use `python run.py`.

The collector validates the EIA downloads, processes local imagery when present, retrains both models and saves the first estimates for each new input week under runs/YYYY-MM-DD with inputs and optional scene metadata. On later visits the log scores those frozen estimates against the latest available outcomes. A failed scene search leaves estimates intact. A failed image batch blocks new archived estimates until corrected. The dashboard recalculates historical results separately from this archive. Check issuance and target dates for late runs before evaluating forecast skill.

### From pixels to model

- Open the dashboard and load a square north-up PNG or JPEG of one known external floating roof. Use a centered original-resolution crop, at most 2048 pixels per side. Enter scale in metres per pixel, diameter and height in metres, elevation and sun azimuth in degrees clockwise from north. Click **Detect rim & estimate fill**. Preview requests send grayscale data to the local API without saving it.
- For repeatable forecasting, copy manifest.example.csv to imagery/manifest.csv. Replace all example rows with your own licensed crop filenames relative to imagery/ and real metadata. Use a stable tank ID, dimensions and a common publication date for each complete panel. Keep availability at or after the date when the final crop was processed. Do not use future observations. Run `python vision.py` to regenerate panel.csv. This replaces an existing manual panel on success. The daily collector also rebuilds it if a manifest exists.
- OpenCV finds a circle within a narrow radius range. Seventeen parallel rays search for the inner shadow boundary. At least twelve must have sufficient contrast, low dispersion and a physically plausible median gap. Reject contaminated scenes manually before ingestion. The algorithm does not classify roof types or correct parallax. One pixel of error can materially change fill. 
- The panel uses total estimated barrels divided by total geometric capacity. A missing tank, duplicate, invalid date order or rejected crop stops the batch. Only weeks with enough prior panel observations receive enhanced forecasts. Compare the matched-date EIA error shown beside the panel results.
- Earth Search provides regional Sentinel-2 context only. It does not supply the calibrated high-resolution crop archive. No usable tank imagery is bundled. The image regression test generates synthetic crops in a temporary directory. Those measurements never enter the research data.

## First experiment

625 consecutive Fridays from 2015-01-02 to 2026-12-18. Data from the US Energy Information Administration, [WTI weekly spot averages](https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?n=PET&s=RWTC&f=W) in dollars per barrel and [Cushing ending stocks excluding SPR](https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?n=PET&s=W_EPC0_SAX_YCUOK_MBBL&f=W) in thousands of barrels, converted to millions in the API.

| Target relative to last joint observation | Scored | Model MAE | Last value MAE |
|---|---:|---:|---:|
| Stocks +1 week, million bbl |516|0.936|1.124|
| WTI +2 weeks, USD/bbl |514|3.590|3.586|

The stock model reduced mean absolute error by 16.8%. The WTI model failed to improve on persistence. Neither used satellite data. These are revised-history results. Publication delays, holidays and revisions can change real-time performance. No trading profitability is implied.

Each Friday label t denotes the last joint observation, assumed known by the end of the following Thursday. This leaves a near-term stock estimate and a subsequent full price week. Fit separate ridge regressions on one- and four-week differences of both series. Forecast the change from t, using only training outcomes through t, minimum 104 examples, rolling cap 260, training-only standardization and penalty 25. Missing outcomes stay unscored. The dashboard shows up to 52 forecasts and full-history scores.

## Imagery workflow

1. Browse recent Sentinel-2 metadata via Earth Search at /scenes. Use thumbnails for context only. Both endpoints were exercised during development.
2. Obtain licensed, orthorectified, near-nadir imagery with measured ground sampling distance and acquisition sun angles. Use known external floating roofs. Exclude fixed roofs, clouds, off-axis shadows and occlusions.
3. Load an original-scale PNG or JPEG in the ruler. Enter actual calibration, click inner rim then shadow edge along the shadow direction. Repeat to reset. Gap equals pixel length times metres per pixel times tangent of solar elevation. A 20 px shadow at 0.5 m/px and 45 degrees implies a 10 m gap. For a 20 m tank that gives 50% geometric fill. Roof offsets, dead volume and viewing geometry require field calibration. The three-pixel filter is only a sanity check.
4. For a consistent set of tanks, divide summed estimated volume by summed capacity. Save one row per available observation in local panel.csv with headers **available,fill**. Use ISO publication dates and fractions from 0 to 1. Use the date when all inputs and processing were actually available. Do not backdate to acquisition. Keep raw imagery outside Git.
5. Reload to fit additional panel models. Each origin accepts the most recent release from Friday through the following Thursday (t through t+6 inclusive). Missing weeks are skipped. Require 104 usable training rows. Compare common target dates in /report, since dashboard averages may cover different samples. No panel is bundled.

## Further field validation and expansion

| Week | Deliverable | Acceptance test |
|---|---|---|
| 1 | Reproduce baseline and archive weekly releases with UTC retrieval time, official release time and checksum | Replay holiday weeks without using unpublished inputs |
| 2 | Map 30 Cushing tanks in GeoJSON with stable IDs, roof type, dimensions and sources | Two reviewers agree on usable roofs and exclude uncertain dimensions |
| 3 | Obtain paired high-resolution dates and label shadow endpoints independently | Report disagreement, cloud rejection and volume uncertainty for a one-pixel shift |
| 4 | Automate rim detection with OpenCV and sample shadows along solar azimuth | Evaluate on unseen tanks and dates against manual labels. Reject low-confidence images |
| 5 | Build capacity-weighted weekly panel and experiment with orbit-matched Sentinel-1 changes | Track coverage and sensor drift. If history is insufficient, collect forward observations and keep baseline active |
| 6 | Replay stocks using identical dates and training windows with and without imagery | Reserve final 52 eligible weeks. Require lower MAE and a block-bootstrap improvement interval above zero |
| 7 | Feed only out-of-sample inventory surprises to WTI models. Test weather and freight separately | Compare with persistence and price-only models on matching dates. Report failures and interval coverage |
| 8 | Schedule ingestion, store immutable predictions and outcomes in SQLite, maintain the public read-only dashboard | Simulate feed outages, mark stale inputs, prevent duplicate forecasts and retain rollback snapshots |

Start with the public data and CPU models. Before buying imagery, verify archive depth, redistribution rights, usable roof count and cost per valid observation. If roof measurement fails, retain the inventory baseline and test regional radar changes separately. Expand to other hubs only after a second independent evaluation.
