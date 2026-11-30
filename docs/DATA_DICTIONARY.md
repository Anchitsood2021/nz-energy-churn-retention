# Data dictionary
All customer-level content is synthetic; EA market context is separate. Dates in CSV are ISO; report display is dd/MM/yyyy. Key/relationship definitions are in src/warehouse.py.

## dim_date
Source: Synthetic pipeline; src/data.py / src/modelling.py / src/warehouse.py. Grain key: date_key.
| Column | Type | Meaning | Example |
|---|---|---|---|
| date_key | int64 | Integer YYYYMMDD join key | 20040101 |
| date | datetime64[ns] | Calendar date | 2004-01-01 00:00:00 |
| year_month | object | Chronological YYYY-MM label | 2004-01 |
| calendar_year | int32 | Calendar year | 2004 |
| month_number | int32 | Calendar month 1-12 | 1 |
| fiscal_year_ending | int64 | Year ending 31 March | 2004 |
| fiscal_month | int32 | April=1 through March=12 | 10 |
| holiday_name | object | NZ national holiday name, including Matariki from 2022; empty on other days | New Year's Day |

## dim_region
Source: Synthetic pipeline; src/data.py / src/modelling.py / src/warehouse.py. Grain key: region_key.
| Column | Type | Meaning | Example |
|---|---|---|---|
| region_key | int64 | Project key for one of the 16 NZ regions | 1 |
| region_name | object | NZ region name; geography is not ethnicity | Northland |

## dim_customer
Source: Synthetic pipeline; src/data.py / src/modelling.py / src/warehouse.py. Grain key: customer_key.
| Column | Type | Meaning | Example |
|---|---|---|---|
| customer_key | int64 | Stable synthetic customer ID; never a predictor | 1 |
| region_key | int64 | Project key for one of the 16 NZ regions | 8 |
| join_date | datetime64[ns] | Synthetic account commencement date | 2024-03-17 00:00:00 |
| plan_type | object | Fixed or Flexible tariff contract | Fixed |
| payment_method | object | Direct debit or Manual | Direct debit |
| marketing_consent | int64 | Synthetic consent flag, 1=yes | 1 |
| monthly_margin_nzd | float64 | Assumed monthly contribution margin NZD excl GST; scenario input only | 102.7 |

## dim_model
Source: Synthetic pipeline; src/data.py / src/modelling.py / src/warehouse.py. Grain key: model.
| Column | Type | Meaning | Example |
|---|---|---|---|
| model | object | prevalence, logistic or tree | prevalence |
| is_champion | int64 | 1=model selected by purged training CV | 0 |

## fact_snapshot
Source: Synthetic pipeline; src/data.py / src/modelling.py / src/warehouse.py. Grain key: snapshot_key.
| Column | Type | Meaning | Example |
|---|---|---|---|
| snapshot_key | int64 | Unique customer/month snapshot surrogate | 1 |
| customer_key | int64 | Stable synthetic customer ID; never a predictor | 1 |
| date_key | int64 | Integer YYYYMMDD join key | 20241130 |
| label_mature | int64 | 1 only when complete 60-day horizon observed | 1 |
| churn_60d | float64 | 1=departure in next 60 days; 0=none; null=incomplete horizon | 0.0 |
| eligible | int64 | Consent and no known switch notice at the snapshot | 1 |
| known_switch_notice | int64 | Notice known by as-of date; operational suppression only | 0 |
| tenure_months | int64 | Floor of account age days /30.4375 | 8 |
| bill_mean_3m | float64 | Mean of last three available bills, NZD incl GST | 157.3633333333 |
| kwh_mean_3m | float64 | Mean of last three available kWh measurements, excluding nulls | 377.17 |
| late_days_max_3m | float64 | Maximum late-payment days in three available months | 35.0 |
| complaints_3m | float64 | Sum of complaint events over three available months | 0.0 |
| logins_mean_3m | float64 | Mean digital logins across three available months | 2.6666666667 |
| missing_meter_3m | float64 | Number of missing meter records over three available months | 0.0 |

## fact_score
Source: Synthetic pipeline; src/data.py / src/modelling.py / src/warehouse.py. Grain key: customer_key.
| Column | Type | Meaning | Example |
|---|---|---|---|
| customer_key | int64 | Stable synthetic customer ID; never a predictor | 1 |
| date_key | int64 | Integer YYYYMMDD join key | 20261031 |
| churn_probability | float64 | Frozen model calibrated probability of churn within 60 days | 0.0414350579 |
| eligible | int64 | Consent and no known switch notice at the snapshot | 1 |
| known_switch_notice | int64 | Notice known by as-of date; operational suppression only | 0 |
| selected | int64 | 1=selected under frozen global value/capacity/cooldown policy | 0 |
| expected_value_nzd | float64 | p x .25 x monthly margin x12 -30 -4, excl GST | -21.2338586693 |
| risk_band | object | Low <=5%, Medium >5-15%, High >15%; descriptive only | Low <=5% |
| tenure_months | int64 | Floor of account age days /30.4375 | 31 |
| monthly_margin_nzd | float64 | Assumed monthly contribution margin NZD excl GST; scenario input only | 102.7 |

## fact_evaluation
Source: Synthetic pipeline; src/data.py / src/modelling.py / src/warehouse.py. Grain key: snapshot_key, model.
| Column | Type | Meaning | Example |
|---|---|---|---|
| snapshot_key | int64 | Unique customer/month snapshot surrogate | 355544 |
| customer_key | int64 | Stable synthetic customer ID; never a predictor | 1 |
| date_key | int64 | Integer YYYYMMDD join key | 20260731 |
| churn_60d | float64 | 1=departure in next 60 days; 0=none; null=incomplete horizon | 0.0 |
| eligible | int64 | Consent and no known switch notice at the snapshot | 1 |
| model | object | prevalence, logistic or tree | prevalence |
| probability | float64 | Calibrated test probability, or constant baseline training prevalence | 0.0648114046 |

## fact_metric
Source: Synthetic pipeline; src/data.py / src/modelling.py / src/warehouse.py. Grain key: model.
| Column | Type | Meaning | Example |
|---|---|---|---|
| model | object | prevalence, logistic or tree | prevalence |
| average_precision | float64 | Fixed untouched-test step-weighted average precision | 0.0407200213 |
| roc_auc | float64 | Fixed test ROC area | 0.5 |
| brier | float64 | Fixed test mean squared probability error | 0.0396422959 |
| prevalence | float64 | Observed test positive share | 0.0407200213 |
| capacity_contacts | int64 | Top-K eligible observations across both test months | 2000 |
| precision_at_capacity | float64 | Positive share among monthly top-K eligible ranking | 0.038 |
| recall_at_capacity | float64 | Top-K positives / all eligible positives | 0.1001317523 |
| lift_at_capacity | float64 | Top-K precision / eligible prevalence | 1.1426534914 |

## fact_calibration
Source: Synthetic pipeline; src/data.py / src/modelling.py / src/warehouse.py. Grain key: model, bin.
| Column | Type | Meaning | Example |
|---|---|---|---|
| model | object | prevalence, logistic or tree | prevalence |
| bin | object | Probability interval | (-0.001, 0.1] |
| count | int64 | Test observations in calibration bin | 26277 |
| mean_predicted | float64 | Mean probability within calibration bin | 0.0648114046 |
| observed_rate | float64 | Observed churn share in calibration bin | 0.0407200213 |

## fact_monitoring
Source: Synthetic pipeline; src/data.py / src/modelling.py / src/warehouse.py. Grain key: feature.
| Column | Type | Meaning | Example |
|---|---|---|---|
| feature | object | Original or transformed predictor name | tenure_months |
| psi | float64 | Training/current fixed-bin population stability index | 3.2445443034 |
| train_missing_rate | float64 | Training fraction missing | 0.0 |
| current_missing_rate | float64 | Current fraction missing | 0.0 |
| alert | object | Review if PSI>=0.2; otherwise Within heuristic | Review |
| train_mean | float64 | Training numeric feature mean | 32.8610223093 |
| current_mean | float64 | Current numeric feature mean | 51.6823906939 |

## fact_shap
Source: Synthetic pipeline; src/data.py / src/modelling.py / src/warehouse.py. Grain key: feature.
| Column | Type | Meaning | Example |
|---|---|---|---|
| feature | object | Original or transformed predictor name | numeric__logins_mean_3m |
| mean_abs_shap_log_odds | float64 | Mean absolute SHAP contribution over 400 priority candidates; raw log-odds | 0.7634730316 |

## fact_reason
Source: Synthetic pipeline; src/data.py / src/modelling.py / src/warehouse.py. Grain key: customer_key.
| Column | Type | Meaning | Example |
|---|---|---|---|
| customer_key | int64 | Stable synthetic customer ID; never a predictor | 7397 |
| reason_1 | object | Rank 1 transformed SHAP feature by absolute contribution | numeric__complaints_3m |
| reason_1_log_odds | float64 | Signed raw-log-odds contribution of reason 1 | 1.7899610419 |
| reason_2 | object | Rank 2 transformed SHAP feature by absolute contribution | numeric__logins_mean_3m |
| reason_2_log_odds | float64 | Signed raw-log-odds contribution of reason 2 | 0.9564281705 |
| reason_3 | object | Rank 3 transformed SHAP feature by absolute contribution | numeric__bill_mean_3m |
| reason_3_log_odds | float64 | Signed raw-log-odds contribution of reason 3 | -0.290219522 |

## fact_market
Source: Electricity Authority, pinned data/source_switching.csv. Grain key: date_key.
| Column | Type | Meaning | Example |
|---|---|---|---|
| date_key | int64 | Integer YYYYMMDD join key | 20040131 |
| date | datetime64[ns] | Calendar date | 2004-01-31 00:00:00 |
| average_icps | int64 | EA published mean installation control points in month | 1820598 |
| switches | int64 | EA monthly national switch events | 11341 |
| switch_rate | float64 | EA published monthly rate as a fraction | 0.0062 |
| rolling_12m_switches | float64 | EA rolling 12-month switch count; first 11 months null | 161650.0 |
| rolling_12m_switch_rate | float64 | EA published rolling 12-month rate as fraction; not sum of rates | 0.0883 |

## fact_event
Source: Synthetic pipeline; src/data.py / src/modelling.py / src/warehouse.py. Grain key: customer_key.
| Column | Type | Meaning | Example |
|---|---|---|---|
| customer_key | int64 | Stable synthetic customer ID; never a predictor | 2 |
| date_key | int64 | Integer YYYYMMDD join key | 20260719 |

## security_user_region
Source: Synthetic pipeline; src/data.py / src/modelling.py / src/warehouse.py. Grain key: user_upn, region_key.
| Column | Type | Meaning | Example |
|---|---|---|---|
| user_upn | object | Fictional demonstration user principal name | auckland.analyst@example.com |
| region_key | int64 | Project key for one of the 16 NZ regions | 2 |

## calibration
Source: Synthetic pipeline; src/data.py / src/modelling.py / src/warehouse.py. Grain key: see column definitions and originating stage.
| Column | Type | Meaning | Example |
|---|---|---|---|
| model | object | prevalence, logistic or tree | prevalence |
| bin | object | Probability interval | (-0.001, 0.1] |
| count | int64 | Test observations in calibration bin | 26277 |
| mean_predicted | float64 | Mean probability within calibration bin | 0.0648114046 |
| observed_rate | float64 | Observed churn share in calibration bin | 0.0407200213 |

## current_scores
Source: Synthetic pipeline; src/data.py / src/modelling.py / src/warehouse.py. Grain key: see column definitions and originating stage.
| Column | Type | Meaning | Example |
|---|---|---|---|
| customer_key | int64 | Stable synthetic customer ID; never a predictor | 1 |
| snapshot_date | object | Month-end forecast as-of date | 2026-10-31 |
| period_end | object | Monthly bill period end | 2026-09-30 |
| available_date | object | Source availability date, period end plus five days | 2026-10-05 |
| bill_mean_3m | float64 | Mean of last three available bills, NZD incl GST | 182.64 |
| kwh_mean_3m | float64 | Mean of last three available kWh measurements, excluding nulls | 393.07 |
| late_days_max_3m | float64 | Maximum late-payment days in three available months | 0.0 |
| complaints_3m | float64 | Sum of complaint events over three available months | 0.0 |
| logins_mean_3m | float64 | Mean digital logins across three available months | 3.0 |
| bill_change | float64 | Latest available bill / preceding bill -1 | 0.0183737295 |
| missing_meter_3m | float64 | Number of missing meter records over three available months | 0.0 |
| region_key | int64 | Project key for one of the 16 NZ regions | 8 |
| join_date | object | Synthetic account commencement date | 2024-03-17 |
| plan_type | object | Fixed or Flexible tariff contract | Fixed |
| payment_method | object | Direct debit or Manual | Direct debit |
| marketing_consent | int64 | Synthetic consent flag, 1=yes | 1 |
| monthly_margin_nzd | float64 | Assumed monthly contribution margin NZD excl GST; scenario input only | 102.7 |
| churn_date | float64 | Synthetic departure event date, label construction only | null (unobserved) |
| notice_date | float64 | Synthetic date a switch notice became known | null (unobserved) |
| tenure_months | int64 | Floor of account age days /30.4375 | 31 |
| contract_months_remaining | int64 | Fixed contract months to next annual renewal; Flexible=0 | 5 |
| region_name | object | NZ region name; geography is not ethnicity | Manawatū-Whanganui |
| label_mature | int64 | 1 only when complete 60-day horizon observed | 0 |
| churn_60d | float64 | 1=departure in next 60 days; 0=none; null=incomplete horizon | null (unobserved) |
| known_switch_notice | int64 | Notice known by as-of date; operational suppression only | 0 |
| eligible | int64 | Consent and no known switch notice at the snapshot | 1 |
| tenure_band | object | 0-12,13-36,37+ months | 13-36 months |
| date_key | int64 | Integer YYYYMMDD join key | 20261031 |
| snapshot_key | int64 | Unique customer/month snapshot surrogate | 394547 |
| churn_probability | float64 | Frozen model calibrated probability of churn within 60 days | 0.0414350579 |
| expected_value_nzd | float64 | p x .25 x monthly margin x12 -30 -4, excl GST | -21.2338586693 |
| selected | int64 | 1=selected under frozen global value/capacity/cooldown policy | 0 |
| scenario_realised_value_nzd | float64 | Offline Y x assumed save x margin less contact costs for selected rows; not realised commercial value | null (unobserved) |
| risk_band | object | Low <=5%, Medium >5-15%, High >15%; descriptive only | Low <=5% |

## expected_region_values
Source: Synthetic pipeline; src/data.py / src/modelling.py / src/warehouse.py. Grain key: see column definitions and originating stage.
| Column | Type | Meaning | Example |
|---|---|---|---|
| region_name | object | NZ region name; geography is not ethnicity | Auckland |
| current_customers | int64 | Current active customer count | 4287 |
| eligible_customers | float64 | Current eligible customer count | 3734.0 |
| selected_contacts | float64 | Current selected contact count | 73.0 |
| mean_risk | float64 | Mean current calibrated risk | 0.0439368225 |
| expected_value_nzd | float64 | p x .25 x monthly margin x12 -30 -4, excl GST | 945.3836994789 |

## features
Source: Synthetic pipeline; src/data.py / src/modelling.py / src/warehouse.py. Grain key: see column definitions and originating stage.
| Column | Type | Meaning | Example |
|---|---|---|---|
| customer_key | int64 | Stable synthetic customer ID; never a predictor | 1 |
| snapshot_date | object | Month-end forecast as-of date | 2024-11-30 |
| period_end | object | Monthly bill period end | 2024-10-31 |
| available_date | object | Source availability date, period end plus five days | 2024-11-05 |
| bill_mean_3m | float64 | Mean of last three available bills, NZD incl GST | 157.3633333333 |
| kwh_mean_3m | float64 | Mean of last three available kWh measurements, excluding nulls | 377.17 |
| late_days_max_3m | float64 | Maximum late-payment days in three available months | 35.0 |
| complaints_3m | float64 | Sum of complaint events over three available months | 0.0 |
| logins_mean_3m | float64 | Mean digital logins across three available months | 2.6666666667 |
| bill_change | float64 | Latest available bill / preceding bill -1 | -0.1842373313 |
| missing_meter_3m | float64 | Number of missing meter records over three available months | 0.0 |
| region_key | int64 | Project key for one of the 16 NZ regions | 8 |
| join_date | object | Synthetic account commencement date | 2024-03-17 |
| plan_type | object | Fixed or Flexible tariff contract | Fixed |
| payment_method | object | Direct debit or Manual | Direct debit |
| marketing_consent | int64 | Synthetic consent flag, 1=yes | 1 |
| monthly_margin_nzd | float64 | Assumed monthly contribution margin NZD excl GST; scenario input only | 102.7 |
| churn_date | object | Synthetic departure event date, label construction only | 2026-07-19 |
| notice_date | object | Synthetic date a switch notice became known | 2026-07-09 |
| tenure_months | int64 | Floor of account age days /30.4375 | 8 |
| contract_months_remaining | int64 | Fixed contract months to next annual renewal; Flexible=0 | 4 |
| region_name | object | NZ region name; geography is not ethnicity | Manawatū-Whanganui |
| label_mature | int64 | 1 only when complete 60-day horizon observed | 1 |
| churn_60d | float64 | 1=departure in next 60 days; 0=none; null=incomplete horizon | 0.0 |
| known_switch_notice | int64 | Notice known by as-of date; operational suppression only | 0 |
| eligible | int64 | Consent and no known switch notice at the snapshot | 1 |
| tenure_band | object | 0-12,13-36,37+ months | 0-12 months |
| date_key | int64 | Integer YYYYMMDD join key | 20241130 |
| snapshot_key | int64 | Unique customer/month snapshot surrogate | 1 |

## model_metrics
Source: Synthetic pipeline; src/data.py / src/modelling.py / src/warehouse.py. Grain key: see column definitions and originating stage.
| Column | Type | Meaning | Example |
|---|---|---|---|
| model | object | prevalence, logistic or tree | prevalence |
| average_precision | float64 | Fixed untouched-test step-weighted average precision | 0.0407200213 |
| roc_auc | float64 | Fixed test ROC area | 0.5 |
| brier | float64 | Fixed test mean squared probability error | 0.0396422959 |
| prevalence | float64 | Observed test positive share | 0.0407200213 |
| capacity_contacts | int64 | Top-K eligible observations across both test months | 2000 |
| precision_at_capacity | float64 | Positive share among monthly top-K eligible ranking | 0.038 |
| recall_at_capacity | float64 | Top-K positives / all eligible positives | 0.1001317523 |
| lift_at_capacity | float64 | Top-K precision / eligible prevalence | 1.1426534914 |

## monitoring
Source: Synthetic pipeline; src/data.py / src/modelling.py / src/warehouse.py. Grain key: see column definitions and originating stage.
| Column | Type | Meaning | Example |
|---|---|---|---|
| feature | object | Original or transformed predictor name | tenure_months |
| psi | float64 | Training/current fixed-bin population stability index | 3.2445443034 |
| train_missing_rate | float64 | Training fraction missing | 0.0 |
| current_missing_rate | float64 | Current fraction missing | 0.0 |
| alert | object | Review if PSI>=0.2; otherwise Within heuristic | Review |
| train_mean | float64 | Training numeric feature mean | 32.8610223093 |
| current_mean | float64 | Current numeric feature mean | 51.6823906939 |

## quarantine
Source: Synthetic pipeline; src/data.py / src/modelling.py / src/warehouse.py. Grain key: see column definitions and originating stage.
| Column | Type | Meaning | Example |
|---|---|---|---|
| customer_key | int64 | Stable synthetic customer ID; never a predictor | 51 |
| period_end | object | Monthly bill period end | 2024-08-31 |
| available_date | object | Source availability date, period end plus five days | 2024-09-05 |
| kwh | float64 | Monthly electricity usage; null if meter missing | -10.0 |
| bill_cents_incl_gst | int64 | Integer monthly billed cents including 15% GST | 21365 |
| late_days | int64 | Monthly payment delay in days | 8 |
| complaints | int64 | Monthly complaint event count | 1 |
| logins | int64 | Monthly digital login count | 2 |
| missing_meter | int64 | 1=monthly meter value unavailable | 0 |
| reason | object | Quarantine reason: negative kWh or unknown customer | negative_kwh |

## score_reasons
Source: Synthetic pipeline; src/data.py / src/modelling.py / src/warehouse.py. Grain key: see column definitions and originating stage.
| Column | Type | Meaning | Example |
|---|---|---|---|
| customer_key | int64 | Stable synthetic customer ID; never a predictor | 7397 |
| reason_1 | object | Rank 1 transformed SHAP feature by absolute contribution | numeric__complaints_3m |
| reason_1_log_odds | float64 | Signed raw-log-odds contribution of reason 1 | 1.7899610419 |
| reason_2 | object | Rank 2 transformed SHAP feature by absolute contribution | numeric__logins_mean_3m |
| reason_2_log_odds | float64 | Signed raw-log-odds contribution of reason 2 | 0.9564281705 |
| reason_3 | object | Rank 3 transformed SHAP feature by absolute contribution | numeric__bill_mean_3m |
| reason_3_log_odds | float64 | Signed raw-log-odds contribution of reason 3 | -0.290219522 |

## segment_audit
Source: Synthetic pipeline; src/data.py / src/modelling.py / src/warehouse.py. Grain key: see column definitions and originating stage.
| Column | Type | Meaning | Example |
|---|---|---|---|
| attribute | object | Audit axis: region_name or tenure_band | region_name |
| group | object | Audit category | Auckland |
| rows | int64 | Snapshot observations in audit group | 9060 |
| customers | int64 | Distinct customers in audit group | 4581 |
| prevalence | float64 | Observed test positive share | 0.044812362 |
| mean_probability | float64 | Mean calibrated score in audit group | 0.0440503539 |
| brier | float64 | Fixed test mean squared probability error | 0.0417124411 |
| selection_rate | float64 | Value-policy selections / group observations | 0.0119205298 |
| recall | float64 | Selected positives / group positives | 0.0418719212 |

## shap_importance
Source: Synthetic pipeline; src/data.py / src/modelling.py / src/warehouse.py. Grain key: see column definitions and originating stage.
| Column | Type | Meaning | Example |
|---|---|---|---|
| feature | object | Original or transformed predictor name | numeric__logins_mean_3m |
| mean_abs_shap_log_odds | float64 | Mean absolute SHAP contribution over 400 priority candidates; raw log-odds | 0.7634730316 |

## stg_monthly
Source: Synthetic pipeline; src/data.py / src/modelling.py / src/warehouse.py. Grain key: see column definitions and originating stage.
| Column | Type | Meaning | Example |
|---|---|---|---|
| customer_key | int64 | Stable synthetic customer ID; never a predictor | 1 |
| period_end | object | Monthly bill period end | 2024-08-31 |
| available_date | object | Source availability date, period end plus five days | 2024-09-05 |
| kwh | float64 | Monthly electricity usage; null if meter missing | 472.19 |
| bill_cents_incl_gst | int64 | Integer monthly billed cents including 15% GST | 18687 |
| late_days | int64 | Monthly payment delay in days | 35 |
| complaints | int64 | Monthly complaint event count | 0 |
| logins | int64 | Monthly digital login count | 4 |
| missing_meter | int64 | 1=monthly meter value unavailable | 0 |

## test_policy
Source: Synthetic pipeline; src/data.py / src/modelling.py / src/warehouse.py. Grain key: see column definitions and originating stage.
| Column | Type | Meaning | Example |
|---|---|---|---|
| customer_key | int64 | Stable synthetic customer ID; never a predictor | 1 |
| snapshot_date | object | Month-end forecast as-of date | 2026-07-31 |
| period_end | object | Monthly bill period end | 2026-06-30 |
| available_date | object | Source availability date, period end plus five days | 2026-07-05 |
| bill_mean_3m | float64 | Mean of last three available bills, NZD incl GST | 171.36 |
| kwh_mean_3m | float64 | Mean of last three available kWh measurements, excluding nulls | 361.9366666667 |
| late_days_max_3m | float64 | Maximum late-payment days in three available months | 0.0 |
| complaints_3m | float64 | Sum of complaint events over three available months | 1.0 |
| logins_mean_3m | float64 | Mean digital logins across three available months | 5.6666666667 |
| bill_change | float64 | Latest available bill / preceding bill -1 | 0.0413796997 |
| missing_meter_3m | float64 | Number of missing meter records over three available months | 0.0 |
| region_key | int64 | Project key for one of the 16 NZ regions | 8 |
| join_date | object | Synthetic account commencement date | 2024-03-17 |
| plan_type | object | Fixed or Flexible tariff contract | Fixed |
| payment_method | object | Direct debit or Manual | Direct debit |
| marketing_consent | int64 | Synthetic consent flag, 1=yes | 1 |
| monthly_margin_nzd | float64 | Assumed monthly contribution margin NZD excl GST; scenario input only | 102.7 |
| churn_date | float64 | Synthetic departure event date, label construction only | null (unobserved) |
| notice_date | float64 | Synthetic date a switch notice became known | null (unobserved) |
| tenure_months | int64 | Floor of account age days /30.4375 | 28 |
| contract_months_remaining | int64 | Fixed contract months to next annual renewal; Flexible=0 | 8 |
| region_name | object | NZ region name; geography is not ethnicity | Manawatū-Whanganui |
| label_mature | int64 | 1 only when complete 60-day horizon observed | 1 |
| churn_60d | float64 | 1=departure in next 60 days; 0=none; null=incomplete horizon | 0.0 |
| known_switch_notice | int64 | Notice known by as-of date; operational suppression only | 0 |
| eligible | int64 | Consent and no known switch notice at the snapshot | 1 |
| tenure_band | object | 0-12,13-36,37+ months | 13-36 months |
| date_key | int64 | Integer YYYYMMDD join key | 20260731 |
| snapshot_key | int64 | Unique customer/month snapshot surrogate | 355544 |
| churn_probability | float64 | Frozen model calibrated probability of churn within 60 days | 0.0218538189 |
| expected_value_nzd | float64 | p x .25 x monthly margin x12 -30 -4, excl GST | -27.2668384059 |
| selected | int64 | 1=selected under frozen global value/capacity/cooldown policy | 0 |
| scenario_realised_value_nzd | float64 | Offline Y x assumed save x margin less contact costs for selected rows; not realised commercial value | -0.0 |

## test_predictions
Source: Synthetic pipeline; src/data.py / src/modelling.py / src/warehouse.py. Grain key: see column definitions and originating stage.
| Column | Type | Meaning | Example |
|---|---|---|---|
| snapshot_key | int64 | Unique customer/month snapshot surrogate | 355544 |
| customer_key | int64 | Stable synthetic customer ID; never a predictor | 1 |
| region_key | int64 | Project key for one of the 16 NZ regions | 8 |
| snapshot_date | object | Month-end forecast as-of date | 2026-07-31 |
| date_key | int64 | Integer YYYYMMDD join key | 20260731 |
| churn_60d | float64 | 1=departure in next 60 days; 0=none; null=incomplete horizon | 0.0 |
| eligible | int64 | Consent and no known switch notice at the snapshot | 1 |
| model | object | prevalence, logistic or tree | prevalence |
| probability | float64 | Calibrated test probability, or constant baseline training prevalence | 0.0648114046 |

## raw/customers
Source: Synthetic pipeline; src/data.py / src/modelling.py / src/warehouse.py. Grain key: see column definitions and originating stage.
| Column | Type | Meaning | Example |
|---|---|---|---|
| customer_key | int64 | Stable synthetic customer ID; never a predictor | 1 |
| region_key | int64 | Project key for one of the 16 NZ regions | 8 |
| join_date | object | Synthetic account commencement date | 2024-03-17 |
| plan_type | object | Fixed or Flexible tariff contract | Fixed |
| payment_method | object | Direct debit or Manual | Direct debit |
| marketing_consent | int64 | Synthetic consent flag, 1=yes | 1 |
| monthly_margin_nzd | float64 | Assumed monthly contribution margin NZD excl GST; scenario input only | 102.7 |

## raw/monthly
Source: Synthetic pipeline; src/data.py / src/modelling.py / src/warehouse.py. Grain key: see column definitions and originating stage.
| Column | Type | Meaning | Example |
|---|---|---|---|
| customer_key | int64 | Stable synthetic customer ID; never a predictor | 1 |
| period_end | object | Monthly bill period end | 2024-08-31 |
| available_date | object | Source availability date, period end plus five days | 2024-09-05 |
| kwh | float64 | Monthly electricity usage; null if meter missing | 472.19 |
| bill_cents_incl_gst | int64 | Integer monthly billed cents including 15% GST | 18687 |
| late_days | int64 | Monthly payment delay in days | 35 |
| complaints | int64 | Monthly complaint event count | 0 |
| logins | int64 | Monthly digital login count | 4 |
| missing_meter | int64 | 1=monthly meter value unavailable | 0 |

## raw/outcomes
Source: Synthetic pipeline; src/data.py / src/modelling.py / src/warehouse.py. Grain key: see column definitions and originating stage.
| Column | Type | Meaning | Example |
|---|---|---|---|
| customer_key | int64 | Stable synthetic customer ID; never a predictor | 2 |
| churn_date | object | Synthetic departure event date, label construction only | 2026-07-19 |
| notice_date | object | Synthetic date a switch notice became known | 2026-07-09 |
