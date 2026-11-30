"""Regression checks for leakage, grain, policy safety and report contracts."""
import json
import shutil
import joblib
import numpy as np
import pandas as pd
import pytest
from jsonschema import Draft7Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT7
from src.data import FEATURES, NUMERIC, features, market_context
from src.modelling import batch_score, calibrated_probability, select_contacts, split_frames
from src.pbir_validation import validate_report_package
from src.utils import ROOT, config, sha256
from src.warehouse import KEYS, RELATIONSHIPS, read_frame


@pytest.fixture(scope="module")
def full():
    needed = set(FEATURES) | {"customer_key", "snapshot_date", "available_date", "churn_60d", "label_mature"}
    return pd.read_csv(ROOT / "data/processed/features.csv", usecols=list(needed),
                       parse_dates=["snapshot_date", "available_date"])


@pytest.fixture(scope="module")
def frames():
    # Grain and referential-integrity checks need every row, but only key columns.
    required = {name: set(keys) for name, keys in KEYS.items()}
    for fact, key, dim, target in RELATIONSHIPS:
        required[fact].add(key)
        required[dim].add(target)
    return {name: pd.read_csv(ROOT / f"data/processed/{name}.csv", usecols=list(columns))
            for name, columns in required.items()}


@pytest.mark.parametrize("name", list(KEYS))
def test_star_grains(name, frames):
    assert not frames[name].duplicated(KEYS[name]).any()
    assert frames[name][KEYS[name]].notna().all().all()


def test_foreign_keys(frames):
    for fact, key, dim, target in RELATIONSHIPS:
        assert frames[fact][key].isin(frames[dim][target]).all()


def test_point_in_time_and_maturity(full):
    assert full.available_date.le(full.snapshot_date).all()
    mature = full.snapshot_date + pd.Timedelta(days=60) <= pd.Timestamp(config()["outcomes_observed_through"])
    assert full.churn_60d.notna().equals(mature)
    assert not set(FEATURES) & {"customer_key", "churn_date", "churn_60d", "notice_date", "known_switch_notice", "eligible", "snapshot_date"}


def test_future_bills_do_not_change_past_features():
    c = pd.read_csv(ROOT / "data/raw/customers.csv", parse_dates=["join_date"]).head(50)
    m = read_frame("stg_monthly", ["period_end", "available_date"])
    m = m.loc[m.customer_key.isin(c.customer_key)].copy()
    o = pd.read_csv(ROOT / "data/raw/outcomes.csv", parse_dates=["churn_date", "notice_date"])
    o = o.loc[o.customer_key.isin(c.customer_key)]
    a = features(c, m, o, persist=False)
    m.loc[m.period_end >= "2025-05-31", "bill_cents_incl_gst"] *= 50
    b = features(c, m, o, persist=False)
    pd.testing.assert_frame_equal(a.loc[a.snapshot_date <= "2025-05-31", FEATURES], b.loc[b.snapshot_date <= "2025-05-31", FEATURES])


def test_split_gaps_and_same_customer_scope(full):
    b = split_frames(full)
    for earlier, later in [("train", "calibration"), ("calibration", "policy"), ("policy", "test")]:
        assert b[earlier].snapshot_date.max() + pd.Timedelta(days=60) < b[later].snapshot_date.min()
    assert set(b["test"].customer_key).issubset(set(b["train"].customer_key))
    assert b["current"].churn_60d.isna().all()


def test_frozen_training_transform(full):
    pack = joblib.load(ROOT / "models/churn_v1.joblib")
    train = split_frames(full)["train"]
    np.testing.assert_allclose(pack["pipeline"]["prepare"].named_transformers_["numeric"]["impute"].statistics_, train[NUMERIC].median().to_numpy(), atol=1e-8)


def test_contacts_eligibility_value_and_cooldown():
    for name in ["current_scores", "test_policy"]:
        f = read_frame(name, ["snapshot_date"])
        chosen = f.loc[f.selected.eq(1)].sort_values(["customer_key", "snapshot_date"])
        assert chosen.eligible.eq(1).all() and chosen.known_switch_notice.eq(0).all()
        assert chosen.expected_value_nzd.gt(json.loads((ROOT / "reports/model_results.json").read_text())["policy_cutoff_nzd"]).all()
        assert chosen.groupby("snapshot_date").size().le(config()["contact_capacity"]).all()
        assert chosen.groupby("customer_key").snapshot_date.diff().dropna().dt.days.gt(60).all()


def test_policy_ties_and_exclusions():
    f = pd.DataFrame({"customer_key": [3, 2, 1, 1], "snapshot_date": pd.to_datetime(["2026-07-31"] * 3 + ["2026-08-31"]),
        "eligible": [0, 1, 1, 1], "monthly_margin_nzd": [100] * 4, "churn_60d": [1] * 4})
    out = select_contacts(f, np.array([.5] * 4), 0)
    assert out.selected.to_list() == [0, 1, 1, 0]
    assert select_contacts(f, np.array([.001] * 4), 0).selected.sum() == 0


def test_scoring_round_trip_and_bad_contract(tmp_path):
    f = read_frame("current_scores", ["snapshot_date"])
    input_file, output_file = tmp_path / "input.csv", tmp_path / "output.csv"
    f.drop(columns=["churn_60d"]).to_csv(input_file, index=False)
    batch_score(str(input_file), str(output_file))
    got = pd.read_csv(output_file)
    np.testing.assert_allclose(got.churn_probability, f.churn_probability, atol=1e-9)
    assert got.selected.equals(f.selected)
    f.drop(columns=["bill_mean_3m"]).to_csv(input_file, index=False)
    with pytest.raises(ValueError, match="Missing contract"):
        batch_score(str(input_file), str(output_file))
    pd.concat([f, f.head(1)]).to_csv(input_file, index=False)
    with pytest.raises(ValueError, match="Duplicate"):
        batch_score(str(input_file), str(output_file))


def test_model_manifest_and_probabilities(full):
    path = ROOT / "models/churn_v1.joblib"
    manifest = json.loads((ROOT / "models/model_manifest.json").read_text())
    assert sha256(path) == manifest["artifact_sha256"]
    p = calibrated_probability(joblib.load(path), full.tail(1000))
    assert np.isfinite(p).all() and (p >= 0).all() and (p <= 1).all()


def test_source_independent_and_rounded_rate():
    f = market_context()
    assert len(f) == 274
    np.testing.assert_allclose(f.switches / f.average_icps, f.switch_rate, atol=.0000501, rtol=0)
    assert f.rolling_12m_switch_rate.isna().sum() == 11


def test_known_cleaning_counts():
    q = json.loads((ROOT / "reports/data_quality.json").read_text())
    assert q["quarantined_rows"] == 18 and q["exact_duplicates_removed"] == 37
    assert q["raw_monthly_rows"] - 55 == q["clean_monthly_rows"]


def test_sql_reconciliation_evidence():
    q = json.loads((ROOT / "reports/duckdb_verification.json").read_text())
    assert q["status"] == "PASS" and q["feature_rows_compared"] == len(read_frame("fact_snapshot"))


def test_microsoft_schemas():
    schemas = json.loads((ROOT / "tests/schemas/microsoft_pbir_schemas.json").read_text())
    registry = Registry().with_resources((url, Resource.from_contents(s, default_specification=DRAFT7)) for url, s in schemas.items())
    count = 0
    for path in (ROOT / "powerbi").rglob("*"):
        if path.suffix in [".json", ".pbip", ".pbir", ".pbism"] and ".pbi" not in path.parts:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and "$schema" in data:
                errors = list(Draft7Validator(schemas[data["$schema"]], registry=registry).iter_errors(data))
                assert not errors, str(path) + ": " + "; ".join(e.message for e in errors)
                count += 1
    assert count >= 40


def test_pbir_loader_regression(tmp_path):
    path = ROOT / "powerbi/NZEnergyChurn.Report"
    actual = validate_report_package(path)
    assert len(actual["pages"]) == 6 and len(actual["visible_pages"]) == 4
    target = tmp_path / "Report"
    shutil.copytree(path, target, ignore=shutil.ignore_patterns(".pbi"))
    file = target / "definition/version.json"
    data = json.loads(file.read_text())
    data["version"] = "4.0.0"
    file.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="Unsupported"):
        validate_report_package(target)


def test_model_references_and_security():
    model = json.loads((ROOT / "powerbi/NZEnergyChurn.SemanticModel/model.bim").read_text(encoding="utf-8"))["model"]
    columns = {t["name"]: {c["name"] for c in t["columns"]} | {m["name"] for m in t.get("measures", [])} for t in model["tables"]}
    permissions = {p["name"]: p["filterExpression"] for p in model["roles"][0]["tablePermissions"]}
    assert "USERPRINCIPALNAME()" in permissions["DimRegion"]
    for fact in ["FactMetric", "FactCalibration", "FactMonitoring", "FactShap"]:
        assert permissions[fact] == "FALSE()"
    for rel in model["relationships"]:
        assert rel["fromColumn"] in columns[rel["fromTable"]] and rel["toColumn"] in columns[rel["toTable"]]
        assert rel["crossFilteringBehavior"] == "oneDirection"
    for page in (ROOT / "powerbi/NZEnergyChurn.Report/definition/pages").iterdir():
        if not page.is_dir():
            continue
        orders = []
        for path in page.rglob("visual.json"):
            data = json.loads(path.read_text(encoding="utf-8"))
            orders.append(data["position"]["tabOrder"])
            assert data["visual"]["visualContainerObjects"]["general"][0]["properties"]["altText"]
            for role in data["visual"]["query"]["queryState"].values():
                for projection in role["projections"]:
                    item = next(iter(projection["field"].values()))
                    assert item["Property"] in columns[item["Expression"]["SourceRef"]["Entity"]]
        assert len(orders) == len(set(orders))
