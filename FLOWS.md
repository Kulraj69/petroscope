# Market flows and WTI

[Dashboard](https://petroscope-cushing.kulraj-1343.chatgpt.site/#flows) · [Matched predictions and outcomes](monitoring/flows.json)

## Data

* [IMF PortWatch](https://portwatch.imf.org/) daily chokepoint data via [ArcGIS](https://www.arcgis.com/home/item.html?id=3da2b9ca97684916b75c4013f95d18ab). Counts and estimated tanker capacity include non-crude traffic. The same vessel can cross several corridors. Never sum the routes as independent oil shipments. Port arrivals, actual loads and departures remain unverified.
* [EIA](https://www.eia.gov/petroleum/supply/weekly/) weekly US refinery crude inputs in thousand barrels per day and utilization in percent from monitoring/signals.csv. Changes may reflect demand, maintenance or outages. No individual shutdown is inferred.
* [WTI contracts](https://www.tradingview.com/symbols/NYMEX-CL1!/contracts/) provide a delayed indicative nearby minus following spread. Skip expired months, reject unequal bar timestamps and bars over five days old. Displayed dates refer to the quote bars in UTC. No settlement or real-time guarantee. Display only. EIA RCLC1 and RCLC2 workbooks stopped in April 2024, so no futures feature was added to the 2025–26 comparison.

## Test design

Use python flows.py after signals.py, volume_replay.py and upgrade.py. The scheduled workflow adds --issue. Each Thursday estimate targets the following Friday's weekly average. Use refinery data through the prior Friday and tanker periods ending eight days before that Friday. Historical availability is assumed, since the sources are revised. A missing day excludes the affected period.

Each lane compares the last seven days of transits with the previous four-week weekly average. The disruption model uses the portion of a decline exceeding 25 percentage points. This is a traffic anomaly, with no geopolitical cause assigned. The refinery model uses changes in runs and utilization. Each model fits the daily price forecast residual using a 52-observation rolling ridge regression with penalty 80 after 20 eligible observations. Training uses only targets through the origin Friday. The adaptive forecast combines these three challengers and the daily price, weighting by 1/(1+MAE) on up to 26 earlier matched predictions. Start with equal weights. This adapts to replay errors, including revised data, separately from prospective scoring.

The rows field gives target Friday, observed WTI and model estimates. The first 82 paired observations gave adaptive MAE 4.4354 versus daily 4.4970 USD per barrel. The estimated saving has an eight-week circular block bootstrap interval spanning zero (5,000 draws, seed 42). This does not establish a trading advantage.

## Forward record

When a daily forecast exists, the workflow can issue one adaptive estimate per origin from Thursday to Sunday UTC before target week. No historical calls are backfilled. The scorecard retains the weekly carry comparison and adds daily_error for a paired benchmark. The raw ledger and Git history preserve the original calls. Missing input or failed updates should never be treated as zero traffic. Check the reporting dates before interpreting a signal.
