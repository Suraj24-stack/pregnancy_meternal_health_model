import streamlit as st
import requests
import re
import json
from datetime import datetime
from rag_engine.retriever import retrieve_clinical_guidance

st.set_page_config(
    page_title="Maternal & Family Health AI Assistant",
    page_icon="🤰",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ---------------------------------------------------------
# Custom Styling & CSS Enhancement
# ---------------------------------------------------------
st.markdown("""
<style>
    /* Clean modern container & typography */
    .main {
        background-color: #f8fafc;
    }
    
    /* Prominent visible border & styling for the chat input */
    [data-testid="stChatInput"] {
        border: 2px solid #cbd5e1 !important;
        border-radius: 14px !important;
        background-color: #ffffff !important;
        box-shadow: 0 4px 12px rgba(15, 23, 42, 0.08) !important;
        padding: 4px 8px !important;
        transition: all 0.2s ease-in-out;
    }
    [data-testid="stChatInput"]:focus-within {
        border-color: #0284c7 !important;
        box-shadow: 0 4px 16px rgba(2, 132, 199, 0.18) !important;
    }
    
    /* Prompt chip styling */
    .prompt-chip-btn {
        background-color: #f1f5f9;
        border: 1px solid #e2e8f0;
        border-radius: 20px;
        padding: 6px 14px;
        font-size: 0.85rem;
        color: #334155;
        cursor: pointer;
        transition: all 0.15s ease;
        display: inline-block;
        margin-right: 6px;
        margin-bottom: 6px;
    }
    .prompt-chip-btn:hover {
        background-color: #e2e8f0;
        border-color: #cbd5e1;
    }
    
    /* Status badges */
    .status-badge-online {
        display: inline-block;
        background-color: #dcfce7;
        color: #166534;
        padding: 3px 10px;
        border-radius: 9999px;
        font-weight: 600;
        font-size: 0.8rem;
    }
    .status-badge-offline {
        display: inline-block;
        background-color: #fee2e2;
        color: #991b1b;
        padding: 3px 10px;
        border-radius: 9999px;
        font-weight: 600;
        font-size: 0.8rem;
    }

    /* Clinical risk banner cards */
    .risk-card-high {
        background-color: #fef2f2;
        border: 1.5px solid #f87171;
        border-radius: 12px;
        padding: 16px 20px;
        margin-bottom: 12px;
    }
    .risk-card-low {
        background-color: #f0fdf4;
        border: 1.5px solid #4ade80;
        border-radius: 12px;
        padding: 16px 20px;
        margin-bottom: 12px;
    }

    /* Disclaimer box */
    .disclaimer-box {
        font-size: 0.78rem;
        color: #64748b;
        background-color: #f8fafc;
        border-left: 3px solid #94a3b8;
        padding: 8px 12px;
        border-radius: 4px;
        margin-top: 15px;
    }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------
# Helper Functions: Backend & Vitals Parsing
# ---------------------------------------------------------
def check_backend_health():
    """Verify connectivity to the FastAPI risk assessment microservice."""
    try:
        resp = requests.get("http://127.0.0.1:8000/health", timeout=2)
        if resp.status_code == 200:
            return True, resp.json()
    except Exception:
        pass
    return False, None

def parse_vitals_from_text(text: str):
    """Regex-based parser to identify physiological metrics from conversational text."""
    text_lower = text.lower()
    bp_match = re.search(r'(?:bp|blood pressure)?\s*(\d{2,3})\s*/\s*(\d{2,3})', text_lower)
    bs_match = re.search(r'(?:bs|sugar|glucose)\s*(?:is|=|:)?\s*(\d+(?:\.\d+)?)', text_lower)
    age_match = re.search(r'(?:age)\s*(?:is|=|:)?\s*(\d{2})', text_lower)
    hr_match = re.search(r'(?:hr|heart\s*rate|pulse)\s*(?:is|=|:)?\s*(\d{2,3})', text_lower)

    if bp_match or bs_match:
        sys_bp = float(bp_match.group(1)) if bp_match else 120.0
        dia_bp = float(bp_match.group(2)) if bp_match else 80.0
        bs_val = float(bs_match.group(1)) if bs_match else 6.5
        age_val = float(age_match.group(1)) if age_match else 28.0
        hr_val = float(hr_match.group(1)) if hr_match else 75.0

        return {
            "Age": age_val,
            "SystolicBP": sys_bp,
            "DiastolicBP": dia_bp,
            "BS": bs_val,
            "Body Temp": 98.6,
            "BMI": 24.5,
            "HeartRate": hr_val,
            "MAP": dia_bp + (sys_bp - dia_bp) / 3.0,
            "PulsePressure": sys_bp - dia_bp,
            "High_BS_Flag": 1 if bs_val >= 7.8 else 0,
            "High_Risk_Age": 1 if age_val >= 35 else 0,
            "Metabolic_Risk_Score": 1.0 if bs_val >= 7.8 else 0.0,
            "Hypertension_Risk": 1.0 if (sys_bp >= 140 or dia_bp >= 90) else 0.0,
            "Previous Complications": 0.0,
            "Preexisting Diabetes": 0.0,
            "Gestational Diabetes": 0.0,
            "Mental Health": 0.0
        }
    return None

def call_predict_api(payload):
    """Execute risk evaluation prediction against the FastAPI backend."""
    resp = requests.post("http://127.0.0.1:8000/predict", json=payload, timeout=5)
    return resp.json()

# ---------------------------------------------------------
# Sidebar: Controls, Health Monitor & Guidelines Reference
# ---------------------------------------------------------
with st.sidebar:
    st.image("https://img.icons8.com/fluency/96/pregnant.png", width=64)
    st.title("Clinical Control Panel")
    
    # 1. Backend Microservice Status Check
    is_online, health_data = check_backend_health()
    if is_online:
        st.markdown('**ML Backend:** <span class="status-badge-online">● Online (Port 8000)</span>', unsafe_allow_html=True)
        model_name = health_data.get("model_loaded", "Production Pipeline") if health_data else "Production"
        st.caption(f"Engine: `{model_name}`")
    else:
        st.markdown('**ML Backend:** <span class="status-badge-offline">● Offline</span>', unsafe_allow_html=True)
        st.caption("Start with: `uvicorn app:app --reload --port 8000`")
        if st.button("🔄 Retry Connection"):
            st.rerun()

    st.divider()

    # 2. Clinical Reference Thresholds (ACOG/WHO)
    with st.expander("📖 Clinical Vitals Reference (ACOG/WHO)", expanded=False):
        st.markdown("""
        **Blood Pressure (mmHg):**
        - *Normal:* Systolic < 120 and Diastolic < 80
        - *Prehypertension:* 120–139 / 80–89
        - *Hypertension (High Risk):* ≥ 140 / ≥ 90

        **Blood Sugar (mmol/L):**
        - *Fasting Target:* < 5.3 mmol/L
        - *Post-prandial Target:* < 7.8 mmol/L
        - *Gestational Diabetes Alert:* ≥ 7.8 mmol/L

        **Heart Rate:** 70–90 bpm (Resting maternal)
        **Body Temp:** 97.0°F – 99.5°F (36.1°C – 37.5°C)
        """)

    # 3. Emergency Triage Warning
    st.error("""
    🚨 **Immediate Red Flags:**
    - Severe unrelenting headache
    - Vision changes / blurry vision
    - Vaginal bleeding or fluid leakage
    - Noticeable decrease in fetal movement
    *If experienced, call maternity emergency immediately.*
    """)

    st.divider()

    # 4. Action Buttons: Reset & Export
    col_reset, col_export = st.columns(2)
    with col_reset:
        if st.button("🧹 Clear Chat", use_container_width=True):
            st.session_state.messages = [
                {
                    "role": "assistant",
                    "content": "Hello! I am your maternal health assistant. You can ask any pregnancy-related questions or submit vitals (e.g., BP 140/90, Sugar 8.5, Age 32) for an instant clinical risk evaluation."
                }
            ]
            st.rerun()

    with col_export:
        if "messages" in st.session_state and len(st.session_state.messages) > 1:
            chat_export = "\n\n".join([f"[{m['role'].upper()}]: {m['content']}" for m in st.session_state.messages])
            st.download_button(
                label="📥 Export Log",
                data=chat_export,
                file_name=f"maternal_health_consultation_{datetime.now().strftime('%Y%m%d_%H%M')}.txt",
                mime="text/plain",
                use_container_width=True
            )

# ---------------------------------------------------------
# App Header
# ---------------------------------------------------------
st.title("🤱 Maternal & Family Health AI Assistant")
st.markdown("Evidence-based clinical guidance (**ACOG & WHO**) and real-time physiological risk evaluation.")

# ---------------------------------------------------------
# Tabs Navigation
# ---------------------------------------------------------
tab_chat, tab_calculator, tab_guidelines = st.tabs([
    "💬 AI Clinical Consultation", 
    "🎛️ Physiological Risk Calculator", 
    "📚 Clinical Knowledgebase & Emergency"
])

# ---------------------------------------------------------
# TAB 1: Conversational Chatbot
# ---------------------------------------------------------
with tab_chat:
    # Initialize chat history
    if "messages" not in st.session_state:
        st.session_state.messages = [
            {
                "role": "assistant",
                "content": "Hello! I am your maternal health assistant. You can ask any pregnancy-related questions or submit vitals (e.g., BP 140/90, Sugar 8.5, Age 32) for an instant clinical risk evaluation."
            }
        ]

    # Quick prompt chip suggestions
    st.markdown("##### 💡 Suggested Questions & Quick Vitals:")
    q_col1, q_col2, q_col3, q_col4 = st.columns(4)
    
    suggested_prompt = None
    with q_col1:
        if st.button("🩺 High BP: 145/95, Sugar 9.2", use_container_width=True):
            suggested_prompt = "Patient vitals: BP 145/95, Sugar 9.2, Age 33. Evaluate clinical risk profile."
    with q_col2:
        if st.button("🟢 Normal: 115/75, Sugar 5.4", use_container_width=True):
            suggested_prompt = "Patient vitals: BP 115/75, Sugar 5.4, Age 28. Evaluate clinical risk profile."
    with q_col3:
        if st.button("💧 2nd Trimester Nutrition", use_container_width=True):
            suggested_prompt = "What is the recommended hydration and nutritional guideline for the 2nd trimester?"
    with q_col4:
        if st.button("🚨 Preeclampsia Signs", use_container_width=True):
            suggested_prompt = "What are the early warning symptoms of preeclampsia?"

    st.divider()

    # Render conversation history
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"], avatar="👩" if msg["role"] == "user" else "🩺"):
            st.markdown(msg["content"])

    # Handle user query (either typed or clicked from prompt chips)
    user_query = st.chat_input("Ask a question or enter vitals (e.g., BP 140/90, Sugar 8.5, Age 32)...")
    active_prompt = suggested_prompt if suggested_prompt else user_query

    if active_prompt:
        st.session_state.messages.append({"role": "user", "content": active_prompt})
        with st.chat_message("user", avatar="👩"):
            st.markdown(active_prompt)

        with st.chat_message("assistant", avatar="🩺"):
            vitals_payload = parse_vitals_from_text(active_prompt)

            if vitals_payload:
                with st.spinner("Analyzing physiological vitals with ML Risk Pipeline..."):
                    try:
                        data = call_predict_api(vitals_payload)
                        risk = data.get("prediction", "Low Risk")
                        conf = data.get("confidence_pct", 95.0)
                        guidance = data.get("clinical_guidance", "")
                        classes = data.get("class_probabilities", {})

                        if risk == "High Risk":
                            reply = (
                                f"### ⚠️ Clinical Risk Assessment: High Risk Profile ({conf}% confidence)\n\n"
                                f"- **Identified Vitals:** Blood Pressure: `{int(vitals_payload['SystolicBP'])}/{int(vitals_payload['DiastolicBP'])} mmHg` | Blood Glucose: `{vitals_payload['BS']} mmol/L` | Age: `{int(vitals_payload['Age'])}`\n"
                                f"- **Clinical Assessment:** {guidance}\n"
                                f"- **Probability Matrix:** High Risk: `{classes.get('High Risk (1)', 0.0) * 100:.1f}%` | Low Risk: `{classes.get('Low Risk (0)', 0.0) * 100:.1f}%`\n\n"
                                "🚨 **Clinical Action:** *Please contact your obstetrician or attend a maternity triage clinic promptly for comprehensive evaluation.*"
                            )
                        else:
                            reply = (
                                f"### 🟢 Clinical Risk Assessment: Low Risk Profile ({conf}% confidence)\n\n"
                                f"- **Identified Vitals:** Blood Pressure: `{int(vitals_payload['SystolicBP'])}/{int(vitals_payload['DiastolicBP'])} mmHg` | Blood Glucose: `{vitals_payload['BS']} mmol/L` | Age: `{int(vitals_payload['Age'])}`\n"
                                f"- **Clinical Assessment:** {guidance}\n"
                                f"- **Probability Matrix:** Low Risk: `{classes.get('Low Risk (0)', 0.0) * 100:.1f}%` | High Risk: `{classes.get('High Risk (1)', 0.0) * 100:.1f}%`\n\n"
                                "👉 **Clinical Action:** *Continue scheduled antenatal checkups, maintain balanced hydration, and track fetal kick counts.*"
                            )
                    except Exception:
                        reply = "⚠️ **Backend API Unreachable:** Ensure the FastAPI server is running (`uvicorn app:app --reload --port 8000`)."
            else:
                with st.spinner("Retrieving verified ACOG & WHO guidelines..."):
                    rag_res = retrieve_clinical_guidance(active_prompt)

                    if rag_res.get("status") == "success":
                        alert_banner = "🚨 **EMERGENCY SYMPTOM DETECTED** - Seek emergency obstetrical care immediately!\n\n" if rag_res.get("is_emergency") else ""
                        reply = (
                            alert_banner +
                            f"### 📋 {rag_res.get('topic', 'Clinical Topic')} ({rag_res.get('subtopic', '')})\n"
                            f"**Pregnancy Stage:** `{rag_res.get('pregnancy_stage', 'All Trimesters')}` | **Evidence Level:** `{rag_res.get('evidence_level', 'A')}`\n\n"
                            f"{rag_res.get('recommendation', '')}\n\n"
                            "---\n"
                            f"**Source:** {rag_res.get('guideline_reference', '')} (*{rag_res.get('source_org', 'ACOG/WHO')}*)\n\n"
                            f"[🔗 Official Guideline Documentation]({rag_res.get('source_url', '#')})"
                        )
                    else:
                        reply = (
                            f"💬 {rag_res.get('message', 'Please consult your healthcare provider.')}\n\n"
                            "⚠️ *Educational guidance only. Always confirm clinical decisions with your obstetrician or midwife.*"
                        )

            st.markdown(reply)
            st.session_state.messages.append({"role": "assistant", "content": reply})

    st.markdown('<div class="disclaimer-box">⚠️ <b>Medical Disclaimer:</b> This AI assistant is intended for clinical decision support and educational reference only. It does not substitute professional medical diagnosis, treatment, or direct physician care.</div>', unsafe_allow_html=True)

# ---------------------------------------------------------
# TAB 2: Direct Physiological Risk Calculator
# ---------------------------------------------------------
with tab_calculator:
    st.subheader("🎛️ Direct Physiological Risk Calculator")
    st.caption("Input maternal clinical metrics directly for instant machine learning risk profiling.")

    calc_col1, calc_col2 = st.columns(2)

    with calc_col1:
        st.markdown("#### Primary Physiological Vitals")
        calc_age = st.slider("Maternal Age (Years)", min_value=15, max_value=55, value=29, step=1)
        calc_sys = st.slider("Systolic Blood Pressure (mmHg)", min_value=70, max_value=200, value=120, step=1)
        calc_dia = st.slider("Diastolic Blood Pressure (mmHg)", min_value=40, max_value=130, value=80, step=1)
        calc_bs = st.slider("Blood Glucose / Sugar (mmol/L)", min_value=3.0, max_value=20.0, value=6.2, step=0.1)

    with calc_col2:
        st.markdown("#### Secondary Biometrics & History")
        calc_hr = st.slider("Resting Heart Rate (bpm)", min_value=50, max_value=140, value=76, step=1)
        calc_temp = st.slider("Body Temperature (°F)", min_value=96.0, max_value=104.0, value=98.6, step=0.1)
        calc_bmi = st.slider("Body Mass Index (BMI)", min_value=16.0, max_value=48.0, value=24.5, step=0.1)
        
        st.markdown("#### Clinical Risk Modifiers")
        c_prev = st.checkbox("Previous Pregnancy Complications", value=False)
        c_p_diab = st.checkbox("Pre-existing Diabetes Mellitus", value=False)
        c_g_diab = st.checkbox("Current Gestational Diabetes Mellitus", value=False)

    calc_btn = st.button("⚡ Evaluate Physiological Risk Profile", type="primary", use_container_width=True)

    if calc_btn:
        map_val = calc_dia + (calc_sys - calc_dia) / 3.0
        pp_val = calc_sys - calc_dia
        high_bs_flag = 1 if calc_bs >= 7.8 else 0
        high_age_flag = 1 if calc_age >= 35 else 0
        htn_risk = 1.0 if (calc_sys >= 140 or calc_dia >= 90) else 0.0
        metabolic_score = (1.0 if high_bs_flag else 0.0) + (1.0 if c_p_diab or c_g_diab else 0.0)

        payload = {
            "Age": float(calc_age),
            "SystolicBP": float(calc_sys),
            "DiastolicBP": float(calc_dia),
            "BS": float(calc_bs),
            "Body Temp": float(calc_temp),
            "BMI": float(calc_bmi),
            "HeartRate": float(calc_hr),
            "MAP": round(map_val, 2),
            "PulsePressure": round(pp_val, 2),
            "High_BS_Flag": high_bs_flag,
            "High_Risk_Age": high_age_flag,
            "Metabolic_Risk_Score": metabolic_score,
            "Hypertension_Risk": htn_risk,
            "Previous Complications": 1.0 if c_prev else 0.0,
            "Preexisting Diabetes": 1.0 if c_p_diab else 0.0,
            "Gestational Diabetes": 1.0 if c_g_diab else 0.0,
            "Mental Health": 0.0
        }

        with st.spinner("Computing probability distribution from ensemble pipeline..."):
            try:
                res_data = call_predict_api(payload)
                pred_label = res_data.get("prediction", "Low Risk")
                conf_val = res_data.get("confidence_pct", 95.0)
                probas = res_data.get("class_probabilities", {})

                st.divider()

                m_col1, m_col2, m_col3, m_col4 = st.columns(4)
                with m_col1:
                    st.metric("Clinical Risk", pred_label, delta="High Risk" if pred_label == "High Risk" else "Normal", delta_color="inverse")
                with m_col2:
                    st.metric("Model Confidence", f"{conf_val}%")
                with m_col3:
                    st.metric("Mean Arterial Pressure", f"{map_val:.1f} mmHg")
                with m_col4:
                    st.metric("Pulse Pressure", f"{pp_val:.0f} mmHg")

                # Visual Alert Box
                if pred_label == "High Risk":
                    st.markdown("""
                    <div class="risk-card-high">
                        <h4 style="color: #b91c1c; margin-top: 0;">🚨 HIGH RISK STRATIFICATION DETECTED</h4>
                        <p style="color: #7f1d1d; margin-bottom: 0;">
                            Patient exhibits physiological markers exceeding standard safety thresholds. Elevated risk of hypertensive disorders of pregnancy (gestational hypertension, preeclampsia) or metabolic dysregulation.
                        </p>
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    st.markdown("""
                    <div class="risk-card-low">
                        <h4 style="color: #15803d; margin-top: 0;">🟢 LOW RISK STRATIFICATION</h4>
                        <p style="color: #14532d; margin-bottom: 0;">
                            Physiological indicators remain within established low-risk baseline parameters. Standard antenatal schedule is appropriate.
                        </p>
                    </div>
                    """, unsafe_allow_html=True)

                st.markdown("##### Probability Breakdown")
                p_high = probas.get("High Risk (1)", 0.0)
                p_low = probas.get("Low Risk (0)", 1.0)
                st.progress(float(p_high), text=f"High Risk Probability: {p_high*100:.1f}% | Low Risk Probability: {p_low*100:.1f}%")

            except Exception:
                st.error("⚠️ Failed to connect to FastAPI microservice. Ensure `uvicorn app:app --reload --port 8000` is active.")

# ---------------------------------------------------------
# TAB 3: Clinical Guidelines & Emergency Triage
# ---------------------------------------------------------
with tab_guidelines:
    st.subheader("📚 Verified Clinical Guidelines & Emergency Matrix")
    st.markdown("Search verified clinical consensus from the **American College of Obstetricians and Gynecologists (ACOG)** and the **World Health Organization (WHO)**.")

    search_query = st.text_input("🔍 Search clinical topic (e.g., Gestational Diabetes, Preeclampsia, Iron Deficiency, Kick Counts):")
    if search_query:
        with st.spinner("Searching semantic knowledgebase..."):
            res = retrieve_clinical_guidance(search_query)
            if res.get("status") == "success":
                st.success(f"**Found Guideline:** {res.get('topic')} — {res.get('subtopic')}")
                st.markdown(f"**Recommendation:** {res.get('recommendation')}")
                st.caption(f"Source: {res.get('guideline_reference')} ({res.get('source_org')})")
            else:
                st.info(res.get("message", "No exact guideline match found."))

    st.divider()

    st.markdown("#### 🚨 Emergency Obstetric Triage Protocol")
    st.table([
        {"Symptom": "Systolic BP ≥ 160 or Diastolic BP ≥ 110", "Risk Implication": "Severe Preeclampsia / Eclampsia Emergency", "Action Protocol": "Immediate ER triage, IV antihypertensives"},
        {"Symptom": "Severe constant right upper quadrant / epigastric pain", "Risk Implication": "HELLP Syndrome hepatic distension", "Action Protocol": "STAT Liver enzymes & platelet count"},
        {"Symptom": "Sudden vision loss, scotoma, or unyielding headache", "Risk Implication": "Cerebral edema / imminent seizure risk", "Action Protocol": "Immediate magnesium sulfate prophylaxis assessment"},
        {"Symptom": "Persistent vaginal bleeding / fluid leakage", "Risk Implication": "Placental abruption / Preterm premature rupture", "Action Protocol": "Continuous fetal monitoring & sterile speculum exam"},
        {"Symptom": "Noticeable decrease or cessation in fetal kicks", "Risk Implication": "Fetal hypoxia / placental insufficiency", "Action Protocol": "Non-Stress Test (NST) & Biophysical Profile (BPP)"}
    ])
