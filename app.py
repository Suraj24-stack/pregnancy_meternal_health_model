import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field, model_validator
from typing import Optional

from ml_pipeline.features import compute_engineered_features

app = FastAPI(
    title="Maternal Health Risk Prediction API",
    description="Production API for real-time maternal physiological risk assessment.",
    version="1.1.0",
)

# 1. Load the tuned production pipeline
MODEL_PATH = "final_tuned_pregnancy_pipeline.joblib"
pipeline = joblib.load(MODEL_PATH)


# 2. Pydantic schema with physiological validation & server-side feature computation
class PatientVitals(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    Age: float = Field(..., ge=12.0, le=60.0, examples=[32.0])
    SystolicBP: float = Field(..., ge=50.0, le=260.0, examples=[140.0])
    DiastolicBP: float = Field(..., ge=30.0, le=160.0, examples=[90.0])
    BS: float = Field(..., ge=1.0, le=40.0, examples=[9.5])
    Body_Temp: Optional[float] = Field(98.6, ge=93.0, le=107.0, alias="Body Temp", examples=[98.6])
    BMI: Optional[float] = Field(24.5, ge=12.0, le=70.0, examples=[28.4])
    Previous_Complications: Optional[float] = Field(0.0, ge=0.0, le=1.0, alias="Previous Complications", examples=[1.0])
    Preexisting_Diabetes: Optional[float] = Field(0.0, ge=0.0, le=1.0, alias="Preexisting Diabetes", examples=[0.0])
    Gestational_Diabetes: Optional[float] = Field(0.0, ge=0.0, le=1.0, alias="Gestational Diabetes", examples=[1.0])
    Mental_Health: Optional[float] = Field(0.0, ge=0.0, le=1.0, alias="Mental Health", examples=[0.0])
    HeartRate: Optional[float] = Field(76.0, ge=30.0, le=220.0, examples=[82.0])

    # Optional derived fields: if omitted (or stale), always recomputed from raw vitals
    MAP: Optional[float] = None
    PulsePressure: Optional[float] = None
    High_BS_Flag: Optional[int] = None
    High_Risk_Age: Optional[int] = None
    Metabolic_Risk_Score: Optional[float] = None
    Hypertension_Risk: Optional[float] = None

    @model_validator(mode="after")
    def validate_and_fill_optional_defaults(self) -> "PatientVitals":
        if self.SystolicBP <= self.DiastolicBP:
            raise ValueError("SystolicBP must be strictly greater than DiastolicBP.")
        if self.Body_Temp is None:
            self.Body_Temp = 98.6
        if self.BMI is None:
            self.BMI = 24.5
        if self.HeartRate is None:
            self.HeartRate = 76.0
        if self.Previous_Complications is None:
            self.Previous_Complications = 0.0
        if self.Preexisting_Diabetes is None:
            self.Preexisting_Diabetes = 0.0
        if self.Gestational_Diabetes is None:
            self.Gestational_Diabetes = 0.0
        if self.Mental_Health is None:
            self.Mental_Health = 0.0
        return self


@app.get("/")
def root():
    return {
        "status": "online",
        "service": "Maternal Health Risk Prediction Microservice",
        "docs_url": "/docs",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "model_loaded": MODEL_PATH,
        "pipeline_stage": "Production",
    }


@app.post("/predict")
def predict_risk(vitals: PatientVitals):
    try:
        raw_dict = vitals.model_dump(by_alias=True)
        # Deterministically compute derived features from validated patient inputs
        engineered_dict = compute_engineered_features(raw_dict, dataset_type="df1")
        input_df = pd.DataFrame([engineered_dict])

        # Predict using the loaded end-to-end pipeline
        pred = int(pipeline.predict(input_df)[0])
        probas = pipeline.predict_proba(input_df)[0]

        risk_label = "High Risk" if pred == 1 else "Low Risk"
        confidence = round(float(probas[pred]) * 100, 2)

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
                "High Risk (1)": round(float(probas[1]), 4),
            },
            "derived_features": {
                "MAP": round(float(engineered_dict["MAP"]), 2),
                "PulsePressure": round(float(engineered_dict["PulsePressure"]), 2),
                "High_BS_Flag": int(engineered_dict["High_BS_Flag"]),
                "High_Risk_Age": int(engineered_dict["High_Risk_Age"]),
                "Metabolic_Risk_Score": float(engineered_dict["Metabolic_Risk_Score"]),
                "Hypertension_Risk": float(engineered_dict["Hypertension_Risk"]),
            },
            "clinical_guidance": guidance,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
