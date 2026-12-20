-- Recreate the settlement calendar from actuals. Earlier dates win ties.
CREATE TEMP VIEW classified AS
WITH sequence AS (
    SELECT d.*,
           CAST(substr(date, 1, 4) AS INTEGER) AS year,
           substr(date, 6, 2) AS month,
           ROW_NUMBER() OVER (
               PARTITION BY policy, substr(date, 1, 4)
               ORDER BY actual_mw DESC, date
           ) AS peak_rank,
           COUNT(first_he) OVER (
               PARTITION BY policy, substr(date, 1, 4)
               ORDER BY date ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING
           ) AS prior_calls
    FROM decisions AS d
)
SELECT s.*, duration,
       peak_rank <= target_days AS is_peak,
       cap - prior_calls AS room,
       CASE
           WHEN peak_rank > target_days AND first_he IS NULL THEN 'Idle'
           WHEN peak_rank > target_days THEN 'Off-target'
           WHEN first_he IS NULL THEN 'No call'
           WHEN actual_he BETWEEN first_he AND first_he + duration - 1 THEN 'Hit'
           ELSE 'Wrong hour'
       END AS derived_outcome
FROM sequence AS s CROSS JOIN contract;

-- Exceptions must be empty before the monthly breakdown can be released.
CREATE TEMP VIEW exceptions AS
WITH replay AS (
    SELECT policy, year, COUNT(*) AS n,
           COUNT(first_he) AS calls,
           SUM(derived_outcome = 'Hit') AS hits,
           SUM(derived_outcome = 'Wrong hour') AS wrong_hour,
           SUM(derived_outcome = 'No call') AS no_call,
           SUM(is_peak AND room = 0) AS missed_after_cap,
           SUM(room <> remaining OR is_peak <> target OR outcome <> derived_outcome
               OR (first_he IS NOT NULL AND (first_he < 1 OR first_he > 25 - duration))
           ) AS invalid_rows
    FROM classified GROUP BY policy, year
),
balances AS (
    SELECT r.*, ROUND(
        (1000.0 * credit * hits / target_days - calls * duration * cost)
        * delivery - 1000.0 * fee, 2
    ) AS margin, cap
    FROM replay AS r CROSS JOIN contract
)
SELECT b.policy, b.year, 'unreconciled season' AS reason
FROM balances AS b LEFT JOIN annual AS a USING (policy, year)
WHERE a.year IS NULL OR b.n <> 92 OR b.calls > b.cap OR b.invalid_rows > 0
   OR a.calls <> b.calls OR a.hits <> b.hits OR a.wrong_hour <> b.wrong_hour
   OR a.no_call <> b.no_call OR a.missed_after_cap <> b.missed_after_cap
   OR a.margin_usd_per_mw <> b.margin
UNION ALL
SELECT a.policy, a.year, 'missing daily ledger'
FROM annual AS a LEFT JOIN balances AS b USING (policy, year)
WHERE b.year IS NULL;

-- Diagnose the reason for missing each seasonal target, by calendar month.
CREATE TEMP VIEW monthly AS
SELECT policy, month, COUNT(*) AS days, COUNT(first_he) AS events,
       SUM(is_peak) AS targets, SUM(derived_outcome = 'Hit') AS hits,
       SUM(derived_outcome = 'Wrong hour') AS wrong_hour,
       SUM(derived_outcome = 'No call' AND room = 0) AS cap_exhausted,
       SUM(derived_outcome = 'No call' AND room > 0) AS below_threshold,
       SUM(derived_outcome = 'Off-target') AS off_target_calls
FROM classified GROUP BY policy, month;
