# Contributing to PETROSCOPE

Fork the repo, create a branch and follow the local setup in the README. Run `python -m unittest` before opening a pull request. For forecasting changes, run `python history.py` and include matched-week error against the last-value baseline for each target.

Explain what changed, which data was available at forecast time, and how you tested it. Keep existing predictions and first-seen outcomes intact. Label historical reconstructions separately. Document source terms and availability dates for new data. Keep credentials, proprietary imagery and private observations out of commits, logs and issues.

Useful starting points include testing cloud masks, quantifying image alignment error and adding release-time data vintages. Include a small reproducible fixture with new processing code.
