"""Replay a summer event budget against archived day-ahead forecasts."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "outputs"
BUDGET = 12
TARGETS = 10
BLOCK = 3
TEST_YEARS = range(2022, 2026)
POLICIES = ("Fixed", "Paced")
CREDIT = 60  # USD per kW of average delivered response in the ten peak hours
FEE = 18  # USD per enrolled kW per summer
DELIVERY = 0.85  # fraction of contracted capacity that responds
COST = 250  # USD per MWh actually curtailed


def load(path=ROOT / "data/daily_peaks.csv"):
    data = pd.read_csv(path, index_col="date", parse_dates=["date"])
    expected = pd.DatetimeIndex([
        day for year in range(2019, 2026)
        for day in pd.date_range(f"{year}-07-01", f"{year}-09-30")
    ])
    if not expected.equals(data.index):
        raise ValueError("Expected one row per summer day in chronological order")
    for field in ("actual", "forecast"):
        if not data[field + "_he"].isin(range(1, 25)).all():
            raise ValueError("Invalid hour ending")
        if not (data[field + "_mw"].gt(0) & np.isfinite(data[field + "_mw"])).all():
            raise ValueError("Invalid MW")
    if not data.adjusted_hours.isin(range(25)).all():
        raise ValueError("Invalid adjustment count")
    return data


def schedule(history, forecast, policy, budget=BUDGET):
    """Only prior summers and the current day's forecast inform each call."""
    if not isinstance(budget, int) or isinstance(budget, bool) or budget < 0:
        raise ValueError("Expected a nonnegative integer call limit")
    if policy not in POLICIES:
        raise ValueError(policy)
    remaining = budget
    calls = []
    for i, (date, day) in enumerate(forecast.iterrows()):
        fraction = (remaining / (len(forecast) - i) if policy == "Paced"
                    else budget / len(forecast))
        threshold = np.quantile(history, 1 - min(1, fraction))
        call = remaining > 0 and day.forecast_mw >= threshold
        # First hour ending of a 3h block centered on the forecast peak.
        first = int(np.clip(day.forecast_he - 1, 1, 24 - BLOCK + 1)) if call else None
        calls.append([date, remaining, threshold, first])
        remaining -= int(call)
    return pd.DataFrame(calls, columns=["date", "remaining", "threshold_mw",
                                        "first_he"]).set_index("date")


def score(data, year, policy, budget=BUDGET):
    train = data[data.index.year.isin(range(year - 3, year))]
    test = data[data.index.year == year]
    calls = schedule(train.forecast_mw, test[["forecast_mw", "forecast_he"]],
                     policy, budget)
    result = test.join(calls)
    result["target"] = result.index.isin(test.actual_mw.nlargest(TARGETS).index)
    called = result.first_he.notna()
    in_window = (result.actual_he - result.first_he).between(0, BLOCK - 1)
    result["outcome"] = np.select(
        [result.target & in_window, result.target & called, result.target, called],
        ["Hit", "Wrong hour", "No call", "Off-target"], default="Idle"
    )
    result["policy"] = policy
    return result


def margin(hits, calls, credit=CREDIT, fee=FEE, cost=COST, delivery=DELIVERY):
    """Summer contribution per enrolled MW, excluding overhead and taxes."""
    income = credit * 1000 * delivery * hits / TARGETS
    expense = fee * 1000 + calls * BLOCK * cost * delivery
    return income - expense


def backtest(data, budget=BUDGET):
    ledger = pd.concat([score(data, y, p, budget) for p in POLICIES for y in TEST_YEARS])
    rows = []
    for (policy, year), days in ledger.groupby(["policy", ledger.index.year]):
        calls = days.first_he.count()
        hits = days.outcome.eq("Hit").sum()
        wrong = days.outcome.eq("Wrong hour").sum()
        skipped = days.outcome.eq("No call").sum()
        exhausted = days.target[days.remaining == 0].sum()
        rows.append([policy, year, calls, hits, wrong, skipped, exhausted,
                     margin(hits, calls)])
    summary = pd.DataFrame(rows, columns=[
        "policy", "year", "calls", "hits", "wrong_hour", "no_call",
        "missed_after_cap", "margin_usd_per_mw"
    ])
    return ledger, summary


if __name__ == "__main__":
    data = load()
    ledger, summary = backtest(data)
    print(summary.to_string(index=False))
    from chart import render

    OUT.mkdir(exist_ok=True)
    summary.to_csv(OUT / "annual.csv", index=False, float_format="%.2f")
    ledger.to_csv(OUT / "daily_decisions.csv", float_format="%.3f")
    scenarios = []
    for cap in [8, 12, 16]:
        _, annual = backtest(data, cap)
        for policy, group in annual.groupby("policy"):
            for cost in [100, 150, 200, 250, 300, 400]:
                for delivery in [0.70, 0.85, 1.00]:
                    pnl = margin(group.hits, group.calls, cost=cost, delivery=delivery)
                    scenarios.append([policy, cap, cost, delivery, group.calls.mean(),
                                      group.hits.mean(), pnl.mean(), pnl.min()])
    pd.DataFrame(scenarios, columns=[
        "policy", "cap", "usd_per_mwh", "delivery", "avg_calls", "avg_hits",
        "mean_usd_per_mw", "worst_usd_per_mw"
    ]).to_csv(OUT / "sensitivity.csv", index=False, float_format="%.2f")
    render(summary, OUT / "summer.svg")
    from timing import timing_comparison
    timing_comparison(data, ledger).to_csv(OUT / "timing.csv", index=False, float_format="%.2f")
    from review import review

    review()
    from repeat_dispatch import run as stress_delivery

    stress_delivery()
