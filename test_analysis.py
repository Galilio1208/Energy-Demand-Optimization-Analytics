import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

from analysis import BUDGET, POLICIES, TARGETS, backtest, load, margin, schedule, score


class ReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load()
        cls.days, cls.annual = backtest(cls.data)

    def test_season_coverage_and_adjustments(self):
        self.assertEqual(len(self.data), 644)
        self.assertEqual(self.data.adjusted_hours.sum(), 11)
        self.assertEqual(self.data.loc["2022":].adjusted_hours.sum(), 0)
        self.assertEqual(len(self.days), 736)
        self.assertTrue(self.annual.calls.between(0, BUDGET).all())
        self.assertTrue((self.annual[["hits", "wrong_hour", "no_call"]]
                         .sum(axis=1) == TARGETS).all())

    def test_missing_day_rejected(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "gap.csv"
            self.data.iloc[1:].to_csv(path)
            with self.assertRaises(ValueError):
                load(path)

    def test_later_forecasts_and_actuals_do_not_change_early_calls(self):
        changed = self.data.copy()
        changed["actual_mw"] = 1
        changed["actual_he"] = 1
        changed.loc["2023-08-01":, "forecast_mw"] = 90000
        for rule in POLICIES:
            cols = ["first_he", "remaining", "threshold_mw"]
            before = score(self.data, 2023, rule).loc[:"2023-07-31", cols]
            after = score(changed, 2023, rule).loc[:"2023-07-31", cols]
            pd.testing.assert_frame_equal(before, after)

    def test_no_overrun_even_at_threshold_and_day_boundaries(self):
        sample = pd.DataFrame({"forecast_he": [1, 24, 4], "forecast_mw": [1, 1, 1]})
        for rule in POLICIES:
            ordered = schedule([1, 1], sample, rule, budget=2)
            self.assertEqual(ordered.first_he.dropna().tolist(), [1, 22])
            self.assertEqual(ordered.remaining.tolist(), [2, 1, 0])

    def test_sql_rejects_corrupt_settlement(self):
        from review import review

        with TemporaryDirectory() as tmp:
            out = Path(tmp)
            self.days.to_csv(out / "daily_decisions.csv")
            tampered = self.annual.copy()
            tampered.loc[0, "margin_usd_per_mw"] += 0.01
            tampered.to_csv(out / "annual.csv", index=False)
            with self.assertRaisesRegex(ValueError, "Reconciliation failed"):
                review(out)
            self.assertFalse((out / "monthly.csv").exists())

    def test_model_reconciles(self):
        self.assertEqual(margin(hits=5, calls=12), -150)
        self.assertEqual(margin(hits=0, calls=0), -18000)
        totals = self.annual.groupby("policy").sum()
        self.assertEqual(totals.hits.to_dict(), {"Fixed": 21, "Paced": 22})
        self.assertEqual(totals.calls.to_dict(), {"Fixed": 35, "Paced": 47})
        self.assertEqual(totals.margin_usd_per_mw.to_dict(),
                         {"Fixed": 12787.5, "Paced": 10237.5})
        # One extra hit in exchange for twelve extra calls.
        self.assertAlmostEqual(margin(1, 12, fee=0, cost=6000 / 36), 0)


if __name__ == "__main__":
    unittest.main()
