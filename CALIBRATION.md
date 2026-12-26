# What the imagery can measure

Use python upgrade.py after volume_replay.py in the repository root. The daily workflow does both and scorecard.py scores eligible issues. The audit object in monitoring/volume.json includes the comparisons, raw matches and reference metadata.

## Image provenance

One registry point per hub was queried against [Esri World Imagery layer 0](https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/0). See monitoring/references.json for coordinates, dates, resolutions and suppliers. These are free-to-view references. No permission to extract, train on or redistribute third-party tiles is assumed. [Wayback](https://livingatlas.arcgis.com/wayback/) lets visitors inspect earlier maps. Its publication dates may differ from acquisition dates. The analytical series remains Sentinel-2.

## Inventory evidence

Cushing had no accepted geometry. We tested whether scene contrast could estimate [EIA Cushing stocks](https://www.eia.gov/dnav/pet/hist_xls/W_EPC0_SAX_YCUOK_MBBLw.xls) in million barrels. Each nonprovisional scene is paired with the nearest Friday within three days. An expanding linear regression uses at least twelve previously available scene pairs. The comparator carries the last matching inventory forward. This is a retrospective calibration diagnostic with revised observations, not an as-issued forecast. Contrast performed worse. No calibrated estimate is published.

Fujairah has geometry but the tanks observed change. The following checks compare samples with zone-wide oil products reported by FOIZ via S&P Global. The columns cover different populations.

| Scene | Tanks | Conditional sample bbl | Reporting week | Zone million bbl |
|---|---:|---:|---|---:|
| 2025-01-12 | 3 | 221532 | [Jan 13](https://www.spglobal.com/energy/en/news-research/latest-news/refined-products/011525-fujairah-data-oil-products-stocks-rise-again-on-jet-fuel-gasoil-gains) | 18.469 |
| 2025-03-18 | 1 | 19145 | [Mar 17](https://www.spglobal.com/energy/en/news-research/latest-news/crude-oil/031925-fujairah-data-oil-product-stocks-jump-to-11-month-high) | 21.673 |
| 2025-12-13 | 1 | 88872 | [Dec 15](https://www.spglobal.com/energy/en/news-research/latest-news/crude-oil/121725-fujairah-data-oil-product-stocks-drop-across-all-categories) | 20.142 |

No tank appears on all three dates. A multiplier from those sample sums would confuse changing coverage with changes in inventory. Rotterdam needs matched terminal stocks. Houston and Singapore lack accepted roof measurements. Independent same-tank readings, roof type and dimensions are needed for physical validation.

## WTI challenger

For a Thursday decision, use the most recent EIA [daily spot observation](https://www.eia.gov/dnav/pet/hist_xls/RWTCd.xls) dated no later than Monday and at most four days older. Skip missing windows. Compare against the prior weekly average for the same next-week target. This tests fresher information, not satellite skill. Actual publication times are unavailable in this revised workbook. Historical availability is assumed. Validate prospectively before promotion.

History columns are target Friday, daily price date, daily forecast, realized weekly average and previous weekly price. Calibration pairs contain scene date, contrast, matched Friday, stock and estimated availability. Error arrays show candidate then comparator. Never backfill an issued forecast from these replays. Only new entries before the target week can be scored as live calls.
