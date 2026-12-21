"""Refresh a portable Tableau workbook and check its references and results."""
import csv
from decimal import Decimal
from io import StringIO
from pathlib import Path
import xml.etree.ElementTree as ET
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent
CSV = "Data/annual.csv"
BOOK = "Dispatch.twb"
PACKAGE = ROOT / "Dispatch.twbx"


def check(condition, message):
    if not condition:
        raise ValueError(message)


SHEETS = {"Summer contribution": "margin_usd_per_mw", "Hits out of 10": "hits",
          "Calls out of 12": "calls"}


def validate(book, data):
    root = ET.fromstring(book)
    connection = root.find(".//connection[@class='textscan']")
    check(connection is not None and
          f"{connection.get('directory')}/{connection.get('filename')}" == CSV,
          "Unexpected data source path")
    rows = csv.DictReader(StringIO(data.decode("utf-8")))
    relations = root.findall(".//relation")
    check(len(relations) == 2, "Expected logical and physical CSV relations")
    leaf, = root.findall(".//named-connection")
    for relation in relations:
        check(relation.get("connection") == leaf.get("name") and
              relation.get("table") == "[annual#csv]", "Broken CSV reference")
        check([c.get("name") for c in relation.findall("columns/column")] == rows.fieldnames,
              "CSV headers differ from the Tableau relation")
    datasource = root.find("datasources/datasource")
    fields = {c.get("name") for c in datasource.findall("column")}
    sheets = set()
    for sheet in root.findall("worksheets/worksheet"):
        sheets.add(sheet.get("name"))
        dep = sheet.find("table/view/datasource-dependencies")
        check(dep.get("datasource") == datasource.get("name"), "Broken data source")
        refs = set()
        for item in dep.findall("column-instance"):
            check(item.get("column") in fields, "Missing data source column")
            refs.add(f"[{dep.get('datasource')}].{item.get('name')}")
        for element in sheet.findall(".//encodings/*"):
            check(element.get("column") in refs, "Missing field on Marks card")
        prefix = f"[{datasource.get('name')}]."
        measure = prefix + f"[sum:{SHEETS.get(sheet.get('name'))}:qk]"
        check(sheet.findtext("table/cols") == measure and measure in refs, "Incorrect metric on axis")
        dims = [prefix + "[none:year:ok]", prefix + "[none:policy:nk]"]
        check(sheet.findtext("table/rows").strip("()").split(" / ") == dims
              and set(dims) <= refs, "Missing year or policy split")
        enc = sheet.find(".//encodings")
        check(enc.find("color").get("column") == dims[1] and
              enc.find("text").get("column") == measure, "Inconsistent mark label or colour")
        check(sheet.find(".//mark").get("class") == "Bar", "Expected bar chart")
    check(len(root.findall("worksheets/worksheet")) == 3 and set(SHEETS) == sheets == {
        z.get("name") for z in root.findall(".//zone[@name]")
    } == {v.get("name") for v in root.findall(".//viewpoints/viewpoint")},
          "Dashboard references do not match the three worksheets")

    results = {}
    for r in rows:
        key = r["policy"], int(r["year"])
        check(key not in results, f"Duplicate policy and year {key}")
        hits, calls = int(r["hits"]), int(r["calls"])
        check(0 <= hits <= calls <= 12, f"Invalid calls or hits for {key}")
        wrong, skipped, exhausted = (int(r[k]) for k in ("wrong_hour", "no_call", "missed_after_cap"))
        check(hits + wrong + skipped == 10 and 0 <= wrong <= calls - hits
              and 0 <= exhausted <= skipped, "Peak count mismatch")
        margin = Decimal(r["margin_usd_per_mw"])
        check(5100 * hits - 18000 - Decimal("637.5") * calls == margin,
              f"Unexpected contract economics for {key}")
        results[key] = hits, calls, margin
    check(set(results) == {(p, y) for p in ("Fixed", "Paced") for y in range(2022, 2026)},
          "Expected both policies for every summer")
    difference = [sum(row[i] * (1 if p == "Paced" else -1)
                      for (p, year), row in results.items()) for i in range(3)]
    check(difference == [1, 12, -2550], "Refresh dashboard headline before publishing")


def main():
    files = {BOOK: (ROOT / BOOK).read_bytes(),
             CSV: (ROOT.parent / "outputs/annual.csv").read_bytes()}
    validate(files[BOOK], files[CSV])
    (ROOT / CSV).parent.mkdir(exist_ok=True)
    (ROOT / CSV).write_bytes(files[CSV])
    with ZipFile(PACKAGE, "w") as archive:
        for name, contents in files.items():
            archive.writestr(ZipInfo(name), contents, compress_type=ZIP_DEFLATED)
    verify_package()
    print("Validated three worksheets, eight policy-year records and the packaged CSV.")


def verify_package(path=PACKAGE):
    """Check a committed or downloaded package independently of the rebuild step."""
    expected = {BOOK: (ROOT / BOOK).read_bytes(), CSV: (ROOT.parent / "outputs/annual.csv").read_bytes()}
    check((ROOT / CSV).read_bytes() == expected[CSV], "Stale local Tableau extract")
    with ZipFile(path) as archive:
        check(archive.testzip() is None and sorted(archive.namelist()) == sorted(expected),
              "Invalid archive or duplicate file")
        check(all(archive.read(k) == v for k, v in expected.items()), "Package differs from source")
        validate(archive.read(BOOK), archive.read(CSV))


if __name__ == "__main__":
    main()
