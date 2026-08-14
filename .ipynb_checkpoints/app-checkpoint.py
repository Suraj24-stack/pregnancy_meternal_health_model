
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
import joblib
import pandas as pd
import numpy as np

app = FastAPI(title="Maternal Health Risk Prediction API", version="1.0.0")

# Load model artifact at server startup
pipeline = joblib.load("final_tuned_pregnancy_pipeline.joblib")

class PatientVitals(BaseModel):
    Age: float
    SystolicBP: float
    DiastolicBP: float
    BS: float
    Body_Temp: Optional[float] = 98.0
    BMI: Optional[float] = 24.0
    HeartRate: Optional[float] = 75.0
    Previous_Complications: Optional[float] = 0.0
    Preexisting_Diabetes: Optional[float] = 0.0
    Gestational_Diabetes: Optional[float] = 0.0
    Mental_Health: Optional[float] = 0.0
    MAP: Optional[float] = 90.0
    PulsePressure: Optional[float] = 40.0
    High_BS_Flag: Optional[int] = 0
    High_Risk_Age: Optional[int] = 0
    Metabolic_Risk_Score: Optional[float] = 0.0
    Hypertension_Risk: Optional[float] = 0.0

@app.post("/predict")
def predict_risk(vitals: PatientVitals):
    try:
        input_data = pd.DataFrame([vitals.dict()])
        # Rename keys to match training column format if needed
        input_data.columns = [c.replace('_', ' ') for c in input_data.columns]

        pred = int(pipeline.predict(input_data)[0])
        probas = pipeline.predict_proba(input_data)[0]

        return {
            "prediction": "High Risk" if pred == 1 else "Low Risk",
            "confidence": round(float(probas[pred]) * 100, 2),
            "probabilities": {
                "low_risk": round(float(probas[0]), 4),
                "high_risk": round(float(probas[1]), 4)
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
def health_check():
    return {"status": "online", "model": "GradientBoosting_Tuned_v1"}
