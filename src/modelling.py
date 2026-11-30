"""Purged temporal selection, disjoint calibration, policy freezing and evaluation."""
from __future__ import annotations

import json
import logging
import platform
from typing import Any
import joblib
import numpy as np
import pandas as pd
import sklearn
from scipy.special import logit
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from threadpoolctl import threadpool_limits
from src.data import CATEGORICAL, FEATURES, NUMERIC
from src.utils import ROOT, config, save_frame, sha256, write_json


def model(kind: str, setting: float) -> Pipeline:
    """Fit transformations only inside a model's training fold."""
    numeric = Pipeline([("impute", SimpleImputer(strategy="median", add_indicator=True)), ("scale", StandardScaler())])
    categorical = Pipeline([("impute", SimpleImputer(strategy="most_frequent")),
        ("encode", OneHotEncoder(handle_unknown="ignore", sparse_output=False))])
    prep = ColumnTransformer([("numeric", numeric, NUMERIC), ("category", categorical, CATEGORICAL)])
    estimator = LogisticRegression(C=setting, class_weight="balanced", max_iter=350, random_state=config()["seed"]) if kind == "logistic" else HistGradientBoostingClassifier(
        max_iter=120, learning_rate=.07, max_leaf_nodes=int(setting), min_samples_leaf=60, l2_regularization=2,
        early_stopping=False, random_state=config()["seed"])
    return Pipeline([("prepare", prep), ("estimate", estimator)])


def split_frames(f: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Purge at least 60 days between fitting, calibration, policy and test blocks."""
    c = config()
    mature = f.loc[f.label_mature.eq(1)]
    result = {"train": mature.loc[mature.snapshot_date <= c["train_end"]].copy()}
    for name in ["calibration", "policy", "test"]:
        result[name] = mature.loc[mature.snapshot_date.between(c[name + "_start"], c[name + "_end"])].copy()
    for a, b in zip(["train", "calibration", "policy"], ["calibration", "policy", "test"]):
        if result[a].snapshot_date.max() + pd.Timedelta(days=c["horizon_days"]) >= result[b].snapshot_date.min():
            raise ValueError(f"Overlapping label windows: {a}/{b}")
    for name, frame in result.items():
        assert len(frame) and frame.churn_60d.notna().all(), name
    result["current"] = f.loc[f.snapshot_date.eq(pd.Timestamp(c["snapshot_end"]))].copy()
    return result


def calibrated_probability(pack: dict[str, Any], frame: pd.DataFrame) -> np.ndarray:
    """Apply the frozen sigmoid calibrator to raw model probabilities."""
    raw = pack["pipeline"].predict_proba(frame[FEATURES])[:, 1]
    logits = logit(np.clip(raw, 1e-7, 1 - 1e-7)).reshape(-1, 1)
    return pack["calibrator"].predict_proba(logits)[:, 1]


def metrics(y: np.ndarray, p: np.ndarray, weights: np.ndarray | None = None) -> dict[str, float]:
    """Report threshold-free discrimination and probability quality."""
    return {"average_precision": float(average_precision_score(y, p, sample_weight=weights)),
        "roc_auc": float(roc_auc_score(y, p, sample_weight=weights)),
        "brier": float(brier_score_loss(y, p, sample_weight=weights)),
        "prevalence": float(np.average(y, weights=weights))}


def select_contacts(frame: pd.DataFrame, p: np.ndarray, cutoff: float, save_probability: float | None = None) -> pd.DataFrame:
    """Rank eligible rows each month; costs apply to every selected contact.

    Expected incremental value is an assumption-based scenario, not measured
    treatment effect. A negative expected-value customer is never selected.
    """
    c = config()
    rate = c["assumed_save_probability"] if save_probability is None else save_probability
    out = frame.copy()
    out["churn_probability"] = p
    out["expected_value_nzd"] = p * rate * out.monthly_margin_nzd * c["margin_horizon_months"] - c["offer_cost_nzd"] - c["contact_cost_nzd"]
    out["selected"] = 0
    candidates = out.loc[out.eligible.eq(1) & out.expected_value_nzd.gt(max(cutoff, 0))].sort_values(
        ["snapshot_date", "expected_value_nzd", "customer_key"], ascending=[True, False, True])
    last_contact: dict[int, pd.Timestamp] = {}
    for date, group in candidates.groupby("snapshot_date", sort=True):
        available = [i for i, key in zip(group.index, group.customer_key)
            if key not in last_contact or (date - last_contact[key]).days > c["horizon_days"]]
        chosen = available[:c["contact_capacity"]]
        out.loc[chosen, "selected"] = 1
        last_contact.update({int(out.loc[i, "customer_key"]): date for i in chosen})
    out["scenario_realised_value_nzd"] = out.selected * (out.churn_60d * rate * out.monthly_margin_nzd * c["margin_horizon_months"] - c["offer_cost_nzd"] - c["contact_cost_nzd"])
    return out


def capacity_metrics(frame: pd.DataFrame, p: np.ndarray) -> dict[str, float | int]:
    """Evaluate a fixed top-K eligible risk ranking separately from profit policy."""
    temp = frame.assign(p=p).loc[frame.eligible.eq(1)].sort_values(["snapshot_date", "p", "customer_key"], ascending=[True, False, True])
    top = temp.groupby("snapshot_date", sort=False).head(config()["contact_capacity"])
    prevalence = float(temp.churn_60d.mean())
    return {"capacity_contacts": len(top), "precision_at_capacity": float(top.churn_60d.mean()),
        "recall_at_capacity": float(top.churn_60d.sum() / temp.churn_60d.sum()),
        "lift_at_capacity": float(top.churn_60d.mean() / prevalence)}


def fit_evaluate(f: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict, dict]:
    """Freeze all decisions before reporting untouched July/August test metrics."""
    c = config()
    blocks = split_frames(f)
    train, calibration, policy, test = [blocks[k] for k in ["train", "calibration", "policy", "test"]]
    trials = []
    with threadpool_limits(limits=2):
        for kind, settings in [("logistic", [.1, 1.0]), ("tree", [15, 31])]:
            for setting in settings:
                fold_scores = []
                for fold in c["cv_folds"]:
                    a = train.loc[train.snapshot_date <= fold["train_end"]]
                    b = train.loc[train.snapshot_date.between(fold["validation_start"], fold["validation_end"])]
                    assert a.snapshot_date.max() + pd.Timedelta(days=c["horizon_days"]) < b.snapshot_date.min()
                    fitted = model(kind, setting).fit(a[FEATURES], a.churn_60d.astype(int))
                    fold_scores.append(float(average_precision_score(b.churn_60d, fitted.predict_proba(b[FEATURES])[:, 1])))
                trials.append({"model": kind, "setting": setting, "fold_average_precision": fold_scores, "mean_average_precision": float(np.mean(fold_scores))})
                logging.info("Purged CV %s %s: AP %.4f", kind, setting, np.mean(fold_scores))
        choices = {k: max([t for t in trials if t["model"] == k], key=lambda t: t["mean_average_precision"]) for k in ["logistic", "tree"]}
        champion = max(choices, key=lambda k: choices[k]["mean_average_precision"])
        packs = {}
        for kind, choice in choices.items():
            pipe = model(kind, choice["setting"]).fit(train[FEATURES], train.churn_60d.astype(int))
            raw = pipe.predict_proba(calibration[FEATURES])[:, 1]
            calibrator = LogisticRegression(C=1e6, max_iter=300, random_state=c["seed"]).fit(
                logit(np.clip(raw, 1e-7, 1 - 1e-7)).reshape(-1, 1), calibration.churn_60d.astype(int))
            packs[kind] = {"pipeline": pipe, "calibrator": calibrator, "model": kind, "features": FEATURES}
        frozen = packs[champion]
        policy_probability = calibrated_probability(frozen, policy)
        policy_trials = []
        for cutoff in [0.0, 5.0, 10.0, 20.0, 40.0]:
            selected = select_contacts(policy, policy_probability, cutoff)
            policy_trials.append({"cutoff_nzd": cutoff, "contacts": int(selected.selected.sum()),
                "assumption_based_validation_value_nzd": float(selected.scenario_realised_value_nzd.sum())})
        best = max(policy_trials, key=lambda r: (r["assumption_based_validation_value_nzd"], -r["cutoff_nzd"]))
        frozen["policy_cutoff_nzd"] = best["cutoff_nzd"]
        frozen["metadata"] = {"version": "1.0.0", "python": platform.python_version(), "sklearn": sklearn.__version__,
            "seed": c["seed"], "features": FEATURES, "training_end": c["train_end"], "label_horizon_days": c["horizon_days"],
            "selection": "two purged CV folds: highest mean average precision", "champion": champion,
            "calibration_end": c["calibration_end"], "policy_end": c["policy_end"],
            "training_input_sha256": sha256(ROOT / "data/processed/features.csv")}
        # Test access begins only after champion, calibration and policy are frozen.
        probabilities = {"prevalence": np.full(len(test), train.churn_60d.mean()), **{k: calibrated_probability(v, test) for k, v in packs.items()}}
        performance, predictions, bins = [], [], []
        for key, p in probabilities.items():
            rank_score = np.random.default_rng(c["seed"] + 2).random(len(test)) if key == "prevalence" else p
            result = {"model": key, **metrics(test.churn_60d.to_numpy(), p), **capacity_metrics(test, rank_score)}
            performance.append(result)
            pred = test[["snapshot_key", "customer_key", "region_key", "snapshot_date", "date_key", "churn_60d", "eligible"]].copy()
            pred["model"] = key
            pred["probability"] = p
            predictions.append(pred)
            for bucket, group in pred.groupby(pd.cut(p, np.linspace(0, 1, 11), include_lowest=True), observed=True):
                bins.append({"model": key, "bin": str(bucket), "count": len(group), "mean_predicted": float(group.probability.mean()), "observed_rate": float(group.churn_60d.mean())})
        ptest = probabilities[champion]
        policy_test = select_contacts(test, ptest, frozen["policy_cutoff_nzd"])
        current = select_contacts(blocks["current"], calibrated_probability(frozen, blocks["current"]), frozen["policy_cutoff_nzd"])
        current["risk_band"] = pd.cut(current.churn_probability, bins=[-1, .05, .15, 1], labels=["Low <=5%", "Medium >5-15%", "High >15%"], right=True).astype(str)
        # Resample whole customers, preserving their repeated monthly observations.
        rng = np.random.default_rng(c["seed"] + 1)
        unique, index = np.unique(test.customer_key.to_numpy(), return_inverse=True)
        boot = []
        for _ in range(c["bootstrap_repetitions"]):
            weights = np.bincount(rng.integers(0, len(unique), len(unique)), minlength=len(unique))[index]
            boot.append(metrics(test.churn_60d.to_numpy(), ptest, weights))
        intervals = {name: [float(v) for v in np.quantile([b[name] for b in boot], [.025, .975])] for name in boot[0]}
        group_rows = []
        test_scored = test.assign(p=ptest, selected=policy_test.selected)
        for attr in ["region_name", "tenure_band"]:
            for value, group in test_scored.groupby(attr):
                group_rows.append({"attribute": attr, "group": value, "rows": len(group), "customers": group.customer_key.nunique(),
                    "prevalence": float(group.churn_60d.mean()), "mean_probability": float(group.p.mean()),
                    "brier": float(brier_score_loss(group.churn_60d, group.p)), "selection_rate": float(group.selected.mean()),
                    "recall": float(group.loc[group.selected.eq(1), "churn_60d"].sum() / group.churn_60d.sum()) if group.churn_60d.sum() else None})
        sensitivity = []
        for rate in [.10, .25, .40]:
            scenario = select_contacts(blocks["current"], current.churn_probability.to_numpy(), frozen["policy_cutoff_nzd"], rate)
            sensitivity.append({"assumed_save_probability": rate, "contacts": int(scenario.selected.sum()),
                "expected_value_nzd": float(scenario.loc[scenario.selected.eq(1), "expected_value_nzd"].sum())})
        results = {"champion": champion, "cv_trials": trials, "policy_trials": policy_trials, "policy_cutoff_nzd": frozen["policy_cutoff_nzd"],
            "splits": {name: {"rows": len(b), "customers": int(b.customer_key.nunique()), "start": b.snapshot_date.min().date().isoformat(),
                "end": b.snapshot_date.max().date().isoformat(), "positive_labels": int(b.churn_60d.sum()) if name != "current" else None} for name, b in blocks.items()},
            "test_metrics": performance, "customer_cluster_bootstrap_95pct": intervals, "bootstrap_repetitions": c["bootstrap_repetitions"],
            "test_policy_contacts": int(policy_test.selected.sum()), "test_policy_scenario_value_nzd": float(policy_test.scenario_realised_value_nzd.sum()),
            "current_customers": len(current), "current_eligible": int(current.eligible.sum()), "current_selected": int(current.selected.sum()),
            "current_expected_value_nzd": float(current.loc[current.selected.eq(1), "expected_value_nzd"].sum()), "sensitivity": sensitivity,
            "capacity_baseline": "Prevalence probabilities with independently seeded random ranking for top-K only; seed + 2",
            "contact_policy": "No repeat contact within 60 days inside each simulated policy/test block. No real campaign has been run.",
            "value_caution": "Synthetic data and assumed treatment response. No causal uplift estimate or realised savings claim."}
        joblib.dump(frozen, ROOT / "models/churn_v1.joblib", compress=3)
        manifest = {**frozen["metadata"], "artifact_sha256": sha256(ROOT / "models/churn_v1.joblib"), "policy_cutoff_nzd": frozen["policy_cutoff_nzd"]}
        write_json(ROOT / "models/model_manifest.json", manifest)
        write_json(ROOT / "reports/model_results.json", results)
        save_frame("test_predictions", pd.concat(predictions, ignore_index=True))
        save_frame("model_metrics", pd.DataFrame(performance))
        save_frame("calibration", pd.DataFrame(bins))
        save_frame("segment_audit", pd.DataFrame(group_rows))
        save_frame("current_scores", current)
        save_frame("test_policy", policy_test)
        explain(frozen, train, current)
        monitor(train, blocks["current"])
    return current, pd.concat(predictions, ignore_index=True), results, frozen


def explain(pack: dict, train: pd.DataFrame, current: pd.DataFrame) -> None:
    """Explain raw model log-odds, not causal effects or calibrated probabilities."""
    import shap
    pipe = pack["pipeline"]
    prep, estimate = pipe["prepare"], pipe["estimate"]
    background = prep.transform(train.sample(min(100, len(train)), random_state=config()["seed"])[FEATURES])
    sample = current.sort_values(["selected", "expected_value_nzd", "customer_key"], ascending=[False, False, True]).head(config()["shap_sample"])
    x = prep.transform(sample[FEATURES])
    explainer = shap.TreeExplainer(estimate, data=background, model_output="raw", feature_perturbation="interventional") if pack["model"] == "tree" else shap.LinearExplainer(estimate, background)
    explanation = explainer(x)
    values = np.asarray(explanation.values)
    raw = estimate.decision_function(x)
    np.testing.assert_allclose(values.sum(axis=1) + explanation.base_values, raw, atol=1e-5)
    names = prep.get_feature_names_out()
    importance = pd.DataFrame({"feature": names, "mean_abs_shap_log_odds": np.abs(values).mean(axis=0)}).sort_values("mean_abs_shap_log_odds", ascending=False)
    save_frame("shap_importance", importance)
    rows = []
    for i, key in enumerate(sample.customer_key):
        ix = np.argsort(np.abs(values[i]))[-3:][::-1]
        rows.append({"customer_key": key, "reason_1": names[ix[0]], "reason_1_log_odds": values[i, ix[0]],
            "reason_2": names[ix[1]], "reason_2_log_odds": values[i, ix[1]], "reason_3": names[ix[2]], "reason_3_log_odds": values[i, ix[2]]})
    save_frame("score_reasons", pd.DataFrame(rows))
    write_json(ROOT / "reports/shap_verification.json", {"status": "PASS", "rows": len(sample), "features": len(names), "output": "raw model log-odds",
        "sampling": "Top 400 current candidates by selected flag then scenario expected value; not a population random sample",
        "max_additivity_error": float(np.max(np.abs(values.sum(axis=1) + explanation.base_values - raw)))})


def monitor(train: pd.DataFrame, current: pd.DataFrame) -> None:
    """Calculate fixed-training-bin PSI and missingness; alerts require review."""
    rows = []
    for feature in NUMERIC:
        edges = np.unique(np.quantile(train[feature].dropna(), np.linspace(0, 1, 11)))
        edges[0], edges[-1] = -np.inf, np.inf
        a = np.histogram(train[feature].dropna(), edges)[0].astype(float) + .5
        b = np.histogram(current[feature].dropna(), edges)[0].astype(float) + .5
        a, b = a / a.sum(), b / b.sum()
        psi = float(np.sum((b - a) * np.log(b / a)))
        rows.append({"feature": feature, "psi": psi, "train_missing_rate": float(train[feature].isna().mean()),
            "current_missing_rate": float(current[feature].isna().mean()), "alert": "Review" if psi >= .2 else "Within heuristic",
            "train_mean": float(train[feature].mean()), "current_mean": float(current[feature].mean())})
    save_frame("monitoring", pd.DataFrame(rows))


def batch_score(input_path: str, output_path: str) -> None:
    """Validate the portable scoring contract; load only this trusted local artefact."""
    from pathlib import Path
    manifest = json.loads((ROOT / "models/model_manifest.json").read_text(encoding="utf-8"))
    if sha256(ROOT / "models/churn_v1.joblib") != manifest["artifact_sha256"]:
        raise ValueError("Model artefact hash does not match manifest")
    if sklearn.__version__ != manifest["sklearn"]:
        raise ValueError("Use the pinned scikit-learn version to load this model")
    frame = pd.read_csv(input_path, parse_dates=["snapshot_date"])
    required = set(FEATURES + ["customer_key", "snapshot_date", "eligible", "monthly_margin_nzd"])
    if required - set(frame):
        raise ValueError(f"Missing contract fields: {sorted(required - set(frame))}")
    if frame.duplicated(["customer_key", "snapshot_date"]).any():
        raise ValueError("Duplicate customer/snapshot input")
    if not frame.eligible.isin([0, 1]).all() or not frame.monthly_margin_nzd.between(0, 1000).all():
        raise ValueError("Invalid eligibility or scenario margin")
    if len(frame.snapshot_date.unique()) != 1:
        raise ValueError("Batch scoring requires one as-of month")
    # No outcome column is needed or read to calculate probabilities or selection.
    frame["churn_60d"] = np.nan
    pack = joblib.load(ROOT / "models/churn_v1.joblib")
    with threadpool_limits(limits=2):
        output = select_contacts(frame, calibrated_probability(pack, frame), pack["policy_cutoff_nzd"])
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    output.to_csv(output_path, index=False, float_format="%.10f", lineterminator="\n")
