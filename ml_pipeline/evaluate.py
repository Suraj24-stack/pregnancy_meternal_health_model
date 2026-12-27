"""Publication-grade ML evaluation: CV, feature ablation, calibration, latency, and held-out test metrics."""

from __future__ import annotations

import json
import os
import time
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV, calibration_curve
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import (
    accuracy_score,
    brier_score_loss,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold, cross_validate, train_test_split

from ml_pipeline.data_cleaning import (
    compute_cross_dataset_overlap,
    load_and_clean_df1,
    load_and_clean_df2,
)
from ml_pipeline.train_eval import (
    build_training_pipeline,
    select_best_model_via_cv,
    train_and_export_production_pipeline,
)


def compute_ece(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 10) -> float:
    """Compute Expected Calibration Error (ECE) for binary probabilities."""
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y_true)
    for i in range(n_bins):
        mask = (y_prob >= bins[i]) & (y_prob < bins[i + 1] if i < n_bins - 1 else y_prob <= bins[i + 1])
        if np.any(mask):
            acc = float(np.mean(y_true[mask]))
            conf = float(np.mean(y_prob[mask]))
            ece += (np.sum(mask) / n) * abs(acc - conf)
    return float(ece)


def run_feature_ablation(X_train: pd.DataFrame, y_train: pd.Series, n_splits: int = 5) -> list[dict]:
    """
    Evaluate feature sets under identical 5-fold stratified CV on X_train:
      1. raw: 7 raw vitals only
      2. engineered_vitals: 7 raw vitals + MAP, PulsePressure, High_BS_Flag, High_Risk_Age, Hypertension_Risk
      3. full_no_metabolic: all 11 raw features + engineered features WITHOUT Metabolic_Risk_Score
      4. full: all 11 raw features + all engineered features including Metabolic_Risk_Score
    """
    skf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=42)
    scoring = {
        "accuracy": "accuracy",
        "f1_macro": "f1_macro",
        "f1_weighted": "f1_weighted",
        "roc_auc": "roc_auc",
    }
    modes = ["raw", "engineered_vitals", "full_no_metabolic", "full"]
    ablation_rows = []
    for mode in modes:
        pipe = build_training_pipeline(
            GradientBoostingClassifier(n_estimators=100, random_state=42),
            dataset_type="df1",
            feature_mode=mode,
        )
        res = cross_validate(pipe, X_train, y_train, cv=skf, scoring=scoring, n_jobs=-1)
        ablation_rows.append(
            {
                "feature_mode": mode,
                "cv_accuracy_mean": round(float(np.mean(res["test_accuracy"])), 4),
                "cv_f1_macro_mean": round(float(np.mean(res["test_f1_macro"])), 4),
                "cv_f1_macro_std": round(float(np.std(res["test_f1_macro"])), 4),
                "cv_f1_weighted_mean": round(float(np.mean(res["test_f1_weighted"])), 4),
                "cv_roc_auc_mean": round(float(np.mean(res["test_roc_auc"])), 4),
            }
        )
    return ablation_rows


def benchmark_inference_latency(model, X_sample_df: pd.DataFrame, n_runs: int = 300) -> dict:
    """Measure single-sample and batch inference latency in milliseconds."""
    single = X_sample_df.iloc[[0]]
    # Warmup
    for _ in range(10):
        model.predict_proba(single)

    single_times = []
    for _ in range(n_runs):
        t0 = time.perf_counter()
        model.predict_proba(single)
        single_times.append((time.perf_counter() - t0) * 1000.0)

    batch_times = []
    for _ in range(50):
        t0 = time.perf_counter()
        model.predict_proba(X_sample_df)
        batch_times.append((time.perf_counter() - t0) * 1000.0)

    return {
        "single_sample_ms": {
            "mean": round(float(np.mean(single_times)), 3),
            "p50": round(float(np.percentile(single_times, 50)), 3),
            "p95": round(float(np.percentile(single_times, 95)), 3),
        },
        "batch_ms": {
            "batch_size": int(len(X_sample_df)),
            "mean": round(float(np.mean(batch_times)), 3),
            "p95": round(float(np.percentile(batch_times, 95)), 3),
        },
    }


def evaluate_held_out_test(model, X_test: pd.DataFrame, y_test: pd.Series) -> dict:
    """Evaluate locked final pipeline once on held-out test set."""
    y_pred = model.predict(X_test)
    y_proba = model.predict_proba(X_test)[:, 1]
    brier = brier_score_loss(y_test, y_proba)
    ece = compute_ece(y_test.to_numpy(), y_proba)
    frac_pos, mean_pred = calibration_curve(y_test, y_proba, n_bins=10, strategy="uniform")

    return {
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "precision_macro": round(float(precision_score(y_test, y_pred, average="macro", zero_division=0)), 4),
        "recall_macro": round(float(recall_score(y_test, y_pred, average="macro", zero_division=0)), 4),
        "f1_macro": round(float(f1_score(y_test, y_pred, average="macro")), 4),
        "f1_weighted": round(float(f1_score(y_test, y_pred, average="weighted")), 4),
        "roc_auc": round(float(roc_auc_score(y_test, y_proba)), 4),
        "brier_score": round(float(brier), 4),
        "ece": round(float(ece), 4),
        "calibration_curve": {
            "mean_predicted_prob": [round(float(x), 4) for x in mean_pred],
            "fraction_of_positives": [round(float(x), 4) for x in frac_pos],
        },
        "confusion_matrix": confusion_matrix(y_test, y_pred).tolist(),
        "classification_report": classification_report(y_test, y_pred, output_dict=True),
    }


def run_full_ml_evaluation(output_dir: str = "eval/results") -> dict:
    """Run complete audit, CV selection, ablation, calibration, latency, and test evaluation."""
    X1, y1, audit1 = load_and_clean_df1("Dataset - Updated.csv")
    X2_drop, y2_drop, audit2_drop = load_and_clean_df2("Maternal Health Risk Data Set.csv", conflict_strategy="drop")
    X2_maj, y2_maj, audit2_maj = load_and_clean_df2("Maternal Health Risk Data Set.csv", conflict_strategy="majority")
    overlap = compute_cross_dataset_overlap(X1, X2_drop)

    # Train/export DF1 production pipeline strictly via CV on X_train
    train_summary = train_and_export_production_pipeline(
        X1, y1, export_path="final_tuned_pregnancy_pipeline.joblib", calibrate=False
    )
    splits = train_summary["splits"]
    X_train, X_test, y_train, y_test = splits["X_train"], splits["X_test"], splits["y_train"], splits["y_test"]
    best_pipe = train_summary["pipeline"]

    # Ablation on X_train
    ablation = run_feature_ablation(X_train, y_train)

    # Calibration comparison (uncalibrated vs isotonic vs sigmoid) on held-out test
    uncal_test = evaluate_held_out_test(best_pipe, X_test, y_test)

    cal_iso = CalibratedClassifierCV(best_pipe, method="isotonic", cv=5)
    cal_iso.fit(X_train, y_train)
    iso_test = evaluate_held_out_test(cal_iso, X_test, y_test)

    cal_sig = CalibratedClassifierCV(best_pipe, method="sigmoid", cv=5)
    cal_sig.fit(X_train, y_train)
    sig_test = evaluate_held_out_test(cal_sig, X_test, y_test)

    # Latency benchmark
    latency = benchmark_inference_latency(best_pipe, X_test)

    # Fallback dataset (DF2) CV benchmark (both drop and majority-vote sensitivity)
    X2_tr, X2_te, y2_tr, y2_te = train_test_split(X2_drop, y2_drop, test_size=0.2, random_state=42, stratify=y2_drop)
    df2_cv_drop, df2_best_drop = select_best_model_via_cv(X2_tr, y2_tr, dataset_type="df2", feature_mode="full")

    X2m_tr, _, y2m_tr, _ = train_test_split(X2_maj, y2_maj, test_size=0.2, random_state=42, stratify=y2_maj)
    df2_cv_maj, df2_best_maj = select_best_model_via_cv(X2m_tr, y2m_tr, dataset_type="df2", feature_mode="full")

    report = {
        "dataset_audits": {
            "df1": audit1.to_dict(),
            "df2_drop_conflicts": audit2_drop.to_dict(),
            "df2_majority_conflicts": audit2_maj.to_dict(),
            "cross_dataset_overlap": overlap,
        },
        "df1_cv_leaderboard": train_summary["cv_leaderboard"],
        "df1_selected_model": {
            "algorithm": train_summary["best_algorithm"],
            "best_params": train_summary["best_params"],
            "best_cv_f1_macro": round(train_summary["best_cv_f1_macro"], 4),
        },
        "df1_feature_ablation_cv": ablation,
        "df1_held_out_test": {
            "uncalibrated": uncal_test,
            "calibrated_isotonic": iso_test,
            "calibrated_sigmoid": sig_test,
        },
        "inference_latency": latency,
        "df2_fallback_cv": {
            "conflict_drop_best": df2_best_drop,
            "conflict_drop_leaderboard": df2_cv_drop.to_dict(orient="records"),
            "conflict_majority_best": df2_best_maj,
            "conflict_majority_leaderboard": df2_cv_maj.to_dict(orient="records"),
        },
    }

    os.makedirs(output_dir, exist_ok=True)
    out_path = os.path.join(output_dir, "ml_evaluation_report.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    return report


if __name__ == "__main__":
    res = run_full_ml_evaluation()
    print("=== ML Evaluation Complete ===")
    print("DF1 Selected:", res["df1_selected_model"])
    print("DF1 Held-out Test (Uncalibrated):", {k: res["df1_held_out_test"]["uncalibrated"][k] for k in ["accuracy", "f1_macro", "f1_weighted", "roc_auc", "brier_score", "ece"]})
    print("DF1 Held-out Test (Isotonic):", {k: res["df1_held_out_test"]["calibrated_isotonic"][k] for k in ["accuracy", "f1_macro", "f1_weighted", "roc_auc", "brier_score", "ece"]})
    print("Latency:", res["inference_latency"])
