# Data quality

Actual evidence: `reports/data_quality.json`.

| Check | Result | Treatment |
|---|---:|---|
| Raw monthly records | 482,066 | Preserve immutable generated input |
| Negative kWh / unknown customer rows | 18 | Quarantine before deduplication |
| Exact duplicates | 37 | Remove exact full-row copies only |
| Conflicting customer/month keys | 0 | Fail rather than arbitrarily pick a version |
| Clean monthly records | 482,011 | Unique customer/period key |
| Missing meter kWh | 5,759 | Retain null plus missingness feature; training-only imputation |
| Star primary-key and FK violations | 0 | Assert all 15 grains and 14 relationships |
| Public source hash mismatch | 0 | Fail if pinned EA snapshot changes |

The defects are deliberately injected (37 duplicates, 11 negative kWh, 7 orphan keys) to exercise the cleaning pipeline. They are not evidence of defects in EA data. Raw customer fields are synthetic and contain no names, addresses or contact details. Missing kWh is not zero usage; a missing measurement can still have a generated bill. Public first-year rolling switching rates have 11 unavailable values and remain null. Supplied monthly rate rounding is checked to 0.00501 percentage points.

Availability is distinct from event date. The complete horizon must be observed before assigning a negative label. Tests mutate future bills and confirm historical predictors do not change. Boundary checks enforce active accounts, 60-day labels, purged blocks and policy cooldown. See `tests/test_pipeline.py`.
