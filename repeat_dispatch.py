"""Stress delivery after consecutive calls. All changes hold dispatch dates fixed."""
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from itertools import product
from pathlib import Path
import csv

OUT = Path(__file__).resolve().parent / "outputs"
YEARS = (2022, 2023, 2024, 2025)
POLICIES = ("Fixed", "Paced")


@dataclass(frozen=True)
class Exposure:
    calls: int
    hits: int
    repeat_calls: int
    repeat_hits: int

    def contribution(self, repeat_pct, cost, overhead):
        """Return USD cents per enrolled MW. Rate applies to both revenue and cost."""
        if not 0 <= repeat_pct <= 100 or min(cost, overhead) < 0:
            raise ValueError("Check delivery, cost and overhead")
        hit_units = 85 * (self.hits - self.repeat_hits) + repeat_pct * self.repeat_hits
        call_units = 85 * (self.calls - self.repeat_calls) + repeat_pct * self.repeat_calls
        return 6000 * hit_units - 3 * cost * call_units - 100 * (18000 + overhead)


def exposures(rows):
    ledger = {(p, y): {} for p, y in product(POLICIES, YEARS)}
    for r in rows:
        day = date.fromisoformat(r["date"])
        bucket = ledger[r["policy"], day.year]
        if day in bucket:
            raise ValueError("Duplicate decision")
        called = bool(r["first_he"])
        if called != (r["outcome"] in ("Hit", "Wrong hour", "Off-target")):
            raise ValueError("Outcome inconsistent with event")
        bucket[day] = called, r["outcome"] == "Hit"
    result = {}
    for key, days in ledger.items():
        start = date(key[1], 7, 1)
        if set(days) != {start + timedelta(days=i) for i in range(92)}:
            raise ValueError("Incomplete dispatch calendar")
        calls = {day for day, (called, _) in days.items() if called}
        hits = {day for day, (_, hit) in days.items() if hit}
        repeats = {day for day in calls if day - timedelta(days=1) in calls}
        result[key] = Exposure(len(calls), len(hits), len(repeats), len(hits & repeats))
    return result


def dollars(cents, n=1):
    return (Decimal(cents) / (100 * n)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def scenarios(book):
    for rate, cost, overhead, omit in product((55, 70, 85), (150, 250), (0, 2000), (None, *YEARS)):
        years = [y for y in YEARS if y != omit]
        values = [[book[p, y].contribution(rate, cost, overhead) for y in years] for p in POLICIES]
        fixed, paced = (sum(v) for v in values)
        if max(fixed, paced) <= 0:
            choice = "Decline"
        elif fixed == paced:
            choice = "Tie"
        else:
            choice = "Fixed" if fixed > paced else "Paced"
        yield (rate, cost, overhead, omit or "none", dollars(fixed, len(years)), dollars(paced, len(years)),
               dollars(min(values[0])), dollars(min(values[1])), choice)


def run(path=OUT):
    with (path / "daily_decisions.csv").open(encoding="utf8", newline="") as stream:
        book = exposures(csv.DictReader(stream))
    with (path / "repeat_events.csv").open("w", newline="", encoding="utf8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["policy", "year", "calls", "hits", "repeat_calls", "repeat_hits"])
        for key, row in book.items():
            writer.writerow([*key, row.calls, row.hits, row.repeat_calls, row.repeat_hits])
    with (path / "repeat_scenarios.csv").open("w", newline="", encoding="utf8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["repeat_delivery_pct", "usd_per_mwh", "overhead_usd_per_mw", "omit_summer",
                         "fixed_mean", "paced_mean", "fixed_min", "paced_min", "best_mean_vs_zero"])
        writer.writerows(scenarios(book))


if __name__ == "__main__":
    run()
