# Demand response | Is a season of parallel testing worth funding?

[Decision memo](DECISION.md) · [Contract scenarios](outputs/sensitivity.csv) · [Operating checklist](HANDOVER.md)

**Proposed decision — fund one summer of simulated dispatch and defer customer commitments.** The fixed trigger earns $637.50 more per enrolled MW per summer on average in the four-year replay. Its worst summer loses $9,075 per MW. The trial would test whether operators receive forecasts in time to act and whether the downside fits the operating budget.

## Business requirements and proposed owners

**Scope.** Compare fixed and paced triggers on the same California ISO forecasts from July through September. Allow up to 12 three-hour events per rule. Score the ten highest-demand days after the season. The [replay](data/README.md) and proposed pilot exclude live notifications, enrollment and market settlement.

**Accountability.** The program director owns the funding decision. Finance sets a seasonal loss limit and verifies contract terms. Operations records each forecast and decision before the dispatch deadline. Analytics reconciles outcomes. Customer programs reviews metered delivery, opt-outs and rebound using a comparable portfolio. These roles and acceptance criteria are proposed for review.

## From historical replay to a prospective pilot

| Current evidence | Proposed control |
| --- | --- |
| Archived forecasts can include revisions | Preserve the original issue time, receipt time and forecast version. Log a late feed separately from a deliberate skip |
| More hits can require more customer calls | Record both schedules daily and charge every call, including misses. Send no customer instructions |
| The replay assumes 85% delivery | Compare metered response with committed capacity, especially on consecutive hot days. Flag missing evidence before pricing a bid |

```mermaid
flowchart LR
  A[Freeze terms and rules] --> B{Forecast on time?}
  B -->|No| C[Record exception]
  B -->|Yes| D[Log both schedules]
  C --> E[Review after September]
  D --> E
  E --> F{Data and costs reconciled?}
  F -->|No| G[Hold and investigate]
  F -->|Yes| H[Compare both bids with declining]
```

## KPI and data dictionary

| Field or KPI | Definition | Decision use |
| --- | --- | --- |
| `forecast_mw`, `forecast_he` | Day-ahead maximum demand in MW and its Pacific hour ending | Compare demand with the trigger and center the event on the forecast hour |
| `remaining`, `first_he` | Calls left before today's decision and first hour ending of a scheduled block | A blank start means no event. A start of 17 covers 16:00–19:00 local time |
| Peak coverage | Hits divided by ten target days per summer | A hit covers the actual peak hour on a target day. Count wrong-hour and uncalled targets separately |
| `missed_after_cap` | Uncalled targets with zero calls remaining | A subset of missed days. Count each miss once |
| Delivery | Metered MWh delivered ÷ (committed MW × event hours) | Validate the 85% assumption against an agreed baseline |
| `margin_usd_per_mw` | At base terms, $5,100 × hits less $637.50 × calls less $18,000 per summer | Compare mean contribution and worst summer before overhead. The observed minimum gives no guarantee about future losses |

## Functional requirements and user acceptance tests

These examples use the published replay. The final row requires prospective evidence.

| ID and user story | Required behavior | Acceptance example and evidence |
| --- | --- | --- |
| E1 · As an operator I need a decision I could have made that morning | Exclude actual demand and future forecasts from each call | Change actuals and all forecasts from August 2023 onward. Both July schedules must remain unchanged. [Timing test](test_analysis.py#L32-L41) |
| E2 · As a contract manager I need a hard call limit | Stop when the last event is used | Fixed spends its final call on 6 September 2022. The next day's 49,867 MW forecast exceeds the trigger, yet the start stays blank. [Daily ledger](outputs/daily_decisions.csv#L69-L70) |
| E3 · As a settlement analyst I need to distinguish a timing miss from a skipped day | Match the actual hour to the three scheduled hours | On 15 August 2023 the fixed event covers hours ending 17–19. The peak at hour ending 20 earns no credit and the call still costs money. [Input](data/daily_peaks.csv#L415) · [Decision](outputs/daily_decisions.csv#L139) |
| E4 · As a finance lead I need to detect a change in the preferred bid | Hold delivery at 85% and change variable cost from $250 to $150/MWh | The mean lead switches from fixed by $637.50 to paced by $127.50 per MW per summer. [Fixed](outputs/sensitivity.csv#L42-L48) · [Paced](outputs/sensitivity.csv#L60-L66) |
| E5 · As a reviewer I need reliable totals | Reconcile each annual result to the daily ledger | A one-cent change must fail the [settlement test](test_analysis.py#L50-L61) before a new monthly summary is written |
| E6 · As the director I need a defensible live record | Preserve all 92 daily records, including exceptions | Simulate a late forecast. Require a timestamped exception, an owner and no backfilled call. Review the [pilot log requirements](HANDOVER.md#operating-cadence) before launch |

## Pilot economics and rollout

**Illustrative labor budget.** Fifteen minutes a day for both rules over 92 days plus eight hours for setup and close gives 31 hours. At $80 per hour, labor costs **$2,480**. At 4 MW the historical mean difference between policies scales to $2,550 per summer. That comparison puts the review cost in context. A simulation generates no dispatch revenue. Price data feeds and metering separately.

1. **Before July** — Finance records the loss limit, quotes and full operating costs. Operations tests the forecast cutoff and exception log. Freeze the rules before observing results.
2. **Through September** — Log both schedules daily. Review exceptions weekly and retain the original forecast alongside any revision. Suspend scoring for unresolved gaps.
3. **After September** — Reconcile each policy and review comparable meter evidence. At 70% delivery both [fixed](outputs/sensitivity.csv#L47) and [paced](outputs/sensitivity.csv#L65) lose money on average. Advance a bid only if it covers all costs and meets the agreed downside limit. Otherwise decline or renegotiate.
