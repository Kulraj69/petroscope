# Rehoboam optical experiment

[Private ledger](monitoring/atlas-optical.json) · [Public control and storage forecast](https://github.com/Kulraj69/vivarium/blob/forecast-data/energy-ledger.json) · [Scheduled job](.github/workflows/atlas-optical.yml)

Does an optical change at Cushing add information about a future 10% move in weekly Brent, after accounting for reported inventories? This is independent of the WTI and local inventory regressions in Petroscope. The dates, targets and scores are different.

The private job reads the public JSON and the local [observation snapshot](monitoring/current.json). Only the private repository receives the result. The public application requires no access token or private imagery. The bridge fetches no remote code.

1. Accept a reference no older than 36 hours. Freeze at most one private observation per target before the start of the target week. Resolve previously paired rows even when there is no usable new image.
2. Use the newest valid pair of Sentinel-2 observations from tile 14SQE, spaced 2–14 days apart. The newest must be at most 10 days old and the catalog check at most 48 hours old. Require at least ten shared footprints out of 19. The feature is the median absolute change in visible intensity on those same footprints. Clouds, shadows, sunlight, snow and alignment can all affect it. It is not calibrated to oil volume.
3. Collect 12 resolved weekly examples before issuing an optical estimate. No historical reconstruction is counted as a live prediction. Then choose eight earlier examples with the closest optical changes. Add their summed storage-model residuals divided by 16 to the public storage probability, clipping to [0,1]. The extra eight zero-residual observations shrink noisy corrections toward zero.
4. Compare mean Brier losses for the original, storage and augmented estimates only on the same resolved, post-warmup targets. Record issue times, training counts and neighbor IDs. Scores stay null before resolution. The optical arm can use later information before the target starts. This comparison cannot establish causal effects or predictive skill from a handful of cases.

Run `python3 -m unittest test_atlas_bridge` and then `python3 atlas_bridge.py` from the repository root. The scheduled job shares the Cushing writer lock with the collector. To inspect the first readings, open the private ledger. Pending rows without an augmented value are training examples.
