# Tableau | Peak dispatch review

Open [Dispatch.twbx](Dispatch.twbx) in **Tableau Desktop 2026.1 or later**. The package carries eight policy-year observations and has no external database connection. For direct editing, keep [Dispatch.twb](Dispatch.twb) alongside [Data/annual.csv](Data/annual.csv).

Start on **Dispatch review** and compare the same pair of rows across all three charts. Hover over a bar to see how many target peaks the policy missed because it called the wrong block, skipped the day or had already exhausted its event budget. Budget exhaustion is a subset of skipped peaks.

The fixed rule earned more across the four modeled summers. The paced rule reduced the worst single-summer loss from $9,075 to $150 per enrolled MW. Its one additional hit earned $5,100, while 12 additional calls cost $7,650. These figures use the illustrative contract in the [analysis](../README.md).

## Rebuild

Run these commands from the project root with the analysis dependencies installed.

```sh
python analysis.py
python tableau/package.py
```

The second command reads [annual.csv](../outputs/annual.csv), verifies the header, unique keys, event limits, peak counts and contract calculations, then refreshes the local CSV and packages it with the editable workbook. If the headline figures change, update the dashboard text and the corresponding check before shipping a new version.

## Verification

The XML passed a syntax check against [Tableau’s 2026.1 schema](https://github.com/tableau/tableau-document-schemas/tree/main/schemas/2026_1) using local declarations for unused XML and user namespace imports. The packaging script independently checks sheet references, marks, shelves, ZIP integrity and source bytes. Native rendering remains unverified.

For a desktop acceptance check, open the package away from the source folder. Confirm it opens without a file prompt, renders eight bars in each panel and shows the following values on hover.

| Summer and rule | Contribution per MW | Peak hits | Calls |
|---|---:|---:|---:|
| 2022 fixed | $15,150 | 8 | 12 |
| 2025 fixed | −$9,075 | 2 | 2 |
| 2025 paced | −$150 | 5 | 12 |

## Release tests

Run `python -m unittest test_dispatch_stress.DistributionTests -v` from the project root to inspect the shipped workbook before rebuilding. The tests compare the stored XML and CSV with the editable sources, check that year and policy are present on every sheet and verify the exact measure on each axis and label. Negative tests substitute a different valid measure and a stale CSV to confirm both fail.

The [repeat-delivery scenarios](../outputs/repeat_scenarios.csv) have a different grain. Keep them separate from the eight annual rows in this workbook.
