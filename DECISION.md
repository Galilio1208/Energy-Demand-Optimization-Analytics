# Executive decision memo

**For the demand response program director and finance lead**  
**Decision requested** — Approve a season of parallel simulation before making a capacity commitment.

## Keep the fixed trigger as the financial benchmark

Under the proposed terms, fixed dispatch earns an average **$3,196.88 per enrolled MW per summer**. The paced rule earns $2,559.38. That $637.50 gap buys a better worst observed result under pacing, a loss of $150 instead of $9,075. Both policies lose money in two of the four summers.

The choice depends on the loss the program can absorb. Finance should retain the fixed trigger for a margin objective and evaluate pacing if a repeat of the 2025 loss would breach the operating budget. Neither policy offers a guaranteed loss limit.

## Why coverage alone misleads

Over four summers the paced rule covers one extra peak. It also calls customers 12 more times. At 85% delivery, each extra three-hour event curtails 2.55 MWh per enrolled MW.

| Increment from pacing | Four summers, per enrolled MW |
| --- | ---: |
| One more hit at $60 per kW × 1,000 kW × 85% ÷ 10 targets | +$5,100 |
| 12 more calls × 2.55 MWh × $250 per MWh | −$7,650 |
| Change in contribution | **−$2,550** |

The two strategies break even against one another at **$166.67 per MWh** ($5,100 ÷ 30.6 MWh). At lower variable cost, pacing wins on average in this replay. This calculation assumes equal delivery rates across calls, including consecutive hot days.

[September accounts for 16 of 40 target days](outputs/monthly.csv). Pacing adds ten September calls and covers two additional September peaks. It still runs out of events before seven September targets. A separate reserve for late-season events deserves a prospective test. Choosing the reserve size using the same four seasons would weaken the evidence.

## Two decisions for contract negotiations

First, check the operator’s right to move the dispatch window. Holding call dates fixed, [forecast timing](outputs/timing.csv) improves fixed-trigger contribution by $56,100 per MW over four summers compared with a window based on historical peaks. The entire gain occurs in the first two summers. Avoid committing to a recurring flexibility premium on that evidence alone.

Second, compare each bid with declining the contract. At $250/MWh with an $18/kW fee, the mean contribution reaches zero at **72.2% delivery for fixed** and **74.4% for paced**, before overhead. Divide the seasonal fee by the mean credit less variable cost at full delivery to obtain each threshold. A ranking between two loss-making options is insufficient grounds to enrol.

## What could overturn the decision

- **Weather mix.** The fixed rule wins in 2022 and 2023. The paced rule wins in 2024 and 2025. Remove 2022 from the four-year comparison and pacing leads by $4,250 per MW per summer. Remove 2025 and fixed leads by $3,825. These are arithmetic omissions of annual scores with the training windows left intact.
- **Customer delivery.** At 70% response, the [modeled mean](outputs/sensitivity.csv) turns negative under both policies. The cost model excludes fatigue, rebound, acquisition, metering and penalties. At base assumptions the fixed strategy has just $3,196.88 per MW per summer to cover all additional costs.
- **Settlement terms.** This exercise prices an illustrative seasonal peak product. Actual tariff definitions, notification deadlines and performance baselines could change both the event schedule and revenue.

## Proposed pilot controls

| Owner | Evidence required before a commercial rollout |
| --- | --- |
| Operations | Record the original forecast and publication time before each decision. Simulate both rules without customer dispatch and flag missing feeds or calls beyond the cap. |
| Customer programs | Validate 85% delivery and three-hour availability against metered pilot events or comparable portfolios. Check rebound, opt-outs and consecutive-day performance separately. |
| Finance | Replace all illustrative prices with contract quotes, include operating costs and agree a seasonal loss limit before reviewing results. |
| Analytics | Freeze rules before July. After September, reconcile event timestamps and settlement to the meter data. Escalate any unresolved difference and report outcomes against both policies. |

Revisit the recommendation only after the prospective replay and metered evidence support a positive contribution after costs within the agreed risk limit.
