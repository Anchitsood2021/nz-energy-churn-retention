# Explain this project

## 30 seconds
I built a reproducible NZ electricity retention portfolio using 25,000 fictional customers. It joins availability-aware SQL features to calibrated machine learning and Power BI. My temporal test average precision is 0.096, compared with 0.041 prevalence. The current policy proposes 216 contacts under explicit cost and response assumptions. I have not run a campaign or measured savings.

## Two minutes
The decision is who merits a limited retention offer before a known switching notice. I generated a closed cohort, kept public EA context separate, and constructed 60-day labels only where outcomes are mature. Bills are available five days after month end, so features use earlier bills. I verified all 407,011 feature rows independently in SQL. Two purged folds select the logistic model; different months calibrate its probabilities, choose a value cutoff and provide untouched evaluation. Region/tenure audits, SHAP and a drift dashboard expose limitations. The portfolio demonstrates a safe analytical workflow rather than real-world business impact.

## Five minutes
Expand the two-minute pitch by showing the split diagram, source timestamp assertion, independent SQL view, model comparison, selected-customer policy and a failing contract test. Explain why a tree did not automatically win; AP/CV differences are small. Show the NZ$2,395.05 scenario alongside the 10%/25%/40% response sensitivity, then explain why only an experiment can identify uplift. Finish with the governance boundary: no protected-group claims, known-notice suppression, customer-level explanations, viewer RLS and human approval before real outreach.

## File walkthrough
`run_pipeline.py` orchestrates; `src/data.py` generates/cleans/features; `src/warehouse.py` builds keys and reconciles SQL; `src/modelling.py` fits/calibrates/selects/scores/explains; `src/powerbi.py` authors PBIP; `src/documentation.py` and `src/study_content.py` produce evidence-linked materials. `scripts/build_interview_workbook.mjs` authors the supplied XLSX with the bundled spreadsheet runtime. Notebooks explore saved outputs and are not required to run production stages. Tests target future leakage, missing contracts, grains, policy boundaries and the earlier no-pages regression.

## Decisions and alternatives
Use a calibrated logistic baseline because interpretability and stable probabilities matter; compare a bounded tree challenger. Use time splits because random snapshot splits share customers and future conditions. Keep source event time separate from availability time. Do not oversample temporal rows or optimise on the final test set. Use DuckDB for portable independent verification and T-SQL for employer-relevant warehouse work. Keep PBIP text definitions reviewable; do not mistake JSON schema validation for native Desktop execution.

## With more time
Obtain consented real data with stakeholder governance, validate new-customer/generalisation cohorts, model acquisition and re-entry, incorporate operational contact history, compare calibrated uncertainty over multiple rolling origins, conduct a randomised offer pilot and add integration monitoring. Update the feature version and repeat temporal evaluation when definitions change. Never tune on this same held-out test repeatedly and continue calling it untouched.

## Three truthful portfolio STAR outlines
1. **Leakage:** Situation: bills arrive after period end. Task: forecast without future data. Action: lag available periods, purge 60-day windows and mutate future bills in a regression test. Result: independent SQL matches 407,011 snapshot rows; this is technical verification, not employer impact.
2. **Model choice:** Situation: rare churn and competing models. Task: choose a reliable baseline. Action: bounded CV, disjoint calibration, cluster bootstrap and a cost policy. Result: AP 0.0960, ROC AUC 0.7116, 216 current scenario contacts; no treatment effect claimed.
3. **Delivery:** Situation: a portfolio must be reproducible and understandable. Task: ship code, report, tests and explanations. Action: pin sources/dependencies, type the model, apply regional RLS and write exact native checks. Result: a runnable local package with documented limits; native UI acceptance remains pending until I perform it.

## Glossary

The expanded [project glossary](GLOSSARY.md) defines the engineering, statistics, ML, SQL and Power BI terms used throughout this delivery.
AP: step-weighted average precision. Calibration: agreement between predicted probabilities and observed frequencies. Brier: mean squared probability error. Purge: remove temporal windows whose labels overlap the next block. ICP: installation control point, not necessarily one customer. SHAP: additive model-output attribution under an explicit reference distribution. PSI: heuristic fixed-bin distribution shift. Uplift: incremental causal treatment effect. RLS: row-level access restriction, separate from visual filters. FYTD: fiscal year to date beginning 1 April. GST: 15% goods and services tax. Censoring: outcome horizon is not fully observed.
