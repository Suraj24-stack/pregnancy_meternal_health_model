"""Integration tests for FastAPI /predict schema validation and server-side feature computation."""

import unittest
from fastapi.testclient import TestClient

from app import app


class TestFastAPIContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.client = TestClient(app)

    def test_health_endpoint(self):
        resp = self.client.get("/health")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "healthy")

    def test_predict_computes_derived_features_from_raw_inputs(self):
        payload = {
            "Age": 26.0,
            "SystolicBP": 115.0,
            "DiastolicBP": 75.0,
            "BS": 5.8,
        }
        resp = self.client.post("/predict", json=payload)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        derived = data["derived_features"]
        # Must NOT use old hardcoded defaults (MAP=106.6, High_BS_Flag=1, High_Risk_Age=1)
        self.assertAlmostEqual(derived["MAP"], 88.33, places=2)
        self.assertEqual(derived["PulsePressure"], 40.0)
        self.assertEqual(derived["High_BS_Flag"], 0)
        self.assertEqual(derived["High_Risk_Age"], 0)
        self.assertEqual(derived["Metabolic_Risk_Score"], 0.0)
        self.assertEqual(derived["Hypertension_Risk"], 0.0)

    def test_predict_rejects_systolic_le_diastolic(self):
        bad_payload = {
            "Age": 28.0,
            "SystolicBP": 80.0,
            "DiastolicBP": 90.0,
            "BS": 6.0,
        }
        resp = self.client.post("/predict", json=bad_payload)
        self.assertEqual(resp.status_code, 422)

    def test_predict_accepts_explicit_null_for_optional_vitals(self):
        payload = {
            "Age": 28.0,
            "SystolicBP": 120.0,
            "DiastolicBP": 80.0,
            "BS": 6.0,
            "Body Temp": None,
            "BMI": None,
            "HeartRate": None,
        }
        resp = self.client.post("/predict", json=payload)
        self.assertEqual(resp.status_code, 200)

    def test_predict_rejects_out_of_range_vitals(self):
        bad_payload = {
            "Age": 28.0,
            "SystolicBP": 120.0,
            "DiastolicBP": 80.0,
            "BS": 6.0,
            "BMI": 0.0,
        }
        resp = self.client.post("/predict", json=bad_payload)
        self.assertEqual(resp.status_code, 422)


if __name__ == "__main__":
    unittest.main()
