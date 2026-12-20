"""Isolate the value of day-ahead timing while keeping event days unchanged."""
import pandas as pd

from analysis import BLOCK, TARGETS, POLICIES, TEST_YEARS, margin


def historical_start(data, year):
    """Use only the top ten days per prior summer. Earliest tied window wins."""
    prior = []
    for season in range(year - 3, year):
        days = data.loc[data.index.year == season]
        if len(days) != 92:
            raise ValueError(f"Incomplete prior summer {season}")
        prior.extend(days.nlargest(TARGETS, "actual_mw").actual_he)
    return max(range(1, 26 - BLOCK),
               key=lambda start: sum(start <= hour < start + BLOCK for hour in prior))


def timing_comparison(data, ledger):
    """Give the two timings exactly the same call dates, costs and call cap."""
    records = []
    for year in TEST_YEARS:
        first = historical_start(data, year)
        for policy in POLICIES:
            season = ledger[(ledger.index.year == year) & (ledger.policy == policy)]
            calls = season[season.first_he.notna()]
            eligible = calls[calls.target]
            reference_hits = int(eligible.actual_he.between(first, first + BLOCK - 1).sum())
            daily_hits = int(eligible.outcome.eq("Hit").sum())
            reference = margin(reference_hits, len(calls))
            daily = margin(daily_hits, len(calls))
            records.append((year, policy, len(calls), first, reference_hits, daily_hits,
                            reference, daily, daily - reference))
    return pd.DataFrame(records, columns=[
        "year", "policy", "calls", "historical_first_he", "historical_hits", "forecast_hits",
        "historical_usd_per_mw", "forecast_usd_per_mw", "timing_difference_usd_per_mw",
    ])
