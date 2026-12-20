# Data provenance and field guide

The U.S. Energy Information Administration publishes [Hourly Electric Grid Monitor](https://www.eia.gov/electricity/gridmonitor/) data from Form EIA-930. This case uses the July–December balance files for 2019–2025 and filters to the California Independent System Operator balancing authority (`CISO`) for July through September. [EIA permits public-domain reuse](https://www.eia.gov/about/copyrights_reuse.php). All calculations, policies and contract terms are independent of EIA.

[fetch.py](../fetch.py) downloads the seven files using the [2025 file](https://www.eia.gov/electricity/gridmonitor/sixMonthFiles/EIA930_BALANCE_2025_Jul_Dec.csv) naming convention. It checks that 2,208 hourly observations per season match an uninterrupted UTC sequence and their Pacific daylight time labels. The extract reduces 15,456 hourly rows to 644 days. All four evaluation summers have complete unadjusted reports. The earlier seasons contain 11 hours with missing reported demand, for which EIA supplies adjusted values. Training uses forecast MW alone.

| Daily field | Definition |
| --- | --- |
| `date` | EIA data date, Pacific daylight time, including the final hour ending at midnight |
| `forecast_mw`, `forecast_he` | Maximum of Demand Forecast (MW) and the hour ending when that forecast is highest |
| `actual_mw`, `actual_he` | Maximum of Demand (MW) (Adjusted) and the corresponding hour ending |
| `adjusted_hours` | Count of reported values missing or different from the EIA adjusted series |

Hour ending 19 represents 18:00–19:00 local time. Maxima use the earliest tied hour. Settlement ranks days by actual daily maximum, breaking ties by earlier date. Downloaded archives can include later revisions, so this exercise cannot verify the precise forecast available at a historical dispatch deadline.

## Reading the decision ledger

Each row in [daily_decisions.csv](../outputs/daily_decisions.csv) represents one policy and date. `remaining` measures the budget before that day's decision. The trigger uses the unrounded threshold, exported to three decimals. A blank `first_he` means no dispatch. With a value of 18, the event runs from 17:00 to 20:00. Target status is assigned only after the season.

Outcomes separate covered target hours (`Hit`), calls on target days outside the realized peak hour (`Wrong hour`), target days without an event (`No call`), other dispatched days (`Off-target`) and remaining days (`Idle`). In [annual.csv](../outputs/annual.csv), `missed_after_cap` is a subset of `no_call`. The [monthly audit](../outputs/monthly.csv) separates cap exhaustion from days below the forecast threshold.

## Timing control

Each row of [timing.csv](../outputs/timing.csv) holds a policy's call dates fixed for one test summer. The historical counterfactual uses one three-hour block for all calls. `historical_first_he` is the first hour ending in that block, so 16 means 15:00–18:00 Pacific daylight time. The difference column subtracts historical-window contribution from forecast-window contribution, in USD per enrolled MW. The historical fit uses adjusted demand from prior summers. All three-hour windows carry the same cost in this comparison.
