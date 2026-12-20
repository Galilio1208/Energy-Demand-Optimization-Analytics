"""Check the historical control window, limited information and ledger provenance."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

from analysis import backtest, load, schedule
from review import review
from timing import historical_start, timing_comparison


class TimingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load()
        cls.days, cls.summary = backtest(cls.data)

    def test_same_event_days(self):
        comparison = timing_comparison(self.data, self.days)
        expected = self.summary.astype({"year": "int64"}).set_index(["year", "policy"]).sort_index()
        observed = comparison.set_index(["year", "policy"]).sort_index()
        for new, old in [("calls", "calls"), ("forecast_hits", "hits"),
                         ("forecast_usd_per_mw", "margin_usd_per_mw")]:
            pd.testing.assert_series_equal(observed[new], expected[old], check_names=False)
        self.assertEqual(comparison.groupby("policy").historical_hits.sum().to_dict(),
                         {"Fixed": 10, "Paced": 15})
        self.assertEqual(comparison.historical_first_he.tolist(), [16, 16, 17, 17, 18, 18, 18, 18])

    def test_training_excludes_current_and_future_summers(self):
        changed = self.data.copy()
        changed.loc["2023":, "actual_he"] = 1
        self.assertEqual(historical_start(changed, 2023), historical_start(self.data, 2023))
        changed["actual_he"] = 20
        self.assertEqual(historical_start(changed, 2024), 18)

    def test_no_dispatch_and_invalid_limits(self):
        sample = self.data.iloc[:3]
        self.assertTrue(schedule([1, 2], sample, "Paced", 0).first_he.isna().all())
        for bad in (-1, 0.5, True):
            with self.assertRaises(ValueError):
                schedule([1, 2], sample, "Fixed", bad)

    def test_ledger_can_balance_with_wrong_source_or_window(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp)
            self.summary.to_csv(out / "annual.csv", index=False)
            for column, message in [("forecast_mw", "Source"), ("first_he", "Schedule")]:
                corrupted = self.days.reset_index()
                row = corrupted[corrupted.outcome == "Off-target"].index[0]
                corrupted.loc[row, column] += 1
                corrupted.to_csv(out / "daily_decisions.csv", index=False)
                with self.assertRaisesRegex(ValueError, message):
                    review(out)
