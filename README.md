# 🤰 Maternal Health Risk Prediction & AI Clinical Assistant

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-009688.svg?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.30%2B-FF4B4B.svg?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Scikit-Learn](https://img.shields.io/badge/Scikit--Learn-1.3%2B-F7931E.svg?logo=scikit-learn&logoColor=white)](https://scikit-learn.org/)
[![Model Accuracy](https://img.shields.io/badge/Model%20Accuracy-98.72%25-brightgreen.svg)]()
[![nbviewer](https://img.shields.io/badge/Render-nbviewer-orange.svg)](https://nbviewer.org/github/Suraj24-stack/pregnancy_meternal_health_model/blob/main/prepregnancy-model.ipynb)
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/Suraj24-stack/pregnancy_meternal_health_model/blob/main/prepregnancy-model.ipynb)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

An end-to-end clinical machine learning solution designed to evaluate physiological vitals and predict pregnancy-related maternal health risks in real time. The repository encompasses complete exploratory data analysis (EDA), automated feature engineering, multi-algorithm benchmarking across 6 machine learning classifiers, stratified cross-validation, hyperparameter optimization, a production-ready **FastAPI** inference microservice, and an interactive **Streamlit** AI clinical advisor UI.

---

## 📑 Table of Contents

- [Project Overview](#-project-overview)
- [Folder Structure](#-folder-structure)
- [System Flow & Architecture](#-system-flow--architecture)
- [Datasets & Preprocessing](#-datasets--preprocessing)
- [Physiological Feature Engineering](#-physiological-feature-engineering)
- [Machine Learning Models & Benchmark Results](#-machine-learning-models--benchmark-results)
- [Champion Model Evaluation & Interpretability](#-champion-model-evaluation--interpretability)
- [File Breakdown & Responsibilities](#-file-breakdown--responsibilities)
- [API Documentation & Usage (FastAPI)](#-api-documentation--usage-fastapi)
- [Frontend Chatbot & Clinical Assistant (Streamlit)](#-frontend-chatbot--clinical-assistant-streamlit)
- [Installation & Quickstart Guide](#-installation--quickstart-guide)
- [License & Author](#-license--author)

---

## 🌟 Project Overview

Maternal complications during pregnancy (e.g., gestational hypertension, preeclampsia, gestational diabetes) remain a leading cause of maternal mortality worldwide. Early risk detection enables timely medical interventions.

This project delivers:
1. **Automated Risk Stratification**: Classifies patients into **Low Risk (0)** vs. **High Risk (1)** profiles using standard antenatal vital signs.
2. **Clinical Decision Support**: Provides real-time clinical recommendations, urgency tiering, and probability confidence intervals.
3. **Conversational Maternal Support**: A conversational AI interface to assist expectant mothers and families with prenatal care, hydration guidelines, and symptom warnings.

---

## 📁 Folder Structure

```plaintext
pregnancy_meternal_health_model/
│
├── 📊 Datasets & Reports
│   ├── Dataset - Updated.csv                     # Primary dataset (1,205 records, 12 clinical attributes)
│   ├── Maternal Health Risk Data Set.csv         # Secondary benchmark dataset (1,014 records, 7 attributes)
│   └── Comparing Primary Dataset (df1)... .html  # Automated interactive comparative profiling report
│
├── 🧠 Machine Learning & Pipelines
│   ├── prepregnancy-model.ipynb                  # Complete 145-cell end-to-end ML lifecycle notebook
│   ├── pregnancy_risk_pipeline.joblib            # Baseline exported pipeline (Standard Gradient Boosting)
│   └── final_tuned_pregnancy_pipeline.joblib     # Champion production pipeline (GridSearchCV tuned)
│
├── 🚀 Applications & Microservices
│   ├── app.py                                    # Production FastAPI REST microservice
│   └── chatbot_app.py                            # Streamlit web UI & Conversational Assistant
│
├── 📜 Project Configuration & Docs
│   ├── README.md                                 # Comprehensive project documentation
│   ├── LICENSE                                   # MIT License
│   └── venv/                                     # Python isolated virtual environment
```

---

## 🔄 System Flow & Architecture

```mermaid
flowchart TD
    subgraph Data Layer
        A1["Primary Dataset (1,205 rows)"]
        A2["Fallback Dataset (1,014 rows)"]
    end

    subgraph Feature & Preprocessing Engine
        B["Column Standardization & Deduplication"]
        C["Median / Mode Missing Imputation"]
        D["Physiological Feature Engineering (MAP, Pulse Pressure, Metabolic Score)"]
        E["ColumnTransformer (StandardScaler + SimpleImputer + OneHotEncoder)"]
    end

    subgraph Model Training & Optimization
        F["6-Algorithm Evaluation (RF, XGB, LGBM, GB, SVM, LR)"]
        G["Stratified 5-Fold Cross Validation"]
        H["GridSearchCV Optimization (270 fits)"]
        I["Serialized Production Pipeline (.joblib)"]
    end

    subgraph Production & Deployment
        J["FastAPI Microservice (app.py:8000)"]
        K["Streamlit Interactive UI (chatbot_app.py:8501)"]
    end

    A1 --> B
    A2 --> B
    B --> C --> D --> E --> F --> G --> H --> I
    I --> J --> K
```

---

## 📊 Datasets & Preprocessing

### 1. Primary Dataset: `Dataset - Updated.csv`
- **Samples**: 1,205 rows
- **Features**: 12 clinical attributes:
  `Age`, `Systolic BP`, `Diastolic`, `BS` (Blood Sugar), `Body Temp`, `BMI`, `Previous Complications`, `Preexisting Diabetes`, `Gestational Diabetes`, `Mental Health`, `Heart Rate`, and `Risk Level`.

### 2. Secondary/Fallback Dataset: `Maternal Health Risk Data Set.csv`
- **Samples**: 1,014 rows
- **Features**: 7 standard vitals (`Age`, `SystolicBP`, `DiastolicBP`, `BS`, `BodyTemp`, `HeartRate`, `RiskLevel`).

### Preprocessing Strategy
1. **Standardization**: Column names unified to clean camel/snake format (`Systolic BP` $\rightarrow$ `SystolicBP`, `Diastolic` $\rightarrow$ `DiastolicBP`, `BodyTemp` $\rightarrow$ `Body Temp`).
2. **Missing Target Elimination**: Rows missing target labels (18 instances) dropped.
3. **Median & Mode Imputation**: Missing numeric values filled with feature medians; binary and categorical features imputed with mode.
4. **Deduplication**: Duplicate rows removed to prevent training leakage.

---

## 🧮 Physiological Feature Engineering

To capture non-linear cardiovascular and metabolic risk interactions, domain-specific features are engineered prior to modeling:

| Feature Name | Clinical Formula / Definition | Rationale |
| :--- | :--- | :--- |
| **MAP** *(Mean Arterial Pressure)* | $\text{DiastolicBP} + \frac{\text{SystolicBP} - \text{DiastolicBP}}{3}$ | Standard indicator of continuous organ perfusion and cardiovascular strain. |
| **Pulse Pressure** | $\text{SystolicBP} - \text{DiastolicBP}$ | Measures arterial stiffness and vascular compliance. |
| **High BS Flag** | $\mathbb{I}(\text{BS} \ge 7.8 \text{ mmol/L})$ | Identifies hyperglycemia and pre-diabetic blood sugar spikes. |
| **High Risk Age** | $\mathbb{I}(\text{Age} \ge 35 \text{ years})$ | Advanced maternal age indicator for obstetric risk. |
| **Metabolic Risk Score** | $\text{High\_BS\_Flag} + \mathbb{I}(\text{BMI} \ge 30)$ | Composite score combining obesity and glycemic abnormality. |
| **Hypertension Risk** | $\mathbb{I}(\text{SystolicBP} \ge 140 \lor \text{DiastolicBP} \ge 90)$ | Clinical criteria for Stage 1/2 Gestational Hypertension. |

---

## 🏆 Machine Learning Models & Benchmark Results

All models were evaluated using an 80/20 train-test split with weighted scoring metrics:

### 📈 6-Algorithm Benchmark (`Dataset - Updated.csv`)

| Rank | Algorithm | Accuracy (%) | F1-Score (%) | Precision (%) | Recall (%) |
| :---: | :--- | :---: | :---: | :---: | :---: |
| 🥇 **1** | **Gradient Boosting Classifier** *(Champion)* | **98.72%** | **98.72%** | **98.76%** | **98.72%** |
| 🥈 **2** | **LightGBM Classifier** | **98.29%** | **98.29%** | **98.29%** | **98.29%** |
| 🥉 **3** | **XGBoost Classifier** | **97.44%** | **97.44%** | **97.46%** | **97.44%** |
| 4 | **Random Forest Classifier** | 97.01% | 97.01% | 97.02% | 97.01% |
| 5 | **Support Vector Machine (SVM - RBF)** | 97.01% | 97.01% | 97.01% | 97.01% |
| 6 | **Logistic Regression** | 97.01% | 97.01% | 97.02% | 97.01% |

*Note: Models evaluated on the secondary fallback dataset achieved 61.54% – 68.13% accuracy due to fewer physiological parameters (7 features).*

---

## 🎯 Champion Model Evaluation & Interpretability

### 1. Hyperparameter Tuning via GridSearchCV
The champion **Gradient Boosting Classifier** was optimized using 5-Fold Stratified Cross-Validation across 54 parameter combinations:
- `n_estimators`: `200`
- `learning_rate`: `0.1`
- `max_depth`: `3`
- `subsample`: `0.8`
- **Mean 5-Fold CV F1-Score**: **98.50%**

### 2. Test Set Performance Metrics (Unseen Data)

```plaintext
              precision    recall  f1-score   support

Low Risk (0)       0.99      0.98      0.99       139
High Risk (1)      0.97      0.99      0.98        95

    accuracy                           0.98       234
   macro avg       0.98      0.98      0.98       234
weighted avg       0.98      0.98      0.98       234
```

### 3. Top Clinical Risk Drivers (Feature Importance)

```plaintext
Metabolic_Risk_Score    ████████████████████████████████  75.89%
BMI                     █████                             10.97%
HeartRate               ██                                 3.28%
Mental Health           █                                  2.80%
Hypertension_Risk       █                                  2.03%
Age                     ▌                                  1.35%
Blood Sugar (BS)        ▌                                  1.03%
High_BS_Flag            ▍                                  0.88%
SystolicBP              ▎                                  0.55%
Gestational Diabetes    ▎                                  0.45%
```

---

## 📄 File Breakdown & Responsibilities

| File | Description & Purpose |
| :--- | :--- |
| [`app.py`](app.py) | **FastAPI Backend Microservice**: Exposes high-throughput `/predict` and `/health` REST endpoints with automatic Pydantic data validation and triage advice. |
| [`chatbot_app.py`](chatbot_app.py) | **Streamlit UI Application**: Provides an interactive clinical calculator sidebar, payload construction, visual risk badges, and conversational chatbot for maternal advice. |
| [`final_tuned_pregnancy_pipeline.joblib`](final_tuned_pregnancy_pipeline.joblib) | **Champion Production Pipeline**: Bundles `ColumnTransformer` (median imputation + scaling) and tuned `GradientBoostingClassifier`. |
| [`pregnancy_risk_pipeline.joblib`](pregnancy_risk_pipeline.joblib) | **Baseline Pipeline**: Baseline untuned model artifact for benchmarking. |
| [`prepregnancy-model.ipynb`](prepregnancy-model.ipynb) | **Data Science Lifecycle Notebook**: Contains EDA, visual distributions, multi-dataset benchmarking, GridSearch tuning, and model monitoring drift detectors. |
| [`Dataset - Updated.csv`](Dataset%20-%20Updated.csv) | Primary clinical dataset containing 1,205 entries. |
| [`Maternal Health Risk Data Set.csv`](Maternal%20Health%20Risk%20Data%20Set.csv) | Secondary comparative dataset containing 1,014 entries. |
| [`Comparing Primary Dataset... .html`](Comparing%20Primary%20Dataset%20(df1)%20and%20Fallback%20Dataset%20(df2).html) | Interactive HTML data profiling report comparing both datasets. |
| [`LICENSE`](LICENSE) | MIT open-source license. |

---

## 🔌 API Documentation & Usage (FastAPI)

### Start the REST API Server

```bash
uvicorn app:app --reload --port 8000
```
Interactive Swagger API docs will be available at: `http://127.0.0.1:8000/docs`

### `POST /predict` Endpoint

#### Request Payload (`application/json`)
```json
{
  "Age": 32.0,
  "SystolicBP": 140.0,
  "DiastolicBP": 90.0,
  "BS": 9.5,
  "Body Temp": 98.6,
  "BMI": 28.4,
  "HeartRate": 82.0,
  "MAP": 106.67,
  "PulsePressure": 50.0,
  "High_BS_Flag": 1,
  "High_Risk_Age": 0,
  "Metabolic_Risk_Score": 1.0,
  "Hypertension_Risk": 1.0,
  "Previous Complications": 0.0,
  "Preexisting Diabetes": 0.0,
  "Gestational Diabetes": 1.0,
  "Mental Health": 0.0
}
```

#### Example `curl` Command
```bash
curl -X POST "http://127.0.0.1:8000/predict" \
     -H "Content-Type: application/json" \
     -d '{
       "Age": 32.0,
       "SystolicBP": 140.0,
       "DiastolicBP": 90.0,
       "BS": 9.5,
       "Body Temp": 98.6,
       "BMI": 28.4,
       "HeartRate": 82.0,
       "MAP": 106.67,
       "PulsePressure": 50.0,
       "High_BS_Flag": 1,
       "High_Risk_Age": 0,
       "Metabolic_Risk_Score": 1.0,
       "Hypertension_Risk": 1.0,
       "Previous Complications": 0.0,
       "Preexisting Diabetes": 0.0,
       "Gestational Diabetes": 1.0,
       "Mental Health": 0.0
     }'
```

#### Response Payload (`200 OK`)
```json
{
  "prediction": "High Risk",
  "predicted_class": 1,
  "confidence_pct": 98.54,
  "class_probabilities": {
    "Low Risk (0)": 0.0146,
    "High Risk (1)": 0.9854
  },
  "clinical_guidance": "Elevated maternal risk detected. Immediate clinical assessment and obstetric consultation recommended."
}
```

---

## 💬 Frontend Chatbot & Clinical Assistant (Streamlit)

Launch the Streamlit interactive UI:

```bash
streamlit run chatbot_app.py --server.port 8501
```

### UI Capabilities:
1. **Interactive Vitals Input**: Input Age, Blood Pressure, Blood Sugar, BMI, Body Temp, and Heart Rate.
2. **Instant Risk Assessment**: Automatically constructs derived clinical indices (MAP, Pulse Pressure, Metabolic Risk) and calls the FastAPI backend.
3. **Conversational Assistant**: Chat with the assistant for prenatal guidelines, hydration, nutrition advice, and emergency warning symptoms.

---

## ⚡ Installation & Quickstart Guide

### 1. Clone the Repository
```bash
git clone https://github.com/Suraj24-stack/pregnancy_meternal_health_model.git
cd pregnancy_meternal_health_model
```

### 2. Activate Python Virtual Environment
```bash
# On macOS / Linux:
source venv/bin/activate

# On Windows:
venv\Scripts\activate
```

### 3. Install Dependencies
```bash
pip install fastapi uvicorn streamlit scikit-learn pandas numpy pydantic requests joblib
```

### 4. Run the Full Stack
Open two terminal windows:

**Terminal 1 (Backend API):**
```bash
uvicorn app:app --reload --port 8000
```

**Terminal 2 (Frontend Chatbot UI):**
```bash
streamlit run chatbot_app.py
```

Visit `http://localhost:8501` to use the interactive application!

---

## 📜 License & Author

- **Author**: [Suraj Khadka](https://github.com/Suraj24-stack)
- **License**: Released under the [MIT License](LICENSE).
