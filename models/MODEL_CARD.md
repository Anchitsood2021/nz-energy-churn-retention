# Model card - churn_v1

Owner: Anchit. Educational synthetic portfolio, version 1.0.0. Selected model: logistic. Intended use: forecasting existing fictional customers' 60-day departure risk and studying conditional retention scenarios. Not approved for real automated offers, customer disadvantage, credit decisions or essential-service restrictions.

Training ends 31/08/2025; calibration November/December 2025; policy March/April 2026; test July/August 2026; current scoring 31/10/2026. Same customers may recur across dates. Feature whitelist, source hash, seed and sklearn version are in model_manifest.json. Load only the trusted supplied joblib. Refit/calibration changes require a new version and later holdout evidence.

Evaluation and uncertainty: reports/model_results.json. Negative held-out policy scenario value: NZ$-314.96. This is not proof of commercial benefit. Response is assumed, data synthetic, and no treatment was assigned. No protected-group fairness conclusion is possible from region/tenure slices. SHAP explains raw log-odds in a selected sample; numeric PSI is a monitoring heuristic.

Operational contract: one monthly batch, unique customer/date, required predictor types, eligible flag and margin. Production integration must independently derive current consent/notice suppression, maintain prior contacts and idempotent campaign IDs, log model/version decisions, validate unknown-category rates and support human review/rollback. This local scorer sends nothing.
