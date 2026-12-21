"""Checks for path-dependent delivery and packaged Tableau evidence."""
from decimal import Decimal as D
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from zipfile import ZipFile

from repeat_dispatch import OUT, exposures, scenarios
from tableau.package import BOOK, CSV, PACKAGE, ROOT, validate, verify_package


def read(name):
    with (OUT / name).open(newline="", encoding="utf8") as f:
        return list(csv.DictReader(f))


class StressTests(TestCase):
    def setUp(self):
        self.rows = read("daily_decisions.csv")
        self.book = exposures(self.rows)

    def test_independent_of_sort_and_no_cross_year_carry(self):
        self.assertEqual(exposures(reversed(self.rows)), self.book)
        for row in self.rows:
            row.update(first_he="17", outcome="Hit")
        for r in exposures(self.rows).values():
            self.assertEqual((r.calls, r.repeat_calls, r.repeat_hits), (92, 91, 91))

    def test_missing_day_or_duplicated_decision_invalidates_repeat_flag(self):
        for bad in (self.rows[1:], self.rows + self.rows[:1]):
            with self.assertRaises(ValueError):
                exposures(bad)

    def test_constant_delivery_recovers_all_settlements(self):
        for row in read("annual.csv"):
            case = self.book[row["policy"], int(row["year"])]
            self.assertEqual(case.contribution(85, 250, 0), 100 * D(row["margin_usd_per_mw"]))

    def test_differential_delivery_and_skip_option(self):
        runs = list(scenarios(self.book))
        self.assertEqual(len(runs), 60)
        outcomes = {r[:4]: r[4:] for r in runs}
        base = outcomes[85, 250, 0, "none"]
        self.assertEqual((base[0] - base[1], base[-1]), (D("637.50"), "Fixed"))
        self.assertEqual(outcomes[70, 250, 0, "none"][:2], (D("243.75"), D("393.75")))
        self.assertEqual(outcomes[70, 250, 2000, "none"][-1], "Decline")
        self.assertEqual(outcomes[85, 250, 0, 2022][-1], "Paced")
        self.assertEqual([list(map(str, r)) for r in runs],
                         [list(r.values()) for r in read("repeat_scenarios.csv")])


class DistributionTests(TestCase):
    def test_offline_assets(self):
        verify_package()
        page = (OUT.parent / "dashboard.html").read_text(encoding="utf8")
        self.assertNotRegex(page.lower(), r"<script[^>]+src=|<link[^>]+stylesheet|@import|fetch\(")

    def test_semantic_axis_check(self):
        xml = (ROOT / BOOK).read_bytes()
        # A valid field can be placed on the wrong sheet without breaking XML.
        altered = xml.replace(b"<cols>[federated.ciso].[sum:hits:qk]",
                              b"<cols>[federated.ciso].[sum:calls:qk]")
        with self.assertRaisesRegex(ValueError, "Incorrect metric"):
            validate(altered, (ROOT / CSV).read_bytes())

    def test_reject_stale_csv_even_with_valid_archive(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / PACKAGE.name
            with ZipFile(path, "w") as archive:
                archive.writestr(BOOK, (ROOT / BOOK).read_bytes())
                archive.writestr(CSV, (ROOT / CSV).read_bytes() + b"\n")
            with self.assertRaisesRegex(ValueError, "differs from source"):
                verify_package(path)
