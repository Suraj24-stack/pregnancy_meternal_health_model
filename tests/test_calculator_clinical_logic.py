"""Unit tests for the Enhanced Direct Physiological Risk Calculator clinical engine."""

import unittest

from ui.clinical_logic import (
    build_calculator_response,
    classify_clinical_risk,
    validate_calculator_inputs,
)
from ui.components import build_structured_card_html


def _base_inputs(**overrides) -> dict:
    data = {
        "age": 29,
        "sys_bp": 116,
        "dia_bp": 74,
        "blood_glucose": 5.0,
        "glucose_type": "Fasting",
        "heart_rate": 78,
        "body_temp": 98.6,
        "bmi": 24.0,
        "pregnancy_stage": "Second Trimester (13–27 wks)",
        "gestational_age_weeks": 22,
        "emergency_symptoms": [],
        "monitoring_symptoms": [],
        "clinical_history": [],
    }
    data.update(overrides)
    return data


class TestCalculatorClinicalLogic(unittest.TestCase):
    def test_empty_inputs_return_insufficient_never_normal(self):
        inputs = _base_inputs(sys_bp=None, dia_bp=None, blood_glucose=None, age=None, heart_rate=None, body_temp=None, bmi=None)
        structured, _ = build_calculator_response(inputs)
        self.assertEqual(structured["priority"], "insufficient")
        self.assertTrue(structured["is_insufficient"])
        self.assertFalse(structured["is_emergency"])

    def test_missing_glucose_returns_insufficient(self):
        inputs = _base_inputs(blood_glucose=None)
        res = classify_clinical_risk(inputs)
        self.assertEqual(res["priority"], "insufficient")
        self.assertIn("Blood Glucose", res["missing_core"])

    def test_emergency_symptom_overrides_missing_vitals_and_low_risk_ml(self):
        inputs = _base_inputs(
            sys_bp=None,
            dia_bp=None,
            blood_glucose=None,
            emergency_symptoms=["vaginal_bleeding"],
        )
        fake_ml = {"prediction": "Low Risk", "class_probabilities": {"High Risk (1)": 0.05}}
        structured, _ = build_calculator_response(inputs, api_result=fake_ml)
        self.assertEqual(structured["priority"], "emergency")
        self.assertTrue(structured["is_emergency"])
        self.assertIsNotNone(structured["emergency_message"])

    def test_severe_bp_triggers_emergency_overriding_low_ml(self):
        inputs = _base_inputs(sys_bp=164, dia_bp=112)
        fake_ml = {"prediction": "Low Risk", "class_probabilities": {"High Risk (1)": 0.10}}
        res = classify_clinical_risk(inputs, api_result=fake_ml)
        self.assertEqual(res["priority"], "emergency")
        self.assertTrue(res["is_emergency"])

    def test_high_bp_with_gestational_age_context(self):
        inputs = _base_inputs(sys_bp=144, dia_bp=92, gestational_age_weeks=28, pregnancy_stage="Third Trimester (28–40+ wks)")
        structured, _ = build_calculator_response(inputs)
        self.assertEqual(structured["priority"], "high")
        bp_assess = next(v for v in structured["vital_assessments"] if v["label"] == "Blood Pressure")
        self.assertIn("28 weeks", bp_assess["interpretation"])
        self.assertIn("preeclampsia", bp_assess["interpretation"].lower())

    def test_context_specific_glucose_thresholds(self):
        # 5.8 mmol/L: HIGH if Fasting (>= 5.3), NORMAL if 1-Hour Post-Meal (< 7.8), MODERATE if Unknown
        fasting = classify_clinical_risk(_base_inputs(blood_glucose=5.8, glucose_type="Fasting"))
        post_meal = classify_clinical_risk(_base_inputs(blood_glucose=5.8, glucose_type="1-Hour Post-Meal"))
        unknown = classify_clinical_risk(_base_inputs(blood_glucose=5.8, glucose_type="Not specified / Unknown"))

        self.assertEqual(fasting["priority"], "high")
        self.assertEqual(post_meal["priority"], "normal")
        self.assertEqual(unknown["priority"], "moderate")

    def test_moderate_priority_borderline_bp(self):
        res = classify_clinical_risk(_base_inputs(sys_bp=128, dia_bp=84))
        self.assertEqual(res["priority"], "moderate")

    def test_low_priority_age_or_history_with_normal_vitals(self):
        res = classify_clinical_risk(_base_inputs(age=36, clinical_history=["prev_complications"]))
        self.assertEqual(res["priority"], "low")

    def test_normal_priority_all_normal_no_modifiers(self):
        res = classify_clinical_risk(_base_inputs())
        self.assertEqual(res["priority"], "normal")

    def test_validation_rejects_sbp_le_dbp_and_partial_bp(self):
        ok1, errs1 = validate_calculator_inputs(_base_inputs(sys_bp=80, dia_bp=90))
        self.assertFalse(ok1)
        self.assertTrue(len(errs1) > 0)

        ok2, errs2 = validate_calculator_inputs(_base_inputs(sys_bp=120, dia_bp=None))
        self.assertFalse(ok2)
        self.assertTrue(len(errs2) > 0)

    def test_all_ten_required_output_sections_and_html_render(self):
        for prio_inputs in [
            _base_inputs(),
            _base_inputs(age=37),
            _base_inputs(sys_bp=130, dia_bp=84),
            _base_inputs(sys_bp=146, dia_bp=94),
            _base_inputs(emergency_symptoms=["severe_headache"]),
            _base_inputs(sys_bp=None, dia_bp=None, blood_glucose=None),
        ]:
            structured, plain = build_calculator_response(prio_inputs)
            self.assertTrue(structured["priority"])
            self.assertTrue(structured["summary"])
            self.assertTrue(structured["vital_assessments"])
            self.assertIsInstance(structured["identified_risk_factors"], list)
            self.assertTrue(structured["recommended_actions"])
            self.assertTrue(structured["precautions"])
            self.assertTrue(structured["warning_signs"])
            self.assertTrue(structured["consultation_timeframe"])
            self.assertTrue(structured["clinical_references"])
            self.assertIn("Medical Disclaimer", structured["uncertainty_note"])
            self.assertTrue(len(plain) > 100)

            rendered_html = build_structured_card_html(structured)
            self.assertIn("Individual Vital Assessment", rendered_html)
            self.assertIn("Recommended Consultation Timeframe", rendered_html)
            self.assertIn("Clinical References", rendered_html)


if __name__ == "__main__":
    unittest.main()
