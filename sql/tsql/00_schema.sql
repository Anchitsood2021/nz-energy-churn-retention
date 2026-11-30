-- Run on an EMPTY, ownership-marked project database, or use run_pipeline.py --sqlserver.

IF DB_NAME()<>'NZEnergyChurnPortfolioP3' THROW 50000,'Wrong database; use the dedicated project database.',1;

IF NOT EXISTS(SELECT 1 FROM sys.extended_properties WHERE class=0 AND name='PortfolioOwner' AND CAST(value AS nvarchar(200))='NZEnergyChurnPortfolioP3:2026-11-30') THROW 50000,'Ownership marker missing.',1;

CREATE TABLE dbo.[dim_date] ([date_key] bigint NOT NULL,
[date] date NULL,
[year_month] nvarchar(200) NULL,
[calendar_year] bigint NULL,
[month_number] bigint NULL,
[fiscal_year_ending] bigint NULL,
[fiscal_month] bigint NULL,
[holiday_name] nvarchar(200) NULL);

ALTER TABLE dbo.[dim_date] ADD CONSTRAINT PK_dim_date PRIMARY KEY NONCLUSTERED ([date_key]) WITH(MAXDOP=1);

CREATE TABLE dbo.[dim_region] ([region_key] bigint NOT NULL,
[region_name] nvarchar(200) NULL);

ALTER TABLE dbo.[dim_region] ADD CONSTRAINT PK_dim_region PRIMARY KEY NONCLUSTERED ([region_key]) WITH(MAXDOP=1);

CREATE TABLE dbo.[dim_customer] ([customer_key] bigint NOT NULL,
[region_key] bigint NULL,
[join_date] date NULL,
[plan_type] nvarchar(200) NULL,
[payment_method] nvarchar(200) NULL,
[marketing_consent] bigint NULL,
[monthly_margin_nzd] float NULL);

ALTER TABLE dbo.[dim_customer] ADD CONSTRAINT PK_dim_customer PRIMARY KEY NONCLUSTERED ([customer_key]) WITH(MAXDOP=1);

CREATE TABLE dbo.[dim_model] ([model] nvarchar(200) NOT NULL,
[is_champion] bigint NULL);

ALTER TABLE dbo.[dim_model] ADD CONSTRAINT PK_dim_model PRIMARY KEY NONCLUSTERED ([model]) WITH(MAXDOP=1);

CREATE TABLE dbo.[fact_snapshot] ([snapshot_key] bigint NOT NULL,
[customer_key] bigint NULL,
[date_key] bigint NULL,
[label_mature] bigint NULL,
[churn_60d] float NULL,
[eligible] bigint NULL,
[known_switch_notice] bigint NULL,
[tenure_months] bigint NULL,
[bill_mean_3m] float NULL,
[kwh_mean_3m] float NULL,
[late_days_max_3m] float NULL,
[complaints_3m] float NULL,
[logins_mean_3m] float NULL,
[missing_meter_3m] float NULL);

ALTER TABLE dbo.[fact_snapshot] ADD CONSTRAINT PK_fact_snapshot PRIMARY KEY NONCLUSTERED ([snapshot_key]) WITH(MAXDOP=1);

CREATE TABLE dbo.[fact_score] ([customer_key] bigint NOT NULL,
[date_key] bigint NULL,
[churn_probability] float NULL,
[eligible] bigint NULL,
[known_switch_notice] bigint NULL,
[selected] bigint NULL,
[expected_value_nzd] float NULL,
[risk_band] nvarchar(200) NULL,
[tenure_months] bigint NULL,
[monthly_margin_nzd] float NULL);

ALTER TABLE dbo.[fact_score] ADD CONSTRAINT PK_fact_score PRIMARY KEY NONCLUSTERED ([customer_key]) WITH(MAXDOP=1);

CREATE TABLE dbo.[fact_evaluation] ([snapshot_key] bigint NOT NULL,
[customer_key] bigint NULL,
[date_key] bigint NULL,
[churn_60d] float NULL,
[eligible] bigint NULL,
[model] nvarchar(200) NOT NULL,
[probability] float NULL);

ALTER TABLE dbo.[fact_evaluation] ADD CONSTRAINT PK_fact_evaluation PRIMARY KEY NONCLUSTERED ([snapshot_key],[model]) WITH(MAXDOP=1);

CREATE TABLE dbo.[fact_metric] ([model] nvarchar(200) NOT NULL,
[average_precision] float NULL,
[roc_auc] float NULL,
[brier] float NULL,
[prevalence] float NULL,
[capacity_contacts] bigint NULL,
[precision_at_capacity] float NULL,
[recall_at_capacity] float NULL,
[lift_at_capacity] float NULL);

ALTER TABLE dbo.[fact_metric] ADD CONSTRAINT PK_fact_metric PRIMARY KEY NONCLUSTERED ([model]) WITH(MAXDOP=1);

CREATE TABLE dbo.[fact_calibration] ([model] nvarchar(200) NOT NULL,
[bin] nvarchar(200) NOT NULL,
[count] bigint NULL,
[mean_predicted] float NULL,
[observed_rate] float NULL);

ALTER TABLE dbo.[fact_calibration] ADD CONSTRAINT PK_fact_calibration PRIMARY KEY NONCLUSTERED ([model],[bin]) WITH(MAXDOP=1);

CREATE TABLE dbo.[fact_monitoring] ([feature] nvarchar(200) NOT NULL,
[psi] float NULL,
[train_missing_rate] float NULL,
[current_missing_rate] float NULL,
[alert] nvarchar(200) NULL,
[train_mean] float NULL,
[current_mean] float NULL);

ALTER TABLE dbo.[fact_monitoring] ADD CONSTRAINT PK_fact_monitoring PRIMARY KEY NONCLUSTERED ([feature]) WITH(MAXDOP=1);

CREATE TABLE dbo.[fact_shap] ([feature] nvarchar(200) NOT NULL,
[mean_abs_shap_log_odds] float NULL);

ALTER TABLE dbo.[fact_shap] ADD CONSTRAINT PK_fact_shap PRIMARY KEY NONCLUSTERED ([feature]) WITH(MAXDOP=1);

CREATE TABLE dbo.[fact_reason] ([customer_key] bigint NOT NULL,
[reason_1] nvarchar(200) NULL,
[reason_1_log_odds] float NULL,
[reason_2] nvarchar(200) NULL,
[reason_2_log_odds] float NULL,
[reason_3] nvarchar(200) NULL,
[reason_3_log_odds] float NULL);

ALTER TABLE dbo.[fact_reason] ADD CONSTRAINT PK_fact_reason PRIMARY KEY NONCLUSTERED ([customer_key]) WITH(MAXDOP=1);

CREATE TABLE dbo.[fact_market] ([date_key] bigint NOT NULL,
[date] date NULL,
[average_icps] bigint NULL,
[switches] bigint NULL,
[switch_rate] float NULL,
[rolling_12m_switches] float NULL,
[rolling_12m_switch_rate] float NULL);

ALTER TABLE dbo.[fact_market] ADD CONSTRAINT PK_fact_market PRIMARY KEY NONCLUSTERED ([date_key]) WITH(MAXDOP=1);

CREATE TABLE dbo.[fact_event] ([customer_key] bigint NOT NULL,
[date_key] bigint NULL);

ALTER TABLE dbo.[fact_event] ADD CONSTRAINT PK_fact_event PRIMARY KEY NONCLUSTERED ([customer_key]) WITH(MAXDOP=1);

CREATE TABLE dbo.[security_user_region] ([user_upn] nvarchar(200) NOT NULL,
[region_key] bigint NOT NULL);

ALTER TABLE dbo.[security_user_region] ADD CONSTRAINT PK_security_user_region PRIMARY KEY NONCLUSTERED ([user_upn],[region_key]) WITH(MAXDOP=1);

CREATE TABLE dbo.[stg_monthly] ([customer_key] bigint NULL,
[period_end] date NULL,
[available_date] date NULL,
[kwh] float NULL,
[bill_cents_incl_gst] bigint NULL,
[late_days] bigint NULL,
[complaints] bigint NULL,
[logins] bigint NULL,
[missing_meter] bigint NULL);

CREATE TABLE dbo.[stg_outcomes] ([customer_key] bigint NULL,
[churn_date] date NULL,
[notice_date] date NULL);

CREATE INDEX IX_monthly_customer_period ON dbo.stg_monthly(customer_key,period_end) INCLUDE(available_date,bill_cents_incl_gst,kwh,late_days,complaints,logins,missing_meter) WITH(MAXDOP=1);

ALTER TABLE dbo.[dim_customer] ADD CONSTRAINT [FK_dim_customer_region_key] FOREIGN KEY ([region_key]) REFERENCES dbo.[dim_region] ([region_key]);

ALTER TABLE dbo.[fact_snapshot] ADD CONSTRAINT [FK_fact_snapshot_customer_key] FOREIGN KEY ([customer_key]) REFERENCES dbo.[dim_customer] ([customer_key]);

ALTER TABLE dbo.[fact_score] ADD CONSTRAINT [FK_fact_score_customer_key] FOREIGN KEY ([customer_key]) REFERENCES dbo.[dim_customer] ([customer_key]);

ALTER TABLE dbo.[fact_evaluation] ADD CONSTRAINT [FK_fact_evaluation_customer_key] FOREIGN KEY ([customer_key]) REFERENCES dbo.[dim_customer] ([customer_key]);

ALTER TABLE dbo.[fact_reason] ADD CONSTRAINT [FK_fact_reason_customer_key] FOREIGN KEY ([customer_key]) REFERENCES dbo.[dim_customer] ([customer_key]);

ALTER TABLE dbo.[fact_event] ADD CONSTRAINT [FK_fact_event_customer_key] FOREIGN KEY ([customer_key]) REFERENCES dbo.[dim_customer] ([customer_key]);

ALTER TABLE dbo.[fact_snapshot] ADD CONSTRAINT [FK_fact_snapshot_date_key] FOREIGN KEY ([date_key]) REFERENCES dbo.[dim_date] ([date_key]);

ALTER TABLE dbo.[fact_score] ADD CONSTRAINT [FK_fact_score_date_key] FOREIGN KEY ([date_key]) REFERENCES dbo.[dim_date] ([date_key]);

ALTER TABLE dbo.[fact_evaluation] ADD CONSTRAINT [FK_fact_evaluation_date_key] FOREIGN KEY ([date_key]) REFERENCES dbo.[dim_date] ([date_key]);

ALTER TABLE dbo.[fact_market] ADD CONSTRAINT [FK_fact_market_date_key] FOREIGN KEY ([date_key]) REFERENCES dbo.[dim_date] ([date_key]);

ALTER TABLE dbo.[fact_event] ADD CONSTRAINT [FK_fact_event_date_key] FOREIGN KEY ([date_key]) REFERENCES dbo.[dim_date] ([date_key]);

ALTER TABLE dbo.[fact_evaluation] ADD CONSTRAINT [FK_fact_evaluation_model] FOREIGN KEY ([model]) REFERENCES dbo.[dim_model] ([model]);

ALTER TABLE dbo.[fact_metric] ADD CONSTRAINT [FK_fact_metric_model] FOREIGN KEY ([model]) REFERENCES dbo.[dim_model] ([model]);

ALTER TABLE dbo.[fact_calibration] ADD CONSTRAINT [FK_fact_calibration_model] FOREIGN KEY ([model]) REFERENCES dbo.[dim_model] ([model]);
