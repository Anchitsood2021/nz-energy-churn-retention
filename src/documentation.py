"""Generate project documentation and verification targets from measured outputs."""
from __future__ import annotations
import json
import platform
import pandas as pd
from src.utils import ROOT, config, write_json
from src.warehouse import KEYS, RELATIONSHIPS, read_frame


def put(relative: str, content: str) -> None:
    """Write UTF-8 repository documentation, preserving deliberate newlines."""
    acceptance_path = ROOT / "reports/user_acceptance.json"
    if acceptance_path.exists() and relative in {
        "README.md", "docs/VERIFICATION.md", "powerbi/VERIFICATION_CHECKLIST.md", "powerbi/BUILD_GUIDE.md"
    }:
        acceptance = json.loads(acceptance_path.read_text(encoding="utf-8"))
        if acceptance.get("status") == "PASS (user-reported)":
            heading, body = content.strip().split("\n", 1)
            note = ("**USER-VERIFIED — PASS (user-reported, 30/11/2026).** "
                    "The owner confirmed all 12 native Power BI checklist steps passed. "
                    "The assistant did not control Desktop or independently observe these checks. "
                    "See reports/user_acceptance.json. Earlier pending labels in captured build evidence "
                    "describe the state before this confirmation; repeat the checklist after material changes.")
            content = heading + "\n\n" + note + "\n" + body
            content = content.replace("Power_BI_checks-pending-B36A00", "Power_BI-user_verified-196127")
            content = content.replace("Power BI manual checks pending", "Power BI checks passed (user-reported)")
            content = content.replace("Native Desktop checks remain **USER-VERIFIED - pending**.",
                                      "Native Desktop checks passed according to the owner's confirmation.")
            content = content.replace("All native checks are **USER-VERIFIED - pending** until you perform them.",
                                      "All 12 native checks are **USER-VERIFIED — PASS (user-reported)** for the delivered baseline.")
    target = ROOT / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content.strip() + "\n", encoding="utf-8")


def docs(frames: dict[str, pd.DataFrame]) -> None:
    """Describe the implementation, limits, actual results and pending native checks."""
    c = config()
    r = json.loads((ROOT / "reports/model_results.json").read_text(encoding="utf-8"))
    q = json.loads((ROOT / "reports/data_quality.json").read_text())
    m = next(x for x in r["test_metrics"] if x["model"] == r["champion"])
    regions = read_frame("expected_region_values")
    au = regions.loc[regions.region_name.eq("Auckland")].iloc[0]
    events = frames["fact_event"]
    fy = int(events.date_key.between(20260401, 20261031).sum())
    prior = int(events.date_key.between(20250401, 20251031).sum())
    score = frames["fact_score"]
    expected = {"row_counts": {k: len(v) for k, v in frames.items()},
        "overview": {"current_customers": len(score), "eligible_customers": int(score.eligible.sum()), "proposed_contacts": int(score.selected.sum()),
            "scenario_value_nzd": float(score.loc[score.selected.eq(1), "expected_value_nzd"].sum()), "average_risk": float(score.churn_probability.mean())},
        "auckland": json.loads(au.to_json()), "champion_test": m, "fytd_events_2026": fy, "same_dates_prior_year_events": prior,
        "source_latest": json.loads(frames["fact_market"].tail(1).to_json(orient="records", date_format="iso"))[0],
        "native_status": "USER-VERIFIED - pending", "formula_note": "Scenario value uses selected rows only; Python and DuckDB independently agree."}
    write_json(ROOT / "powerbi/EXPECTED_VALUES.json", expected)
    metric_cols = ["model", "average_precision", "roc_auc", "brier", "lift_at_capacity"]
    metrics_table = "| " + " | ".join(metric_cols) + " |\n|" + "---|" * len(metric_cols) + "\n" + "\n".join(
        "| " + " | ".join(str(row[k]) if k == "model" else f"{row[k]:.4f}" for k in metric_cols) + " |" for row in r["test_metrics"])
    put("README.md", rf'''# NZ Energy Customer Churn & Retention Targeting

Prioritise retention decisions with time-aware churn forecasts and transparent commercial scenarios.

![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB) ![Customer data synthetic](https://img.shields.io/badge/customer_data-synthetic-00838F) ![Licence MIT](https://img.shields.io/badge/licence-MIT-196127) ![Power BI manual checks pending](https://img.shields.io/badge/Power_BI_checks-pending-B36A00)

An Auckland-focused data-science portfolio by Anchit. **All customer-level data is fictional.** The Electricity Authority's official monthly switching statistics are a separate public context dataset. No customer campaign has been run and no commercial savings are claimed.

The decision: which consenting, active customers merit a limited retention offer, before a known switch notice, given uncertain response and contact costs? The reproducible pipeline compares calibrated logistic regression with histogram gradient boosting, freezes a cost policy, scores the current cohort and produces a native Power BI project.

## Results

- {c['customers']:,} fictional customers; {len(frames['fact_snapshot']):,} monthly snapshots, November 2024-October 2026.
- {r['splits']['test']['rows']:,} untouched July/August 2026 test observations; prevalence {m['prevalence']:.2%}.
- Champion: **{r['champion']}**, selected by two purged training-only folds, before calibration/policy/test evaluation.
- Test average precision **{m['average_precision']:.4f}**, ROC AUC **{m['roc_auc']:.4f}**, Brier **{m['brier']:.4f}**. Eligible top-1,000-per-month lift **{m['lift_at_capacity']:.2f}x**.
- Current batch: **{r['current_customers']:,}** active, **{r['current_eligible']:,}** eligible, **{r['current_selected']:,}** proposed contacts, **NZ${r['current_expected_value_nzd']:,.2f} scenario value**. This depends on an unmeasured 25% save probability; it is not causal uplift or realised revenue.
- **Do not deploy this policy as proven profitable:** its frozen test-period scenario value was **NZ${r['test_policy_scenario_value_nzd']:,.2f}** across {r['test_policy_contacts']} non-repeated contacts. Positive current expected value did not establish positive held-out policy value. Investigate calibration/shift and run a controlled pilot before any real use.

{metrics_table}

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

The full delivery ZIP includes generated data and the trusted local model. Open `powerbi/NZEnergyChurn.pbip`, accept Apply changes if shown, then Home > Refresh. If you moved the folder, run the pipeline first to update DataFolder, or change that parameter in Power Query. Start with [the exact verification checklist](powerbi/VERIFICATION_CHECKLIST.md). Native Desktop checks remain **USER-VERIFIED - pending**.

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

The [project plan](docs/PROJECT_3_PLAN.md) includes the repository tree. The [Power BI build guide](powerbi/BUILD_GUIDE.md) describes the pages, connections and interactions. Below is a generated layout schematic, not a Desktop screenshot; actual screenshots are pending your native verification and can be added as described in the [publishing guide](docs/PUBLISHING_GUIDE.md).

![Retention page schematic](reports/figures/wireframe_Retention.png)

## Interpretation and reproducibility

The cohort is closed: customers leave but none enter. Surviving customers therefore differ from the training cohort. Repeated snapshots are valid for forecasting existing customers; they do not establish performance on unseen customers. Test uncertainty resamples whole customers. No upsampling is performed; weighted logistic training is followed by separate sigmoid calibration. SHAP explains raw-model log-odds for 400 priority candidates, not causal drivers or population effects.

Contact/offer costs are per selected customer, NZ$4 + NZ$30, excluding GST; projected contribution margin also excludes GST. Historic bills include GST at 15%. Policy requires expected value > NZ${r['policy_cutoff_nzd']:.0f}, eligibility and a monthly cap of 1,000, with a 60-day cooldown in multi-month simulations. No real contact history exists in this fictional exercise; production integration must add prior contacts, consent updates and regulatory review before use.

The model is not refitted through the test period. The final scoring artefact retains the original train/calibration/policy separation. Public source download is an explicit action via `scripts/acquire_context.py`; ordinary reruns use the hash-pinned snapshot. `--reuse-model` rebuilds delivery assets without fitting; `--rebuild-powerbi` explicitly replaces generated report definitions, so back up personal edits first.

Notice-feed limitation: synthetic notices are derived from departures observed by the outcome cutoff. The current active batch therefore has no known notices, while historical simulations exercise notice suppression. A real deployment must ingest a separate, current notice feed, including pending switches, before deriving eligibility; the exported eligible flag is not production clearance.

## Attribution and ownership

Code and synthetic data: MIT, Anchit. Official context: www.emi.ea.govt.nz provided by the Electricity Authority (New Zealand), CC BY 4.0 subject to provider exceptions; see `config/sources.json` and `docs/SOURCES.md`. Microsoft JSON schemas retain their upstream attribution. AI-assisted portfolio work; explain and verify the implementation yourself. No co-author trailers or additional contributors are added. The public portfolio repository is [Anchitsood2021/nz-energy-churn-retention](https://github.com/Anchitsood2021/nz-energy-churn-retention); the [full release](https://github.com/Anchitsood2021/nz-energy-churn-retention/releases/tag/v1.0.0) contains raw data, intermediate outputs, the model and checksums.

## Author

Anchit — [Anchitsood2021 on GitHub](https://github.com/Anchitsood2021). Portfolio focus: Data Analyst and Data Scientist roles in Auckland. Personal contact details and a preferred professional biography can be added by the author before publication.
''')
    put("docs/METHODOLOGY.md", f'''# Methodology

## Decision and scope

Forecast a fictional active customer's departure within 60 days, then prioritise consenting customers without a known switch notice for a hypothetical retention offer. This is predictive targeting, not causal uplift estimation. The current batch is 31/10/2026; outcomes are observed only through that date. Public EA data never supplies labels or individual attributes.

## Generation and observation

Seed {c['seed']}; {c['customers']:,} initial customers across 16 NZ regions, with Auckland weighted most heavily. Earlier join dates, fixed/flexible plans, payment methods and scenario margins are sampled. Monthly electricity consumption has winter seasonality. Latent dissatisfaction creates persistent correlations with complaints, payment delays and digital engagement, and a stochastic future departure hazard. The latent variable is never exported to the model. Generated coefficients are educational assumptions, not estimates from NZ consumers. Attrition creates survivor bias and declining prevalence; there are no new acquisitions.

Billing history starts August 2024. Each monthly record becomes available five days after its period end. A snapshot at month end therefore uses the preceding three bills, not the current month's unavailable bill. Explicit source availability timestamps are retained and tested. Missing meter values remain null and are imputed using training-only medians; no future-fill or full-data scaling is used. T-SQL and DuckDB reconstruct nine feature/label/policy columns for every snapshot from staging rather than reading prepared feature values.

## Labels and splits

Active means no departure on or before snapshot date. Label=1 only for a departure after the snapshot and within 60 calendar days. If the complete horizon is not observed, the label is null, never zero. September/October snapshots are censored. Join keys and future outcome/notice fields are excluded from the feature whitelist. A known notice is an operational suppression flag only.

```json
{json.dumps(r['splits'], indent=2)}
```

Train ends August 2025. Calibration uses November/December 2025. Policy selection uses March/April 2026. Test uses July/August 2026. Each block starts after all previous-block label windows end; intervening months are intentionally unused for fitting. Two purged training folds choose among logistic C=0.1/1 and tree leaves=15/31 using average precision. Preprocessing is fitted independently inside each fold. Customers may repeat across blocks: the use case forecasts existing accounts. IDs are excluded, and unseen-customer generalisation is not claimed.

## Calibration, baseline and selection

Logistic training uses balanced class weights; trees use their natural prevalence. Separate sigmoid calibration fits a logistic transformation of clipped raw log-odds on the calibration block. It is not fitted on the test set. The champion is chosen on CV AP, not test lift; the close model comparison does not justify claims of statistical superiority. Baseline probabilities equal training prevalence. Its top-K capacity benchmark uses independent seeded random ranking, so ties do not favour low customer IDs.

The capacity benchmark picks 1,000 eligible customers per test month by risk and measures precision/recall/lift against the **eligible** population. It is not the smaller value-based contact policy. The policy computes p(churn) × assumed save probability × monthly contribution margin × 12 - offer cost - contact cost. Both costs are charged for every contact. A validation grid of EV cutoffs [0,5,10,20,40] selects NZ${r['policy_cutoff_nzd']:.0f}, using observed labels times an assumed response probability. Positive value, eligibility, capacity and a 60-day repeat-contact cooldown all apply. No campaign occurred in the validation/test blocks; they are offline simulations. A production feed must add prior campaign history across scoring runs.

## Evaluation and uncertainty

{metrics_table}

The frozen policy's test scenario yielded NZ${r['test_policy_scenario_value_nzd']:,.2f} across {r['test_policy_contacts']} distinct contacted customers. This negative holdout result is retained, not tuned away. It rejects a claim of demonstrated profitable targeting even though ranking beats a random baseline. Positive current expected value rests on predicted risk and an unvalidated response assumption. Recommendation: no automated rollout; investigate shift/calibration and collect experimental response evidence.

AP is scikit-learn average precision (step-weighted precision), not trapezoidal PR area. Prevalence is {m['prevalence']:.4%}. ROC AUC alone would hide rare-event precision. Brier evaluates calibrated probabilities. Two hundred whole-customer bootstrap resamples give champion AP 95% interval {r['customer_cluster_bootstrap_95pct']['average_precision'][0]:.4f}-{r['customer_cluster_bootstrap_95pct']['average_precision'][1]:.4f}. These intervals condition on this trained model and synthetic generator; they do not cover model selection, scenario response or real-world domain shift.

## Explainability, fairness and monitoring

SHAP checks raw-log-odds additivity for 400 priority candidates with 100 training reference rows. It does not explain the sigmoid-calibrated probability or prove causal influence. Region and tenure audits report sample size, prevalence, calibration error and selection/recall. They cannot establish protected-group fairness because no ethnicity or protected-characteristic data is generated. No ethnicity is inferred from region.

Numeric PSI uses training decile edges, half-count smoothing and a 0.2 review threshold. It is a heuristic, not a significance test. Missingness, schema, unknown categories and prediction distributions should also be monitored. The closed cohort's increasing tenure naturally causes drift; a warning does not automatically trigger retraining. Retraining requires newly matured outcomes, refreshed temporal validation and governance approval.

## Experiment before deployment

Randomise eligible customers within region/risk strata to offer versus no offer, with pre-registered incremental contribution margin and 60-day retention outcomes. Track opt-outs, complaints and cost; power the experiment using a defensible minimum detectable effect. Use intention-to-treat and avoid contamination/repeated offers. Estimate heterogeneous uplift only after enough randomised treatment/control evidence exists. The present 25% save probability is an explicit scenario, not experimental evidence.
''')
    put("docs/DATA_QUALITY.md", f'''# Data quality

Actual evidence: `reports/data_quality.json`.

| Check | Result | Treatment |
|---|---:|---|
| Raw monthly records | {q['raw_monthly_rows']:,} | Preserve immutable generated input |
| Negative kWh / unknown customer rows | {q['quarantined_rows']} | Quarantine before deduplication |
| Exact duplicates | {q['exact_duplicates_removed']} | Remove exact full-row copies only |
| Conflicting customer/month keys | 0 | Fail rather than arbitrarily pick a version |
| Clean monthly records | {q['clean_monthly_rows']:,} | Unique customer/period key |
| Missing meter kWh | {q['unknown_kwh_retained']:,} | Retain null plus missingness feature; training-only imputation |
| Star primary-key and FK violations | 0 | Assert all {len(KEYS)} grains and {len(RELATIONSHIPS)} relationships |
| Public source hash mismatch | 0 | Fail if pinned EA snapshot changes |

The defects are deliberately injected (37 duplicates, 11 negative kWh, 7 orphan keys) to exercise the cleaning pipeline. They are not evidence of defects in EA data. Raw customer fields are synthetic and contain no names, addresses or contact details. Missing kWh is not zero usage; a missing measurement can still have a generated bill. Public first-year rolling switching rates have 11 unavailable values and remain null. Supplied monthly rate rounding is checked to 0.00501 percentage points.

Availability is distinct from event date. The complete horizon must be observed before assigning a negative label. Tests mutate future bills and confirm historical predictors do not change. Boundary checks enforce active accounts, 60-day labels, purged blocks and policy cooldown. See `tests/test_pipeline.py`.
''')
    put("docs/ETHICS_PRIVACY.md", '''# Ethics, privacy and NZ context

All individual records are fictional. Public EA context is national aggregate data; no identity resolution or contact action occurs. This project demonstrates engineering controls and is not a legal opinion or production compliance certification.

For a real implementation, establish a specific lawful purpose, minimise collection, document compatible uses, restrict access, protect retained records, correct errors and set retention/deletion periods. Provide clear access/correction and human review channels. The [Privacy Commissioner principles](https://www.privacy.org.nz/privacy-principles/) now include IPP3A for indirect collection from 1 May 2026; do not copy older claims that the original 13 principles are the entire current obligation set. A real deployment needs privacy assessment and current specialist advice about its specific facts.

[Te Mana Raraunga](https://www.temanararaunga.maori.nz/nga-rauemi) provides Māori data sovereignty resources. Synthetic records do not confer authority to define Māori interests. If real Māori data is involved, engage Māori partners in decisions about purpose, access, stewardship, interpretation and benefits. Do not infer ethnicity from location, names or billing behaviour. Region/tenure audits here cannot prove equity for protected groups.

The [Algorithm Charter for Aotearoa New Zealand](https://www.data.govt.nz/toolkit/data-ethics/government-algorithm-transparency-and-accountability/algorithm-charter) applies to participating government agencies. It is used here as a voluntary governance reference, not a claim that this fictional private retailer is a signatory. Document assumptions, human accountability, evidence limitations, explanations and avenues to challenge outcomes.

The Electricity Authority's [saves and win-backs guidance](https://www.ea.govt.nz/documents/6010/Saves_and_win-backs_Guidelines.pdf) concerns customer protection around switching. This project conservatively suppresses proactive retention selection once a switch notice is known. The notice is excluded from predictors. This simplified rule is not a complete implementation of the customer-level protected period or its exceptions, and does not prohibit ordinary service communications. No campaign may be launched from this portfolio without current operational/legal review, consent checks and protections for vulnerable customers.

Costs and margins are excluding GST; source bills include 15% GST. No prices or offers should be mistaken for an actual electricity tariff. High risk must not automatically cause worse prices or reduced access to essential support. Human review should consider customer benefit, opt-outs, complaints and distributive effects, not only expected margin. Power BI RLS is a demonstration: workspace Admin/Member/Contributor roles are not constrained like Viewers. Test real viewer identities after any authorised deployment.
''')
    columns = {
        "customer_key": "Stable synthetic customer ID; never a predictor", "region_key": "Project key for one of the 16 NZ regions", "region_name": "NZ region name; geography is not ethnicity",
        "date_key": "Integer YYYYMMDD join key", "date": "Calendar date", "year_month": "Chronological YYYY-MM label", "calendar_year": "Calendar year",
        "month_number": "Calendar month 1-12", "fiscal_year_ending": "Year ending 31 March", "fiscal_month": "April=1 through March=12", "holiday_name": "NZ national holiday name, including Matariki from 2022; empty on other days",
        "join_date": "Synthetic account commencement date", "plan_type": "Fixed or Flexible tariff contract", "payment_method": "Direct debit or Manual",
        "marketing_consent": "Synthetic consent flag, 1=yes", "monthly_margin_nzd": "Assumed monthly contribution margin NZD excl GST; scenario input only",
        "snapshot_key": "Unique customer/month snapshot surrogate", "snapshot_date": "Month-end forecast as-of date", "label_mature": "1 only when complete 60-day horizon observed", "churn_60d": "1=departure in next 60 days; 0=none; null=incomplete horizon",
        "eligible": "Consent and no known switch notice at the snapshot", "known_switch_notice": "Notice known by as-of date; operational suppression only", "tenure_months": "Floor of account age days /30.4375",
        "bill_mean_3m": "Mean of last three available bills, NZD incl GST", "kwh_mean_3m": "Mean of last three available kWh measurements, excluding nulls",
        "late_days_max_3m": "Maximum late-payment days in three available months", "complaints_3m": "Sum of complaint events over three available months", "logins_mean_3m": "Mean digital logins across three available months", "missing_meter_3m": "Number of missing meter records over three available months",
        "churn_probability": "Frozen model calibrated probability of churn within 60 days", "selected": "1=selected under frozen global value/capacity/cooldown policy", "expected_value_nzd": "p x .25 x monthly margin x12 -30 -4, excl GST", "risk_band": "Low <=5%, Medium >5-15%, High >15%; descriptive only",
        "model": "prevalence, logistic or tree", "is_champion": "1=model selected by purged training CV", "probability": "Calibrated test probability, or constant baseline training prevalence",
        "average_precision": "Fixed untouched-test step-weighted average precision", "roc_auc": "Fixed test ROC area", "brier": "Fixed test mean squared probability error", "prevalence": "Observed test positive share",
        "capacity_contacts": "Top-K eligible observations across both test months", "precision_at_capacity": "Positive share among monthly top-K eligible ranking", "recall_at_capacity": "Top-K positives / all eligible positives", "lift_at_capacity": "Top-K precision / eligible prevalence",
        "bin": "Probability interval", "count": "Test observations in calibration bin", "mean_predicted": "Mean probability within calibration bin", "observed_rate": "Observed churn share in calibration bin",
        "feature": "Original or transformed predictor name", "psi": "Training/current fixed-bin population stability index", "train_missing_rate": "Training fraction missing", "current_missing_rate": "Current fraction missing", "alert": "Review if PSI>=0.2; otherwise Within heuristic", "train_mean": "Training numeric feature mean", "current_mean": "Current numeric feature mean",
        "mean_abs_shap_log_odds": "Mean absolute SHAP contribution over 400 priority candidates; raw log-odds", "average_icps": "EA published mean installation control points in month", "switches": "EA monthly national switch events",
        "switch_rate": "EA published monthly rate as a fraction", "rolling_12m_switches": "EA rolling 12-month switch count; first 11 months null", "rolling_12m_switch_rate": "EA published rolling 12-month rate as fraction; not sum of rates",
        "user_upn": "Fictional demonstration user principal name", "period_end": "Monthly bill period end", "available_date": "Source availability date, period end plus five days", "kwh": "Monthly electricity usage; null if meter missing", "bill_cents_incl_gst": "Integer monthly billed cents including 15% GST", "late_days": "Monthly payment delay in days", "complaints": "Monthly complaint event count", "logins": "Monthly digital login count", "missing_meter": "1=monthly meter value unavailable", "churn_date": "Synthetic departure event date, label construction only", "notice_date": "Synthetic date a switch notice became known", "contract_months_remaining": "Fixed contract months to next annual renewal; Flexible=0", "bill_change": "Latest available bill / preceding bill -1", "tenure_band": "0-12,13-36,37+ months", "scenario_realised_value_nzd": "Offline Y x assumed save x margin less contact costs for selected rows; not realised commercial value",
        "reason": "Quarantine reason: negative kWh or unknown customer", "attribute": "Audit axis: region_name or tenure_band", "group": "Audit category", "rows": "Snapshot observations in audit group", "customers": "Distinct customers in audit group", "mean_probability": "Mean calibrated score in audit group", "selection_rate": "Value-policy selections / group observations", "recall": "Selected positives / group positives"}
    for i in range(1, 4):
        columns[f"reason_{i}"] = f"Rank {i} transformed SHAP feature by absolute contribution"
        columns[f"reason_{i}_log_odds"] = f"Signed raw-log-odds contribution of reason {i}"
    dictionary = ["# Data dictionary", "All customer-level content is synthetic; EA market context is separate. Dates in CSV are ISO; report display is dd/MM/yyyy. Key/relationship definitions are in src/warehouse.py."]
    all_tables = dict(frames)
    for path in sorted((ROOT / "data/processed").glob("*.csv")):
        if path.stem not in all_tables:
            all_tables[path.stem] = pd.read_csv(path, nrows=3)
    for path in sorted((ROOT / "data/raw").glob("*.csv")):
        all_tables["raw/" + path.stem] = pd.read_csv(path, nrows=3)
    unknown = set()
    for name, frame in all_tables.items():
        origin = "Electricity Authority, pinned data/source_switching.csv" if name == "fact_market" else "Synthetic pipeline; src/data.py / src/modelling.py / src/warehouse.py"
        dictionary += [f"\n## {name}", f"Source: {origin}. Grain key: {', '.join(KEYS.get(name, ['see column definitions and originating stage']))}.", "| Column | Type | Meaning | Example |", "|---|---|---|---|"]
        for col in frame:
            desc = columns.get(col)
            if desc is None:
                unknown.add(col)
                desc = {"current_customers": "Current active customer count", "eligible_customers": "Current eligible customer count", "selected_contacts": "Current selected contact count", "mean_risk": "Mean current calibrated risk", "assumed_save_probability": "Scenario conditional save probability"}.get(col, "")
            example = str(frame[col].dropna().iloc[0]) if frame[col].notna().any() else "null (unobserved)"
            dictionary.append(f"| {col} | {frame[col].dtype} | {desc} | {example.replace('|','/')} |")
    put("docs/DATA_DICTIONARY.md", "\n".join(dictionary))
    write_json(ROOT / "reports/dictionary_coverage.json", {"tables": len(all_tables), "columns": sum(len(t.columns) for t in all_tables.values()), "missing_meanings": [c for c in unknown if c not in ["current_customers", "eligible_customers", "selected_contacts", "mean_risk", "assumed_save_probability"]]})
    put("powerbi/MODEL_DIAGRAM.md", "# Model and filter paths\n\n```mermaid\nflowchart LR\n" + "\n".join(f"    {dim} -->|{key}| {fact}" for fact, key, dim, target in RELATIONSHIPS) + "\n```\n\nAll links filter one way from the unique dimension key. Region -> Customer -> customer facts enforces regional RLS without ambiguous alternate paths. Disconnected global diagnostics are denied under the role. National EA context is public and intentionally remains visible. RiskMetric is a disconnected field parameter.\n")
    counts = "\n".join(f"| {''.join(w.title() for w in name.split('_'))} | {len(frame):,} |" for name, frame in frames.items())
    put("powerbi/VERIFICATION_CHECKLIST.md", f'''# Power BI verification - one step at a time

All native checks are **USER-VERIFIED - pending** until you perform them. Static JSON/schema checks and Python/SQL calculations have passed separately; they do not prove native DAX or rendering. Stop at the first discrepancy and retain the exact error. Do not assume Project 1/2 acceptance applies here.

1. Open `powerbi/NZEnergyChurn.pbip`. Expected: four visible pages: Retention, Auckland, Model, EA; Region detail and Risk context are hidden drill-through/tooltip pages. If prompted about TMDL conversion, choose Don't upgrade to retain the supplied model.bim layout. Never copy wrapper version 4.0 into the report definition version, which is 2.0.0.
2. If prompted, Apply changes, then Home > Refresh. Wait until complete. If DataFolder is wrong: Transform data > Edit parameters > DataFolder = this project's `data/processed` folder. DataBackend stays CSV. Expected: no missing-table or calculated-object warning; populated cards.
3. Clear region selection on Retention. Expected Current Customers **{r['current_customers']:,}**, Eligible **{r['current_eligible']:,}**, Proposed Contacts **{r['current_selected']:,}**, Scenario Value **NZ${r['current_expected_value_nzd']:,.2f}**. Card display units may abbreviate; use DAX Query view below for exact values.
4. In Data view, check each imported table's row count. `_Measures` has 1 row; `RiskMetric` has 2 calculated rows. No blank key member should appear.

| Table | Rows |
|---|---:|
{counts}

5. Select Auckland on Retention. Expected active **{int(au.current_customers):,}**, eligible **{int(au.eligible_customers):,}**, contacts **{int(au.selected_contacts):,}**, value **NZ${au.expected_value_nzd:,.2f}**. Clear the selection; all national values return. Selecting a region filters the frozen global contacts; it does not refill capacity.
6. Open Auckland targeting. Expect the same Auckland cards and **{int(au.selected_contacts)}** proposed customer rows. All displayed risk probabilities are 0-1; each customer has a positive scenario value above NZ${r['policy_cutoff_nzd']:.0f}. The historical departure line contains counts, not rates. Right-click Auckland in the overview table > Drill through > Region detail: the same filtered cards and contact rows appear.
7. Hover an overview region bar. Expected Risk context tooltip with that region's mean probability and selected scenario value. Toggle the RiskMetric slicer: Average risk shows percentages; Proposed contacts shows the frozen contact counts. View > Bookmarks: Executive, Auckland and ModelReview navigate to the corresponding pages without resetting data selections.
8. Open Model page and clear model selection. Champion cards: AP **{m['average_precision']:.4f}**, ROC AUC **{m['roc_auc']:.4f}**, Brier **{m['brier']:.4f}**, Lift **{m['lift_at_capacity']:.2f}**. Select tree or prevalence; compare every row with `EXPECTED_VALUES.json` / `data/processed/model_metrics.csv`. Global metrics must not be described as region-filtered performance.
9. Run the DAX query below in DAX Query view. Expect FYTD events **{fy:,}**, same-date prior-year events **{prior:,}**. The daily calendar must be marked as date table using DimDate[date]. Distinguish unique event counts from overlapping 60-day labels.
10. Modeling > View as > RegionalRetentionAnalyst + Other user `auckland.analyst@example.com`. Expected only Auckland customer rows and the step-5 cards; global diagnostics are blank; public national EA context remains visible. Test `unknown@example.com`: zero visible customer rows (COUNTROWS cards can render blank), no other-region customer IDs. Test `national.analyst@example.com`: national customer counts; global diagnostics still blank under this restricted role. Stop View as afterwards. These are examples, not real accounts or service role assignments.
11. EA page: latest month is October 2026. Compare exact published counts/rates to `EXPECTED_VALUES.json.source_latest`; no regional filter or individual-model score should alter this national source. The initial 11 rolling-year observations remain null in Data view.
12. Test keyboard tab order, title readability, meaningful alternative text and Show as table for charts. Check 100% zoom and your actual display for clipping. Save, close and reopen; refresh again. Expected six discoverable pages, unchanged counts/values and no upgrade/no-pages error. Record a screenshot and result below only after you execute the check.

```dax
EVALUATE ROW(
 "Current", [Current Customers],
 "Eligible", [Eligible Customers],
 "Contacts", [Proposed Contacts],
 "ScenarioNZD", [Scenario Value],
 "FYTD", [Churn Events FYTD],
 "PriorSameDates", CALCULATE([Observed Churn Events],DATESBETWEEN(DimDate[date],DATE(2025,4,1),DATE(2025,10,31)))
)
```

Record: check number, PASS/FAIL, date, actual values and screenshot path. Do not mark pending checks as passed by assumption. Publishing and service RLS are outside this local build and have not been performed.
''')
    put("powerbi/BUILD_GUIDE.md", '''# Build the report from scratch

The supplied PBIP is already authored. This guide teaches reconstruction without controlling your desktop. Use the same generated CSVs, preserve the semantic grain and verify exact values in VERIFICATION_CHECKLIST.md.

1. Start a blank Power BI Desktop report. File > Options > Current file > Regional settings: English (New Zealand). In Power Query create text parameters DataFolder, DataBackend (CSV), SqlServer (.\\SQLEXPRESS), SqlDatabase (NZEnergyChurnPortfolioP3).
2. For each named query in power_query.m create Blank query > Advanced Editor, paste that query and name it as its preceding table comment. The CSV branch preserves UTF-8 and quoted delimiters; Nulls converts empty strings to null; Typed applies explicit types using en-NZ. Do not replace missing kWh with zero. Close & Apply.
3. Build each one-to-many, single-direction relationship in MODEL_DIAGRAM.md. Confirm the unique side has no duplicate keys. Region filters Customer, then the customer facts. Do not add a second active Region-to-fact route or bidirectional fact relationships. DimModel filters evaluation/calibration/metric facts. DimDate filters snapshot, score, event, evaluation and public market facts.
4. Select DimDate > Table tools > Mark as date table > date. Confirm daily contiguous dates; disable Auto date/time for this file. Format dates dd/MM/yyyy, percentage measures 0.00%, scenario values NZD with two decimals. Hide surrogate join keys except customer_key used in targeting. Set raw numeric columns to Don't summarise; create explicit measures.
5. Create a one-row _Measures table using Enter data or the supplied M expression. Add each measure from measures.dax. CALCULATE changes filter context; KEEPFILTERS intersects selections with policy flags; SUM applies only to selected scenario values. Average risk is a mean over current customer rows, not sum. Historical departure events are flows, current customers are a stock and fixed test metrics must not be summed by date.
6. Modeling > New parameter > Fields. Create RiskMetric with Average Risk and Proposed Contacts, add the slicer and use the parameter in the overview regional bar's value well. Select one metric to avoid mixed units. The supplied semantic model already contains the exact field-parameter metadata.
7. View > Themes > Browse for themes: theme.json. Create four visible pages using wireframes.json for x/y/width/height and the supplied PBIR visual definitions for field wells. Overview: four cards, region slicer, metric slicer, regional bar and exact table. Auckland: apply region_key=2 at page level, four cards, selected-contact table and historical event line. Model: fixed metrics, model slicer, drift and SHAP bars. EA: date slicer and two national switching lines.
8. Contact table: DimCustomer[customer_key], Customer Risk, Customer Scenario Value. Visual filter FactScore[selected]=1. Do not drag a standalone reason column from another fact into this table: it can retain rows whose score measure is blank. Detailed SHAP reasons are supplied separately in fact_reason/score_reasons.csv.
9. Create Region detail, add DimRegion[region_name] as a drill-through field, turn Keep all filters on, duplicate the targeting layout and hide the page. Create Risk context with tooltip page size 400x260, Tooltip on, Region field binding and two cards. Set the overview bar's tooltip type Report page and select Risk context. Test both interactions.
10. View > Bookmarks: save Executive, Auckland and ModelReview navigation states; disable Data for each bookmark so changing pages does not silently reset filters. Use the Bookmarks pane to navigate. Check the page order and hidden-page settings.
11. Modeling > Manage roles: RegionalRetentionAnalyst. Use the exact model.bim role expressions. DimRegion is filtered to SecurityUserRegion rows matching LOWER(USERPRINCIPALNAME()). SecurityUserRegion is filtered to that same user. Set FALSE() on FactMetric, FactCalibration, FactMonitoring and FactShap. Public FactMarket remains visible. Validate the three example identities in the checklist; a report filter is not a security boundary.
12. Selection pane: order visuals left-to-right then top-to-bottom. Format > General > Alt text: describe the measurement and synthetic/scenario limitation. Keep navy text on white, meaningful titles, and a table alternative. Do not rely on colour alone. Inspect long feature labels at normal zoom. Native accessibility remains a manual check.
13. Save as NZEnergyChurn.pbip. If enhanced report format is offered, the report and semantic-model migrations are separate choices. Retain a backup; the supplied project uses a TMSL model.bim and enhanced PBIR pages. Run every verification check and record evidence before taking report screenshots for recruiters.

Optional SQL: first execute the project's ownership-protected --sqlserver load, then set DataBackend=SQLServer and use Windows authentication. Re-run row-count and exact-value checks. The CSV and SQL branches have the same column contracts.
''')
    put("docs/EXPLAIN_THIS_PROJECT.md", f'''# Explain this project

## 30 seconds
I built a reproducible NZ electricity retention portfolio using {c['customers']:,} fictional customers. It joins availability-aware SQL features to calibrated machine learning and Power BI. My temporal test average precision is {m['average_precision']:.3f}, compared with {m['prevalence']:.3f} prevalence. The current policy proposes {r['current_selected']} contacts under explicit cost and response assumptions. I have not run a campaign or measured savings.

## Two minutes
The decision is who merits a limited retention offer before a known switching notice. I generated a closed cohort, kept public EA context separate, and constructed 60-day labels only where outcomes are mature. Bills are available five days after month end, so features use earlier bills. I verified all {len(frames['fact_snapshot']):,} feature rows independently in SQL. Two purged folds select the logistic model; different months calibrate its probabilities, choose a value cutoff and provide untouched evaluation. Region/tenure audits, SHAP and a drift dashboard expose limitations. The portfolio demonstrates a safe analytical workflow rather than real-world business impact.

## Five minutes
Expand the two-minute pitch by showing the split diagram, source timestamp assertion, independent SQL view, model comparison, selected-customer policy and a failing contract test. Explain why a tree did not automatically win; AP/CV differences are small. Show the NZ${r['current_expected_value_nzd']:,.2f} scenario alongside the 10%/25%/40% response sensitivity, then explain why only an experiment can identify uplift. Finish with the governance boundary: no protected-group claims, known-notice suppression, customer-level explanations, viewer RLS and human approval before real outreach.

## File walkthrough
`run_pipeline.py` orchestrates; `src/data.py` generates/cleans/features; `src/warehouse.py` builds keys and reconciles SQL; `src/modelling.py` fits/calibrates/selects/scores/explains; `src/powerbi.py` authors PBIP; `src/documentation.py` and `src/study_content.py` produce evidence-linked materials. `scripts/build_interview_workbook.mjs` authors the supplied XLSX with the bundled spreadsheet runtime. Notebooks explore saved outputs and are not required to run production stages. Tests target future leakage, missing contracts, grains, policy boundaries and the earlier no-pages regression.

## Decisions and alternatives
Use a calibrated logistic baseline because interpretability and stable probabilities matter; compare a bounded tree challenger. Use time splits because random snapshot splits share customers and future conditions. Keep source event time separate from availability time. Do not oversample temporal rows or optimise on the final test set. Use DuckDB for portable independent verification and T-SQL for employer-relevant warehouse work. Keep PBIP text definitions reviewable; do not mistake JSON schema validation for native Desktop execution.

## With more time
Obtain consented real data with stakeholder governance, validate new-customer/generalisation cohorts, model acquisition and re-entry, incorporate operational contact history, compare calibrated uncertainty over multiple rolling origins, conduct a randomised offer pilot and add integration monitoring. Update the feature version and repeat temporal evaluation when definitions change. Never tune on this same held-out test repeatedly and continue calling it untouched.

## Three truthful portfolio STAR outlines
1. **Leakage:** Situation: bills arrive after period end. Task: forecast without future data. Action: lag available periods, purge 60-day windows and mutate future bills in a regression test. Result: independent SQL matches {len(frames['fact_snapshot']):,} snapshot rows; this is technical verification, not employer impact.
2. **Model choice:** Situation: rare churn and competing models. Task: choose a reliable baseline. Action: bounded CV, disjoint calibration, cluster bootstrap and a cost policy. Result: AP {m['average_precision']:.4f}, ROC AUC {m['roc_auc']:.4f}, {r['current_selected']} current scenario contacts; no treatment effect claimed.
3. **Delivery:** Situation: a portfolio must be reproducible and understandable. Task: ship code, report, tests and explanations. Action: pin sources/dependencies, type the model, apply regional RLS and write exact native checks. Result: a runnable local package with documented limits; native UI acceptance remains pending until I perform it.

## Glossary

The expanded [project glossary](GLOSSARY.md) defines the engineering, statistics, ML, SQL and Power BI terms used throughout this delivery.
AP: step-weighted average precision. Calibration: agreement between predicted probabilities and observed frequencies. Brier: mean squared probability error. Purge: remove temporal windows whose labels overlap the next block. ICP: installation control point, not necessarily one customer. SHAP: additive model-output attribution under an explicit reference distribution. PSI: heuristic fixed-bin distribution shift. Uplift: incremental causal treatment effect. RLS: row-level access restriction, separate from visual filters. FYTD: fiscal year to date beginning 1 April. GST: 15% goods and services tax. Censoring: outcome horizon is not fully observed.
''')
    put("docs/LEARNING_NOTES.md", '''# Learning and practice plan

Budget 20-25 hours/week. Start with one data path and explain it without reading the code.

1. 4 hours: trace one customer from raw monthly input to the as-of feature row. Recompute the three-bill mean by hand; inspect the SQL window definition and source availability timestamp.
2. 4 hours: explain every temporal block and why missing future outcomes are not negatives. Read scikit-learn's calibration and model-evaluation documentation linked in SOURCES.md. Reproduce prevalence, AP and Brier from test_predictions.csv.
3. 4 hours: alter only a training parameter in an isolated copy; compare purged-CV results. Do not use this final test to choose new parameters. Explain why the simpler model was selected and what the bootstrap interval excludes.
4. 4 hours: rebuild one Power BI page from BUILD_GUIDE.md. Explain CALCULATE, KEEPFILTERS, filter direction and the RLS unknown-user test. Verify the actual Desktop output yourself.
5. 4 hours: complete four coding exercises without the solution, then use the supplied expected outputs. Rehearse the 30-second and two-minute pitches and a case where the correct recommendation is not to contact a customer.
6. 2-5 hours: review Privacy Act/IPP3A, Te Mana Raraunga, EA switching guidance and the Algorithm Charter's scope. Write your own deployment checklist and distinguish a retention probability model from an uplift experiment.

The interview bank contains original practice questions grounded in this code and public NZ role requirements. It is not a list of secret employer questions. Model answers are starting points; learn the reasoning and disclose the use of synthetic data and AI assistance.

Free primary resources: [pandas grouping](https://pandas.pydata.org/docs/user_guide/groupby.html) for aggregation; [T-SQL windows](https://learn.microsoft.com/en-us/sql/t-sql/queries/select-over-clause-transact-sql?view=sql-server-ver17) for partitions/order/frames; [scikit-learn evaluation](https://scikit-learn.org/1.7/modules/model_evaluation.html) and [calibration](https://scikit-learn.org/1.7/modules/calibration.html) for probability evidence; [SHAP](https://shap.readthedocs.io/en/latest/generated/shap.LinearExplainer.html) for attribution; [DAX CALCULATE](https://learn.microsoft.com/en-us/dax/calculate-function-dax) and [RLS](https://learn.microsoft.com/en-us/fabric/security/service-admin-row-level-security) for the report. Ethics resources and exact source status are in SOURCES.md. Use the pinned runtime for exercises because current documentation can describe newer versions.
''')
    put("docs/CV_LINKEDIN.md", f'''# Recruiter-ready drafts

Use these only after you can explain and reproduce the work. They describe a portfolio, not paid employment or real commercial results.

- Built a reproducible NZ electricity-retention portfolio with 25,000 synthetic customers and {len(frames['fact_snapshot']):,} monthly snapshots, using Python, SQL Server, DuckDB and Power BI.
- Compared calibrated logistic regression and gradient boosting with purged temporal validation; achieved untouched-test AP {m['average_precision']:.3f} versus {m['prevalence']:.3f} prevalence and ROC AUC {m['roc_auc']:.3f}.
- Independently reconciled all snapshot features/labels in SQL and implemented source-availability, label-maturity, batch-contract and 60-day contact-cooldown checks.
- Produced a retention scenario for {r['current_selected']} current customers, with explicit costs, response sensitivity, SHAP explanations and regional report security; no realised uplift or savings claimed.

LinkedIn draft: I have built a synthetic NZ energy-retention portfolio to practise production-minded analytics: point-in-time features, temporal model validation, calibrated probabilities, cost-aware decisions and Power BI. The most useful lesson was distinguishing churn prediction from incremental offer impact. Public EA switching data provides context, while all individual records are fictional. I am targeting Auckland data analyst/data scientist roles and can walk through the code and its limitations.
''')
    put("docs/PUBLISHING_GUIDE.md", '''# Publishing guide - Project 3 is currently local

Suggested repository: `Anchitsood2021/nz-energy-churn-retention`, public only when you decide to publish. Description: "NZ electricity churn and retention portfolio: synthetic customer histories, temporal ML, T-SQL, SHAP and Power BI." Topics: python, sql-server, power-bi, scikit-learn, churn-prediction, new-zealand, responsible-ai, data-science-portfolio.

Review README, licences and native verification first. Capture actual Desktop overview, Auckland targeting, model page and RLS screenshots into reports/screenshots after executing the checklist. Do not label generated matplotlib figures as Power BI screenshots. This package contains no native screenshots because the assistant did not control Desktop.

From this repository, using your own authenticated GitHub account:

After publishing, pin this repository alongside Projects 1 and 2 on your GitHub profile. Keep the recruiter-facing README focused on the decision, measured results, adverse evidence, report screenshots and a short run path. Use small, imperative commits separating data-contract, modelling, report and documentation changes; tag a reviewed delivery release rather than committing generated caches.

```powershell
git init -b main
git config user.name "Anchit"
git config user.email "131604762+Anchitsood2021@users.noreply.github.com"
git add .
git status --short
git commit -m "Build NZ energy churn and retention portfolio"
git remote add origin https://github.com/Anchitsood2021/nz-energy-churn-retention.git
git push -u origin main
```

Create the empty repository on GitHub before the push. Do not add co-author trailers, bot signatures or another person's identity. Upstream data/schema attribution belongs in documentation and is not contributor authorship. Never commit .venv, .env secrets, Desktop caches or large generated raw/processed/model files; .gitignore excludes them. Attach the full delivery ZIP, SHA256 and manifest to a release so recruiters can use prebuilt data/model without training. Generated data and models can always be reproduced locally. No GitHub publication is performed by this guide.
''')
    put("docs/VERIFICATION.md", f'''# Verification evidence

Environment: Python {platform.python_version()}, Windows local build, pinned requirements.txt. Source vintage and client-facing build date: 30/11/2026, Pacific/Auckland.

Run `.\\.venv\\Scripts\\python.exe run_pipeline.py`, then `.\\.venv\\Scripts\\python.exe -m pytest -q` and `.\\.venv\\Scripts\\python.exe -m ruff check src tests scripts run_pipeline.py`. Optional native SQL uses `--reuse-model --sqlserver`. The final actual results are in `reports/final_verification.json`, `reports/clean_run_verification.json`, `reports/sqlserver_verification.json`, `reports/duckdb_verification.json` and `reports/delivery_verification.json`; no pending run is represented as passed here.

Measured baseline: {len(frames['fact_snapshot']):,} snapshots; {r['current_customers']:,} active current customers; {r['current_selected']} selected contacts; AP {m['average_precision']:.8f}; Brier {m['brier']:.8f}. SQL reconciliation compares keys, nulls and all nine recomputed numerical columns, tolerance 1e-8 absolute/1e-9 relative. Tests cover input availability, future perturbation, maturity, cooldown, exact keys and scoring parity. See reports for exact row counts and environment hashes.

Power BI's report wrapper and every authored page/visual are checked against bundled Microsoft public JSON schemas, and the known definition-version/no-pages failure is tested. Native M/DAX execution, rendered layout, field parameters, drill-through, tooltips, bookmarks, RLS and reopen remain **USER-VERIFIED - pending**, with exact instructions and expected values in `powerbi/VERIFICATION_CHECKLIST.md`. No Desktop control or service deployment was performed.

The workbook is authored using the bundled spreadsheet runtime, recalculated, re-opened and each tab rendered. Cell content is independently compared against canonical JSON via OOXML. The PDF uses the same complete content and is text-checked/rendered. A user can study supplied artifacts without that authoring runtime; Python regenerates the PDF and canonical content. To author a changed XLSX, use the documented bundled Node script where @oai/artifact-tool is available; CI verifies the committed workbook against the canonical content.
''')
    put("CONTEXT_CARRYOVER.md", f'''# Project 3 handover

As of 30/11/2026, Project 3 is NZ Energy Customer Churn & Retention Targeting. User: Anchit / Anchitsood2021; Auckland priority; no desktop control. Project 1 and Project 2 were accepted and published separately. Project 3 publication is not authorised yet.

Build and validation evidence: reports/final_verification.json and reports/clean_run_verification.json. Champion {r['champion']}; test AP {m['average_precision']:.8f}; current customers {r['current_customers']}; eligible {r['current_eligible']}; selected {r['current_selected']}; scenario NZ${r['current_expected_value_nzd']:.2f}. These are synthetic/assumption-based, not commercial uplift. Seed {c['seed']}; pinned source hash in config/sources.json; dependencies in requirements.txt.

Open powerbi/NZEnergyChurn.pbip; use powerbi/VERIFICATION_CHECKLIST.md one step at a time. All native checks are USER-VERIFIED - pending. No desktop actions or service publishing have been performed. Keep TMSL model.bim unless deliberately migrating with backup; report definition version must remain 2.0.0, separate from wrapper 4.0.

Do not start Project 4 without the user's APPROVED - start Project 4 instruction. Do not add contributors, co-author trailers or publish this repository without authorisation. Reruns preserve existing report edits; --rebuild-powerbi is an explicit overwrite of generated definitions. No credentials are needed for CSV/DuckDB; optional SQL uses Windows authentication against the dedicated ownership-marked P3 database only.
''')
    put("notebooks/README.md", "# Exploration only\n\nOpen 01_explore_outputs.ipynb after running the pipeline. It reads saved outputs; it does not fit models, mutate data or replace the orchestrator.")
    write_json(ROOT / "notebooks/01_explore_outputs.ipynb", {"nbformat": 4, "nbformat_minor": 5, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}}, "cells": [
        {"cell_type": "markdown", "metadata": {}, "source": ["# Explore Project 3 outputs\n", "All customer records are synthetic. Fit and score through run_pipeline.py; use this notebook only to inspect saved evidence."]},
        {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": ["from pathlib import Path\n", "import pandas as pd\n", "root = Path.cwd().parent if Path.cwd().name == 'notebooks' else Path.cwd()\n", "pd.read_csv(root / 'data/processed/model_metrics.csv')"]},
        {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": ["scores = pd.read_csv(root / 'data/processed/current_scores.csv')\n", "scores.groupby('region_name').agg(customers=('customer_key','size'), mean_risk=('churn_probability','mean'), contacts=('selected','sum'))"]}]})
