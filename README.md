# NZ Energy Customer Churn & Retention Targeting

[Full release ZIP and checksums](https://github.com/Anchitsood2021/nz-energy-churn-retention/releases/tag/v1.0.0) · [Publication contents](docs/PUBLICATION.md)

**USER-VERIFIED — PASS (user-reported, 30/11/2026).** The owner confirmed all 12 native Power BI checklist steps passed. The assistant did not control Desktop or independently observe these checks. See reports/user_acceptance.json. Earlier pending labels in captured build evidence describe the state before this confirmation; repeat the checklist after material changes.

Prioritise retention decisions with time-aware churn forecasts and transparent commercial scenarios.

![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB) ![Customer data synthetic](https://img.shields.io/badge/customer_data-synthetic-00838F) ![Licence MIT](https://img.shields.io/badge/licence-MIT-196127) ![Power BI checks passed (user-reported)](https://img.shields.io/badge/Power_BI-user_verified-196127)

An Auckland-focused data-science portfolio by Anchit. **All customer-level data is fictional.** The Electricity Authority's official monthly switching statistics are a separate public context dataset. No customer campaign has been run and no commercial savings are claimed.

The decision: which consenting, active customers merit a limited retention offer, before a known switch notice, given uncertain response and contact costs? The reproducible pipeline compares calibrated logistic regression with histogram gradient boosting, freezes a cost policy, scores the current cohort and produces a native Power BI project.

## Results

- 25,000 fictional customers; 407,011 monthly snapshots, November 2024-October 2026.
- 26,277 untouched July/August 2026 test observations; prevalence 4.07%.
- Champion: **logistic**, selected by two purged training-only folds, before calibration/policy/test evaluation.
- Test average precision **0.0960**, ROC AUC **0.7116**, Brier **0.0381**. Eligible top-1,000-per-month lift **3.02x**.
- Current batch: **12,465** active, **10,907** eligible, **216** proposed contacts, **NZ$2,395.05 scenario value**. This depends on an unmeasured 25% save probability; it is not causal uplift or realised revenue.
- **Do not deploy this policy as proven profitable:** its frozen test-period scenario value was **NZ$-314.96** across 365 non-repeated contacts. Positive current expected value did not establish positive held-out policy value. Investigate calibration/shift and run a controlled pilot before any real use.

| model | average_precision | roc_auc | brier | lift_at_capacity |
|---|---|---|---|---|
| prevalence | 0.0407 | 0.5000 | 0.0396 | 1.1427 |
| logistic | 0.0960 | 0.7116 | 0.0381 | 3.0220 |
| tree | 0.0956 | 0.7094 | 0.0381 | 3.0521 |

![Temporal test performance](reports/figures/model_evaluation.png)

## Architecture and skills

```mermaid
flowchart LR
  A[Seeded synthetic histories] --> B[Cleaning and availability-aware features]
  B --> C[T-SQL and DuckDB reconciliation]
  B --> D[Temporal CV and calibrated models]
  D --> E[Frozen cost policy and batch scoring]
  E --> F[Power BI retention report]
  G[EA national switching statistics] --> F
  D --> H[SHAP and segment audit]
```

Python 3.12, pandas, NumPy and scikit-learn handle data and modelling; SHAP explains model scores; T-SQL and DuckDB independently reconstruct features; Power BI provides the star model and retention report. Pytest and Ruff support the supplied GitHub Actions workflow. The workflow has not run on GitHub because this project is currently local.

| Skill requested in the researched NZ roles | Evidence in this project |
|---|---|
| SQL and data quality | CTE/window feature reconstruction, trusted keys and 407,011-row reconciliation |
| Python and statistical modelling | Purged temporal CV, separate calibration, customer-cluster uncertainty |
| Power BI and stakeholder communication | PBIP, regional RLS and a one-page decision brief |
| Reproducibility and responsible analytics | Pinned dependencies, leakage tests, model card and explicit adverse policy result |

See [research and its vacancy-status caveats](docs/RESEARCH.md), [methodology](docs/METHODOLOGY.md) and [source licences](docs/SOURCES.md). The stack mapping is evidence from reviewed roles, not a claim about all NZ employers.

## Quick start

Requires Python 3.12. Run from this repository in PowerShell. Dependencies install from PyPI; an existing environment runs the pipeline in minutes, but installation time depends on your connection.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run_pipeline.py
.\.venv\Scripts\python.exe -m pytest -q
```

macOS/Linux Python setup uses the same pinned requirements and portable CSV/DuckDB pipeline:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python run_pipeline.py
.venv/bin/python -m pytest -q
```

The captured clean-run evidence is Windows-only; the macOS/Linux commands have not been executed on those operating systems. If the pinned pyodbc wheel is unavailable for your platform, install the unixODBC development dependency before installing requirements. Native Power BI Desktop requires Windows, and native SQL Server verification here uses the documented Windows instance.

The full delivery ZIP includes generated data and the trusted local model. Open `powerbi/NZEnergyChurn.pbip`, accept Apply changes if shown, then Home > Refresh. If you moved the folder, run the pipeline first to update DataFolder, or change that parameter in Power Query. Start with [the exact verification checklist](powerbi/VERIFICATION_CHECKLIST.md). Native Desktop checks passed according to the owner's confirmation.

Optional native SQL: `.\.venv\Scripts\python.exe run_pipeline.py --reuse-model --sqlserver`. This uses Windows authentication and only the ownership-marked `NZEnergyChurnPortfolioP3` database. CSV/DuckDB is the portable default. Never put credentials in source control.

Batch scoring: `.\.venv\Scripts\python.exe run_pipeline.py --score-input data/processed/current_scores.csv --score-output outputs/project3/rescored.csv`. One monthly snapshot per batch; the model hash, feature contract and library version are checked. Never load an untrusted joblib file.

## Deliverables

| Path | Purpose |
|---|---|
| `src/data.py`, `src/modelling.py` | Synthetic histories, availability-aware features, temporal modelling, calibration, SHAP and monitoring |
| `sql/tsql/` | Native window-feature view, schema, indexed staging and parameterised contact procedure |
| `sql/duckdb/` | Independently executed portable feature reconciliation |
| `powerbi/` | Six-page PBIP, M, DAX, theme, model diagram, wireframes and exact checks |
| `outputs/project3/` | Interview workbook, full study PDF, one-page brief, package and checksums |
| `docs/` | Methodology, complete dictionaries, ethics, learning notes, interview scripts and publishing guide |
| `reports/` | Actual metrics, calibration, data-quality and verification evidence |
| `tests/` | Leakage, maturity, grain, scoring, cooldown, security and PBIR schema regressions |

The [project plan](docs/PROJECT_3_PLAN.md) includes the repository tree. The [Power BI build guide](powerbi/BUILD_GUIDE.md) describes the pages, connections and interactions. Below is a generated layout schematic, not a Desktop screenshot; native checks are owner-confirmed, while screenshots have not been supplied and can be added as described in the [publishing guide](docs/PUBLISHING_GUIDE.md).

![Retention page schematic](reports/figures/wireframe_Retention.png)

## Interpretation and reproducibility

The cohort is closed: customers leave but none enter. Surviving customers therefore differ from the training cohort. Repeated snapshots are valid for forecasting existing customers; they do not establish performance on unseen customers. Test uncertainty resamples whole customers. No upsampling is performed; weighted logistic training is followed by separate sigmoid calibration. SHAP explains raw-model log-odds for 400 priority candidates, not causal drivers or population effects.

Contact/offer costs are per selected customer, NZ$4 + NZ$30, excluding GST; projected contribution margin also excludes GST. Historic bills include GST at 15%. Policy requires expected value > NZ$0, eligibility and a monthly cap of 1,000, with a 60-day cooldown in multi-month simulations. No real contact history exists in this fictional exercise; production integration must add prior contacts, consent updates and regulatory review before use.

The model is not refitted through the test period. The final scoring artefact retains the original train/calibration/policy separation. Public source download is an explicit action via `scripts/acquire_context.py`; ordinary reruns use the hash-pinned snapshot. `--reuse-model` rebuilds delivery assets without fitting; `--rebuild-powerbi` explicitly replaces generated report definitions, so back up personal edits first.

Notice-feed limitation: synthetic notices are derived from departures observed by the outcome cutoff. The current active batch therefore has no known notices, while historical simulations exercise notice suppression. A real deployment must ingest a separate, current notice feed, including pending switches, before deriving eligibility; the exported eligible flag is not production clearance.

## Attribution and ownership

Code and synthetic data: MIT, Anchit. Official context: www.emi.ea.govt.nz provided by the Electricity Authority (New Zealand), CC BY 4.0 subject to provider exceptions; see `config/sources.json` and `docs/SOURCES.md`. Microsoft JSON schemas retain their upstream attribution. AI-assisted portfolio work; explain and verify the implementation yourself. No co-author trailers or additional contributors are added. The public portfolio repository is [Anchitsood2021/nz-energy-churn-retention](https://github.com/Anchitsood2021/nz-energy-churn-retention); the [full release](https://github.com/Anchitsood2021/nz-energy-churn-retention/releases/tag/v1.0.0) contains raw data, intermediate outputs, the model and checksums.

## Author

Anchit — [Anchitsood2021 on GitHub](https://github.com/Anchitsood2021). Portfolio focus: Data Analyst and Data Scientist roles in Auckland. Personal contact details and a preferred professional biography can be added by the author before publication.
