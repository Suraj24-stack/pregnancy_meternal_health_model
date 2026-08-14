import streamlit as st
import requests
import json

# Set up page configuration
st.set_page_config(
    page_title="Maternal Care AI Assistant",
    page_icon="🤰",
    layout="centered"
)

st.title("🤰 Maternal & Family Health AI Assistant")
st.caption("Empathetic pregnancy support and real-time physiological risk evaluation.")

# Initialize chat history in session state
if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant", 
            "content": "Hello! I am here to support you and your family throughout your pregnancy journey. You can ask me questions or enter your vitals below for a clinical risk evaluation."
        }
    ]

# Sidebar for Quick Vitals Evaluation Input
with st.sidebar:
    st.header("🩺 Enter Patient Vitals")
    age = st.number_input("Age", min_value=12, max_value=60, value=30)
    sys_bp = st.number_input("Systolic BP (mmHg)", min_value=70.0, max_value=220.0, value=130.0)
    dia_bp = st.number_input("Diastolic BP (mmHg)", min_value=40.0, max_value=140.0, value=85.0)
    bs = st.number_input("Blood Glucose / BS (mmol/L)", min_value=2.0, max_value=30.0, value=7.2)
    body_temp = st.number_input("Body Temperature (°F)", min_value=95.0, max_value=106.0, value=98.6)
    bmi = st.number_input("BMI", min_value=14.0, max_value=60.0, value=24.5)
    heart_rate = st.number_input("Heart Rate (bpm)", min_value=40.0, max_value=160.0, value=76.0)

    evaluate_btn = st.button("Evaluate Maternal Risk", type="primary")

# Display previous conversation
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# Trigger evaluation from sidebar button
if evaluate_btn:
    # Build payload aligned with training features
    map_val = dia_bp + (sys_bp - dia_bp) / 3.0
    pulse_pres = sys_bp - dia_bp
    high_bs = 1 if bs >= 7.8 else 0
    high_age = 1 if age >= 35 else 0

    api_payload = {
        "Age": float(age),
        "SystolicBP": float(sys_bp),
        "DiastolicBP": float(dia_bp),
        "BS": float(bs),
        "Body Temp": float(body_temp),
        "BMI": float(bmi),
        "HeartRate": float(heart_rate),
        "MAP": float(map_val),
        "PulsePressure": float(pulse_pres),
        "High_BS_Flag": high_bs,
        "High_Risk_Age": high_age,
        "Metabolic_Risk_Score": float(high_bs + (1 if bmi >= 30 else 0)),
        "Hypertension_Risk": 1.0 if (sys_bp >= 140 or dia_bp >= 90) else 0.0,
        "Previous Complications": 0.0,
        "Preexisting Diabetes": 0.0,
        "Gestational Diabetes": 0.0,
        "Mental Health": 0.0
    }

    user_msg = f"📊 Submitted vitals for assessment: Age {age}, BP {sys_bp}/{dia_bp}, BS {bs} mmol/L, BMI {bmi}"
    st.session_state.messages.append({"role": "user", "content": user_msg})
    with st.chat_message("user"):
        st.markdown(user_msg)

    with st.chat_message("assistant"):
        with st.spinner("Calling Risk API Engine..."):
            try:
                response = requests.post("http://127.0.0.1:8000/predict", json=api_payload, timeout=5)
                res_data = response.json()

                risk_status = res_data.get("prediction", "Low Risk")
                conf = res_data.get("confidence_pct", 95.0)
                guidance = res_data.get("clinical_guidance", "")

                if risk_status == "High Risk":
                    reply = (
                        f"⚠️ **Clinical Alert: Elevated Risk Profile** ({conf}% confidence)\n\n"
                        f"• **Prediction:** {risk_status}\n"
                        f"• **Clinical Action:** {guidance}\n\n"
                        f"👉 *Please consult your obstetrician or healthcare clinic promptly.*"
                    )
                else:
                    reply = (
                        f"🟢 **Status Normal: Low Risk Profile** ({conf}% confidence)\n\n"
                        f"• **Prediction:** {risk_status}\n"
                        f"• **Clinical Action:** {guidance}\n\n"
                        f"👉 *Continue regular hydration, prenatal vitamins, and routine scheduled checkups.*"
                    )
            except Exception as e:
                reply = f"⚠️ Could not reach Prediction API on http://127.0.0.1:8000. Ensure your FastAPI server is running with `uvicorn app:app --reload --port 8000`."

            st.markdown(reply)
            st.session_state.messages.append({"role": "assistant", "content": reply})

# User Chat Input
if user_prompt := st.chat_input("Ask a question about pregnancy care or nutrition..."):
    st.session_state.messages.append({"role": "user", "content": user_prompt})
    with st.chat_message("user"):
        st.markdown(user_prompt)

    with st.chat_message("assistant"):
        # General pregnancy guidance response
        reply = (
            f"Thank you for reaching out! Regarding **'{user_prompt}'**: "
            "For general trimester care, ensure adequate hydration (8-10 glasses/day), "
            "take 400mcg of folic acid daily, and keep track of your regular prenatal appointments. "
            "If you are experiencing severe cramping, bleeding, or dizziness, please contact your maternity provider immediately."
        )
        st.markdown(reply)
        st.session_state.messages.append({"role": "assistant", "content": reply})