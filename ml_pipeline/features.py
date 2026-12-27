"""Consistent clinical feature engineering shared across training, FastAPI, and Streamlit."""

from __future__ import annotations

import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin

DF1_HISTORY_COLS = [
    "Previous Complications",
    "Preexisting Diabetes",
    "Gestational Diabetes",
    "Mental Health",
]

DF1_RAW_VITALS_COLS = [
    "Age",
    "SystolicBP",
    "DiastolicBP",
    "BS",
    "Body Temp",
    "BMI",
    "HeartRate",
]


def compute_engineered_features(data: dict, dataset_type: str = "df1") -> dict:
    """
    Deterministically compute derived clinical features from raw physiological vitals
    and optional medical history flags. Single source of truth for training and inference.
    """
    age = float(data["Age"])
    sys_bp = float(data["SystolicBP"])
    dia_bp = float(data["DiastolicBP"])
    bs = float(data["BS"])
    hr = float(data.get("HeartRate", 76.0))

    map_val = dia_bp + ((sys_bp - dia_bp) / 3.0)
    pp_val = sys_bp - dia_bp
    high_bs_flag = int(bs >= 7.8)
    high_risk_age = int((age >= 35.0) or (age <= 18.0))

    out = dict(data)
    out["MAP"] = round(map_val, 4)
    out["PulsePressure"] = round(pp_val, 4)
    out["High_BS_Flag"] = high_bs_flag
    out["High_Risk_Age"] = high_risk_age

    if dataset_type == "df1":
        prev_comp = float(data.get("Previous Complications", 0.0) or 0.0)
        pre_diab = float(data.get("Preexisting Diabetes", 0.0) or 0.0)
        gest_diab = float(data.get("Gestational Diabetes", 0.0) or 0.0)

        out["Metabolic_Risk_Score"] = float(high_bs_flag + pre_diab + gest_diab)
        out["Hypertension_Risk"] = float(int((sys_bp >= 140.0) or (dia_bp >= 90.0)) + prev_comp)
    elif dataset_type == "df2":
        out["BP_HeartRate_Ratio"] = round(sys_bp / (hr + 1e-5), 6)
    else:
        raise ValueError(f"Unsupported dataset_type: {dataset_type}")

    return out


def engineer_df1_dataframe(df_in: pd.DataFrame, feature_mode: str = "full") -> pd.DataFrame:
    """
    Pure, non-mutating feature engineering for DF1.
    feature_mode:
      - 'raw': 7 raw vitals only (no medical history, no engineered features)
      - 'engineered_no_metabolic': 7 raw vitals + MAP, PulsePressure, High_BS_Flag, High_Risk_Age
      - 'engineered': 7 raw vitals + MAP, PulsePressure, High_BS_Flag, High_Risk_Age, Hypertension_Risk (vitals-only), Metabolic_Risk_Score (BS-only)
      - 'full_no_metabolic': all 11 raw features + engineered features EXCEPT Metabolic_Risk_Score
      - 'full': all 11 raw features + all 6 engineered features (17 columns total)
    """
    df = df_in.copy()

    if feature_mode == "raw":
        return df[DF1_RAW_VITALS_COLS].copy()

    df["MAP"] = df["DiastolicBP"] + ((df["SystolicBP"] - df["DiastolicBP"]) / 3.0)
    df["PulsePressure"] = df["SystolicBP"] - df["DiastolicBP"]
    df["High_BS_Flag"] = (df["BS"] >= 7.8).astype(int)
    df["High_Risk_Age"] = ((df["Age"] >= 35) | (df["Age"] <= 18)).astype(int)

    if feature_mode == "engineered_vitals":
        df["Hypertension_Risk"] = ((df["SystolicBP"] >= 140) | (df["DiastolicBP"] >= 90)).astype(float)
        cols = DF1_RAW_VITALS_COLS + ["MAP", "PulsePressure", "High_BS_Flag", "High_Risk_Age", "Hypertension_Risk"]
        return df[cols].copy()

    # Full history-aware engineered features
    prev_comp = df["Previous Complications"].fillna(0.0) if "Previous Complications" in df.columns else 0.0
    pre_diab = df["Preexisting Diabetes"].fillna(0.0) if "Preexisting Diabetes" in df.columns else 0.0
    gest_diab = df["Gestational Diabetes"].fillna(0.0) if "Gestational Diabetes" in df.columns else 0.0

    df["Hypertension_Risk"] = ((df["SystolicBP"] >= 140) | (df["DiastolicBP"] >= 90)).astype(float) + prev_comp
    df["Metabolic_Risk_Score"] = df["High_BS_Flag"].astype(float) + pre_diab + gest_diab

    if feature_mode == "full_no_metabolic":
        cols = DF1_RAW_VITALS_COLS + DF1_HISTORY_COLS + [
            "MAP",
            "PulsePressure",
            "High_BS_Flag",
            "High_Risk_Age",
            "Hypertension_Risk",
        ]
        return df[cols].copy()

    if feature_mode == "full":
        cols = DF1_RAW_VITALS_COLS + DF1_HISTORY_COLS + [
            "MAP",
            "PulsePressure",
            "High_BS_Flag",
            "High_Risk_Age",
            "Metabolic_Risk_Score",
            "Hypertension_Risk",
        ]
        return df[cols].copy()

    raise ValueError(f"Unsupported feature_mode for DF1: {feature_mode}")


def engineer_df2_dataframe(df2_in: pd.DataFrame, feature_mode: str = "full") -> pd.DataFrame:
    """
    Pure, non-mutating feature engineering for DF2 (Fallback Dataset).
    Fixes the original notebook bug where MAP and PulsePressure were written to `df` instead of `df2`.
    """
    df2 = df2_in.copy()
    if feature_mode == "raw":
        return df2[["Age", "SystolicBP", "DiastolicBP", "BS", "Body Temp", "HeartRate"]].copy()

    df2["MAP"] = df2["DiastolicBP"] + ((df2["SystolicBP"] - df2["DiastolicBP"]) / 3.0)
    df2["PulsePressure"] = df2["SystolicBP"] - df2["DiastolicBP"]
    df2["High_BS_Flag"] = (df2["BS"] >= 7.8).astype(int)
    df2["High_Risk_Age"] = ((df2["Age"] >= 35) | (df2["Age"] <= 18)).astype(int)
    df2["BP_HeartRate_Ratio"] = df2["SystolicBP"] / (df2["HeartRate"] + 1e-5)

    cols = [
        "Age",
        "SystolicBP",
        "DiastolicBP",
        "BS",
        "Body Temp",
        "HeartRate",
        "MAP",
        "PulsePressure",
        "High_BS_Flag",
        "High_Risk_Age",
        "BP_HeartRate_Ratio",
    ]
    return df2[cols].copy()


class ClinicalFeatureEngineer(BaseEstimator, TransformerMixin):
    """Scikit-learn transformer that performs deterministic clinical feature engineering inside a Pipeline."""

    def __init__(self, dataset_type: str = "df1", feature_mode: str = "full"):
        self.dataset_type = dataset_type
        self.feature_mode = feature_mode

    def fit(self, X: pd.DataFrame, y=None):
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        if self.dataset_type == "df1":
            return engineer_df1_dataframe(X, feature_mode=self.feature_mode)
        if self.dataset_type == "df2":
            return engineer_df2_dataframe(X, feature_mode=self.feature_mode)
        raise ValueError(f"Unsupported dataset_type: {self.dataset_type}")
