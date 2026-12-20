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


def validate(book, data):
    root = ET.fromstring(book)
    connection = root.find(".//connection[@class='textscan']")
    check(connection is not None and
          f"{connection.get('directory')}/{connection.get('filename')}" == CSV,
          "Unexpected data source path")
    rows = csv.DictReader(StringIO(data.decode("utf-8")))
    for relation in root.findall(".//relation"):
        check([c.get("name") for c in relation.findall("columns/column")] == rows.fieldnames,
              "CSV headers differ from the Tableau relation")
    check(root.find(".//relation").get("table") == "[annual#csv]", "CSV table mismatch")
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
        check(sheet.findtext("table/cols") in refs, "Invalid measure")
        check(set(sheet.findtext("table/rows").strip("()").split(" / ")) <= refs,
              "Invalid dimension")
    check(len(sheets) == 3 and sheets == {
        z.get("name") for z in root.findall(".//zone[@name]")
    } == {v.get("name") for v in root.findall(".//viewpoints/viewpoint")},
          "Dashboard references do not match the three worksheets")

    results = {}
    for r in rows:
        key = r["policy"], int(r["year"])
        check(key not in results, f"Duplicate policy and year {key}")
        hits, calls = int(r["hits"]), int(r["calls"])
        check(0 <= hits <= calls <= 12, f"Invalid calls or hits for {key}")
        check(hits + int(r["wrong_hour"]) + int(r["no_call"]) == 10, "Peak count mismatch")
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
    with ZipFile(PACKAGE) as archive:
        check(archive.testzip() is None and set(archive.namelist()) == set(files),
              "Invalid archive")
        check(all(archive.read(k) == v for k, v in files.items()), "Package differs from source")
    print("Validated three worksheets, eight policy-year records and the packaged CSV.")


if __name__ == "__main__":
    main()
