---
title: Svasti Maternal Health AI
emoji: 🤰
colorFrom: purple
colorTo: pink
sdk: streamlit
sdk_version: 1.30.0
app_file: chatbot_app.py
pinned: false
---

# 🤰 Maternal Health Risk Prediction & AI Clinical Assistant

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-009688.svg?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.30%2B-FF4B4B.svg?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Scikit-Learn](https://img.shields.io/badge/Scikit--Learn-1.3%2B-F7931E.svg?logo=scikit-learn&logoColor=white)](https://scikit-learn.org/)
[![Sentence Transformers](https://img.shields.io/badge/RAG-all--MiniLM--L6--v2-orange.svg)](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2)
[![Model Accuracy](https://img.shields.io/badge/Model%20Accuracy-98.72%25-brightgreen.svg)]()
[![nbviewer](https://img.shields.io/badge/Render-nbviewer-orange.svg)](https://nbviewer.org/github/Suraj24-stack/pregnancy_meternal_health_model/blob/main/prepregnancy-model.ipynb)
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/Suraj24-stack/pregnancy_meternal_health_model/blob/main/prepregnancy-model.ipynb)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

An end-to-end clinical machine learning & medical RAG (Retrieval-Augmented Generation) system designed to evaluate maternal physiological vitals and answer prenatal clinical queries in real time. The repository encompasses complete exploratory data analysis (EDA), automated feature engineering, multi-algorithm benchmarking across 6 machine learning classifiers, stratified cross-validation, hyperparameter optimization, a production-ready **FastAPI** inference microservice, an offline vector database embedding ACOG/WHO clinical guidelines, and an interactive **Streamlit** AI clinical assistant with an adaptive theme interface.

---

## 📑 Table of Contents

- [Project Overview](#-project-overview)
- [System Code Flow: How Everything Connects](#-system-code-flow-how-everything-connects)
- [Folder Structure](#-folder-structure)
- [File Breakdown & Responsibilities](#-file-breakdown--responsibilities)
- [How the System Works (End-to-End Deep Dive)](#-how-the-system-works-end-to-end-deep-dive)
  - [1. Intent & Entity Extraction Routing](#1-intent--entity-extraction-routing)
  - [2. Route A: Clinical Vitals & ML Microservice](#2-route-a-clinical-vitals--ml-microservice)
  - [3. Route B: Medical RAG Engine & Guardrails](#3-route-b-medical-rag-engine--guardrails)
  - [4. Response Synthesizer & Frontend Interface](#4-response-synthesizer--frontend-interface)
- [Datasets & Preprocessing](#-datasets--preprocessing)
- [Physiological Feature Engineering](#-physiological-feature-engineering)
- [Machine Learning Models & Benchmark Results](#-machine-learning-models--benchmark-results)
- [Champion Model Evaluation & Interpretability](#-champion-model-evaluation--interpretability)
- [API Documentation & Usage (FastAPI)](#-api-documentation--usage-fastapi)
- [Frontend Chatbot & Clinical Assistant (Streamlit)](#-frontend-chatbot--clinical-assistant-streamlit)
- [Installation & Quickstart Guide](#-installation--quickstart-guide)
- [License & Author](#-license--author)

---

## 🌟 Project Overview

Maternal health complications during pregnancy (such as preeclampsia, gestational hypertension, and gestational diabetes) are leading global causes of maternal morbidity. Early identification of abnormal maternal vitals enables timely medical intervention and prevents acute clinical escalation.

This project delivers a multi-tiered clinical AI system:
1. **Automated Risk Stratification (Route A)**: Real-time classification into **Low Risk (0)** vs. **High Risk (1)** profiles using trained gradient boosting models with probability scores.
2. **Medical Knowledge Retrieval (Route B)**: An offline, verified clinical RAG engine powered by `sentence-transformers/all-MiniLM-L6-v2` and ACOG/WHO guidelines.
3. **Emergency Red-Flag Guardrails**: Immediate detection and triaging of acute obstetrical emergencies (e.g., severe bleeding, preeclampsia symptoms, decreased fetal movement).
4. **Adaptive Multimodal UI**: A sleek Streamlit assistant equipped with dual-theme compatibility (Light & Dark modes), structured sidebar vitals evaluation, and interactive chat.

---

## 🔄 System Code Flow: How Everything Connects

The architecture follows an intelligent dual-route execution flow that dynamically distinguishes structured clinical measurements from conversational medical inquiries:

### 📊 ASCII Architectural Flowchart

```plaintext
                          [ User Enters Text ]
                                    │
                                    ▼
       ┌──────────────────────────────────────────────────────────┐
       │             Phase 1: Intent & Entity Router              │
       │                (Detects vitals vs questions)             │
       └────────────────────────────┬─────────────────────────────┘
                                    │
            ┌───────────────────────┴───────────────────────┐
            │                                               │
            ▼                                               ▼
┌───────────────────────────────────────┐ ┌──────────────────────────────────────────────┐
│ Route A: Clinical Vitals              │ │ Route B: Medical RAG                         │
│ "BP is 150/95, Age 32, BS 9.5"        │ │ "How much folic acid should I take?"         │
├───────────────────────────────────────┤ ├──────────────────────────────────────────────┤
│ 1. Regex extracts vitals / entities   │ │ 1. Vectorizes query with MiniLM-L6-v2        │
│ 2. Calculates MAP, PP, Metabolic Score│ │ 2. Queries Vector Store (Cosine similarity)  │
│ 3. Calls FastAPI POST /predict (8000) │ │ 3. Clinical guardrail validates match (>0.35)│
│ 4. Scikit-Learn Pipeline evaluates    │ │ 4. Retrieves ACOG/WHO verified guideline     │
│ 5. Returns High/Low Risk & Confidence │ │                                              │
└───────────────────┬───────────────────┘ └──────────────────────┬───────────────────────┘
                    │                                            │
                    └─────────────────────┬──────────────────────┘
                                          │
                                          ▼
       ┌──────────────────────────────────────────────────────────┐
       │               Phase 3: Response Synthesizer              │
       │ - Formats clinical guidelines & risk prediction cards    │
       │ - Adds ACOG/WHO citations & official source URLs         │
       │ - Triggers red-flag clinical emergency warnings          │
       └────────────────────────────┬─────────────────────────────┘
                                    │
                                    ▼
                          [ Streamlit UI Output ]
```

### 📈 Interactive Mermaid Sequence & Architecture

```mermaid
flowchart TD
    User(["👤 User Enters Text / Submits Form"]) --> Phase1["Phase 1: Intent & Entity Router\n(Detects vitals vs questions)"]

    %% Route A
    Phase1 -->|"Contains Vitals (e.g. BP 150/95, Age 32)"| RouteA["Route A: Clinical Vitals Pipeline"]
    subgraph RouteA_Engine ["Route A: Clinical Machine Learning"]
        RouteA --> Extractor["1. Entity Extractor & Feature Engineering\n(Derives MAP, Pulse Pressure, Metabolic Score)"]
        Extractor --> APICall["2. Calls FastAPI POST /predict (Port 8000)"]
        APICall --> MLModel["3. Scikit-Learn Pipeline (final_tuned_pregnancy_pipeline.joblib)"]
        MLModel --> RiskOut["4. Returns Risk Tier (High/Low) & Confidence %"]
    end

    %% Route B
    Phase1 -->|"Medical Question (e.g. Folic acid dosage)"| RouteB["Route B: Clinical RAG Engine"]
    subgraph RouteB_Engine ["Route B: Knowledge Retrieval"]
        RouteB --> RedFlagCheck{"Emergency Red-Flag Check\n(Bleeding, Seizures, etc.)"}
        RedFlagCheck -->|"Emergency Detected"| FlagAlert["Trigger High-Priority Clinical Alert"]
        RedFlagCheck -->|"Standard Query"| EmbedQuery["1. Vectorize Query via all-MiniLM-L6-v2"]
        EmbedQuery --> CosineMatch["2. Query Vector Store (Cosine Similarity)"]
        CosineMatch --> Guardrail{"3. Guardrail Threshold\nScore >= 0.35?"}
        Guardrail -->|"Yes"| FetchGuideline["4. Retrieve ACOG/WHO Guideline & Meta"]
        Guardrail -->|"No"| FallbackGuidance["Fallback to Provider Consultation Advice"]
    end

    %% Phase 3
    RiskOut --> Phase3["Phase 3: Response Synthesizer\n- Formats clinical recommendations\n- Adds official citations & URLs\n- Injects red-flag warnings"]
    FlagAlert --> Phase3
    FetchGuideline --> Phase3
    FallbackGuidance --> Phase3

    Phase3 --> UIOutput(["🖥️ Streamlit UI Output (Chat & Badges)"])
```

---

## 📁 Folder Structure

```plaintext
pregnancy_meternal_health_model/
│
├── 🚀 Applications & Microservices
│   ├── app.py                                    # Production FastAPI REST microservice (port 8000)
│   └── chatbot_app.py                            # Streamlit web UI & Conversational Assistant (port 8501)
│
├── 🧠 Clinical RAG Engine (`rag_engine/`)
│   ├── __init__.py                               # Package initialization
│   ├── retriever.py                              # Vector search, cosine matching & guardrail logic
│   ├── data/
│   │   └── verified_clinical_guidelines.json     # ACOG & WHO curated maternal health guidelines
│   └── vectorstore/
│       └── guidelines_embeddings.joblib          # Precomputed MiniLM-L6-v2 guideline embeddings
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
├── 📜 Project Configuration & Environment
│   ├── .streamlit/
│   │   └── config.toml                           # Streamlit server & custom theme configuration
│   ├── requirements.txt                          # Frozen Python project dependencies
│   ├── README.md                                 # Comprehensive technical documentation
│   ├── LICENSE                                   # MIT open-source license
│   └── venv/                                     # Isolated Python virtual environment
```

---

## 📄 File Breakdown & Responsibilities

| File / Folder | Role & Description |
| :--- | :--- |
| [`app.py`](app.py) | **FastAPI Backend API**: Exposes REST endpoints (`/predict`, `/health`, `/`). Validates requests against the Pydantic `PatientVitals` schema, feeds payloads to the champion scikit-learn pipeline, and returns risk classifications with confidence probabilities. |
| [`chatbot_app.py`](chatbot_app.py) | **Streamlit AI Assistant**: Full-featured user interface supporting adaptive light/dark themes, regex-based vitals extraction from user prompts, sidebar manual vitals assessment, chat history management, and response synthesis. |
| [`rag_engine/retriever.py`](rag_engine/retriever.py) | **Semantic Retrieval Module**: Vectorizes user queries using `all-MiniLM-L6-v2`, computes cosine similarity against precomputed embeddings in `guidelines_embeddings.joblib`, applies a $0.35$ guardrail threshold, and catches emergency red-flag symptoms. |
| [`rag_engine/data/verified_clinical_guidelines.json`](rag_engine/data/verified_clinical_guidelines.json) | **Clinical Knowledge Base**: Curated evidence-based guidelines from ACOG (American College of Obstetricians and Gynecologists) and WHO covering nutrition, hypertension, diabetes, exercise, and emergency signs. |
| [`rag_engine/vectorstore/guidelines_embeddings.joblib`](rag_engine/vectorstore/guidelines_embeddings.joblib) | **Precomputed Vector Store**: Serialized embedding dictionary containing normalized vectors and metadata for sub-millisecond offline retrieval without external API latency. |
| [`final_tuned_pregnancy_pipeline.joblib`](final_tuned_pregnancy_pipeline.joblib) | **Champion Model Artifact**: Tuned `GradientBoostingClassifier` with `ColumnTransformer` (median imputation, scaling) achieving 98.72% test accuracy. |
| [`pregnancy_risk_pipeline.joblib`](pregnancy_risk_pipeline.joblib) | **Baseline Model Artifact**: Untuned gradient boosting pipeline used as a reference benchmark. |
| [`prepregnancy-model.ipynb`](prepregnancy-model.ipynb) | **Data Science Notebook**: Complete workflow covering exploratory data analysis (EDA), data cleaning, 6-model benchmarking, 5-fold cross-validation, GridSearchCV tuning, and feature importance analysis. |
| [`Dataset - Updated.csv`](Dataset%20-%20Updated.csv) | Primary clinical dataset (1,205 samples, 12 attributes including BMI, mental health, preexisting/gestational diabetes, previous complications). |
| [`Maternal Health Risk Data Set.csv`](Maternal%20Health%20Risk%20Data%20Set.csv) | Secondary dataset (1,014 samples, 7 attributes) used to benchmark model generalization across varying feature sets. |
| [`requirements.txt`](requirements.txt) | Environment manifest pinning versions for FastAPI, Streamlit, Scikit-Learn, PyTorch, Sentence-Transformers, and Uvicorn. |

---

## 🔬 How the System Works (End-to-End Deep Dive)

### 1. Intent & Entity Extraction Routing
When a user submits text in the chat bar:
- The system evaluates the input using regular expressions for physiological entities:
  - **Blood Pressure**: `r'(?:bp|blood pressure)\s*(?:is|:)?\s*(\d{2,3})[/\s](\d{2,3})'`
  - **Age**: `r'(?:age|years old)\s*(?:is|:)?\s*(\d{1,2})'`
  - **Blood Sugar (BS)**: `r'(?:bs|blood sugar|glucose)\s*(?:is|:)?\s*(\d+(?:\.\d+)?)'`
  - **BMI**: `r'(?:bmi|body mass index)\s*(?:is|:)?\s*(\d+(?:\.\d+)?)'`
- **If vitals are detected**: The message is routed to **Route A** (Clinical Vitals Pipeline).
- **If conversational inquiry is detected**: The message is routed to **Route B** (Clinical RAG Engine).

---

### 2. Route A: Clinical Vitals & ML Microservice
1. **Dynamic Feature Synthesis**:
   Missing attributes are filled with safe clinical defaults (e.g., $98.6^\circ\text{F}$ body temperature, $80\text{ bpm}$ heart rate), and physiological markers are dynamically calculated:
   - $\text{MAP} = \text{DiastolicBP} + \frac{\text{SystolicBP} - \text{DiastolicBP}}{3}$
   - $\text{Pulse Pressure} = \text{SystolicBP} - \text{DiastolicBP}$
   - $\text{Metabolic Risk Score} = \mathbb{I}(\text{BS} \ge 7.8) + \mathbb{I}(\text{BMI} \ge 30)$
   - $\text{Hypertension Risk} = \mathbb{I}(\text{SystolicBP} \ge 140 \lor \text{DiastolicBP} \ge 90)$
2. **Microservice Inference**:
   The payload is sent via HTTP POST to `http://localhost:8000/predict`.
3. **Model Prediction**:
   The tuned production pipeline standardizes features and executes inference via `final_tuned_pregnancy_pipeline.joblib`, returning the risk class (`High Risk` vs. `Low Risk`), class probabilities, and urgency guidance.

---

### 3. Route B: Medical RAG Engine & Guardrails
1. **Emergency Interception**:
   Queries are cross-referenced against `RED_FLAG_KEYWORDS` (`"heavy bleeding"`, `"seizure"`, `"baby not moving"`, `"severe headache"`, `"blurry vision"`). If detected, an emergency alert banner is immediately raised.
2. **Dense Vector Search**:
   The user query is encoded into a 384-dimensional dense vector using `SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")`.
3. **Cosine Similarity**:
   Dot product comparison against pre-embedded ACOG/WHO clinical documents is performed:
   $$\text{Similarity}(q, d) = \frac{\mathbf{q} \cdot \mathbf{d}}{\|\mathbf{q}\| \|\mathbf{d}\|}$$
4. **Clinical Guardrail Validation**:
   - If similarity score $\ge 0.35$: Returns verified clinical recommendations, evidence levels, guideline citations, and official URLs.
   - If similarity score $< 0.35$: Triggers a fallback guardrail advising direct consultation with an obstetrician to prevent hallucinated advice.

---

### 4. Response Synthesizer & Frontend Interface
The response synthesizer renders:
- High-contrast **Risk Indicator Badges** (`High Risk` in red/amber, `Low Risk` in emerald).
- Structured **Clinical Breakdown Metrics** (Systolic/Diastolic, MAP, Pulse Pressure, Metabolic Risk).
- **ACOG/WHO Citation Footnotes** with direct links to verified guidelines.
- **Red-Flag Warning Boxes** with immediate emergency contact recommendations.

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
1. **Standardization**: Column names unified to clean format (`Systolic BP` $\rightarrow$ `SystolicBP`, `Diastolic` $\rightarrow$ `DiastolicBP`, `BodyTemp` $\rightarrow$ `Body Temp`).
2. **Missing Target Elimination**: Rows missing target labels dropped.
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

## 🔌 API Documentation & Usage (FastAPI)

### Start the REST API Server

```bash
uvicorn app:app --reload --port 8000
```
Interactive Swagger documentation is available at: `http://127.0.0.1:8000/docs`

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

### UI Features:
1. **Adaptive Dual-Theme Interface**: Seamlessly supports Light, Dark, and System modes with polished glassmorphism cards and custom typography.
2. **Interactive Sidebar Vitals Form**: Input Age, Blood Pressure, Glucose, BMI, Body Temp, and Heart Rate with live feedback.
3. **Conversational Entity Extractor**: Automatically parses vitals directly from conversational messages (e.g., *"My BP is 145/95, Age 34, BS 8.2"*).
4. **Offline Verified Medical RAG**: Queries local vector embeddings of ACOG and WHO guidelines for prenatal questions.
5. **Red-Flag Emergency Interceptor**: Flags high-risk warning symptoms with urgent triage notices.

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
pip install -r requirements.txt
```

### 4. Run the Full Stack
Open two terminal windows:

**Terminal 1 (FastAPI Backend Microservice):**
```bash
uvicorn app:app --reload --port 8000
```

**Terminal 2 (Streamlit AI Clinical UI):**
```bash
streamlit run chatbot_app.py
```

Open your browser at `http://localhost:8501` to start using the system!

---

## 📜 License & Author

- **Author**: [Suraj Khadka](https://github.com/Suraj24-stack)
- **License**: Released under the [MIT License](LICENSE).
