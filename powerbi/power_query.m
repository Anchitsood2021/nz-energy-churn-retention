// DimDate
let
 Csv=()=>Table.PromoteHeaders(Csv.Document(File.Contents(DataFolder & "/dim_date.csv"),[Delimiter=",",Columns=8,Encoding=65001,QuoteStyle=QuoteStyle.Csv]),[PromoteAllScalars=true]),
 Source=if DataBackend="SQLServer" then Sql.Database(SqlServer,SqlDatabase){[Schema="dbo",Item="dim_date"]}[Data] else Csv(),
 Nulls=Table.ReplaceValue(Source,"",null,Replacer.ReplaceValue,Table.ColumnNames(Source)),
 Typed=Table.TransformColumnTypes(Nulls,{{"date_key",Int64.Type},{"date",type date},{"year_month",type text},{"calendar_year",Int64.Type},{"month_number",Int64.Type},{"fiscal_year_ending",Int64.Type},{"fiscal_month",Int64.Type},{"holiday_name",type text}},"en-NZ")
in Typed

// DimRegion
let
 Csv=()=>Table.PromoteHeaders(Csv.Document(File.Contents(DataFolder & "/dim_region.csv"),[Delimiter=",",Columns=2,Encoding=65001,QuoteStyle=QuoteStyle.Csv]),[PromoteAllScalars=true]),
 Source=if DataBackend="SQLServer" then Sql.Database(SqlServer,SqlDatabase){[Schema="dbo",Item="dim_region"]}[Data] else Csv(),
 Nulls=Table.ReplaceValue(Source,"",null,Replacer.ReplaceValue,Table.ColumnNames(Source)),
 Typed=Table.TransformColumnTypes(Nulls,{{"region_key",Int64.Type},{"region_name",type text}},"en-NZ")
in Typed

// DimCustomer
let
 Csv=()=>Table.PromoteHeaders(Csv.Document(File.Contents(DataFolder & "/dim_customer.csv"),[Delimiter=",",Columns=7,Encoding=65001,QuoteStyle=QuoteStyle.Csv]),[PromoteAllScalars=true]),
 Source=if DataBackend="SQLServer" then Sql.Database(SqlServer,SqlDatabase){[Schema="dbo",Item="dim_customer"]}[Data] else Csv(),
 Nulls=Table.ReplaceValue(Source,"",null,Replacer.ReplaceValue,Table.ColumnNames(Source)),
 Typed=Table.TransformColumnTypes(Nulls,{{"customer_key",Int64.Type},{"region_key",Int64.Type},{"join_date",type date},{"plan_type",type text},{"payment_method",type text},{"marketing_consent",Int64.Type},{"monthly_margin_nzd",type number}},"en-NZ")
in Typed

// DimModel
let
 Csv=()=>Table.PromoteHeaders(Csv.Document(File.Contents(DataFolder & "/dim_model.csv"),[Delimiter=",",Columns=2,Encoding=65001,QuoteStyle=QuoteStyle.Csv]),[PromoteAllScalars=true]),
 Source=if DataBackend="SQLServer" then Sql.Database(SqlServer,SqlDatabase){[Schema="dbo",Item="dim_model"]}[Data] else Csv(),
 Nulls=Table.ReplaceValue(Source,"",null,Replacer.ReplaceValue,Table.ColumnNames(Source)),
 Typed=Table.TransformColumnTypes(Nulls,{{"model",type text},{"is_champion",Int64.Type}},"en-NZ")
in Typed

// FactSnapshot
let
 Csv=()=>Table.PromoteHeaders(Csv.Document(File.Contents(DataFolder & "/fact_snapshot.csv"),[Delimiter=",",Columns=14,Encoding=65001,QuoteStyle=QuoteStyle.Csv]),[PromoteAllScalars=true]),
 Source=if DataBackend="SQLServer" then Sql.Database(SqlServer,SqlDatabase){[Schema="dbo",Item="fact_snapshot"]}[Data] else Csv(),
 Nulls=Table.ReplaceValue(Source,"",null,Replacer.ReplaceValue,Table.ColumnNames(Source)),
 Typed=Table.TransformColumnTypes(Nulls,{{"snapshot_key",Int64.Type},{"customer_key",Int64.Type},{"date_key",Int64.Type},{"label_mature",Int64.Type},{"churn_60d",type number},{"eligible",Int64.Type},{"known_switch_notice",Int64.Type},{"tenure_months",Int64.Type},{"bill_mean_3m",type number},{"kwh_mean_3m",type number},{"late_days_max_3m",type number},{"complaints_3m",type number},{"logins_mean_3m",type number},{"missing_meter_3m",type number}},"en-NZ")
in Typed

// FactScore
let
 Csv=()=>Table.PromoteHeaders(Csv.Document(File.Contents(DataFolder & "/fact_score.csv"),[Delimiter=",",Columns=10,Encoding=65001,QuoteStyle=QuoteStyle.Csv]),[PromoteAllScalars=true]),
 Source=if DataBackend="SQLServer" then Sql.Database(SqlServer,SqlDatabase){[Schema="dbo",Item="fact_score"]}[Data] else Csv(),
 Nulls=Table.ReplaceValue(Source,"",null,Replacer.ReplaceValue,Table.ColumnNames(Source)),
 Typed=Table.TransformColumnTypes(Nulls,{{"customer_key",Int64.Type},{"date_key",Int64.Type},{"churn_probability",type number},{"eligible",Int64.Type},{"known_switch_notice",Int64.Type},{"selected",Int64.Type},{"expected_value_nzd",type number},{"risk_band",type text},{"tenure_months",Int64.Type},{"monthly_margin_nzd",type number}},"en-NZ")
in Typed

// FactEvaluation
let
 Csv=()=>Table.PromoteHeaders(Csv.Document(File.Contents(DataFolder & "/fact_evaluation.csv"),[Delimiter=",",Columns=7,Encoding=65001,QuoteStyle=QuoteStyle.Csv]),[PromoteAllScalars=true]),
 Source=if DataBackend="SQLServer" then Sql.Database(SqlServer,SqlDatabase){[Schema="dbo",Item="fact_evaluation"]}[Data] else Csv(),
 Nulls=Table.ReplaceValue(Source,"",null,Replacer.ReplaceValue,Table.ColumnNames(Source)),
 Typed=Table.TransformColumnTypes(Nulls,{{"snapshot_key",Int64.Type},{"customer_key",Int64.Type},{"date_key",Int64.Type},{"churn_60d",type number},{"eligible",Int64.Type},{"model",type text},{"probability",type number}},"en-NZ")
in Typed

// FactMetric
let
 Csv=()=>Table.PromoteHeaders(Csv.Document(File.Contents(DataFolder & "/fact_metric.csv"),[Delimiter=",",Columns=9,Encoding=65001,QuoteStyle=QuoteStyle.Csv]),[PromoteAllScalars=true]),
 Source=if DataBackend="SQLServer" then Sql.Database(SqlServer,SqlDatabase){[Schema="dbo",Item="fact_metric"]}[Data] else Csv(),
 Nulls=Table.ReplaceValue(Source,"",null,Replacer.ReplaceValue,Table.ColumnNames(Source)),
 Typed=Table.TransformColumnTypes(Nulls,{{"model",type text},{"average_precision",type number},{"roc_auc",type number},{"brier",type number},{"prevalence",type number},{"capacity_contacts",Int64.Type},{"precision_at_capacity",type number},{"recall_at_capacity",type number},{"lift_at_capacity",type number}},"en-NZ")
in Typed

// FactCalibration
let
 Csv=()=>Table.PromoteHeaders(Csv.Document(File.Contents(DataFolder & "/fact_calibration.csv"),[Delimiter=",",Columns=5,Encoding=65001,QuoteStyle=QuoteStyle.Csv]),[PromoteAllScalars=true]),
 Source=if DataBackend="SQLServer" then Sql.Database(SqlServer,SqlDatabase){[Schema="dbo",Item="fact_calibration"]}[Data] else Csv(),
 Nulls=Table.ReplaceValue(Source,"",null,Replacer.ReplaceValue,Table.ColumnNames(Source)),
 Typed=Table.TransformColumnTypes(Nulls,{{"model",type text},{"bin",type text},{"count",Int64.Type},{"mean_predicted",type number},{"observed_rate",type number}},"en-NZ")
in Typed

// FactMonitoring
let
 Csv=()=>Table.PromoteHeaders(Csv.Document(File.Contents(DataFolder & "/fact_monitoring.csv"),[Delimiter=",",Columns=7,Encoding=65001,QuoteStyle=QuoteStyle.Csv]),[PromoteAllScalars=true]),
 Source=if DataBackend="SQLServer" then Sql.Database(SqlServer,SqlDatabase){[Schema="dbo",Item="fact_monitoring"]}[Data] else Csv(),
 Nulls=Table.ReplaceValue(Source,"",null,Replacer.ReplaceValue,Table.ColumnNames(Source)),
 Typed=Table.TransformColumnTypes(Nulls,{{"feature",type text},{"psi",type number},{"train_missing_rate",type number},{"current_missing_rate",type number},{"alert",type text},{"train_mean",type number},{"current_mean",type number}},"en-NZ")
in Typed

// FactShap
let
 Csv=()=>Table.PromoteHeaders(Csv.Document(File.Contents(DataFolder & "/fact_shap.csv"),[Delimiter=",",Columns=2,Encoding=65001,QuoteStyle=QuoteStyle.Csv]),[PromoteAllScalars=true]),
 Source=if DataBackend="SQLServer" then Sql.Database(SqlServer,SqlDatabase){[Schema="dbo",Item="fact_shap"]}[Data] else Csv(),
 Nulls=Table.ReplaceValue(Source,"",null,Replacer.ReplaceValue,Table.ColumnNames(Source)),
 Typed=Table.TransformColumnTypes(Nulls,{{"feature",type text},{"mean_abs_shap_log_odds",type number}},"en-NZ")
in Typed

// FactReason
let
 Csv=()=>Table.PromoteHeaders(Csv.Document(File.Contents(DataFolder & "/fact_reason.csv"),[Delimiter=",",Columns=7,Encoding=65001,QuoteStyle=QuoteStyle.Csv]),[PromoteAllScalars=true]),
 Source=if DataBackend="SQLServer" then Sql.Database(SqlServer,SqlDatabase){[Schema="dbo",Item="fact_reason"]}[Data] else Csv(),
 Nulls=Table.ReplaceValue(Source,"",null,Replacer.ReplaceValue,Table.ColumnNames(Source)),
 Typed=Table.TransformColumnTypes(Nulls,{{"customer_key",Int64.Type},{"reason_1",type text},{"reason_1_log_odds",type number},{"reason_2",type text},{"reason_2_log_odds",type number},{"reason_3",type text},{"reason_3_log_odds",type number}},"en-NZ")
in Typed

// FactMarket
let
 Csv=()=>Table.PromoteHeaders(Csv.Document(File.Contents(DataFolder & "/fact_market.csv"),[Delimiter=",",Columns=7,Encoding=65001,QuoteStyle=QuoteStyle.Csv]),[PromoteAllScalars=true]),
 Source=if DataBackend="SQLServer" then Sql.Database(SqlServer,SqlDatabase){[Schema="dbo",Item="fact_market"]}[Data] else Csv(),
 Nulls=Table.ReplaceValue(Source,"",null,Replacer.ReplaceValue,Table.ColumnNames(Source)),
 Typed=Table.TransformColumnTypes(Nulls,{{"date_key",Int64.Type},{"date",type date},{"average_icps",Int64.Type},{"switches",Int64.Type},{"switch_rate",type number},{"rolling_12m_switches",type number},{"rolling_12m_switch_rate",type number}},"en-NZ")
in Typed

// FactEvent
let
 Csv=()=>Table.PromoteHeaders(Csv.Document(File.Contents(DataFolder & "/fact_event.csv"),[Delimiter=",",Columns=2,Encoding=65001,QuoteStyle=QuoteStyle.Csv]),[PromoteAllScalars=true]),
 Source=if DataBackend="SQLServer" then Sql.Database(SqlServer,SqlDatabase){[Schema="dbo",Item="fact_event"]}[Data] else Csv(),
 Nulls=Table.ReplaceValue(Source,"",null,Replacer.ReplaceValue,Table.ColumnNames(Source)),
 Typed=Table.TransformColumnTypes(Nulls,{{"customer_key",Int64.Type},{"date_key",Int64.Type}},"en-NZ")
in Typed

// SecurityUserRegion
let
 Csv=()=>Table.PromoteHeaders(Csv.Document(File.Contents(DataFolder & "/security_user_region.csv"),[Delimiter=",",Columns=2,Encoding=65001,QuoteStyle=QuoteStyle.Csv]),[PromoteAllScalars=true]),
 Source=if DataBackend="SQLServer" then Sql.Database(SqlServer,SqlDatabase){[Schema="dbo",Item="security_user_region"]}[Data] else Csv(),
 Nulls=Table.ReplaceValue(Source,"",null,Replacer.ReplaceValue,Table.ColumnNames(Source)),
 Typed=Table.TransformColumnTypes(Nulls,{{"user_upn",type text},{"region_key",Int64.Type}},"en-NZ")
in Typed
