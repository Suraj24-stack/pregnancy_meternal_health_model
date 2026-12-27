"""Unit tests for leakage-free ML pipeline, dataset cleaning, and feature engineering parity."""

import unittest
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.model_selection import train_test_split

from ml_pipeline.data_cleaning import (
    compute_cross_dataset_overlap,
    load_and_clean_df1,
    load_and_clean_df2,
)
from ml_pipeline.features import compute_engineered_features, engineer_df2_dataframe
from ml_pipeline.train_eval import build_training_pipeline


class TestMLPipeline(unittest.TestCase):
    def test_df1_cleaning_defers_imputation_and_nulls_invalid_bmi(self):
        X1, y1, audit1 = load_and_clean_df1("Dataset - Updated.csv")
        self.assertEqual(audit1.missing_target_dropped, 18)
        self.assertEqual(audit1.invalid_values_nulled.get("BMI<=0"), 1)
        # Missing values remain NaN before pipeline split (no pre-split imputation leakage)
        self.assertGreater(int(X1.isna().sum().sum()), 0)
        self.assertEqual(set(y1.unique()), {0, 1})

    def test_df2_cleaning_deduplicates_and_resolves_conflicts(self):
        X2, y2, audit2 = load_and_clean_df2("Maternal Health Risk Data Set.csv", conflict_strategy="drop")
        self.assertEqual(audit2.exact_duplicates_removed, 562)
        self.assertEqual(audit2.conflicting_feature_groups, 35)
        self.assertEqual(audit2.invalid_values_nulled.get("HeartRate<30"), 2)
        self.assertGreater(len(X2), 300)
        self.assertEqual(set(y2.unique()), {0, 1, 2})

    def test_df2_feature_engineering_adds_map_and_pulse_pressure(self):
        X2, _, _ = load_and_clean_df2("Maternal Health Risk Data Set.csv", conflict_strategy="drop")
        X2_eng = engineer_df2_dataframe(X2.fillna(X2.median()))
        self.assertIn("MAP", X2_eng.columns)
        self.assertIn("PulsePressure", X2_eng.columns)
        self.assertIn("BP_HeartRate_Ratio", X2_eng.columns)
        expected_pp = X2_eng.iloc[0]["SystolicBP"] - X2_eng.iloc[0]["DiastolicBP"]
        self.assertAlmostEqual(float(X2_eng.iloc[0]["PulsePressure"]), float(expected_pp), places=4)

    def test_cross_dataset_overlap_detected(self):
        X1, _, _ = load_and_clean_df1("Dataset - Updated.csv")
        X2, _, _ = load_and_clean_df2("Maternal Health Risk Data Set.csv", conflict_strategy="drop")
        overlap = compute_cross_dataset_overlap(X1, X2)
        self.assertGreater(overlap["exact_overlap_rows"], 100)

    def test_pipeline_fits_raw_with_nans_and_predicts(self):
        X1, y1, _ = load_and_clean_df1("Dataset - Updated.csv")
        X_tr, X_te, y_tr, _ = train_test_split(X1, y1, test_size=0.2, random_state=42, stratify=y1)
        pipe = build_training_pipeline(
            GradientBoostingClassifier(n_estimators=20, random_state=42),
            dataset_type="df1",
            feature_mode="full",
        )
        pipe.fit(X_tr, y_tr)
        preds = pipe.predict(X_te.iloc[:5])
        self.assertEqual(len(preds), 5)

    def test_compute_engineered_features_age_and_htn_parity(self):
        young_patient = {
            "Age": 17.0,
            "SystolicBP": 145.0,
            "DiastolicBP": 95.0,
            "BS": 8.0,
            "Previous Complications": 1.0,
            "Preexisting Diabetes": 0.0,
            "Gestational Diabetes": 1.0,
        }
        eng = compute_engineered_features(young_patient, dataset_type="df1")
        self.assertEqual(eng["High_Risk_Age"], 1)
        self.assertEqual(eng["High_BS_Flag"], 1)
        self.assertEqual(eng["Metabolic_Risk_Score"], 2.0)
        self.assertEqual(eng["Hypertension_Risk"], 2.0)


if __name__ == "__main__":
    unittest.main()
