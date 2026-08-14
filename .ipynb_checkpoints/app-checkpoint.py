import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import Optional

app = FastAPI(
    title="Maternal Health Risk Prediction API",
    description="Production API for real-time maternal physiological risk assessment.",
    version="1.0.0"
)

# 1. Load the tuned production pipeline
MODEL_PATH = "final_tuned_pregnancy_pipeline.joblib"
pipeline = joblib.load(MODEL_PATH)

# 2. Define the Pydantic Schema with exact feature mappings
class PatientVitals(BaseModel):
    Age: float = Field(..., example=32.0)
    SystolicBP: float = Field(..., example=140.0)
    DiastolicBP: float = Field(..., example=90.0)
    BS: float = Field(..., example=9.5)
    Body_Temp: Optional[float] = Field(98.6, alias="Body Temp", example=98.6)
    BMI: Optional[float] = Field(28.4, example=28.4)
    Previous_Complications: Optional[float] = Field(0.0, alias="Previous Complications", example=1.0)
    Preexisting_Diabetes: Optional[float] = Field(0.0, alias="Preexisting Diabetes", example=0.0)
    Gestational_Diabetes: Optional[float] = Field(0.0, alias="Gestational Diabetes", example=1.0)
    Mental_Health: Optional[float] = Field(0.0, alias="Mental Health", example=0.0)
    HeartRate: Optional[float] = Field(82.0, example=82.0)
    MAP: Optional[float] = Field(106.6, example=106.6)
    PulsePressure: Optional[float] = Field(50.0, example=50.0)
    High_BS_Flag: Optional[int] = Field(1, example=1)
    High_Risk_Age: Optional[int] = Field(1, example=1)
    Metabolic_Risk_Score: Optional[float] = Field(2.0, example=2.0)
    Hypertension_Risk: Optional[float] = Field(1.0, example=1.0)

    class Config:
        populate_by_name = True

@app.get("/")
def root():
    return {
        "status": "online",
        "service": "Maternal Health Risk Prediction Microservice",
        "docs_url": "/docs"
    }

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "model_loaded": MODEL_PATH,
        "pipeline_stage": "Production"
    }

@app.post("/predict")
def predict_risk(vitals: PatientVitals):
    try:
        # Dump using actual dataset column aliases
        data_dict = vitals.model_dump(by_alias=True)
        input_df = pd.DataFrame([data_dict])
        
        # Predict using the loaded pipeline
        pred = int(pipeline.predict(input_df)[0])
        probas = pipeline.predict_proba(input_df)[0]
        
        risk_label = "High Risk" if pred == 1 else "Low Risk"
        confidence = round(float(probas[pred]) * 100, 2)
        
        # Clinical Guidance
        if risk_label == "High Risk":
            guidance = "Elevated maternal risk detected. Immediate clinical assessment and obstetric consultation recommended."
        else:
            guidance = "Vitals are within expected ranges. Continue standard antenatal care routine."

        return {
            "prediction": risk_label,
            "predicted_class": pred,
            "confidence_pct": confidence,
            "class_probabilities": {
                "Low Risk (0)": round(float(probas[0]), 4),
                "High Risk (1)": round(float(probas[1]), 4)
            },
            "clinical_guidance": guidance
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))