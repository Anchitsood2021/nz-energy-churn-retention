# Power BI verification - one step at a time

**USER-VERIFIED — PASS (user-reported, 30/11/2026).** The owner confirmed all 12 native Power BI checklist steps passed. The assistant did not control Desktop or independently observe these checks. See reports/user_acceptance.json. Earlier pending labels in captured build evidence describe the state before this confirmation; repeat the checklist after material changes.

All 12 native checks are **USER-VERIFIED — PASS (user-reported)** for the delivered baseline. Static JSON/schema checks and Python/SQL calculations have passed separately; they do not prove native DAX or rendering. Stop at the first discrepancy and retain the exact error. Do not assume Project 1/2 acceptance applies here.

1. Open `powerbi/NZEnergyChurn.pbip`. Expected: four visible pages: Retention, Auckland, Model, EA; Region detail and Risk context are hidden drill-through/tooltip pages. If prompted about TMDL conversion, choose Don't upgrade to retain the supplied model.bim layout. Never copy wrapper version 4.0 into the report definition version, which is 2.0.0.
2. If prompted, Apply changes, then Home > Refresh. Wait until complete. If DataFolder is wrong: Transform data > Edit parameters > DataFolder = this project's `data/processed` folder. DataBackend stays CSV. Expected: no missing-table or calculated-object warning; populated cards.
3. Clear region selection on Retention. Expected Current Customers **12,465**, Eligible **10,907**, Proposed Contacts **216**, Scenario Value **NZ$2,395.05**. Card display units may abbreviate; use DAX Query view below for exact values.
4. In Data view, check each imported table's row count. `_Measures` has 1 row; `RiskMetric` has 2 calculated rows. No blank key member should appear.

| Table | Rows |
|---|---:|
| DimDate | 8,491 |
| DimRegion | 16 |
| DimCustomer | 25,000 |
| DimModel | 3 |
| FactSnapshot | 407,011 |
| FactScore | 12,465 |
| FactEvaluation | 78,831 |
| FactMetric | 3 |
| FactCalibration | 13 |
| FactMonitoring | 9 |
| FactShap | 29 |
| FactReason | 400 |
| FactMarket | 274 |
| FactEvent | 12,535 |
| SecurityUserRegion | 17 |

5. Select Auckland on Retention. Expected active **4,287**, eligible **3,734**, contacts **73**, value **NZ$945.38**. Clear the selection; all national values return. Selecting a region filters the frozen global contacts; it does not refill capacity.
6. Open Auckland targeting. Expect the same Auckland cards and **73** proposed customer rows. All displayed risk probabilities are 0-1; each customer has a positive scenario value above NZ$0. The historical departure line contains counts, not rates. Right-click Auckland in the overview table > Drill through > Region detail: the same filtered cards and contact rows appear.
7. Hover an overview region bar. Expected Risk context tooltip with that region's mean probability and selected scenario value. Toggle the RiskMetric slicer: Average risk shows percentages; Proposed contacts shows the frozen contact counts. View > Bookmarks: Executive, Auckland and ModelReview navigate to the corresponding pages without resetting data selections.
8. Open Model page and clear model selection. Champion cards: AP **0.0960**, ROC AUC **0.7116**, Brier **0.0381**, Lift **3.02**. Select tree or prevalence; compare every row with `EXPECTED_VALUES.json` / `data/processed/model_metrics.csv`. Global metrics must not be described as region-filtered performance.
9. Run the DAX query below in DAX Query view. Expect FYTD events **2,109**, same-date prior-year events **3,975**. The daily calendar must be marked as date table using DimDate[date]. Distinguish unique event counts from overlapping 60-day labels.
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
