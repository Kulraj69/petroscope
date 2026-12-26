# Sentinel-1 experiment

[Live radar lab](https://petroscope-cushing.kulraj-1343.chatgpt.site/#radar) · [Replay and calibration](monitoring/radar.json) · [Scene IDs and signals](monitoring/sar)

## Decision

Retain the daily price model. The first paired replay (11 July 2025 through 18 December 2026) found a mean absolute error of $4.5188 per barrel for the daily price versus $4.6014 with radar over 76 weeks. The 51 weeks in 2026 gave $5.9925 versus $6.0677. These are exploratory historical results on revised data. There are no radar-issued forecasts in the live ledger.

## What was measured

The [Microsoft Planetary Computer collection](https://planetarycomputer.microsoft.com/api/stac/v1/collections/sentinel-1-rtc) supplies Copernicus Sentinel-1 terrain-corrected intensity. The collector uses up to 500 catalog entries per hub from 2023 onward, locks one relative orbit per hub, and saves one early available acquisition per calendar month. The catalog limit shortens the initial Rotterdam and Fujairah histories. Daily runs fill missing months and preserve accepted rows. The initial archive has 209 scenes.

For each mapped tank of radius at least 25 m, use a VV grayscale rendering clipped to 0–3 and quantized to 8 bits. Compute log((1 + mean inside radius)/(1 + mean in annulus 1.3–1.8 radii)). Require masks, at least 12 pixels per region and five tanks. The hub signal is the median. Charts are independently scaled. This is a unitless contrast index. Surrounding tanks, surface moisture, mixed products, view geometry, specular returns and the finite resolution can dominate it. Intensity alone supplies neither interferometric phase nor an identified floating-roof height.

## Calibration

For Cushing, match the nearest EIA Friday within three days. Fit a linear mapping to million barrels from at least 12 previous available matches and compare with the last matched inventory. In 36 chronological tests, errors averaged 3.215 million barrels versus 1.996 million for carry. This rules out using this fit operationally. Scene availability is approximated by four days after acquisition or one day after processing, whichever is later when processing metadata exists. The same assumption applies to the replay. See [inventory evidence](CALIBRATION.md) for geographic and product scope. No suitable time series of matching tank-level observations was verified for the other four hubs. No barrel volumes are inferred for them.

## Reproduction

Run python -m unittest and python -c "from radar import report; report()" at repository root to reproduce from the saved archive. To refresh, run python upgrade.py after volume_replay.py and then python radar.py. The scheduled workflow uses the same steps. Each monitoring/radar.json history row contains target date, daily estimate, radar-adjusted estimate, observed WTI and training count. Calibration matches follow the format in CALIBRATION.md.

Use the change between the two most recent available monthly readings per hub, with the newest at most 55 days old at Thursday cutoff. Require all five. Fit ridge regression without intercept on the daily forecast residual with training-only standard deviations and fixed penalty 100. Use only outcomes through the prior Friday, with a minimum of 26 training observations. Compare both predictions on exactly the same target dates. The shorter evaluation window explains why daily model error differs from the full 103-week comparison.
