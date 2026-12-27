"""Data loading, physiological range validation, deduplication, and conflict resolution without pre-split leakage."""

from __future__ import annotations

from dataclasses import dataclass, asdict
import numpy as np
import pandas as pd

DF1_RAW_FEATURES = [
    "Age",
    "SystolicBP",
    "DiastolicBP",
    "BS",
    "Body Temp",
    "BMI",
    "Previous Complications",
    "Preexisting Diabetes",
    "Gestational Diabetes",
    "Mental Health",
    "HeartRate",
]

DF1_BINARY_COLS = [
    "Previous Complications",
    "Preexisting Diabetes",
    "Gestational Diabetes",
    "Mental Health",
]

DF1_NUMERIC_COLS = [
    "Age",
    "SystolicBP",
    "DiastolicBP",
    "BS",
    "Body Temp",
    "BMI",
    "HeartRate",
]

DF2_RAW_FEATURES = [
    "Age",
    "SystolicBP",
    "DiastolicBP",
    "BS",
    "Body Temp",
    "HeartRate",
]

SHARED_VITALS = ["Age", "SystolicBP", "DiastolicBP", "BS", "Body Temp", "HeartRate"]


@dataclass
class DatasetAudit:
    name: str
    raw_rows: int
    missing_target_dropped: int
    invalid_values_nulled: dict[str, int]
    exact_duplicates_removed: int
    conflicting_feature_groups: int
    conflicting_rows_affected: int
    final_rows: int
    class_distribution: dict[int, int]

    def to_dict(self) -> dict:
        return asdict(self)


def load_and_clean_df1(path: str = "Dataset - Updated.csv") -> tuple[pd.DataFrame, pd.Series, DatasetAudit]:
    """
    Load and clean primary dataset (DF1) WITHOUT imputing missing values.
    Imputation is deferred to the sklearn Pipeline to prevent train/test leakage.
    """
    raw = pd.read_csv(path)
    raw_rows = len(raw)

    df = raw.rename(
        columns={
            "Systolic BP": "SystolicBP",
            "Diastolic": "DiastolicBP",
            "Heart Rate": "HeartRate",
            "Risk Level": "RiskLevel",
        }
    ).copy()

    before_target_drop = len(df)
    df = df.dropna(subset=["RiskLevel"]).copy()
    missing_target_dropped = before_target_drop - len(df)

    df["RiskLevel"] = df["RiskLevel"].astype(str).str.strip().str.lower()
    risk_map = {"low risk": 0, "low": 0, "high risk": 1, "high": 1}
    df["RiskLevel_Encoded"] = df["RiskLevel"].map(risk_map)
    df = df.dropna(subset=["RiskLevel_Encoded"]).copy()
    df["RiskLevel_Encoded"] = df["RiskLevel_Encoded"].astype(int)

    # Convert physiologically impossible values to NaN for in-pipeline imputation
    invalid_nulled: dict[str, int] = {}
    bmi_invalid = df["BMI"].notna() & (df["BMI"] <= 0)
    if bmi_invalid.any():
        invalid_nulled["BMI<=0"] = int(bmi_invalid.sum())
        df.loc[bmi_invalid, "BMI"] = np.nan

    hr_invalid = df["HeartRate"].notna() & (df["HeartRate"] < 30)
    if hr_invalid.any():
        invalid_nulled["HeartRate<30"] = int(hr_invalid.sum())
        df.loc[hr_invalid, "HeartRate"] = np.nan

    # Deduplicate exact rows on raw features + target
    dedup_cols = DF1_RAW_FEATURES + ["RiskLevel_Encoded"]
    before_dedup = len(df)
    df = df.drop_duplicates(subset=dedup_cols).reset_index(drop=True)
    exact_dups_removed = before_dedup - len(df)

    # Check for conflicting labels on identical feature vectors
    grouped = df.groupby(DF1_RAW_FEATURES, dropna=False)["RiskLevel_Encoded"].nunique()
    conflict_groups = int((grouped > 1).sum())
    conflicting_rows_affected = 0
    if conflict_groups > 0:
        conflict_keys = grouped[grouped > 1].index
        mask = df.set_index(DF1_RAW_FEATURES).index.isin(conflict_keys)
        conflicting_rows_affected = int(mask.sum())
        df = df.loc[~mask].reset_index(drop=True)

    X = df[DF1_RAW_FEATURES].copy()
    y = df["RiskLevel_Encoded"].copy()
    class_dist = {int(k): int(v) for k, v in y.value_counts().sort_index().items()}

    audit = DatasetAudit(
        name="Dataset - Updated.csv",
        raw_rows=raw_rows,
        missing_target_dropped=missing_target_dropped,
        invalid_values_nulled=invalid_nulled,
        exact_duplicates_removed=exact_dups_removed,
        conflicting_feature_groups=conflict_groups,
        conflicting_rows_affected=conflicting_rows_affected,
        final_rows=len(df),
        class_distribution=class_dist,
    )
    return X, y, audit


def load_and_clean_df2(
    path: str = "Maternal Health Risk Data Set.csv",
    conflict_strategy: str = "drop",
) -> tuple[pd.DataFrame, pd.Series, DatasetAudit]:
    """
    Load and clean fallback dataset (DF2) WITHOUT imputing missing values.
    conflict_strategy:
      - 'drop': remove all rows belonging to feature combinations with conflicting labels (default).
      - 'majority': keep majority-vote label per conflicting feature vector (for sensitivity analysis).
    """
    raw = pd.read_csv(path)
    raw_rows = len(raw)

    df2 = raw.rename(columns={"BodyTemp": "Body Temp"}).copy()
    df2["RiskLevel"] = df2["RiskLevel"].astype(str).str.strip().str.lower()
    risk_map = {"low risk": 0, "low": 0, "mid risk": 1, "mid": 1, "high risk": 2, "high": 2}
    df2["RiskLevel_Encoded"] = df2["RiskLevel"].map(risk_map)
    df2 = df2.dropna(subset=["RiskLevel_Encoded"]).copy()
    df2["RiskLevel_Encoded"] = df2["RiskLevel_Encoded"].astype(int)

    invalid_nulled: dict[str, int] = {}
    hr_invalid = df2["HeartRate"].notna() & (df2["HeartRate"] < 30)
    if hr_invalid.any():
        invalid_nulled["HeartRate<30"] = int(hr_invalid.sum())
        df2.loc[hr_invalid, "HeartRate"] = np.nan

    before_dedup = len(df2)
    df2 = df2.drop_duplicates(subset=DF2_RAW_FEATURES + ["RiskLevel_Encoded"]).reset_index(drop=True)
    exact_dups_removed = before_dedup - len(df2)

    grouped = df2.groupby(DF2_RAW_FEATURES, dropna=False)["RiskLevel_Encoded"].nunique()
    conflict_groups = int((grouped > 1).sum())
    conflicting_rows_affected = 0

    if conflict_groups > 0:
        conflict_keys = grouped[grouped > 1].index
        mask = df2.set_index(DF2_RAW_FEATURES).index.isin(conflict_keys)
        conflicting_rows_affected = int(mask.sum())
        if conflict_strategy == "drop":
            df2 = df2.loc[~mask].reset_index(drop=True)
        elif conflict_strategy == "majority":
            df2 = (
                df2.groupby(DF2_RAW_FEATURES, dropna=False, as_index=False)["RiskLevel_Encoded"]
                .agg(lambda s: int(s.mode().iloc[0]))
            )
        else:
            raise ValueError(f"Unsupported conflict_strategy: {conflict_strategy}")

    X2 = df2[DF2_RAW_FEATURES].copy()
    y2 = df2["RiskLevel_Encoded"].copy()
    class_dist = {int(k): int(v) for k, v in y2.value_counts().sort_index().items()}

    audit = DatasetAudit(
        name=f"Maternal Health Risk Data Set.csv ({conflict_strategy})",
        raw_rows=raw_rows,
        missing_target_dropped=0,
        invalid_values_nulled=invalid_nulled,
        exact_duplicates_removed=exact_dups_removed,
        conflicting_feature_groups=conflict_groups,
        conflicting_rows_affected=conflicting_rows_affected,
        final_rows=len(df2),
        class_distribution=class_dist,
    )
    return X2, y2, audit


def compute_cross_dataset_overlap(X1: pd.DataFrame, X2: pd.DataFrame) -> dict:
    """Measure exact 6-vital-feature overlap between DF1 and DF2."""
    u1 = X1[SHARED_VITALS].dropna().astype(float).drop_duplicates()
    u2 = X2[SHARED_VITALS].dropna().astype(float).drop_duplicates()
    merged = pd.merge(u1, u2, on=SHARED_VITALS, how="inner")
    return {
        "df1_unique_6vitals": int(len(u1)),
        "df2_unique_6vitals": int(len(u2)),
        "exact_overlap_rows": int(len(merged)),
    }
