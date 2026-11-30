# Project 3 — NZ Energy Customer Churn & Retention Targeting

**Checkpoint A approved by the user's GO/continue on 30/11/2026. Build implemented; final evidence in README.md and reports/.** Auckland priority; Python, SQL Server and Power BI. Projects 1 and 2 are published and verified under Anchitsood2021. [Research and source checks](RESEARCH.md).

**Business decision.** A fictional electricity retailer's retention lead needs to identify eligible existing customers likely to leave within 60 days, understand the signals and allocate a limited contact budget. Finance needs transparent offer-cost assumptions; customer operations needs exclusions and explanations. Predictions and financial scenarios will be labelled synthetic and illustrative.

**Data.** Generate 25,000 fictional customers across 16 NZ regions, with up to 24 monthly snapshots (at most 600,000 customer-month records), using a fixed seed. Include tenure, tariff/billing changes, consumption, service interactions and contract history with explicit event/availability dates. Use the Electricity Authority's [monthly switching report](https://www.emi.ea.govt.nz/Retail/Reports/R_SwT_C?_si=v%7C3) as separate market context, under its [CC BY 4.0 terms and exceptions](https://www.emi.ea.govt.nz/LegalInformation). Public connection-level totals will not be represented as customer-level churn labels. Pin the chosen CSV vintage and hash during ingestion.

**Questions and success criteria.** Which model improves on prevalence/random targeting? Are probabilities calibrated? Who can be contacted within the capacity limit, and under which cost assumptions? Report PR-AUC, ROC-AUC, Brier score, calibration, precision/recall/lift at the selected capacity, and scenario net value. Select models and thresholds on validation data, then evaluate once on an untouched chronological test period. Include 60-day separation where needed to prevent label-window overlap, mature labels, train-only preprocessing, bounded tuning and customer-cluster uncertainty. A weak result is reported honestly, not repaired by tuning on the test set.

```mermaid
flowchart LR
  A[Seeded customer histories] --> B[Point-in-time SQL features]
  B --> C[Temporal training and validation]
  C --> D[Calibration and cost threshold]
  D --> E[Batch scores and eligibility]
  E --> F[Power BI retention report]
  G[EA public switching context] --> F
  C --> H[SHAP, group audit and model card]
```

**Tools and delivery.** Python 3.12, pandas/NumPy, scikit-learn baselines plus a tree challenger, SHAP, T-SQL with independent DuckDB reconciliation, pytest and GitHub Actions. Deliver one-command reproduction, versioned model and scoring contract, an accessible PBIP with executive/targeting/model-monitoring pages, expected-value checks, source/licence records, a model card, stakeholder brief and 60+ question Excel/PDF study bank. No additional cloud platform is needed.

```text
nz-energy-churn-retention/
├── README.md, requirements.txt, run_pipeline.py, LICENSE
├── config/                 # seed, data contracts, costs and model settings
├── data/{raw,sample,processed}/
├── src/                    # ingestion, features, training and scoring
├── sql/{tsql,duckdb}/
├── models/, notebooks/, powerbi/
├── tests/, reports/, docs/, outputs/project3/
└── .github/workflows/ci.yml
```

**Risks and learning.** Keep future outcomes and switching notices out of predictors. Audit error, calibration and selection rates by region and tenure, reporting small groups and the limits of synthetic fairness evidence. Treat retention response rates as assumptions, with sensitivity analysis and an experiment design; churn risk does not establish campaign uplift. Exclude customers in switch-protected periods from proactive retention targeting, following [EA guidance](https://www.ea.govt.nz/documents/6010/Saves_and_win-backs_Guidelines.pdf). Learn leakage prevention, imbalanced evaluation, calibration, explainability, SQL feature engineering and how to defend a commercial decision in an interview.

**Checkpoint status:** GO received and work authorised. This document preserves the agreed design; actual results and remaining native Power BI acceptance are recorded in the delivery, rather than requiring another GO for Project 3.
