"""Independently reconcile annual scores against exported decisions in SQLite."""
from contextlib import closing
from pathlib import Path
import sqlite3

import pandas as pd

ROOT = Path(__file__).resolve().parent


def review(output=ROOT / "outputs"):
    from analysis import BUDGET, TARGETS, CREDIT, DELIVERY, FEE, COST, BLOCK, POLICIES, TEST_YEARS

    daily = pd.read_csv(output / "daily_decisions.csv")
    annual = pd.read_csv(output / "annual.csv")
    keys = {(p, y) for p in POLICIES for y in TEST_YEARS}
    if set(zip(annual.policy, annual.year)) != keys:
        raise ValueError("Missing or unexpected policy years")
    if annual.isna().any().any() or daily.drop(columns="first_he").isna().any().any():
        raise ValueError("Unexpected null values")
    # A ledger can balance financially despite having the wrong date or call hour.
    # Check input provenance and reconstruct calls before the SQL settlement audit.
    from analysis import load, schedule
    source = load()
    for policy, year in sorted(keys):
        dates = source.index[source.index.year == year]
        selected = daily.loc[(daily.policy == policy) & daily.date.str.startswith(str(year))]
        observed = selected.set_index("date").sort_index()
        if not observed.index.equals(dates.strftime("%Y-%m-%d")):
            raise ValueError(f"Invalid calendar for {policy} {year}")
        inputs = source.loc[dates]
        if not observed[inputs.columns].eq(inputs.to_numpy()).all().all():
            raise ValueError(f"Source mismatch for {policy} {year}")
        history = source[source.index.year.isin(range(year - 3, year))]
        plan = schedule(history.forecast_mw, inputs[["forecast_mw", "forecast_he"]], policy)
        plan.index = observed.index
        try:
            pd.testing.assert_frame_equal(observed[plan.columns], plan, check_dtype=False,
                                          atol=0.000501, rtol=0)
        except AssertionError as err:
            raise ValueError(f"Schedule mismatch for {policy} {year}") from err
    with closing(sqlite3.connect(":memory:")) as db:
        daily.to_sql("decisions", db, index=False)
        annual.to_sql("annual", db, index=False)
        db.execute("CREATE UNIQUE INDEX daily_key ON decisions(policy, date)")
        db.execute("CREATE UNIQUE INDEX annual_key ON annual(policy, year)")
        db.execute("CREATE TABLE contract(cap, target_days, credit, delivery, fee, cost, duration)")
        db.execute("INSERT INTO contract VALUES (?, ?, ?, ?, ?, ?, ?)",
                   (BUDGET, TARGETS, CREDIT, DELIVERY, FEE, COST, BLOCK))
        db.executescript((ROOT / "audit.sql").read_text())
        errors = db.execute("SELECT * FROM exceptions").fetchall()
        if errors:
            raise ValueError(f"Reconciliation failed: {errors}")
        monthly = pd.read_sql_query("SELECT * FROM monthly ORDER BY policy, month", db)
        monthly.to_csv(output / "monthly.csv", index=False)
    print(f"SQLite reconciled {len(daily)} decisions to {len(annual)} policy years.")


if __name__ == "__main__":
    review()
