"""Star schema and independent DuckDB/T-SQL point-in-time reconciliation."""
from __future__ import annotations
import json
from typing import Any
from urllib.parse import quote_plus
import duckdb
import holidays
import numpy as np
import pandas as pd
from src.data import market_context
from src.utils import ROOT, REGIONS, config, save_frame, write_json

KEYS = {"dim_date": ["date_key"], "dim_customer": ["customer_key"], "dim_region": ["region_key"], "dim_model": ["model"],
    "fact_snapshot": ["snapshot_key"], "fact_score": ["customer_key"], "fact_evaluation": ["snapshot_key", "model"],
    "fact_metric": ["model"], "fact_calibration": ["model", "bin"], "fact_monitoring": ["feature"], "fact_shap": ["feature"],
    "fact_reason": ["customer_key"], "fact_event": ["customer_key"], "fact_market": ["date_key"], "security_user_region": ["user_upn", "region_key"]}
RELATIONSHIPS = [("dim_customer", "region_key", "dim_region", "region_key")] + [
    (f, "customer_key", "dim_customer", "customer_key") for f in ["fact_snapshot", "fact_score", "fact_evaluation", "fact_reason", "fact_event"]] + [
    (f, "date_key", "dim_date", "date_key") for f in ["fact_snapshot", "fact_score", "fact_evaluation", "fact_market", "fact_event"]] + [
    (f, "model", "dim_model", "model") for f in ["fact_evaluation", "fact_metric", "fact_calibration"]]


def read_frame(name: str, dates: list[str] | None = None) -> pd.DataFrame:
    """Read generated CSVs with date parsing explicit, not locale-dependent."""
    return pd.read_csv(ROOT / f"data/processed/{name}.csv", parse_dates=dates or [])


def star() -> dict[str, pd.DataFrame]:
    """Create compact BI facts; no raw future event dates are imported into Power BI."""
    customers = pd.read_csv(ROOT / "data/raw/customers.csv", parse_dates=["join_date"])
    dates = pd.date_range("2004-01-01", "2027-03-31", freq="D")
    nz_holidays = holidays.NZ(years=range(2004, 2028))
    calendar = pd.DataFrame({"date_key": dates.strftime("%Y%m%d").astype(int), "date": dates,
        "year_month": dates.strftime("%Y-%m"), "calendar_year": dates.year, "month_number": dates.month,
        "fiscal_year_ending": dates.year + (dates.month >= 4).astype(int),
        "fiscal_month": ((dates.month - 4) % 12) + 1, "holiday_name": [nz_holidays.get(d.date(), "") for d in dates]})
    f = read_frame("features", ["snapshot_date", "period_end", "available_date", "join_date", "churn_date", "notice_date"])
    scores = read_frame("current_scores", ["snapshot_date"])
    snapshots = f[["snapshot_key", "customer_key", "date_key", "label_mature", "churn_60d", "eligible", "known_switch_notice", "tenure_months",
        "bill_mean_3m", "kwh_mean_3m", "late_days_max_3m", "complaints_3m", "logins_mean_3m", "missing_meter_3m"]].copy()
    scored = scores[["customer_key", "date_key", "churn_probability", "eligible", "known_switch_notice", "selected", "expected_value_nzd", "risk_band", "tenure_months", "monthly_margin_nzd"]].copy()
    results = json.loads((ROOT / "reports/model_results.json").read_text(encoding="utf-8"))
    models = pd.DataFrame({"model": ["prevalence", "logistic", "tree"]})
    models["is_champion"] = models.model.eq(results["champion"]).astype(int)
    events = pd.read_csv(ROOT / "data/raw/outcomes.csv", parse_dates=["churn_date"])
    events["date_key"] = events.churn_date.dt.strftime("%Y%m%d").astype(int)
    frames = {"dim_date": calendar, "dim_region": pd.DataFrame({"region_key": np.arange(1, 17), "region_name": REGIONS}),
        "dim_customer": customers, "dim_model": models, "fact_snapshot": snapshots, "fact_score": scored,
        "fact_evaluation": read_frame("test_predictions").drop(columns=["snapshot_date", "region_key"]),
        "fact_metric": read_frame("model_metrics"), "fact_calibration": read_frame("calibration"), "fact_monitoring": read_frame("monitoring"),
        "fact_shap": read_frame("shap_importance"), "fact_reason": read_frame("score_reasons"), "fact_market": market_context(),
        "fact_event": events[["customer_key", "date_key"]],
        "security_user_region": pd.DataFrame({"user_upn": ["auckland.analyst@example.com"] + ["national.analyst@example.com"] * 16,
            "region_key": [2] + list(range(1, 17))})}
    for name, frame in frames.items():
        assert not frame.duplicated(KEYS[name]).any(), name
        assert frame[KEYS[name]].notna().all().all(), name
        save_frame(name, frame)
    for fact, key, dim, target in RELATIONSHIPS:
        assert frames[fact][key].isin(frames[dim][target]).all(), (fact, key)
    write_json(ROOT / "reports/row_counts.json", {name: len(frame) for name, frame in frames.items()})
    return frames


def feature_sql(dialect: str) -> str:
    """Produce readable dialect-specific window SQL independent of pandas features."""
    t = dialect == "tsql"
    snap = "EOMONTH(period_end,1)" if t else "last_day(period_end + INTERVAL 1 MONTH)"
    horizon = "DATEADD(day,60,snapshot_date)" if t else "snapshot_date + INTERVAL 60 DAY"
    prefix = "CREATE OR ALTER VIEW dbo.vw_features_independent AS" if t else "CREATE OR REPLACE VIEW vw_features_independent AS"
    cast = "CAST(NULL AS float)" if t else "CAST(NULL AS DOUBLE)"
    floating = "float" if t else "DOUBLE"
    return f'''-- Three prior available bills; future outcomes are used only in the label.
{prefix}
WITH rolling AS (
 SELECT customer_key, period_end, available_date, {snap} AS snapshot_date,
 AVG(CAST(bill_cents_incl_gst AS {floating})/100.0) OVER(PARTITION BY customer_key ORDER BY period_end ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS bill_mean_3m,
 AVG(kwh) OVER(PARTITION BY customer_key ORDER BY period_end ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS kwh_mean_3m,
 MAX(late_days) OVER(PARTITION BY customer_key ORDER BY period_end ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS late_days_max_3m,
 SUM(complaints) OVER(PARTITION BY customer_key ORDER BY period_end ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS complaints_3m,
 AVG(CAST(logins AS {floating})) OVER(PARTITION BY customer_key ORDER BY period_end ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS logins_mean_3m,
 SUM(missing_meter) OVER(PARTITION BY customer_key ORDER BY period_end ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS missing_meter_3m,
 CAST(bill_cents_incl_gst AS {floating})/NULLIF(LAG(bill_cents_incl_gst) OVER(PARTITION BY customer_key ORDER BY period_end),0)-1 AS bill_change
 FROM stg_monthly
), active AS (
 SELECT r.*, o.churn_date, o.notice_date, c.marketing_consent
 FROM rolling r JOIN dim_customer c ON r.customer_key=c.customer_key
 LEFT JOIN stg_outcomes o ON r.customer_key=o.customer_key
 WHERE snapshot_date BETWEEN '2024-11-30' AND '2026-10-31'
 AND (o.churn_date IS NULL OR o.churn_date>snapshot_date)
 AND available_date<=snapshot_date
)
SELECT customer_key, snapshot_date, bill_mean_3m, kwh_mean_3m, late_days_max_3m,
 complaints_3m, logins_mean_3m, missing_meter_3m, bill_change,
 CASE WHEN {horizon}<='2026-10-31' THEN CASE WHEN churn_date<={horizon} THEN 1.0 ELSE 0.0 END ELSE {cast} END AS churn_60d,
 CASE WHEN marketing_consent=1 AND (notice_date IS NULL OR notice_date>snapshot_date) THEN 1 ELSE 0 END AS eligible
FROM active;
'''


def compare(sql: pd.DataFrame, python: pd.DataFrame) -> int:
    """Compare every key, null and numerical result to a tight arithmetic tolerance."""
    cols = ["bill_mean_3m", "kwh_mean_3m", "late_days_max_3m", "complaints_3m", "logins_mean_3m", "missing_meter_3m", "bill_change", "churn_60d", "eligible"]
    keys = ["customer_key", "snapshot_date"]
    a, b = sql.sort_values(keys).reset_index(drop=True), python.sort_values(keys).reset_index(drop=True)
    a.snapshot_date, b.snapshot_date = pd.to_datetime(a.snapshot_date).astype("datetime64[ns]"), pd.to_datetime(b.snapshot_date).astype("datetime64[ns]")
    assert len(a) == len(b) and a[keys].astype(str).equals(b[keys].astype(str)), "SQL/Python keys differ"
    np.testing.assert_allclose(a[cols].to_numpy(float), b[cols].to_numpy(float), atol=1e-8, rtol=1e-9, equal_nan=True)
    return len(a)


def duckdb_check(frames: dict[str, pd.DataFrame]) -> dict[str, Any]:
    """Recompute all historical features and labels from the staging data in SQL."""
    db = duckdb.connect(str(ROOT / "data/churn.duckdb"))
    staging = {"stg_monthly": read_frame("stg_monthly", ["period_end", "available_date"]),
        "stg_outcomes": pd.read_csv(ROOT / "data/raw/outcomes.csv", parse_dates=["churn_date", "notice_date"])}
    for name, frame in {**frames, **staging}.items():
        db.register("incoming", frame)
        db.execute(f'CREATE OR REPLACE TABLE "{name}" AS SELECT * FROM incoming')
    for dialect in ["duckdb", "tsql"]:
        (ROOT / f"sql/{dialect}/01_features.sql").write_text(feature_sql(dialect), encoding="utf-8")
    export_schema(frames, staging)
    db.execute(feature_sql("duckdb"))
    count = compare(db.execute("SELECT * FROM vw_features_independent").df(), read_frame("features", ["snapshot_date"]))
    expected = db.execute("""SELECT r.region_name,COUNT(*) AS current_customers,SUM(s.eligible) AS eligible_customers,
       SUM(s.selected) AS selected_contacts, AVG(s.churn_probability) AS mean_risk,
       SUM(CASE WHEN s.selected=1 THEN s.expected_value_nzd ELSE 0 END) AS expected_value_nzd
       FROM fact_score s JOIN dim_customer c USING(customer_key) JOIN dim_region r USING(region_key)
       GROUP BY r.region_name ORDER BY r.region_name""").df()
    save_frame("expected_region_values", expected)
    result = {"status": "PASS", "feature_rows_compared": count, "numeric_columns_compared": 9,
        "primary_keys": len(KEYS), "foreign_keys": len(RELATIONSHIPS), "regions": json.loads(expected.to_json(orient="records", double_precision=10))}
    write_json(ROOT / "reports/duckdb_verification.json", result)
    db.close()
    return result


def export_schema(frames: dict[str, pd.DataFrame], staging: dict[str, pd.DataFrame]) -> None:
    """Emit the complete T-SQL schema even when no SQL Server is installed."""
    ddl = ["-- Run on an EMPTY, ownership-marked project database, or use run_pipeline.py --sqlserver.",
        "IF DB_NAME()<>'NZEnergyChurnPortfolioP3' THROW 50000,'Wrong database; use the dedicated project database.',1;",
        "IF NOT EXISTS(SELECT 1 FROM sys.extended_properties WHERE class=0 AND name='PortfolioOwner' AND CAST(value AS nvarchar(200))='NZEnergyChurnPortfolioP3:2026-11-30') THROW 50000,'Ownership marker missing.',1;"]
    for name, frame in {**frames, **staging}.items():
        cols = []
        for col in frame:
            dtype = frame[col].dtype
            kind = "date" if pd.api.types.is_datetime64_any_dtype(dtype) else "bigint" if pd.api.types.is_integer_dtype(dtype) else "float" if pd.api.types.is_numeric_dtype(dtype) else "nvarchar(200)"
            cols.append(f"[{col}] {kind}" + (" NOT NULL" if col in KEYS.get(name, []) else " NULL"))
        ddl.append(f"CREATE TABLE dbo.[{name}] (" + ",\n".join(cols) + ");")
        if name in KEYS:
            ddl.append(f"ALTER TABLE dbo.[{name}] ADD CONSTRAINT PK_{name} PRIMARY KEY NONCLUSTERED (" + ",".join(f"[{k}]" for k in KEYS[name]) + ") WITH(MAXDOP=1);")
    ddl.append("CREATE INDEX IX_monthly_customer_period ON dbo.stg_monthly(customer_key,period_end) INCLUDE(available_date,bill_cents_incl_gst,kwh,late_days,complaints,logins,missing_meter) WITH(MAXDOP=1);")
    for fact, key, dim, target in RELATIONSHIPS:
        ddl.append(f"ALTER TABLE dbo.[{fact}] ADD CONSTRAINT [FK_{fact}_{key}] FOREIGN KEY ([{key}]) REFERENCES dbo.[{dim}] ([{target}]);")
    (ROOT / "sql/tsql/00_schema.sql").write_text("\n\n".join(ddl) + "\n", encoding="utf-8")


def sqlserver_check(frames: dict[str, pd.DataFrame]) -> None:
    """Write only an ownership-marked Project 3 database and execute native T-SQL."""
    import pyodbc
    from sqlalchemy import create_engine, types
    c = config()
    name = c["sqlserver_database"]
    if name != "NZEnergyChurnPortfolioP3":
        raise ValueError("Only the dedicated Project 3 database is permitted")
    owner = "NZEnergyChurnPortfolioP3:2026-11-30"
    drivers = [d for d in pyodbc.drivers() if d.startswith("ODBC Driver") and "SQL Server" in d]
    if not drivers:
        raise RuntimeError("Microsoft ODBC Driver for SQL Server is required only for --sqlserver")
    base = f"DRIVER={{{drivers[-1]}}};SERVER={c['sqlserver']};Trusted_Connection=yes;TrustServerCertificate=yes;"
    with pyodbc.connect(base + "DATABASE=master", autocommit=True) as conn:
        conn.timeout = 120
        exists = conn.execute("SELECT DB_ID(?)", name).fetchone()[0] is not None
        if not exists:
            conn.execute(f"CREATE DATABASE [{name}]")
    with pyodbc.connect(base + f"DATABASE={name}", autocommit=True) as conn:
        conn.timeout = 120
        if exists:
            marker = conn.execute("SELECT CAST(value AS nvarchar(200)) FROM sys.extended_properties WHERE class=0 AND name='PortfolioOwner'").fetchone()
            if marker is None or marker[0] != owner:
                raise RuntimeError("Existing database lacks this project's ownership marker; refusing all writes")
        else:
            conn.execute("EXEC sys.sp_addextendedproperty @name=N'PortfolioOwner',@value=?", owner)
        for fact, key, dim, target in RELATIONSHIPS:
            conn.execute(f"IF EXISTS(SELECT 1 FROM sys.foreign_keys WHERE name='FK_{fact}_{key}') ALTER TABLE dbo.[{fact}] DROP CONSTRAINT [FK_{fact}_{key}]")
    engine = create_engine("mssql+pyodbc:///?odbc_connect=" + quote_plus(base + f"DATABASE={name}"), fast_executemany=True)
    staging = {"stg_monthly": read_frame("stg_monthly", ["period_end", "available_date"]),
        "stg_outcomes": pd.read_csv(ROOT / "data/raw/outcomes.csv", parse_dates=["churn_date", "notice_date"])}
    ddl = ["-- Dedicated project database only. run_pipeline.py --sqlserver validates ownership before writes."]
    for table_name, frame in {**frames, **staging}.items():
        dtype, definitions = {}, []
        for col in frame:
            s = frame[col]
            dt, sql_type = (types.Date(), "date") if pd.api.types.is_datetime64_any_dtype(s) else (types.BigInteger(), "bigint") if pd.api.types.is_integer_dtype(s) else (types.Float(), "float") if pd.api.types.is_numeric_dtype(s) else (types.NVARCHAR(200), "nvarchar(200)")
            dtype[col] = dt
            definitions.append(f"[{col}] {sql_type}" + (" NOT NULL" if col in KEYS.get(table_name, []) else " NULL"))
        create = f"CREATE TABLE dbo.[{table_name}] (" + ",\n".join(definitions) + ");"
        ddl.append(create)
        with engine.begin() as conn:
            conn.exec_driver_sql(f"IF OBJECT_ID(N'dbo.{table_name}',N'U') IS NOT NULL DROP TABLE dbo.[{table_name}]")
            conn.exec_driver_sql(create)
            if table_name in KEYS:
                # Create the narrow key index while EMPTY. Sorting a populated
                # wide fact for a clustered PK can exhaust SQL Express grants.
                cmd = f"ALTER TABLE dbo.[{table_name}] ADD CONSTRAINT PK_{table_name} PRIMARY KEY NONCLUSTERED (" + ",".join(f"[{k}]" for k in KEYS[table_name]) + ") WITH (MAXDOP=1)"
                conn.exec_driver_sql(cmd)
                ddl.append(cmd + ";")
            if table_name == "stg_monthly":
                conn.exec_driver_sql("CREATE INDEX IX_monthly_customer_period ON dbo.stg_monthly(customer_key,period_end) INCLUDE(available_date,bill_cents_incl_gst,kwh,late_days,complaints,logins,missing_meter) WITH(MAXDOP=1)")
        # Commit small batches rather than keeping a full fact's insert locks in
        # one transaction. This avoids error 701 on constrained local instances.
        values = frame.copy()
        input_sizes = []
        for column in values:
            series = values[column]
            if pd.api.types.is_datetime64_any_dtype(series):
                values[column] = series.dt.date
                input_sizes.append((pyodbc.SQL_TYPE_DATE, 0, 0))
            elif pd.api.types.is_integer_dtype(series):
                input_sizes.append((pyodbc.SQL_BIGINT, 0, 0))
            elif pd.api.types.is_numeric_dtype(series):
                input_sizes.append((pyodbc.SQL_DOUBLE, 0, 0))
            else:
                input_sizes.append((pyodbc.SQL_WVARCHAR, 200, 0))
        values = values.astype(object).where(pd.notna(values), None)
        insert = f"INSERT INTO dbo.[{table_name}] (" + ",".join(f"[{col}]" for col in frame) + ") VALUES (" + ",".join("?" for _ in frame) + ")"
        with pyodbc.connect(base + f"DATABASE={name}") as bulk:
            bulk.timeout = 120
            cursor = bulk.cursor()
            cursor.fast_executemany = True
            cursor.setinputsizes(input_sizes)
            for start in range(0, len(values), 500):
                cursor.executemany(insert, list(values.iloc[start:start + 500].itertuples(index=False, name=None)))
                bulk.commit()
        print(f"SQL loaded {table_name}: {len(frame):,} rows", flush=True)
    with engine.begin() as conn:
        for fact, key, dim, target in RELATIONSHIPS:
            cmd = f"ALTER TABLE dbo.[{fact}] ADD CONSTRAINT [FK_{fact}_{key}] FOREIGN KEY ([{key}]) REFERENCES dbo.[{dim}] ([{target}])"
            conn.exec_driver_sql(cmd)
            ddl.append(cmd + ";")
        conn.exec_driver_sql(feature_sql("tsql"))
        conn.exec_driver_sql((ROOT / "sql/tsql/02_operations.sql").read_text(encoding="utf-8"))
    # Chunk by the partition key, not time: the complete window history remains
    # available for each customer while memory grants stay small on SQL Express.
    engine.dispose()
    export_schema(frames, staging)
    verify_sqlserver_existing()


def verify_sqlserver_existing() -> None:
    """Verify an already-loaded owned database in small complete-customer batches."""
    import pyodbc
    c = config()
    drivers = [d for d in pyodbc.drivers() if d.startswith("ODBC Driver") and "SQL Server" in d]
    base = f"DRIVER={{{drivers[-1]}}};SERVER={c['sqlserver']};DATABASE=NZEnergyChurnPortfolioP3;Trusted_Connection=yes;TrustServerCertificate=yes;"
    with pyodbc.connect(base, autocommit=True, timeout=15) as conn:
        conn.timeout = 60
        marker = conn.execute("SELECT CAST(value AS nvarchar(200)) FROM sys.extended_properties WHERE class=0 AND name='PortfolioOwner'").fetchone()
        if marker is None or marker[0] != "NZEnergyChurnPortfolioP3:2026-11-30":
            raise ValueError("Refusing an unowned database")
        conn.execute(feature_sql("tsql"))
        conn.execute((ROOT / "sql/tsql/02_operations.sql").read_text(encoding="utf-8"))
        cols = ["customer_key", "snapshot_date", "bill_mean_3m", "kwh_mean_3m", "late_days_max_3m", "complaints_3m", "logins_mean_3m", "missing_meter_3m", "bill_change", "churn_60d", "eligible"]
        expected = pd.read_csv(ROOT / "data/processed/features.csv", usecols=cols, parse_dates=["snapshot_date"])
        compared = 0
        for start in range(1, c["customers"] + 1, 500):
            cursor = conn.execute("SELECT * FROM dbo.vw_features_independent WHERE customer_key BETWEEN ? AND ? OPTION(MAXDOP 1, MAX_GRANT_PERCENT=1)", start, start + 499)
            actual = pd.DataFrame.from_records(cursor.fetchall(), columns=[col[0] for col in cursor.description])
            compared += compare(actual, expected.loc[expected.customer_key.between(start, start + 499)])
            if start % 5000 == 1:
                print(f"Native feature comparison through customer {start+499}: {compared:,} rows", flush=True)
        cursor = conn.execute("EXEC dbo.GetRetentionContacts @RegionKey=2,@Capacity=1000")
        contacts = pd.DataFrame.from_records(cursor.fetchall(), columns=[col[0] for col in cursor.description])
        expected_contacts = read_frame("current_scores")
        expected_contacts = expected_contacts.loc[expected_contacts.region_key.eq(2) & expected_contacts.selected.eq(1)]
        assert set(contacts.customer_key) == set(expected_contacts.customer_key)
        row_counts = {}
        for name in KEYS:
            row_counts[name] = int(conn.execute(f"SELECT COUNT_BIG(*) FROM dbo.[{name}] OPTION(MAXDOP 1, MAX_GRANT_PERCENT=1)").fetchone()[0])
        print(f"Native counts verified for {len(row_counts)} tables", flush=True)
        expected_counts = json.loads((ROOT / "reports/row_counts.json").read_text())
        assert row_counts == expected_counts
        primary = int(conn.execute("SELECT COUNT(*) FROM sys.key_constraints WHERE type='PK'").fetchone()[0])
        foreign = int(conn.execute("SELECT COUNT(*) FROM sys.foreign_keys WHERE is_not_trusted=0 AND is_disabled=0").fetchone()[0])
        assert primary == len(KEYS) and foreign == len(RELATIONSHIPS)
    write_json(ROOT / "reports/sqlserver_verification.json", {"status": "PASS", "database": "NZEnergyChurnPortfolioP3", "driver": drivers[-1],
        "feature_rows_compared": compared, "numeric_columns_compared": 9, "auckland_procedure_contacts": len(contacts),
        "primary_keys": primary, "trusted_foreign_keys": foreign, "row_counts": row_counts,
        "memory_strategy": "Empty-table nonclustered keys, 500-row committed inserts, 500-customer verification batches; no server settings changed"})
