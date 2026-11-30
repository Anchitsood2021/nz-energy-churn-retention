"""Seeded fictional histories, auditable cleaning and point-in-time features."""
from __future__ import annotations

import io
import json
import logging
import numpy as np
import pandas as pd
from scipy.special import expit
from src.utils import ROOT, REGIONS, config, save_frame, sha256, write_json

NUMERIC = ["tenure_months", "contract_months_remaining", "bill_mean_3m", "kwh_mean_3m", "late_days_max_3m",
           "complaints_3m", "logins_mean_3m", "bill_change", "missing_meter_3m"]
CATEGORICAL = ["plan_type", "payment_method", "region_name"]
FEATURES = NUMERIC + CATEGORICAL


def generate() -> None:
    """Simulate a closed cohort; random future events are not deterministic labels.

    Persistent unobserved dissatisfaction affects observed service behaviour and
    next-month hazards. It is deliberately never exported as a modelling feature.
    Prices, margins and effects are illustrative, not estimates of NZ retailers.
    """
    c = config()
    rng = np.random.default_rng(c["seed"])
    n = c["customers"]
    ids = np.arange(1, n + 1)
    weights = np.array([.04, .34, .10, .07, .01, .035, .025, .045, .10, .012, .012, .012, .008, .12, .047, .024])
    regions = rng.choice(np.arange(1, 17), n, p=weights / weights.sum())
    joins = pd.Timestamp("2024-07-31") - pd.to_timedelta(rng.integers(30, 1500, n), unit="D")
    plans = rng.choice(["Fixed", "Flexible"], n, p=[.6, .4])
    payments = rng.choice(["Direct debit", "Manual"], n, p=[.72, .28])
    consent = (rng.random(n) < .88).astype(int)
    margin = np.round(rng.uniform(50, 110, n), 2)
    customers = pd.DataFrame({"customer_key": ids, "region_key": regions, "join_date": joins,
        "plan_type": plans, "payment_method": payments, "marketing_consent": consent, "monthly_margin_nzd": margin})
    save_frame("customers", customers, "raw")
    latent = rng.normal(0, 1, n)
    base_kwh = rng.lognormal(np.log(470), .32, n)
    state = latent.copy()
    churn = np.full(n, np.datetime64("NaT"), dtype="datetime64[ns]")
    history = []
    cutoff = pd.Timestamp(c["outcomes_observed_through"])
    for period in pd.date_range(c["history_start"], cutoff, freq="ME"):
        alive = np.isnat(churn) | (churn > period.to_datetime64())
        ix = np.flatnonzero(alive)
        state = .82 * state + .18 * latent + rng.normal(0, .4, n)
        winter = 1 + .28 * np.cos(2 * np.pi * (period.month - 7) / 12)
        price = .27 + .025 * (period >= pd.Timestamp("2025-04-01")) + .02 * (period >= pd.Timestamp("2026-04-01"))
        kwh = np.maximum(40, base_kwh * winter * rng.lognormal(0, .08, n))
        complaints = rng.poisson(np.exp(-1.15 + .70 * state))
        late = np.where(rng.random(n) < expit(-1.6 + 1.0 * state + .6 * (payments == "Manual")), rng.integers(1, 36, n), 0)
        logins = rng.poisson(np.exp(1.2 - .4 * state))
        missing = rng.random(n) < .012
        bill = np.rint((kwh * price + 35) * 1.15 * 100).astype(int)
        history.append(pd.DataFrame({"customer_key": ids[ix], "period_end": period, "available_date": period + pd.Timedelta(days=5),
            "kwh": np.where(missing[ix], np.nan, np.round(kwh[ix], 2)), "bill_cents_incl_gst": bill[ix],
            "late_days": late[ix], "complaints": complaints[ix], "logins": logins[ix], "missing_meter": missing[ix].astype(int)}))
        next_end = period + pd.offsets.MonthEnd(1)
        if next_end > cutoff or next_end < pd.Timestamp(c["snapshot_start"]):
            continue
        tenure = (period - joins).days / 30.4375
        renewal = ((12 - np.floor(tenure).astype(int) % 12) <= 2) & (plans == "Fixed")
        hazard = expit(-4.25 + .9 * state + .22 * complaints + .035 * late + .40 * renewal + .28 * (plans == "Flexible"))
        switch = alive & (rng.random(n) < hazard)
        event_days = rng.integers(1, next_end.day + 1, n)
        dates = period + pd.to_timedelta(event_days, unit="D")
        churn[switch] = dates.to_numpy()[switch]
    monthly = pd.concat(history, ignore_index=True)
    # Known, deterministic defects exercise real cleaning paths.
    duplicates = monthly.iloc[:37].copy()
    invalid = monthly.iloc[50:61].copy()
    invalid.loc[:, "kwh"] = -10.0
    orphan = monthly.iloc[70:77].copy()
    orphan.loc[:, "customer_key"] = n + 99
    save_frame("monthly", pd.concat([monthly, duplicates, invalid, orphan], ignore_index=True), "raw")
    events = pd.DataFrame({"customer_key": ids[~np.isnat(churn)], "churn_date": churn[~np.isnat(churn)]})
    events["notice_date"] = events.churn_date - pd.Timedelta(days=10)
    save_frame("outcomes", events, "raw")
    write_json(ROOT / "reports/generation.json", {"seed": c["seed"], "customers": n, "clean_monthly_rows": len(monthly),
        "injected_duplicates": 37, "injected_negative_kwh": 11, "injected_orphans": 7, "events": len(events),
        "synthetic": True, "outcomes_observed_through": c["outcomes_observed_through"]})


def clean() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Quarantine invalid rows before deduplication; retain unknown meter values."""
    customers = pd.read_csv(ROOT / "data/raw/customers.csv", parse_dates=["join_date"])
    monthly = pd.read_csv(ROOT / "data/raw/monthly.csv", parse_dates=["period_end", "available_date"])
    outcomes = pd.read_csv(ROOT / "data/raw/outcomes.csv", parse_dates=["churn_date", "notice_date"])
    bad = (monthly.kwh < 0) | ~monthly.customer_key.isin(customers.customer_key)
    quarantine = monthly.loc[bad].copy()
    quarantine["reason"] = np.where(quarantine.kwh < 0, "negative_kwh", "unknown_customer")
    save_frame("quarantine", quarantine)
    valid = monthly.loc[~bad].copy()
    duplicate_count = int(valid.duplicated().sum())
    valid = valid.drop_duplicates().sort_values(["customer_key", "period_end"]).reset_index(drop=True)
    if valid.duplicated(["customer_key", "period_end"]).any():
        raise ValueError("Conflicting customer-period rows: must resolve, not silently deduplicate")
    assert valid.available_date.eq(valid.period_end + pd.Timedelta(days=5)).all()
    month_index = valid.period_end.dt.to_period("M").astype(int)
    assert month_index.groupby(valid.customer_key).diff().dropna().eq(1).all(), "Missing billing months require calendar-aware windows"
    assert customers.customer_key.is_unique and outcomes.customer_key.is_unique
    write_json(ROOT / "reports/data_quality.json", {"status": "PASS", "raw_monthly_rows": len(monthly), "clean_monthly_rows": len(valid),
        "quarantined_rows": len(quarantine), "exact_duplicates_removed": duplicate_count,
        "unknown_kwh_retained": int(valid.kwh.isna().sum()), "conflicting_keys": 0,
        "treatment": "Quarantine invalid/orphan rows; remove exact duplicates; retain missing kWh, impute inside training pipeline."})
    save_frame("stg_monthly", valid)
    return customers, valid, outcomes


def features(customers: pd.DataFrame, monthly: pd.DataFrame, outcomes: pd.DataFrame, persist: bool = True) -> pd.DataFrame:
    """Build prior-three-month aggregates then join only the latest available period.

    At month end, that month's bill is unavailable until day five next month.
    The maximum source timestamp is exported to make this rule testable.
    """
    c = config()
    m = monthly.sort_values(["customer_key", "period_end"]).copy()
    g = m.groupby("customer_key", sort=False)
    m["bill_nzd"] = m.bill_cents_incl_gst / 100
    for dest, source, agg in [("bill_mean_3m", "bill_nzd", "mean"), ("kwh_mean_3m", "kwh", "mean"),
        ("late_days_max_3m", "late_days", "max"), ("complaints_3m", "complaints", "sum"),
        ("logins_mean_3m", "logins", "mean"), ("missing_meter_3m", "missing_meter", "sum")]:
        m[dest] = getattr(g[source].rolling(3, min_periods=1), agg)().reset_index(level=0, drop=True)
    previous = g.bill_nzd.shift(1)
    m["bill_change"] = m.bill_nzd / previous - 1
    m["snapshot_date"] = m.period_end + pd.offsets.MonthEnd(1)
    f = m.loc[m.snapshot_date.between(c["snapshot_start"], c["snapshot_end"]),
        ["customer_key", "snapshot_date", "period_end", "available_date"] + NUMERIC[2:]].copy()
    f = f.merge(customers, on="customer_key", validate="many_to_one").merge(outcomes, on="customer_key", how="left", validate="many_to_one")
    f = f.loc[f.churn_date.isna() | (f.churn_date > f.snapshot_date)].copy()
    f["tenure_months"] = np.floor((f.snapshot_date - f.join_date).dt.days / 30.4375).astype(int)
    f["contract_months_remaining"] = np.where(f.plan_type.eq("Fixed"), 12 - f.tenure_months % 12, 0)
    f["region_name"] = f.region_key.map(dict(enumerate(REGIONS, 1)))
    f["label_mature"] = (f.snapshot_date + pd.Timedelta(days=c["horizon_days"]) <= pd.Timestamp(c["outcomes_observed_through"])).astype(int)
    f["churn_60d"] = np.where(f.label_mature.eq(1), (f.churn_date <= f.snapshot_date + pd.Timedelta(days=c["horizon_days"])).astype(int), np.nan)
    f["known_switch_notice"] = (f.notice_date <= f.snapshot_date).astype(int)
    f["eligible"] = (f.marketing_consent.eq(1) & f.known_switch_notice.eq(0)).astype(int)
    f["tenure_band"] = pd.cut(f.tenure_months, bins=[-1, 12, 36, 999], labels=["0-12 months", "13-36 months", "37+ months"]).astype(str)
    f["date_key"] = f.snapshot_date.dt.strftime("%Y%m%d").astype(int)
    f = f.sort_values(["snapshot_date", "customer_key"]).reset_index(drop=True)
    f["snapshot_key"] = np.arange(1, len(f) + 1)
    assert (f.available_date <= f.snapshot_date).all()
    assert not f.duplicated(["customer_key", "snapshot_date"]).any()
    if persist:
        save_frame("features", f)
        save_frame("features_sample", f.head(200), "sample")
    logging.info("Built %s customer snapshots; %s mature labels", f"{len(f):,}", f"{int(f.label_mature.sum()):,}")
    return f


def market_context() -> pd.DataFrame:
    """Read the pinned EA CSV, preserving incomplete rolling-year observations."""
    source = json.loads((ROOT / "config/sources.json").read_text(encoding="utf-8"))[0]
    path = ROOT / "data/source_switching.csv"
    assert sha256(path) == source["sha256"], "Source changed; explicit acquisition/review required"
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    start = next(i for i, line in enumerate(lines) if "Month start" in line and "Average ICPs" in line)
    raw = pd.read_csv(io.StringIO("\n".join(lines[start:])))
    dates = pd.to_datetime(raw["Month end"], dayfirst=True)
    out = pd.DataFrame({"date_key": dates.dt.strftime("%Y%m%d").astype(int), "date": dates,
        "average_icps": raw["Average ICPs"], "switches": raw["Switches"],
        "switch_rate": raw["Switch rate (%)"] / 100, "rolling_12m_switches": raw["Switches (12 months rolling)"],
        "rolling_12m_switch_rate": raw["Switch rate (% 12 months rolling)"] / 100})
    assert out.date_key.is_unique and len(out) == source["rows"]
    return out.sort_values("date_key").reset_index(drop=True)
