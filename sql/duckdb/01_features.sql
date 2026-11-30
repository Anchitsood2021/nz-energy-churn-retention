-- Three prior available bills; future outcomes are used only in the label.
CREATE OR REPLACE VIEW vw_features_independent AS
WITH rolling AS (
 SELECT customer_key, period_end, available_date, last_day(period_end + INTERVAL 1 MONTH) AS snapshot_date,
 AVG(CAST(bill_cents_incl_gst AS DOUBLE)/100.0) OVER(PARTITION BY customer_key ORDER BY period_end ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS bill_mean_3m,
 AVG(kwh) OVER(PARTITION BY customer_key ORDER BY period_end ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS kwh_mean_3m,
 MAX(late_days) OVER(PARTITION BY customer_key ORDER BY period_end ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS late_days_max_3m,
 SUM(complaints) OVER(PARTITION BY customer_key ORDER BY period_end ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS complaints_3m,
 AVG(CAST(logins AS DOUBLE)) OVER(PARTITION BY customer_key ORDER BY period_end ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS logins_mean_3m,
 SUM(missing_meter) OVER(PARTITION BY customer_key ORDER BY period_end ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS missing_meter_3m,
 CAST(bill_cents_incl_gst AS DOUBLE)/NULLIF(LAG(bill_cents_incl_gst) OVER(PARTITION BY customer_key ORDER BY period_end),0)-1 AS bill_change
 FROM stg_monthly
), active AS (
 SELECT r.*, o.churn_date, o.notice_date, c.marketing_consent
 FROM rolling r JOIN dim_customer c ON r.customer_key=c.customer_key
 LEFT JOIN stg_outcomes o ON r.customer_key=o.customer_key
 WHERE snapshot_date BETWEEN '2024-11-30' AND '2026-10-31'
 AND (o.churn_date IS NULL OR o.churn_date>snapshot_date)
 AND available_date<=snapshot_date
)
SELECT customer_key, snapshot_date, bill_mean_3m, kwh_mean_3m, late_days_max_3m,
 complaints_3m, logins_mean_3m, missing_meter_3m, bill_change,
 CASE WHEN snapshot_date + INTERVAL 60 DAY<='2026-10-31' THEN CASE WHEN churn_date<=snapshot_date + INTERVAL 60 DAY THEN 1.0 ELSE 0.0 END ELSE CAST(NULL AS DOUBLE) END AS churn_60d,
 CASE WHEN marketing_consent=1 AND (notice_date IS NULL OR notice_date>snapshot_date) THEN 1 ELSE 0 END AS eligible
FROM active;
