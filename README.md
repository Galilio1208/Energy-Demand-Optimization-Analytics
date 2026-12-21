# California grid peaks · When should customers cut demand?

[![Verify analysis](https://github.com/Galilio1208/Energy-Demand-Optimization-Analytics/actions/workflows/analysis.yml/badge.svg?branch=main)](https://github.com/Galilio1208/Energy-Demand-Optimization-Analytics/actions/workflows/analysis.yml) · [Portfolio](https://galilio1208.github.io/Galilio1208/) · [Business requirements and acceptance tests](BUSINESS_CASE.md) · [Live dashboard](https://galilio1208.github.io/Galilio1208/dashboards/energy.html)

[Interactive case study](https://galilio1208.github.io/Galilio1208/cases/energy.html) · [2-minute walkthrough](https://galilio1208.github.io/Galilio1208/cases/energy.html#film) · [Implementation, requirements and UAT](IMPLEMENTATION.md) · [Tableau workbook](tableau/Dispatch.twbx)

[Saurabh Malik](https://github.com/Galilio1208) · Python · pandas · SQLite · Tableau · Excel · [Download project ZIP](https://github.com/Galilio1208/Energy-Demand-Optimization-Analytics/archive/refs/heads/main.zip)

**Covering one more peak took twelve extra calls.** For a demand response operator limited to twelve three-hour events each summer, a fixed trigger earned **$637.50 more per MW per summer** on average in this replay. Adjusting the trigger as the season progressed reduced the worst modeled loss from $9,075 to $150 per MW.

[Executive decision memo](DECISION.md) · [Annual results](outputs/annual.csv) · [Daily decisions](outputs/daily_decisions.csv) · [Data provenance](data/README.md)

![Four summer comparisons. Fixed dispatch earned more in 2022 and 2023. Pacing earned more in 2024 and 2025.](outputs/summer.svg)

The [U.S. Energy Information Administration](https://www.eia.gov/electricity/gridmonitor/) supplies the California ISO forecasts and measured demand. All prices, delivery rates and settlement rules are illustrative. The dollar figures describe a simulation.

## Explore the contract

[Download the interactive dashboard](https://github.com/Galilio1208/Energy-Demand-Optimization-Analytics/raw/refs/heads/main/dashboard.html) · [Tableau workbook](tableau/) · [Excel contract model](Dispatch.xlsx) · [Pilot checklist](HANDOVER.md)

Save the HTML file and open it in a browser. Move the event cap from 12 to 16 and compare the average margin with the worst summer. Then lower delivery to 70% to see whether either contract still covers costs.

[![Scenario controls, annual contributions and downside risk for the California ISO replay](dashboard.png)](https://github.com/Galilio1208/Energy-Demand-Optimization-Analytics/raw/refs/heads/main/dashboard.html)

Use [Tableau](tableau/) to inspect the eight policy-year results. For contract negotiations, use the amber Excel inputs to change payment terms, delivery and curtailment cost while keeping the 12-call schedules fixed.

## The decision

Keep the fixed rule as the financial benchmark and run both policies in parallel before committing capacity. The margin advantage is sensitive to cost and weather. With the same event schedules, pacing wins on average below **$166.67 per curtailed MWh**. At 70% customer delivery and the base price of $250/MWh, both policies lose money on average.

| Four summers, 2022–2025 | Fixed trigger | Paced trigger |
| --- | ---: | ---: |
| Peak hours covered | 21 of 40 | 22 of 40 |
| Events called | 35 | 47 |
| Average summer contribution per enrolled MW | $3,196.88 | $2,559.38 |
| Worst summer per enrolled MW | −$9,075 | −$150 |

The [SQLite audit](audit.sql) highlights the scheduling constraint. September accounted for 16 of 40 target days. Pacing added ten calls in September but covered only two more peaks that month. Seven September peaks still fell after the event budget ran out. [Review the monthly breakdown](outputs/monthly.csv).

## What if customers deliver less on consecutive days?

The fixed rule relies on repeat calls for **16 of 21 hits**. Pacing relies on them for **13 of 22**. Hold the first day at 85% delivery and lower each immediately consecutive event to 70%. At $250/MWh, the average lead flips to paced by $150 per MW per summer. With $2,000 of seasonal overhead per MW, both strategies lose money on average.

The [60 repeat-delivery comparisons](outputs/repeat_scenarios.csv) include skipping the contract altogether. [Review the decision rules](IMPLEMENTATION.md#the-decision-turns-on-repeat-delivery) before using a flat delivery rate in the dashboard.

## Is the forecast hour worth using?

A [separate timing test](outputs/timing.csv) holds each rule’s call dates and costs fixed. Before each summer, choose the three-hour window that would have covered the most peak hours on the ten highest-demand days of each of the previous three summers. Break ties in favour of the earliest start. Compare that window with one centred on each day’s forecast peak.

| Trigger | Hits using the historical window | Hits using forecast timing | Difference in modeled contribution over four summers per MW |
| --- | ---: | ---: | ---: |
| Fixed | 10 | 21 | +$56,100 |
| Paced | 15 | 22 | +$35,700 |

**All the positive difference came in 2022 and 2023.** Both methods tied in 2024. In 2025 the historical window caught one more peak under the paced rule. The business case for flexible timing depends on whether peak hours keep shifting. In a pilot, record the value of changing the hour separately from changing the day.

## How the replay works

1. For each July–September test season, use only the three prior summers of daily peak forecasts to set a reference distribution. The first test in 2022 uses 2019–2021.
2. **Fixed** calls when the day's peak forecast reaches the 86.96th percentile, calculated as 1 − 12/92. **Paced** recalculates that percentile each morning as 1 − remaining calls / remaining days, bounded below at zero. Both stop when the budget is exhausted.
3. Center the three-hour block on the forecast peak and keep it within the local day. After the season, identify the ten days with the highest actual peaks. A hit requires covering the actual peak hour on one of those days.
4. Model an $18/kW seasonal enrollment expense and a $60/kW credit on average delivered response across those ten target hours. For each MW enrolled at 85% delivery, a hit earns $5,100 and every call costs $637.50. Subtract $18,000 per summer to get contribution before overhead.

The [108 scenarios](outputs/sensitivity.csv) vary event limits, delivery and cost. Only four seasons are scored, and the forecasts are archived series that can be revised. The [memo](DECISION.md) covers the implications for a live pilot.

## Reproduce the analysis

After installing the requirements, `python verify.py` runs the analysis, dashboard build, Tableau packaging and tests in order. The individual commands are shown below.

Use Python 3.12 from the project directory. The [daily input](data/daily_peaks.csv) is included. After installing dependencies, the replay and tests run offline.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python analysis.py
python dashboard.py
python tableau/package.py
python -m unittest -v
```

[analysis.py](analysis.py) rebuilds the annual scores, ledger, sensitivity grid, [timing comparison](timing.py) and chart. It runs [review.py](review.py) to match dates and dispatch hours against source forecasts, reconstruct the settlement calendar in SQLite, reconcile 736 decisions with eight annual results and produce the monthly breakdown. [Repeat delivery](repeat_dispatch.py) then rebuilds exposure counts and the financial stress cases from the verified ledger. Run `python review.py` to audit existing exports separately.

To refresh the input from EIA, run `python fetch.py` before the replay. It downloads about 300 MB into temporary storage and replaces the compact daily file. Keep the included version to reproduce the published figures.

The dashboard generator checks the published scenario results before embedding them in the HTML file. The Excel test compares the saved base case with the CSV. See the [handover notes](HANDOVER.md) for the refresh steps.
