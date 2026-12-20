# Demand response pilot and handover

**Decision owner** — programme director. The first phase simulates dispatch alongside normal operations. It sends no instructions to customers. Finance signs off on prices and acceptable losses before seeing new results.

## Acceptance tests

| Requirement | Evidence to review | Action on failure |
| --- | --- | --- |
| Decide before observing demand | Only prior summers and the current day-ahead forecast enter the decision. [Tests](test_analysis.py) perturb later forecasts and actuals. | Stop scoring if the original forecast time is missing. Log revised forecasts separately. |
| Stay within the contract | Three consecutive local hours per event, at most one call per day and 12 calls per summer in the benchmark. | Reject an invalid schedule and preserve it for investigation. |
| Reconcile settlement | Each policy has 92 decision dates and ten targets per summer. Hits, wrong-hour misses and uncalled targets sum to ten. [SQLite](audit.sql) checks each event and the annual rollup. | Resolve any time-zone, duplicate or hour-ending discrepancy before valuing the contract. |
| Compare economic outcomes | At the default terms, total hits are 21 and 22. The mean fixed advantage is $637.50 per MW per summer. Set cost to $150/MWh in Excel and confirm the paced rule leads by $127.50 per MW per summer. | Compare unrounded revenue and cost components year by year. |

## Operating cadence

- **Each morning** — Operations archives the issue time, forecast peak, forecast hour, remaining call budget, threshold and planned start for both rules. A missing feed requires an explicit exception. Keep it separate from a decision to skip a day.
- **Weekly** — Customer programmes reviews opt-outs and availability against comparable metered events. Calculate the delivery rate as delivered MWh divided by (committed MW × event hours). Track post-event rebound separately.
- **After September** — Settlement ranks days using actual peaks. Finance reconciles credit and costs per enrolled MW, adds overhead and compares downside with the pre-agreed loss limit. Analytics reports results for every season, including failures.

The [decision memo](DECISION.md) sets the conditions for a commercial commitment. Validate live performance with metered baselines and an agreed comparison group before claiming savings.

## Refresh and reconcile

Run the [replay instructions](README.md#reproduce-the-analysis). Rebuild [Tableau](tableau/) from the annual CSV. For Excel, keep an untouched base case and paste the first four fields from [annual.csv](outputs/annual.csv) into B13:E20 as values. Keep four fixed rows followed by four paced rows in chronological order. A different time window requires resizing the model. Confirm the four contract assumptions on row 9 and the settlement definitions on row 23. Recalculate and save, then rerun [the workbook comparison](test_workbook.py). The test checks saved values against the published benchmark. Use a separate copy for negotiation scenarios.
