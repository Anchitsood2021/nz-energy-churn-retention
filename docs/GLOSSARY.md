# Project glossary

| Concept | Meaning in this project |
|---|---|
| Active cohort | Accounts without a departure on or before the snapshot |
| Availability time | When a source record could actually have been used, five days after billing period end |
| Batch scoring | Applying a frozen model to one month's customer rows |
| Brier score | Mean squared probability error |
| Calibration | Agreement between score levels and observed event frequencies |
| Capacity | Maximum 1,000 hypothetical contacts each month, not a quota |
| Categorical feature | Plan, payment method or region encoded as indicator columns |
| Censoring | A complete future observation horizon is unavailable |
| Class weighting | Increasing the training contribution of rare positives without adding rows |
| Cluster bootstrap | Resampling customers with all their repeated observations |
| Closed cohort | Initial customers can leave, but no new ones enter |
| Contact cooldown | No repeated hypothetical contact within 60 days inside a simulation block |
| Contribution margin | Revenue less variable costs; here a synthetic monthly scenario input excluding GST |
| Counterfactual | Outcome that would have occurred without treatment; not observed from treated data alone |
| Cross-validation | Repeated purged training/validation splits for bounded model selection |
| CTE | SQL named common table expression used to organise window and active-cohort logic |
| Customer key | Stable synthetic identifier, excluded from predictors |
| Data contract | Required fields, types, grain, time semantics and validation rules |
| Date dimension | Contiguous daily calendar with NZ fiscal and holiday attributes |
| DAX | Power BI's calculation language for explicit semantic-model measures |
| Discrimination | How well scores rank events above non-events |
| Drift | Change in feature or outcome distribution over time |
| Drill-through | Navigation carrying a selected region's context to a detail page |
| Eligibility | Consent and absence of a known switch notice; a simplified educational rule |
| Expected value | Probability times assumed response and margin less per-contact costs |
| Feature whitelist | Explicit allowed predictor names; IDs/outcomes/notices excluded |
| Field parameter | Power BI metadata enabling selection among chart measures |
| Filter context | Rows visible to a DAX calculation through slicers, filters and relationships |
| Foreign key | Fact key that must exist in its referenced dimension |
| FYTD | Fiscal year to date, beginning 1 April in this project |
| Grain | Exact definition of one row, such as customer/month/model |
| Gradient boosting | Sequential small trees that reduce a predictive loss; histogram implementation used here |
| GST | NZ goods and services tax; 15% in the synthetic bill generator |
| Hash | SHA256 content fingerprint; integrity evidence, not proof of a trusted publisher |
| Held-out test | July/August observations not used for fitting, calibration or policy selection |
| Histogram bins | Numerical buckets used to train the tree challenger efficiently |
| ICP | Electricity installation control point, not necessarily a unique person or household |
| Idempotency | Repeating an operation does not create duplicate campaign actions; required for future deployment |
| Imputation | Replacing missing predictors using training-derived values |
| Intention-to-treat | Evaluate randomised assignment regardless of treatment uptake |
| Joblib | Python artefact format used to persist the trusted model; unsafe for untrusted inputs |
| KEEPFILTERS | DAX modifier that intersects an added filter with existing context |
| Label horizon | Sixty calendar days after the prediction snapshot |
| Leakage | Use of information unavailable at the real prediction/decision time |
| Lift | Selected/ranked precision divided by prevalence in the relevant eligible population |
| Log-odds / logit | log(p/(1-p)); additive output scale of the raw logistic model |
| Logistic regression | Linear predictor mapped through a sigmoid to model binary outcomes |
| M | Power Query language for typed CSV/SQL ingestion |
| Model card | Intended uses, boundaries, evidence and governance of a model version |
| One-hot encoding | Indicator columns for categorical feature values |
| PBIP | Text-based Power BI project wrapper pointing to report and model folders |
| PBIR | Enhanced report definition with separate page/visual JSON files |
| Point in time | Feature values reconstructed using only information available at a historical as-of date |
| Precision | Positive share of the chosen/ranked observations |
| Prevalence | Positive share of a defined population and period |
| Primary key | Column(s) that uniquely identify a row and cannot be null |
| PR curve / AP | Precision-recall tradeoff; average precision is its step-weighted summary |
| PSI | Smoothed fixed-bin population stability index; 0.2 is a review heuristic here |
| Purge | Temporal separation so previous label windows finish before the next block begins |
| Quarantine | Retained invalid rows with explicit rejection reasons |
| Recall | Share of relevant positives captured by the chosen/ranked observations |
| Regularisation / C | Penalty controlling logistic complexity; lower C means stronger regularisation |
| RLS | Role-based row filters; distinct from visual filters and workspace administration privileges |
| ROC AUC | Positive/negative ranking performance across thresholds |
| Rolling window | Aggregate across the previous three available monthly billing records |
| Scenario | Result conditional on assumptions, not an observed business outcome |
| SHAP | Additive model attribution relative to a stated reference distribution |
| Sigmoid | Smooth mapping from log-odds to probability; also used in held-out calibration |
| Snowflake | A dimension-to-dimension link, here Region -> Customer |
| Snapshot | Month-end active-customer observation used for forecasting |
| SQL Server Express | Local native T-SQL engine with constrained resources |
| Standardisation | Centre/scale numeric features using fitted training statistics |
| Star schema | Dimension/fact modelling with explicit grains and filter paths |
| Stored procedure | Parameterised SQL operation returning already-selected contacts |
| Survivor bias | Later observations exclude departed accounts and represent different customers |
| Temporal validation | Evaluation on later dates, preserving the forecast ordering |
| TMDL / TMSL | Alternative semantic-model text representations; supplied project retains TMSL model.bim |
| Uplift | Incremental causal effect of treatment, not predicted churn probability |
| Virtual environment | Isolated Python interpreter/dependency installation |
| Window function | SQL calculation over related ordered rows without collapsing the row grain |

See EXPLAIN_THIS_PROJECT.md for pitches and LEARNING_NOTES.md / SOURCES.md for free primary learning references.
