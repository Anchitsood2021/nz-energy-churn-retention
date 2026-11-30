# Methodology

## Decision and scope

Forecast a fictional active customer's departure within 60 days, then prioritise consenting customers without a known switch notice for a hypothetical retention offer. This is predictive targeting, not causal uplift estimation. The current batch is 31/10/2026; outcomes are observed only through that date. Public EA data never supplies labels or individual attributes.

## Generation and observation

Seed 20261130; 25,000 initial customers across 16 NZ regions, with Auckland weighted most heavily. Earlier join dates, fixed/flexible plans, payment methods and scenario margins are sampled. Monthly electricity consumption has winter seasonality. Latent dissatisfaction creates persistent correlations with complaints, payment delays and digital engagement, and a stochastic future departure hazard. The latent variable is never exported to the model. Generated coefficients are educational assumptions, not estimates from NZ consumers. Attrition creates survivor bias and declining prevalence; there are no new acquisitions.

Billing history starts August 2024. Each monthly record becomes available five days after its period end. A snapshot at month end therefore uses the preceding three bills, not the current month's unavailable bill. Explicit source availability timestamps are retained and tested. Missing meter values remain null and are imputed using training-only medians; no future-fill or full-data scaling is used. T-SQL and DuckDB reconstruct nine feature/label/policy columns for every snapshot from staging rather than reading prepared feature values.

## Labels and splits

Active means no departure on or before snapshot date. Label=1 only for a departure after the snapshot and within 60 calendar days. If the complete horizon is not observed, the label is null, never zero. September/October snapshots are censored. Join keys and future outcome/notice fields are excluded from the feature whitelist. A known notice is an operational suppression flag only.

```json
{
  "train": {
    "rows": 203637,
    "customers": 23919,
    "start": "2024-11-30",
    "end": "2025-08-31",
    "positive_labels": 13198
  },
  "calibration": {
    "rows": 31832,
    "customers": 16109,
    "start": "2025-11-30",
    "end": "2025-12-31",
    "positive_labels": 1574
  },
  "policy": {
    "rows": 28818,
    "customers": 14574,
    "start": "2026-03-31",
    "end": "2026-04-30",
    "positive_labels": 1265
  },
  "test": {
    "rows": 26277,
    "customers": 13277,
    "start": "2026-07-31",
    "end": "2026-08-31",
    "positive_labels": 1070
  },
  "current": {
    "rows": 12465,
    "customers": 12465,
    "start": "2026-10-31",
    "end": "2026-10-31",
    "positive_labels": null
  }
}
```

Train ends August 2025. Calibration uses November/December 2025. Policy selection uses March/April 2026. Test uses July/August 2026. Each block starts after all previous-block label windows end; intervening months are intentionally unused for fitting. Two purged training folds choose among logistic C=0.1/1 and tree leaves=15/31 using average precision. Preprocessing is fitted independently inside each fold. Customers may repeat across blocks: the use case forecasts existing accounts. IDs are excluded, and unseen-customer generalisation is not claimed.

## Calibration, baseline and selection

Logistic training uses balanced class weights; trees use their natural prevalence. Separate sigmoid calibration fits a logistic transformation of clipped raw log-odds on the calibration block. It is not fitted on the test set. The champion is chosen on CV AP, not test lift; the close model comparison does not justify claims of statistical superiority. Baseline probabilities equal training prevalence. Its top-K capacity benchmark uses independent seeded random ranking, so ties do not favour low customer IDs.

The capacity benchmark picks 1,000 eligible customers per test month by risk and measures precision/recall/lift against the **eligible** population. It is not the smaller value-based contact policy. The policy computes p(churn) × assumed save probability × monthly contribution margin × 12 - offer cost - contact cost. Both costs are charged for every contact. A validation grid of EV cutoffs [0,5,10,20,40] selects NZ$0, using observed labels times an assumed response probability. Positive value, eligibility, capacity and a 60-day repeat-contact cooldown all apply. No campaign occurred in the validation/test blocks; they are offline simulations. A production feed must add prior campaign history across scoring runs.

## Evaluation and uncertainty

| model | average_precision | roc_auc | brier | lift_at_capacity |
|---|---|---|---|---|
| prevalence | 0.0407 | 0.5000 | 0.0396 | 1.1427 |
| logistic | 0.0960 | 0.7116 | 0.0381 | 3.0220 |
| tree | 0.0956 | 0.7094 | 0.0381 | 3.0521 |

The frozen policy's test scenario yielded NZ$-314.96 across 365 distinct contacted customers. This negative holdout result is retained, not tuned away. It rejects a claim of demonstrated profitable targeting even though ranking beats a random baseline. Positive current expected value rests on predicted risk and an unvalidated response assumption. Recommendation: no automated rollout; investigate shift/calibration and collect experimental response evidence.

AP is scikit-learn average precision (step-weighted precision), not trapezoidal PR area. Prevalence is 4.0720%. ROC AUC alone would hide rare-event precision. Brier evaluates calibrated probabilities. Two hundred whole-customer bootstrap resamples give champion AP 95% interval 0.0849-0.1072. These intervals condition on this trained model and synthetic generator; they do not cover model selection, scenario response or real-world domain shift.

## Explainability, fairness and monitoring

SHAP checks raw-log-odds additivity for 400 priority candidates with 100 training reference rows. It does not explain the sigmoid-calibrated probability or prove causal influence. Region and tenure audits report sample size, prevalence, calibration error and selection/recall. They cannot establish protected-group fairness because no ethnicity or protected-characteristic data is generated. No ethnicity is inferred from region.

Numeric PSI uses training decile edges, half-count smoothing and a 0.2 review threshold. It is a heuristic, not a significance test. Missingness, schema, unknown categories and prediction distributions should also be monitored. The closed cohort's increasing tenure naturally causes drift; a warning does not automatically trigger retraining. Retraining requires newly matured outcomes, refreshed temporal validation and governance approval.

## Experiment before deployment

Randomise eligible customers within region/risk strata to offer versus no offer, with pre-registered incremental contribution margin and 60-day retention outcomes. Track opt-outs, complaints and cost; power the experiment using a defensible minimum detectable effect. Use intention-to-treat and avoid contamination/repeated offers. Estimate heterogeneous uplift only after enough randomised treatment/control evidence exists. The present 25% save probability is an explicit scenario, not experimental evidence.
