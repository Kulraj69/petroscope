# Can satellite shadows help forecast WTI?

[Live experiment](https://petroscope-cushing.kulraj-1343.chatgpt.site/#volume) · [Matched weekly predictions](monitoring/volume_replay.csv) · [Latest metrics](monitoring/volume.json) · [Tank records](monitoring/geometry) · [Issued forecasts](RESULTS.md)

## What was measured

The launch archive contains 235 Sentinel-2 L2A scenes from 2023–2026 across five hubs. Only 73 tank-scene pairs across 28 distinct tanks passed the exploratory geometric filter. Rotterdam supplied 52 pairs and Fujairah 21. No qualifying inner edge was found in Cushing, Houston or Singapore. Missing observations do not mean empty tanks. There is no measured inventory ground truth for these individual roofs.

For a **confirmed external floating roof** in an orthorectified, nearly vertical view, a rim shadow of horizontal length L implies a roof gap of approximately L times the tangent of solar elevation. Gross liquid volume in barrels is approximately 6.28981 times pi times radius squared times (shell height minus gap), with distances in meters. Calibration requires a tank strapping table, roof displacement, dead space and correction for viewing geometry. For background see [optical shadow methods](https://www.mdpi.com/2072-4292/11/7/793) and [high-resolution SAR](https://elib.dlr.de/142408/1/IEEE%20JSTARS%20-%20Oil%20storage.pdf).

**These are conditional scenarios, not verified barrels.** Roof type, product and in-service status remain unverified. OpenStreetMap height tags give 18 m for the Fujairah candidates. For other hubs 18 m is a scenario, tested at 12 and 24 m. A one-pixel displacement at 45 degrees changes inferred height by 10 m. The low/high values combine that pixel perturbation with height scenarios, not a statistical confidence interval. Errors from registration, saturation, roof clutter, fixed roofs or incorrect shadow identification can exceed them. Totals sum only qualifying tanks in one scene. Do not compare totals across changing subsets.

## Reproduction

Install requirements and run `python volume_replay.py` to replay stored observations. Run `python -m unittest` to test masks, geometry and timing. Daily Actions checks for the prior closed month via `python volume.py`. The December 2026 launch images are provisional and excluded until replaced. `python volume_replay.py --issue` also archives new eligible predictions before the target week. The scorecard retains the original forecast.

1. The [ODbL registry](GLOBAL.md) uses © OpenStreetMap contributors. Keep only oil-tagged tanks with radius at least 25 m, excluding three damaged-building tags. Scenes contain modified Copernicus Sentinel data via Microsoft Planetary Computer. Select a covering scene with low tile cloud cover per month. For an individual scene use the recorded item ID and registry bounding box with hubs.band for visual and SCL, and volume.extract with the item's STAC properties. Raw pixels are fetched on demand.
2. Exclude solar elevations outside 10–61 degrees and require at least 14 usable pixels and 90% valid footprint. Fit a displaced rim along the solar axis using a 65% opposite-side brightness threshold. Reject offsets below 10 m, poor fits and implausible gaps. The 1 m search grid does not confer 1 m resolution. Each stored tank array holds estimated gap in meters, then low, central and high barrel scenarios.
3. The geometry feature divides the sum of central scenarios by summed modeled capacity for those same roofs. Center around half capacity, encode missing as zero, and expire after 62 days. The separate optical model uses median opposite-minus-sunward intensity divided by 255. The coverage control uses presence alone.
4. Availability is approximated as two days after the later of next month start or product generation, and no earlier than ingestion for new updates. The EIA observation week is assumed available the next Thursday. Fit on the last 260 eligible weekly positions with targets through the input week. Predict the WTI average two Fridays ahead. Compare identical dates. Input features, archive coverage, revised EIA data and registry selection are retrospective. This is an exploratory test without a sealed holdout.

## Launch replay through December 18, 2026

Mean absolute errors in USD per barrel. Lower is better.

| Period | Weeks | Carry | Original | Contrast | Coverage only | Geometry |
|---|---:|---:|---:|---:|---:|---:|
| 2025 | 52 | 2.6310 | 2.4890 | 2.3803 | 2.4986 | 2.3774 |
| 2026 | 51 | 7.2335 | 7.5053 | 7.5330 | 7.5584 | 7.1595 |
| Combined | 103 | 4.9099 | 4.9728 | 4.9316 | 5.0039 | 4.7453 |
| At least one eligible geometry hub | 54 | 5.5478 | 5.6115 | 5.4420 | 5.6394 | 5.2383 |

Geometry reduced replay error by 4.6% versus the original and 3.4% versus persistence. An eight-week circular block resample of paired errors gives an exploratory 95% range of 0.085–0.391 USD/bbl in favor of geometry. This does not address model selection, data revisions, or the sparse and changing physical sample. Retain the original model and compare newly issued forecasts before promotion. Validate actual volumes with same-date operator readings or licensed high-resolution imagery and verified roof metadata.
