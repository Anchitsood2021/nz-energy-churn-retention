# Verification evidence

**USER-VERIFIED — PASS (user-reported, 30/11/2026).** The owner confirmed all 12 native Power BI checklist steps passed. The assistant did not control Desktop or independently observe these checks. See reports/user_acceptance.json. Earlier pending labels in captured build evidence describe the state before this confirmation; repeat the checklist after material changes.

Environment: Python 3.12.14, Windows local build, pinned requirements.txt. Source vintage and client-facing build date: 30/11/2026, Pacific/Auckland.

Run `.\.venv\Scripts\python.exe run_pipeline.py`, then `.\.venv\Scripts\python.exe -m pytest -q` and `.\.venv\Scripts\python.exe -m ruff check src tests scripts run_pipeline.py`. Optional native SQL uses `--reuse-model --sqlserver`. The final actual results are in `reports/final_verification.json`, `reports/clean_run_verification.json`, `reports/sqlserver_verification.json`, `reports/duckdb_verification.json` and `reports/delivery_verification.json`; no pending run is represented as passed here.

Measured baseline: 407,011 snapshots; 12,465 active current customers; 216 selected contacts; AP 0.09604883; Brier 0.03809506. SQL reconciliation compares keys, nulls and all nine recomputed numerical columns, tolerance 1e-8 absolute/1e-9 relative. Tests cover input availability, future perturbation, maturity, cooldown, exact keys and scoring parity. See reports for exact row counts and environment hashes.

Power BI's report wrapper and every authored page/visual are checked against bundled Microsoft public JSON schemas, and the known definition-version/no-pages failure is tested. Native M/DAX execution, rendered layout, field parameters, drill-through, tooltips, bookmarks, RLS and reopen remain **USER-VERIFIED - pending**, with exact instructions and expected values in `powerbi/VERIFICATION_CHECKLIST.md`. No Desktop control or service deployment was performed.

The workbook is authored using the bundled spreadsheet runtime, recalculated, re-opened and each tab rendered. Cell content is independently compared against canonical JSON via OOXML. The PDF uses the same complete content and is text-checked/rendered. A user can study supplied artifacts without that authoring runtime; Python regenerates the PDF and canonical content. To author a changed XLSX, use the documented bundled Node script where @oai/artifact-tool is available; CI verifies the committed workbook against the canonical content.

## Captured delivery baseline

OS: Windows-11-10.0.26300-SP0; Python 3.12.14. Requirements SHA256: ac685f8d6b1b73c0d679255591cc68d5d01c359c993e246ad0ab84aa68e02fd2.

These are actual outputs captured for the delivered baseline, not promises about a future changed environment.

```text
python run_pipeline.py
{
  "status": "PASS",
  "elapsed_seconds": 35.29,
  "reused_model": false,
  "core_only": false,
  "sqlserver_requested": false
}
```

```text
python -m pip check
No broken requirements found.
```

```text
python -m pytest -q
....................................                                     [100%]
36 passed in 15.10s
```

```text
python -m ruff check src tests scripts run_pipeline.py
All checks passed!
```

```text
python scripts/verify_delivery.py
PASS: 1106 workbook cells; 69 questions; 42-page guide; 1-page brief; 8 executed SQL/Python exercises. Four DAX exercises USER-VERIFIED - pending.
```

Native SQL Server: PASS; 407,011 feature rows and nine numeric columns compared, 15 primary keys, 14 trusted foreign keys, 73 Auckland procedure contacts. Memory strategy: Empty-table nonclustered keys, 500-row committed inserts, 500-customer verification batches; no server settings changed.

Fresh copied-folder/environment reproduction: PASS; features.csv, current_scores.csv and model_results.json have identical SHA256 values. Full commands/output are in reports/clean_run_verification.json.

Power BI: USER-VERIFIED - pending for every native item in powerbi/VERIFICATION_CHECKLIST.md. SQL Server memory errors during initial bulk/index attempts were resolved with small transactions and smaller complete-customer queries; no server settings or user applications were changed.
