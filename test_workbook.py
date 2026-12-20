"""Reconcile saved Excel values to the public base case without opening Excel."""
import csv
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent


class ExcelReleaseTest(unittest.TestCase):
    def test_published_snapshot(self):
        # Check the last saved values only. Excel recalculates the editable model.
        with ZipFile(ROOT / "Dispatch.xlsx") as book:
            sheet = ET.fromstring(book.read("xl/worksheets/sheet1.xml"))
            strings = ["".join(t.itertext()) for t in
                       ET.fromstring(book.read("xl/sharedStrings.xml"))]
        values = {}
        for cell in sheet.iterfind(".//{*}c"):
            v = cell.findtext("{*}v")
            self.assertNotEqual(cell.get("t"), "e", cell.get("r"))
            if v is not None:
                if cell.get("t") == "s":
                    v = strings[int(v)]
                elif cell.get("t", "n") == "n":
                    v = float(v)
                values[cell.get("r")] = v

        with (ROOT / "outputs/annual.csv").open(newline="", encoding="utf-8") as source:
            rows = list(csv.DictReader(source))
        self.assertEqual(len(rows), 8)
        for i, row in enumerate(rows, start=13):
            self.assertEqual(values[f"B{i}"], row["policy"])
            for col, field in zip("CDEH", ["year", "calls", "hits", "margin_usd_per_mw"]):
                self.assertAlmostEqual(values[f"{col}{i}"], float(row[field]))
        self.assertEqual(values["H6"] - values["H7"], 637.5)
        self.assertEqual((values["I6"], values["I7"]), (-9075, -150))
