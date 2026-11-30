# Project 3 handover

As of 30/11/2026, Project 3 is NZ Energy Customer Churn & Retention Targeting. User: Anchit / Anchitsood2021; Auckland priority; no desktop control. Project 1 and Project 2 were accepted and published separately. Project 3 publication is not authorised yet.

Build and validation evidence: reports/final_verification.json and reports/clean_run_verification.json. Champion logistic; test AP 0.09604883; current customers 12465; eligible 10907; selected 216; scenario NZ$2395.05. These are synthetic/assumption-based, not commercial uplift. Seed 20261130; pinned source hash in config/sources.json; dependencies in requirements.txt.

Open powerbi/NZEnergyChurn.pbip; use powerbi/VERIFICATION_CHECKLIST.md one step at a time. All native checks are USER-VERIFIED - pending. No desktop actions or service publishing have been performed. Keep TMSL model.bim unless deliberately migrating with backup; report definition version must remain 2.0.0, separate from wrapper 4.0.

Do not start Project 4 without the user's APPROVED - start Project 4 instruction. Do not add contributors, co-author trailers or publish this repository without authorisation. Reruns preserve existing report edits; --rebuild-powerbi is an explicit overwrite of generated definitions. No credentials are needed for CSV/DuckDB; optional SQL uses Windows authentication against the dedicated ownership-marked P3 database only.
