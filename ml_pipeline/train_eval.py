"""Leakage-free model selection, hyperparameter tuning, calibration, and pipeline export."""

from __future__ import annotations

import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV, StratifiedKFold, cross_validate, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

from ml_pipeline.data_cleaning import (
    DF1_BINARY_COLS,
    DF1_NUMERIC_COLS,
    DF2_RAW_FEATURES,
)
from ml_pipeline.features import ClinicalFeatureEngineer


def _get_candidate_algorithms() -> dict:
    algos = {
        "Random Forest": RandomForestClassifier(n_estimators=100, random_state=42),
        "Gradient Boosting": GradientBoostingClassifier(n_estimators=100, random_state=42),
        "Support Vector Machine": SVC(probability=True, random_state=42),
        "Logistic Regression": LogisticRegression(max_iter=1000, random_state=42),
    }
    try:
        from xgboost import XGBClassifier

        algos["XGBoost"] = XGBClassifier(
            n_estimators=100,
            learning_rate=0.1,
            random_state=42,
            eval_metric="logloss",
        )
    except ImportError:
        pass
    try:
        from lightgbm import LGBMClassifier

        algos["LightGBM"] = LGBMClassifier(n_estimators=100, random_state=42, verbose=-1)
    except ImportError:
        pass
    return algos


def build_training_pipeline(
    classifier,
    dataset_type: str = "df1",
    feature_mode: str = "full",
) -> Pipeline:
    """
    Build an end-to-end leakage-free Pipeline:
      raw_imputer (fit on train/fold only)
      -> ClinicalFeatureEngineer (deterministic feature construction)
      -> StandardScaler (fit on train/fold only)
      -> classifier
    """
    if dataset_type == "df1":
        if feature_mode in ("raw", "engineered_vitals"):
            num_cols = [c for c in DF1_NUMERIC_COLS]
            transformers = [("num", SimpleImputer(strategy="median"), num_cols)]
        else:
            transformers = [
                ("num", SimpleImputer(strategy="median"), DF1_NUMERIC_COLS),
                ("bin", SimpleImputer(strategy="most_frequent"), DF1_BINARY_COLS),
            ]
    elif dataset_type == "df2":
        transformers = [("num", SimpleImputer(strategy="median"), DF2_RAW_FEATURES)]
    else:
        raise ValueError(f"Unsupported dataset_type: {dataset_type}")

    raw_imputer = ColumnTransformer(
        transformers=transformers,
        remainder="drop",
        verbose_feature_names_out=False,
    )
    raw_imputer.set_output(transform="pandas")

    scaler = StandardScaler()
    scaler.set_output(transform="pandas")

    return Pipeline(
        steps=[
            ("raw_imputer", raw_imputer),
            ("feature_engineer", ClinicalFeatureEngineer(dataset_type=dataset_type, feature_mode=feature_mode)),
            ("scaler", scaler),
            ("classifier", classifier),
        ]
    )


def select_best_model_via_cv(
    X_train: pd.DataFrame,
    y_train: pd.Series,
    dataset_type: str = "df1",
    feature_mode: str = "full",
    n_splits: int = 5,
    random_state: int = 42,
) -> tuple[pd.DataFrame, str]:
    """
    Evaluate all candidate algorithms strictly on X_train/y_train using Stratified K-Fold CV.
    Test data (X_test, y_test) is NEVER touched during model selection.
    """
    skf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=random_state)
    is_binary = len(np.unique(y_train)) == 2
    scoring = {
        "accuracy": "accuracy",
        "precision_macro": "precision_macro",
        "recall_macro": "recall_macro",
        "f1_macro": "f1_macro",
        "f1_weighted": "f1_weighted",
        "roc_auc": "roc_auc" if is_binary else "roc_auc_ovr_weighted",
    }

    rows = []
    for name, clf in _get_candidate_algorithms().items():
        if name == "XGBoost" and not is_binary and hasattr(clf, "set_params"):
            clf.set_params(eval_metric="mlogloss")
        pipe = build_training_pipeline(clf, dataset_type=dataset_type, feature_mode=feature_mode)
        cv_res = cross_validate(pipe, X_train, y_train, cv=skf, scoring=scoring, n_jobs=-1)
        rows.append(
            {
                "Algorithm": name,
                "CV_Accuracy_Mean": float(np.mean(cv_res["test_accuracy"])),
                "CV_Accuracy_Std": float(np.std(cv_res["test_accuracy"])),
                "CV_Precision_Macro": float(np.mean(cv_res["test_precision_macro"])),
                "CV_Recall_Macro": float(np.mean(cv_res["test_recall_macro"])),
                "CV_F1_Macro_Mean": float(np.mean(cv_res["test_f1_macro"])),
                "CV_F1_Macro_Std": float(np.std(cv_res["test_f1_macro"])),
                "CV_F1_Weighted_Mean": float(np.mean(cv_res["test_f1_weighted"])),
                "CV_F1_Weighted_Std": float(np.std(cv_res["test_f1_weighted"])),
                "CV_ROC_AUC_Mean": float(np.mean(cv_res["test_roc_auc"])),
                "CV_ROC_AUC_Std": float(np.std(cv_res["test_roc_auc"])),
            }
        )

    df_res = pd.DataFrame(rows).sort_values(by=["CV_F1_Macro_Mean", "CV_ROC_AUC_Mean"], ascending=False).reset_index(drop=True)
    best_algo = str(df_res.iloc[0]["Algorithm"])
    return df_res, best_algo


def tune_pipeline_via_cv(
    X_train: pd.DataFrame,
    y_train: pd.Series,
    algo_name: str,
    dataset_type: str = "df1",
    feature_mode: str = "full",
    n_splits: int = 5,
    random_state: int = 42,
) -> tuple[Pipeline, dict, float]:
    """Tune the selected algorithm strictly using Stratified K-Fold CV on X_train."""
    algos = _get_candidate_algorithms()
    base_clf = algos[algo_name]
    base_pipe = build_training_pipeline(base_clf, dataset_type=dataset_type, feature_mode=feature_mode)

    param_grids = {
        "Gradient Boosting": {
            "classifier__n_estimators": [100, 150, 200],
            "classifier__learning_rate": [0.03, 0.05, 0.1],
            "classifier__max_depth": [3, 4, 5],
            "classifier__subsample": [0.8, 1.0],
        },
        "Random Forest": {
            "classifier__n_estimators": [100, 200, 300],
            "classifier__max_depth": [None, 6, 10],
            "classifier__min_samples_split": [2, 5],
        },
        "XGBoost": {
            "classifier__n_estimators": [100, 150, 200],
            "classifier__learning_rate": [0.03, 0.05, 0.1],
            "classifier__max_depth": [3, 4, 5],
        },
        "LightGBM": {
            "classifier__n_estimators": [100, 150, 200],
            "classifier__learning_rate": [0.03, 0.05, 0.1],
            "classifier__num_leaves": [15, 31],
        },
        "Logistic Regression": {
            "classifier__C": [0.1, 1.0, 10.0],
        },
        "Support Vector Machine": {
            "classifier__C": [0.5, 1.0, 5.0],
            "classifier__kernel": ["rbf", "linear"],
        },
    }

    skf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=random_state)
    grid = GridSearchCV(
        estimator=base_pipe,
        param_grid=param_grids.get(algo_name, {}),
        cv=skf,
        scoring="f1_macro",
        n_jobs=-1,
        refit=True,
    )
    grid.fit(X_train, y_train)
    return grid.best_estimator_, dict(grid.best_params_), float(grid.best_score_)


def train_and_export_production_pipeline(
    X1: pd.DataFrame,
    y1: pd.Series,
    export_path: str = "final_tuned_pregnancy_pipeline.joblib",
    calibrate: bool = False,
) -> dict:
    """
    Split DF1 cleanly (80/20 stratified), select & tune strictly on X_train via CV,
    optionally wrap in CalibratedClassifierCV, and export production pipeline.
    """
    X_train, X_test, y_train, y_test = train_test_split(
        X1, y1, test_size=0.2, random_state=42, stratify=y1
    )
    cv_table, best_algo = select_best_model_via_cv(X_train, y_train, dataset_type="df1", feature_mode="full")
    best_pipe, best_params, best_cv_f1 = tune_pipeline_via_cv(
        X_train, y_train, algo_name=best_algo, dataset_type="df1", feature_mode="full"
    )

    final_model = best_pipe
    if calibrate:
        cal = CalibratedClassifierCV(best_pipe, method="isotonic", cv=5)
        cal.fit(X_train, y_train)
        final_model = cal

    joblib.dump(final_model, export_path)
    return {
        "best_algorithm": best_algo,
        "best_params": best_params,
        "best_cv_f1_macro": best_cv_f1,
        "cv_leaderboard": cv_table.to_dict(orient="records"),
        "export_path": export_path,
        "splits": {
            "X_train": X_train,
            "X_test": X_test,
            "y_train": y_train,
            "y_test": y_test,
        },
        "pipeline": final_model,
    }
