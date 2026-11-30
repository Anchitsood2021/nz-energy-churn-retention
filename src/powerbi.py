"""Native PBIP: typed model, regional security and accessible PBIR pages."""
from __future__ import annotations
import json
import uuid
import pandas as pd
from src.pbir_common import SCHEMA, categorical_filter, field, literal, projection, visual
from src.pbir_validation import validate_report_package
from src.utils import ROOT, config, write_json
from src.warehouse import KEYS, RELATIONSHIPS

BASE = "https://developer.microsoft.com/json-schemas/fabric/"
NAMES = {n: "".join(w.title() for w in n.split("_")) for n in KEYS}
NZD = '"NZ$"#,0.00;("NZ$"#,0.00);"NZ$"0.00'


def measures() -> list[dict]:
    """Separate fixed test metrics, current stocks, historical flows and public context."""
    definitions = [
        ("Current Customers", "COUNTROWS(FactScore)", "#,0", "Active customers in the 31/10/2026 scoring batch."),
        ("Eligible Customers", "CALCULATE(COUNTROWS(FactScore),KEEPFILTERS(FactScore[eligible]=1))", "#,0", "Marketing consent and no known switch notice at snapshot; not legal clearance."),
        ("Proposed Contacts", "CALCULATE(COUNTROWS(FactScore),KEEPFILTERS(FactScore[selected]=1))", "#,0", "Frozen global scenario policy. Filtering a region does not rerank contacts."),
        ("Scenario Value", "CALCULATE(SUM(FactScore[expected_value_nzd]),KEEPFILTERS(FactScore[selected]=1))", NZD, "Expected incremental margin under assumed 25% save effectiveness, 12 months margin, NZ$30 offer and NZ$4 contact per selected customer. Not measured uplift."),
        ("Average Risk", "AVERAGE(FactScore[churn_probability])", "0.00%", "Mean calibrated 60-day risk among current customers."),
        ("Customer Risk", "IF(HASONEVALUE(DimCustomer[customer_key]),MAX(FactScore[churn_probability]))", "0.00%", "One customer only; blank for mixed-customer totals."),
        ("Customer Scenario Value", "IF(HASONEVALUE(DimCustomer[customer_key]),MAX(FactScore[expected_value_nzd]))", NZD, "One-customer expected value before eligibility/policy; may be negative."),
        ("Observed Churn Events", "COUNTROWS(FactEvent)", "#,0", "Actual synthetic departure events; each customer counted once."),
        ("Churn Events FYTD", '''VAR lastDate=MIN(MAX(DimDate[date]),DATE(2026,10,31))
VAR firstDate=DATE(YEAR(lastDate)-IF(MONTH(lastDate)<4,1,0),4,1)
RETURN CALCULATE([Observed Churn Events],DATESBETWEEN(DimDate[date],firstDate,lastDate))''', "#,0", "NZ fiscal year starts 1 April; as-of capped at observed outcome date."),
        ("Churn Events Prior Year", "CALCULATE([Observed Churn Events],SAMEPERIODLASTYEAR(DimDate[date]))", "#,0", "Same selected calendar dates one year earlier. Select a comparable period."),
        ("Snapshot Churn Rate", "AVERAGE(FactSnapshot[churn_60d])", "0.00%", "Mature snapshot-level 60-day outcomes; repeat snapshots are not unique churn events."),
        ("Monthly Mean Bill", "AVERAGE(FactSnapshot[bill_mean_3m])", NZD, "Mean three-prior-bill amount including 15% GST. Not total revenue."),
        ("Test AP", "SELECTEDVALUE(FactMetric[average_precision])", "0.0000", "Fixed July/August untouched test average precision. Select exactly one model; region/date filters do not recompute this summary."),
        ("Test ROC AUC", "SELECTEDVALUE(FactMetric[roc_auc])", "0.0000", "Fixed temporal test discrimination."),
        ("Test Brier", "SELECTEDVALUE(FactMetric[brier])", "0.0000", "Fixed temporal test mean squared probability error; lower is better."),
        ("Test Lift at Capacity", "SELECTEDVALUE(FactMetric[lift_at_capacity])", "0.00", "Top 1,000 eligible customers per test month versus eligible prevalence. This benchmark is separate from the cost policy."),
        ("Test Observed Rate", "AVERAGE(FactEvaluation[churn_60d])", "0.00%", "Recomputable regional test outcome rate; one row per customer-month-model."),
        ("Test Mean Risk", "AVERAGE(FactEvaluation[probability])", "0.00%", "Recomputable test mean probability; select one model."),
        ("Drift Alerts", 'CALCULATE(COUNTROWS(FactMonitoring),FactMonitoring[alert]="Review")', "#,0", "Numeric-feature PSI >=0.2 heuristic; not a formal statistical test."),
        ("Feature PSI", "IF(HASONEVALUE(FactMonitoring[feature]),MAX(FactMonitoring[psi]))", "0.000", "Fixed training deciles with smoothing, current versus training cohort."),
        ("SHAP Magnitude", "IF(HASONEVALUE(FactShap[feature]),MAX(FactShap[mean_abs_shap_log_odds]))", "0.000", "Mean absolute raw log-odds SHAP among 400 priority candidates, not representative of all customers."),
        ("National Switches", "SUM(FactMarket[switches])", "#,0", "EA public national ICP switch events; separate from synthetic customer departures."),
        ("National Switch Rate", "IF(HASONEVALUE(DimDate[year_month]),MAX(FactMarket[switch_rate]))", "0.00%", "EA published monthly rate, one month only. No regional allocation."),
    ]
    output = []
    for n, e, f, d in definitions:
        if n in ["Test AP", "Test ROC AUC", "Test Brier", "Test Lift at Capacity"]:
            e = f"IF(NOT ISFILTERED(DimModel),CALCULATE({e},DimModel[is_champion]=1),{e})"
        output.append({"name": n, "expression": e, "formatString": f, "description": d})
    return output


def m_query(name: str, frame: pd.DataFrame) -> str:
    """Explicit CSV headers/types and optional native SQL Server source."""
    changes = []
    for col in frame:
        s = frame[col]
        kind = "type date" if pd.api.types.is_datetime64_any_dtype(s) else "Int64.Type" if pd.api.types.is_integer_dtype(s) else "type number" if pd.api.types.is_numeric_dtype(s) else "type text"
        changes.append('{"' + col + '",' + kind + '}')
    return '\n'.join(["let", f' Csv=()=>Table.PromoteHeaders(Csv.Document(File.Contents(DataFolder & "/{name}.csv"),[Delimiter=",",Columns={len(frame.columns)},Encoding=65001,QuoteStyle=QuoteStyle.Csv]),[PromoteAllScalars=true]),',
        f' Source=if DataBackend="SQLServer" then Sql.Database(SqlServer,SqlDatabase){{[Schema="dbo",Item="{name}"]}}[Data] else Csv(),',
        ' Nulls=Table.ReplaceValue(Source,"",null,Replacer.ReplaceValue,Table.ColumnNames(Source)),',
        ' Typed=Table.TransformColumnTypes(Nulls,{' + ','.join(changes) + '},"en-NZ")', "in Typed"])


def build_model(frames: dict[str, pd.DataFrame]) -> dict:
    """Use one-way dimensions and deny unscoped model diagnostics under regional RLS."""
    tables, queries = [], []
    for source, frame in frames.items():
        cols = []
        for col in frame:
            s = frame[col]
            kind = "dateTime" if pd.api.types.is_datetime64_any_dtype(s) else "int64" if pd.api.types.is_integer_dtype(s) else "double" if pd.api.types.is_numeric_dtype(s) else "string"
            item = {"name": col, "sourceColumn": col, "dataType": kind, "summarizeBy": "none"}
            if kind == "dateTime":
                item["formatString"] = "dd/MM/yyyy"
            if col.endswith("_key") and not (source == "dim_customer" and col == "customer_key"):
                item["isHidden"] = True
            if source == "dim_date" and col == "date":
                item["isKey"] = True
            cols.append(item)
        query = m_query(source, frame)
        queries.append(f"// {NAMES[source]}\n{query}")
        table = {"name": NAMES[source], "columns": cols, "isHidden": source == "security_user_region",
            "partitions": [{"name": NAMES[source], "mode": "import", "source": {"type": "m", "expression": query}}]}
        if source == "dim_date":
            table["dataCategory"] = "Time"
        tables.append(table)
    tables.append({"name": "_Measures", "columns": [{"name": "anchor", "sourceColumn": "anchor", "dataType": "int64", "isHidden": True}],
        "partitions": [{"name": "_Measures", "mode": "import", "source": {"type": "m", "expression": "#table(type table[anchor=Int64.Type],{{0}})"}}], "measures": measures()})
    tables.append({"name": "RiskMetric", "columns": [
        {"name": "Metric", "dataType": "string", "type": "calculatedTableColumn", "sourceColumn": "[Value1]", "sortByColumn": "Order", "relatedColumnDetails": {"groupByColumns": [{"groupingColumn": "Fields"}]}},
        {"name": "Fields", "dataType": "string", "type": "calculatedTableColumn", "sourceColumn": "[Value2]", "isHidden": True,
            "extendedProperties": [{"name": "ParameterMetadata", "type": "json", "value": {"version": 3, "kind": 2}}]},
        {"name": "Order", "dataType": "int64", "type": "calculatedTableColumn", "sourceColumn": "[Value3]", "isHidden": True}],
        "partitions": [{"name": "RiskMetric", "mode": "import", "source": {"type": "calculated", "expression": '{("Average risk",NAMEOF(\'_Measures\'[Average Risk]),0),("Proposed contacts",NAMEOF(\'_Measures\'[Proposed Contacts]),1)}'}}]})
    allow = 'SELECTCOLUMNS(FILTER(SecurityUserRegion,LOWER(SecurityUserRegion[user_upn])=LOWER(USERPRINCIPALNAME())),"Allowed",SecurityUserRegion[region_key])'
    permissions = [{"name": "DimRegion", "filterExpression": "DimRegion[region_key] IN " + allow},
        {"name": "SecurityUserRegion", "filterExpression": "LOWER(SecurityUserRegion[user_upn])=LOWER(USERPRINCIPALNAME())"}]
    permissions += [{"name": NAMES[n], "filterExpression": "FALSE()"} for n in ["fact_metric", "fact_calibration", "fact_monitoring", "fact_shap"]]
    expressions = [{"name": k, "kind": "m", "expression": '"' + v.replace('"', '""') + '" meta [IsParameterQuery=true,Type="Text",IsParameterQueryRequired=true]'}
        for k, v in {"DataFolder": (ROOT / "data/processed").as_posix(), "DataBackend": "CSV", "SqlServer": config()["sqlserver"], "SqlDatabase": config()["sqlserver_database"]}.items()]
    relationships = [{"name": str(uuid.uuid5(uuid.NAMESPACE_URL, f"nzchurn/{f}/{k}/{d}")), "fromTable": NAMES[f], "fromColumn": k,
        "toTable": NAMES[d], "toColumn": target, "fromCardinality": "many", "toCardinality": "one", "crossFilteringBehavior": "oneDirection"} for f, k, d, target in RELATIONSHIPS]
    (ROOT / "powerbi/power_query.m").write_text("\n\n".join(queries) + "\n", encoding="utf-8")
    (ROOT / "powerbi/measures.dax").write_text("\n\n".join(f"// {m['description']}\n{m['name']} =\n{m['expression']}" for m in measures()) + "\n", encoding="utf-8")
    return {"name": "NZEnergyChurn", "compatibilityLevel": 1601, "model": {"culture": "en-NZ", "defaultPowerBIDataSourceVersion": "powerBI_V3", "discourageImplicitMeasures": True,
        "tables": tables, "relationships": relationships, "expressions": expressions, "roles": [{"name": "RegionalRetentionAnalyst", "modelPermission": "read", "tablePermissions": permissions}],
        "annotations": [{"name": "__PBI_TimeIntelligenceEnabled", "value": "0"}]}}


def build_report() -> None:
    """Build six pages with visible scenario caveats, no unsupported decorative assets."""
    report = ROOT / "powerbi/NZEnergyChurn.Report"
    definition = report / "definition"
    write_json(definition / "version.json", {"$schema": SCHEMA + "versionMetadata/1.0.0/schema.json", "version": "2.0.0"})
    theme = {"name": "Harbour Energy", "dataColors": ["#17324D", "#007F86", "#AD611B", "#72548D"], "background": "#FFFFFF", "foreground": "#17324D", "tableAccent": "#007F86",
        "textClasses": {"title": {"fontFace": "Segoe UI", "fontSize": 14, "color": "#17324D"}, "label": {"fontFace": "Segoe UI", "fontSize": 11, "color": "#334E68"}}}
    write_json(ROOT / "powerbi/theme.json", theme)
    write_json(report / "StaticResources/RegisteredResources/HarbourEnergy.json", theme)
    write_json(definition / "report.json", {"$schema": SCHEMA + "report/1.0.0/schema.json", "layoutOptimization": "None",
        "themeCollection": {"customTheme": {"name": "HarbourEnergy", "reportVersionAtImport": "4.0", "type": "RegisteredResources"}},
        "resourcePackages": [{"name": "RegisteredResources", "type": "RegisteredResources", "items": [{"name": "HarbourEnergy", "path": "HarbourEnergy.json", "type": "CustomTheme"}]}]})
    pages = [("Overview", "Retention | synthetic scenario"), ("Targeting", "Auckland | targeting"), ("Monitoring", "Model | fixed test results"),
        ("Market", "EA | national context"), ("RegionDetail", "Region detail"), ("RiskTooltip", "Risk context")]
    write_json(definition / "pages/pages.json", {"$schema": SCHEMA + "pagesMetadata/1.0.0/schema.json", "pageOrder": [n for n, _ in pages], "activePageName": "Overview"})
    wireframes = []
    def m(name: str) -> dict:
        return projection("_Measures", name, True)
    for name, label in pages:
        page = {"$schema": SCHEMA + "page/2.0.0/schema.json", "name": name, "displayName": label, "displayOption": "FitToPage", "width": 1280, "height": 720}
        visuals = []
        if name in ["Overview", "Targeting", "RegionDetail"]:
            for i, measure in enumerate(["Current Customers", "Eligible Customers", "Proposed Contacts", "Scenario Value"]):
                title = measure + (" | assumed 25% save rate" if i == 3 else " | 31/10/2026" if i == 0 else "")
                visuals.append(visual(name + f"_Card{i}", "card", title, 15 + i * 250, 15, 240, 110, i, {"Values": [m(measure)]}))
            visuals.append(visual(name + "_Region", "slicer", "Region | synthetic cohort", 1020, 15, 245, 110, 4, {"Values": [projection("DimRegion", "region_name")]}))
            if name == "Overview":
                visuals.append(visual(name + "_Metric", "slicer", "Regional chart metric | select one", 15, 140, 600, 90, 5, {"Values": [projection("RiskMetric", "Metric")]}))
                chart = visual(name + "_Bar", "barChart", "Current cohort | no automated rollout approved", 15, 245, 620, 450, 6,
                    {"Category": [projection("DimRegion", "region_name")], "Y": [m("Average Risk")]})
                chart["visual"]["query"]["queryState"]["Y"]["fieldParameters"] = [{"parameterExpr": field("RiskMetric", "Fields"), "index": 0, "length": 1}]
                chart["visual"]["visualContainerObjects"]["visualTooltip"] = [{"properties": {"show": literal(True), "type": literal("ReportPage"), "section": literal("RiskTooltip")}}]
                visuals.append(chart)
                visuals.append(visual(name + "_Table", "tableEx", "Exact values | right-click region for drill-through", 650, 140, 615, 555, 7,
                    {"Values": [projection("DimRegion", "region_name"), m("Current Customers"), m("Proposed Contacts"), m("Scenario Value")]}))
            else:
                visuals.append(visual(name + "_Table", "tableEx", "Proposed synthetic contacts | scenario, no campaign sent", 15, 145, 1250, 350, 5,
                    {"Values": [projection("DimCustomer", "customer_key"), m("Customer Risk"), m("Customer Scenario Value")]}))
                visuals[-1]["filterConfig"] = {"filters": [categorical_filter("SelectedOnly", "FactScore", "selected", [1])]}
                visuals.append(visual(name + "_History", "lineChart", "Synthetic observed departures | each event counted once", 15, 510, 1250, 185, 6,
                    {"Category": [projection("DimDate", "year_month")], "Y": [m("Observed Churn Events")]}))
                if name == "Targeting":
                    page["filterConfig"] = {"filters": [categorical_filter("Auckland", "DimRegion", "region_key", [2])]}
                else:
                    page.update({"type": "Drillthrough", "visibility": "HiddenInViewMode", "pageBinding": {"name": "RegionBinding", "type": "Drillthrough",
                        "parameters": [{"name": "Region", "fieldExpr": field("DimRegion", "region_name")}], "acceptsFilterContext": "Default"}})
        elif name == "Monitoring":
            for i, measure in enumerate(["Test AP", "Test ROC AUC", "Test Brier", "Test Lift at Capacity"]):
                visuals.append(visual(name + f"_Card{i}", "card", measure + " | Jul-Aug 2026", 15 + i * 250, 15, 240, 110, i, {"Values": [m(measure)]}))
            visuals.append(visual(name + "_Model", "slicer", "Select one model", 1020, 15, 245, 110, 4, {"Values": [projection("DimModel", "model")]}))
            policy_result = json.loads((ROOT / "reports/model_results.json").read_text())["test_policy_scenario_value_nzd"]
            policy_title = "Frozen policy lost value on test | no automated rollout" if policy_result < 0 else "Policy value is assumption-based | no measured uplift"
            visuals.append(visual(name + "_Metrics", "tableEx", policy_title, 15, 140, 1250, 130, 5,
                {"Values": [projection("DimModel", "model"), m("Test AP"), m("Test ROC AUC"), m("Test Brier"), m("Test Lift at Capacity")]}))
            visuals.append(visual(name + "_Drift", "barChart", "Numeric drift | PSI 0.2 triggers review", 15, 285, 620, 410, 6,
                {"Category": [projection("FactMonitoring", "feature")], "Y": [m("Feature PSI")]}))
            visuals.append(visual(name + "_SHAP", "barChart", "SHAP | top 400 candidates | log-odds, not causes", 650, 285, 615, 410, 7,
                {"Category": [projection("FactShap", "feature")], "Y": [m("SHAP Magnitude")]}))
        elif name == "Market":
            visuals.append(visual(name + "_Date", "slicer", "Official EA context | independent of synthetic customer data", 15, 15, 1250, 95, 0, {"Values": [projection("DimDate", "date")]}))
            visuals.append(visual(name + "_Switches", "lineChart", "National ICP switching events | EA, CC BY 4.0 | monthly flow", 15, 125, 1250, 270, 1,
                {"Category": [projection("DimDate", "year_month")], "Y": [m("National Switches")]}))
            visuals.append(visual(name + "_Rate", "lineChart", "Published monthly switching rate | not customer churn probability", 15, 410, 1250, 285, 2,
                {"Category": [projection("DimDate", "year_month")], "Y": [m("National Switch Rate")]}))
        else:
            page.update({"width": 400, "height": 260, "type": "Tooltip", "visibility": "HiddenInViewMode", "pageBinding": {"name": "RiskBinding", "type": "Tooltip", "parameters": [{"name": "Region", "fieldExpr": field("DimRegion", "region_name")}]}})
            visuals.append(visual("Tooltip_Risk", "card", "Mean calibrated risk | synthetic", 10, 10, 380, 110, 0, {"Values": [m("Average Risk")]}))
            visuals.append(visual("Tooltip_Value", "card", "Scenario value | assumed 25% save rate", 10, 135, 380, 110, 1, {"Values": [m("Scenario Value")]}))
        write_json(definition / "pages" / name / "page.json", page)
        for item in visuals:
            write_json(definition / "pages" / name / "visuals" / item["name"] / "visual.json", item)
            wireframes.append({"page": label, "visual": item["name"], "position": item["position"], "type": item["visual"]["visualType"]})
    write_json(ROOT / "powerbi/wireframes.json", wireframes)
    bookmarks = [("Executive", "Overview"), ("Auckland", "Targeting"), ("ModelReview", "Monitoring")]
    write_json(definition / "bookmarks/bookmarks.json", {"$schema": SCHEMA + "bookmarksMetadata/1.0.0/schema.json", "items": [{"name": n} for n, _ in bookmarks]})
    for name, page in bookmarks:
        write_json(definition / "bookmarks" / (name + ".bookmark.json"), {"$schema": SCHEMA + "bookmark/1.0.0/schema.json", "name": name, "displayName": name,
            "options": {"suppressData": True, "suppressDisplay": True}, "explorationState": {"version": "1.3", "activeSection": page, "sections": {page: {"visualContainers": {}}}}})


def build_powerbi(frames: dict[str, pd.DataFrame], rebuild: bool = False) -> None:
    """Keep user-authored pages on reruns; explicit flag restores the generated report."""
    path = ROOT / "powerbi/NZEnergyChurn.SemanticModel/model.bim"
    if path.exists() and not rebuild:
        model = json.loads(path.read_text(encoding="utf-8"))
        for expression in model["model"]["expressions"]:
            if expression["name"] == "DataFolder":
                expression["expression"] = '"' + (ROOT / "data/processed").as_posix() + '" meta [IsParameterQuery=true,Type="Text",IsParameterQueryRequired=true]'
        write_json(path, model)
    else:
        write_json(path, build_model(frames))
        write_json(path.parent / "definition.pbism", {"$schema": BASE + "item/semanticModel/definitionProperties/1.0.0/schema.json", "version": "4.0", "settings": {}})
        write_json(ROOT / "powerbi/NZEnergyChurn.Report/definition.pbir", {"$schema": BASE + "item/report/definitionProperties/2.0.0/schema.json", "version": "4.0", "datasetReference": {"byPath": {"path": "../NZEnergyChurn.SemanticModel"}}})
        write_json(ROOT / "powerbi/NZEnergyChurn.pbip", {"$schema": BASE + "pbip/pbipProperties/1.0.0/schema.json", "version": "1.0", "artifacts": [{"report": {"path": "NZEnergyChurn.Report"}}], "settings": {"enableAutoRecovery": True}})
        build_report()
    write_json(ROOT / "reports/pbir_structure.json", validate_report_package(ROOT / "powerbi/NZEnergyChurn.Report"))
