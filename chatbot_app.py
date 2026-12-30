import streamlit as st
import requests
import re
from rag_engine.retriever import retrieve_clinical_guidance

st.set_page_config(
    page_title="Maternal & Family Health AI Assistant",
    page_icon="🤰",
    layout="centered"
)

st.title("🤰 Maternal & Family Health AI Assistant")
st.caption("Evidence-based clinical guidance (ACOG & WHO) and real-time physiological risk evaluation.")

if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": "Hello! I am your maternal health assistant. You can ask any pregnancy-related questions or submit vitals (e.g., BP 140/90, Sugar 8.5, Age 32) for an instant clinical risk evaluation."
        }
    ]

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

def parse_vitals_from_text(text: str):
    text_lower = text.lower()
    bp_match = re.search(r'(?:bp|blood pressure)?\s*(\d{2,3})\s*/\s*(\d{2,3})', text_lower)
    bs_match = re.search(r'(?:bs|sugar|glucose)\s*(?:is|=|:)?\s*(\d+(?:\.\d+)?)', text_lower)
    age_match = re.search(r'(?:age)\s*(?:is|=|:)?\s*(\d{2})', text_lower)

    if bp_match or bs_match:
        sys_bp = float(bp_match.group(1)) if bp_match else 120.0
        dia_bp = float(bp_match.group(2)) if bp_match else 80.0
        bs_val = float(bs_match.group(1)) if bs_match else 6.5
        age_val = float(age_match.group(1)) if age_match else 28.0

        return {
            "Age": age_val,
            "SystolicBP": sys_bp,
            "DiastolicBP": dia_bp,
            "BS": bs_val,
            "Body Temp": 98.6,
            "BMI": 24.0,
            "HeartRate": 75.0,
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

if user_input := st.chat_input("Ask a question or enter vitals..."):
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    with st.chat_message("assistant"):
        vitals_payload = parse_vitals_from_text(user_input)

        if vitals_payload:
            with st.spinner("Evaluating physiological risk through ML Engine..."):
                try:
                    resp = requests.post("http://127.0.0.1:8000/predict", json=vitals_payload, timeout=5)
                    data = resp.json()
                    risk = data.get("prediction", "Low Risk")
                    conf = data.get("confidence_pct", 95.0)
                    guidance = data.get("clinical_guidance", "")

                    if risk == "High Risk":
                        reply = (
                            "⚠️ **Clinical Risk Assessment: High Risk Profile** (" + str(conf) + "% confidence)\n\n"
                            "- **Identified Vitals:** BP: " + str(int(vitals_payload['SystolicBP'])) + "/" + str(int(vitals_payload['DiastolicBP'])) + " mmHg, Sugar: " + str(vitals_payload['BS']) + " mmol/L\n"
                            "- **Clinical Recommendation:** " + str(guidance) + "\n\n"
                            "🚨 *Please contact your obstetrician or visit a maternity clinic immediately.*"
                        )
                    else:
                        reply = (
                            "🟢 **Clinical Risk Assessment: Low Risk Profile** (" + str(conf) + "% confidence)\n\n"
                            "- **Identified Vitals:** BP: " + str(int(vitals_payload['SystolicBP'])) + "/" + str(int(vitals_payload['DiastolicBP'])) + " mmHg, Sugar: " + str(vitals_payload['BS']) + " mmol/L\n"
                            "- **Guidance:** " + str(guidance) + "\n\n"
                            "👉 *Continue routine antenatal checkups, balanced nutrition, and hydration.*"
                        )
                except Exception:
                    reply = "⚠️ Unable to connect to the Risk Prediction API. Ensure your FastAPI server is running on port 8000 (`uvicorn app:app --reload --port 8000`)."
        else:
            with st.spinner("Searching verified ACOG & WHO guidelines..."):
                rag_res = retrieve_clinical_guidance(user_input)

                if rag_res["status"] == "success":
                    alert_banner = "🚨 **EMERGENCY SYMPTOM DETECTED** - Seek immediate medical care!\n\n" if rag_res["is_emergency"] else ""
                    reply = (
                        alert_banner +
                        "### 📋 " + str(rag_res['topic']) + " (" + str(rag_res['subtopic']) + ")\n" +
                        "**Pregnancy Stage:** " + str(rag_res['pregnancy_stage']) + " | **Evidence Level:** " + str(rag_res['evidence_level']) + "\n\n" +
                        str(rag_res['recommendation']) + "\n\n" +
                        "---\n" +
                        "**Source:** " + str(rag_res['guideline_reference']) + " (*" + str(rag_res['source_org']) + "*)\n\n" +
                        "[Official Clinical Guideline Link](" + str(rag_res['source_url']) + ")"
                    )
                else:
                    reply = (
                        "💬 " + str(rag_res['message']) + "\n\n" +
                        "⚠️ *Disclaimer: This assistant provides evidence-based educational information and does not replace personalized medical advice from your physician.*"
                    )

        st.markdown(reply)
        st.session_state.messages.append({"role": "assistant", "content": reply})
