"""Rolling absolute-error bands for the daily WTI benchmark."""
from datetime import date, timedelta
from math import ceil


def band(history, origin, forecast):
    errors = sorted((target, abs(actual - prediction))
                    for target, _, prediction, actual, _ in history if target <= origin)[-52:]
    if len(errors) < 26:
        return None
    radius = sorted(e for _, e in errors)[ceil(.8 * (len(errors) + 1)) - 1]
    return dict(low=round(forecast-radius, 2), high=round(forecast+radius, 2),
                n=len(errors), through=errors[-1][0])


def assess(history):
    checks = []
    for target, _, prediction, actual, _ in history:
        origin = str(date.fromisoformat(target) - timedelta(days=14))
        limits = band(history, origin, prediction)
        if limits:
            checks.append([target, limits['low'], actual, limits['high']])
    return dict(checks=checks, hits=sum(bool(lo <= actual <= hi) for _,lo,actual,hi in checks))
