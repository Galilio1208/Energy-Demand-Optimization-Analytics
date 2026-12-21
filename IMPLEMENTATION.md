# Should we bid for a summer demand response contract?

[Interactive case study](https://galilio1208.github.io/Galilio1208/cases/energy.html) · [Decision memo](DECISION.md) · [Operating checklist](HANDOVER.md) · [Replay and assumptions](README.md)

**Recommendation for the program director**

Authorize a summer of parallel simulation. Defer the commercial bid until Finance prices overhead and Operations verifies delivery on consecutive days. The proposed review takes 31 staff hours, or **$2,480** at an illustrative $80 per hour, before data and metering charges. It sends no customer instructions and earns no dispatch revenue.

## The decision turns on repeat delivery

Under a 12-call cap, 16 of the fixed policy’s 21 hits came immediately after another event. Pacing relied on repeats for 13 of 22 hits. A flat 85% delivery assumption hides that difference.

**Mean contribution in USD per enrolled MW per summer**

The table holds the unit cost at $250 per delivered MWh. First calls and calls following a rest day deliver 85%. Only calls on consecutive days vary.

| Delivery on repeat days | Seasonal overhead per MW | Fixed | Paced | Best choice by mean contribution |
| ---: | ---: | ---: | ---: | --- |
| 85% | $0 | $3,196.88 | $2,559.38 | Fixed |
| 70% | $0 | $243.75 | $393.75 | Paced |
| 70% | $2,000 | −$1,756.25 | −$1,606.25 | Decline |
| 55% | $0 | −$2,709.38 | −$1,771.88 | Decline |

At 70% repeat delivery, the paced policy’s worst summer still loses **$2,850 per MW** before overhead. Finance must set its loss limit before the pilot. The highest average alone cannot determine whether to bid.

[Repeat events](outputs/repeat_events.csv) · [60 scenario comparisons](outputs/repeat_scenarios.csv) · [Calculation](repeat_dispatch.py)

The stress test freezes call dates. On a repeat day, multiply the lower delivered fraction by both the $6,000 potential hit credit and the three-hour variable cost. The $18,000 seasonal fee stays fixed. No dispatch on the prior calendar day resets delivery to 85%. The 60 comparisons vary three repeat rates, two prices, two overhead levels and five season selections. Excluding one season changes only the financial average and minimum. The forecast training windows remain intact.

## Business requirements

The decision owner is the program director. The proposed scope ends at a commercial recommendation. Live dispatch, metering integration and contractual settlement require separate approval.

| ID | Business need | Acceptance criterion | Owner |
| --- | --- | --- | --- |
| DR1 | Schedule a decision using information available by the deadline | Preserve issue and receipt timestamps, the original forecast, rule version and daily decision. Record late data as an exception | Operations |
| DR2 | Control customer commitments | At most 12 calls per summer and one three-hour local block per day. Never exceed the remaining budget | Dispatch lead |
| DR3 | Reconcile every charge | Rank ten eligible days per summer, classify timing misses separately from skipped days and charge every call | Settlement analyst |
| DR4 | Decide whether to bid | Include repeat delivery, overhead, the zero alternative and the worst observed summer. Obtain a signed loss limit | Finance |
| DR5 | Protect customers | Review opt-outs, rebound, baseline quality and capacity on consecutive days before enrollment | Customer programs |

## Data architecture

```mermaid
flowchart LR
    A["EIA-930 hourly archive"] --> B["Validate Pacific hours and UTC alignment"]
    B --> C["644 daily peaks across seven summers"]
    C --> D["Prior three summers and current forecast"]
    D --> E["736 policy decisions"]
    C --> F["Actual demand after season close"]
    E --> G["SQLite settlement checks"]
    F --> G
    G --> H["Eight annual results"]
    G --> I["Repeat exposure and 60 stress cases"]
    H --> J["Tableau, Excel and offline HTML"]
    I --> K["Bid review"]
    J --> K
```

Each [daily ledger](outputs/daily_decisions.csv) key combines policy and date. The hour ending 19 denotes 18:00–19:00 Pacific time. A hit needs the actual peak hour inside the scheduled block on a top-ten day. The two trigger rules share the same underlying forecasts. The [source guide](data/README.md) defines the calendar, adjustments and tie handling.

## Proposed operating process

```mermaid
flowchart TD
    A["Freeze prices, delivery assumptions and loss limit"] --> B{"Forecast received on time?"}
    B -->|No| C["Log exception and hold the simulated call"]
    B -->|Yes| D["Record both schedules without dispatch"]
    C --> E{"Daily log and settlement reconcile?"}
    D --> E
    E -->|No| F["Investigate the gap before scoring"]
    F --> E
    E -->|Yes| G{"Meter evidence, positive net and acceptable loss?"}
    G -->|No| H["Decline or renegotiate"]
    G -->|Yes| I["Submit for commercial approval"]
```

## Acceptance and quality evidence

Run `python verify.py` after installing [the dependencies](requirements.txt). The local release passed **18 Python tests**. The [SQLite audit](audit.sql) reconciled 736 decisions to eight annual scores. The workbook checks read saved Excel values. The [Tableau package](tableau/Dispatch.twbx) carries the base annual results. Its XML passed a syntax check against the Tableau 2026.1 schema. Native rendering and Excel recalculation still require desktop verification.

| Review | Expected result | Evidence |
| --- | --- | --- |
| DR1 · Change forecasts after July 2023 and all actuals | July decisions remain unchanged | [Forecast isolation](test_analysis.py) |
| DR2 · Run down the fixed budget on 6 September 2022 | The 7 September call stays blank even with a 49,867 MW forecast | [Decision ledger](outputs/daily_decisions.csv#L69-L70) |
| DR3 · Change a settlement by one cent or alter a call hour | Block publication | [Settlement](test_analysis.py) and [timing](test_timing.py) tests |
| DR4 · Lower repeat delivery to 70% at $250/MWh | Pacing leads by $150 per MW before overhead. Both fail after $2,000 | [Stress and package tests](test_dispatch_stress.py) |
| DR5 · Review consecutive-day meter data and missing-feed logs | Resolve unexplained delivery gaps and obtain approval before enrollment | [Prospective checks](HANDOVER.md) |

## Staged delivery

1. **Before July** — Operations tests a late-feed exception and verifies timestamps. Finance signs off on rates, exclusions and loss tolerance.
2. **July through September** — Log both policies for all 92 days. Review exceptions weekly. Customer programs obtains comparable meter data and measures first-day and repeat-day delivery separately.
3. **After settlement** — Reconcile the ten peaks, revise costs and compare both options against declining. Escalate any missing evidence. Archive forecast versions and signed decisions before another cycle.

**Evidence limits.** The four test summers share training history. Removing 2022 changes the mean winner to paced by $4,250 per MW. Archived forecasts can contain revisions. The repeat rates and contract are illustrative. This replay cannot establish fatigue, live customer response or future savings.
