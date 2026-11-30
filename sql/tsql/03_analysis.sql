-- Current regional scenario: do not describe this as measured retention uplift.
SELECT r.region_name, COUNT(*) AS active_customers, SUM(s.eligible) AS eligible,
 SUM(s.selected) AS proposed_contacts, AVG(s.churn_probability) AS average_risk,
 SUM(CASE WHEN s.selected=1 THEN s.expected_value_nzd ELSE 0 END) AS scenario_value_nzd
FROM dbo.fact_score s JOIN dbo.dim_customer c ON s.customer_key=c.customer_key
JOIN dbo.dim_region r ON c.region_key=r.region_key GROUP BY r.region_name;

-- Defects should be zero after the pipeline's quarantine/deduplication stages.
SELECT customer_key,period_end,COUNT(*) AS duplicates FROM dbo.stg_monthly
GROUP BY customer_key,period_end HAVING COUNT(*)>1;

-- Date and label maturity: final two snapshot months remain unlabelled.
SELECT d.year_month,COUNT(*) AS snapshots,SUM(f.label_mature) AS mature,
 SUM(f.churn_60d) AS churns,AVG(f.churn_60d) AS churn_rate
FROM dbo.fact_snapshot f JOIN dbo.dim_date d ON f.date_key=d.date_key
GROUP BY d.year_month ORDER BY d.year_month;
