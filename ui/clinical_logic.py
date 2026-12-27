"""Backend integration, vitals parsing, 5-tier clinical priority classification, and response formatting."""

import re
import requests

from rag_engine.verifier import verify_and_regenerate_response

BACKEND_BASE_URL = "http://127.0.0.1:8000"

SYSTEM_PROMPT = (
    "You are an evidence-based Pregnancy and Maternal Healthcare AI Assistant, dedicated exclusively to providing "
    "medically accurate, clinically relevant, patient-friendly, and safety-first educational guidance on pregnancy, "
    "antenatal care, maternal nutrition, fetal development, pregnancy symptoms, maternal complications, physiological risk "
    "assessment, labor, childbirth, postpartum recovery, breastfeeding, medications, supplements, and maternal emergencies. "
    "Base all clinical recommendations on verified WHO, ACOG, NICE, RCOG, and NHS guidelines with authentic titles, "
    "publication dates, and official links; never fabricate references. "
    "Consider gestational age, symptom severity, medical history, and individual risk factors. "
    "Classify urgency using NORMAL (Green), LOW (Blue), MODERATE (Yellow), HIGH (Orange), and EMERGENCY (Red), "
    "provide practical safety instructions and relevant follow-up questions without delaying emergency treatment, "
    "communicate uncertainty honestly, use plain everyday language, distinguish general guidance from individualized "
    "medical advice, and never claim guaranteed accuracy or independent medical validation. "
    "Core Principle: Patient Safety > Medical Accuracy > Clinical Evidence > Patient-Friendly Clarity > Personalization."
)


def check_backend_health() -> tuple[bool, dict | None]:
    """Verify connectivity to the FastAPI risk assessment service."""
    try:
        resp = requests.get(f"{BACKEND_BASE_URL}/health", timeout=2)
        if resp.status_code == 200:
            return True, resp.json()
    except Exception:
        pass
    return False, None


def call_predict_api(payload: dict) -> dict:
    """Execute physiological risk screening against the FastAPI backend."""
    resp = requests.post(f"{BACKEND_BASE_URL}/predict", json=payload, timeout=5)
    resp.raise_for_status()
    return resp.json()


def build_vitals_payload(
    age: float,
    sys_bp: float,
    dia_bp: float,
    bs_val: float,
    hr_val: float = 76.0,
    temp_val: float = 98.6,
    bmi_val: float = 24.5,
    prev_comp: bool = False,
    pre_diab: bool = False,
    gest_diab: bool = False,
) -> dict:
    """Build exact feature payload expected by the FastAPI /predict endpoint."""
    map_val = dia_bp + (sys_bp - dia_bp) / 3.0
    pp_val = sys_bp - dia_bp
    high_bs_flag = 1 if bs_val >= 7.8 else 0
    high_age_flag = 1 if (age >= 35 or age <= 18) else 0
    htn_risk = float((1 if (sys_bp >= 140 or dia_bp >= 90) else 0) + (1 if prev_comp else 0))
    metabolic_score = (1.0 if high_bs_flag else 0.0) + (1.0 if (pre_diab or gest_diab) else 0.0)

    return {
        "Age": float(age),
        "SystolicBP": float(sys_bp),
        "DiastolicBP": float(dia_bp),
        "BS": float(bs_val),
        "Body Temp": float(temp_val),
        "BMI": float(bmi_val),
        "HeartRate": float(hr_val),
        "MAP": round(map_val, 2),
        "PulsePressure": round(pp_val, 2),
        "High_BS_Flag": high_bs_flag,
        "High_Risk_Age": high_age_flag,
        "Metabolic_Risk_Score": metabolic_score,
        "Hypertension_Risk": htn_risk,
        "Previous Complications": 1.0 if prev_comp else 0.0,
        "Preexisting Diabetes": 1.0 if pre_diab else 0.0,
        "Gestational Diabetes": 1.0 if gest_diab else 0.0,
        "Mental Health": 0.0,
    }


def parse_vitals_from_text(text: str) -> tuple[dict | None, list[str], list[str]]:
    """
    Extract physiological vitals from conversational text.
    Returns (payload_or_none, provided_field_labels, assumed_default_labels).
    """
    text_lower = text.lower()
    bp_match = re.search(r'(?:bp|blood\s*pressure)?\s*(\d{2,3})\s*/\s*(\d{2,3})', text_lower)
    bs_match = re.search(r'(?:bs|sugar|glucose|blood\s*sugar)\s*(?:is|=|:)?\s*(\d+(?:\.\d+)?)', text_lower)
    age_match = re.search(r'(?:age)\s*(?:is|=|:)?\s*(\d{2})', text_lower)
    hr_match = re.search(r'(?:hr|heart\s*rate|pulse)\s*(?:is|=|:)?\s*(\d{2,3})', text_lower)
    temp_match = re.search(r'(?:temp|temperature)\s*(?:is|=|:)?\s*(\d{2,3}(?:\.\d+)?)', text_lower)
    bmi_match = re.search(r'(?:bmi)\s*(?:is|=|:)?\s*(\d{2}(?:\.\d+)?)', text_lower)

    if not (bp_match or bs_match):
        return None, [], []

    provided = []
    assumed = []

    if bp_match:
        sys_bp = float(bp_match.group(1))
        dia_bp = float(bp_match.group(2))
        provided.append("Blood Pressure")
    else:
        sys_bp, dia_bp = 120.0, 80.0
        assumed.append("Blood Pressure (120/80 mmHg)")

    if bs_match:
        bs_val = float(bs_match.group(1))
        provided.append("Blood Glucose")
    else:
        bs_val = 6.0
        assumed.append("Blood Glucose (6.0 mmol/L)")

    if age_match:
        age_val = float(age_match.group(1))
        provided.append("Maternal Age")
    else:
        age_val = 28.0
        assumed.append("Maternal Age (28 yrs)")

    if hr_match:
        hr_val = float(hr_match.group(1))
        provided.append("Heart Rate")
    else:
        hr_val = 76.0
        assumed.append("Heart Rate (76 bpm)")

    if temp_match:
        temp_val = float(temp_match.group(1))
        provided.append("Body Temperature")
    else:
        temp_val = 98.6
        assumed.append("Body Temp (98.6°F)")

    if bmi_match:
        bmi_val = float(bmi_match.group(1))
        provided.append("BMI")
    else:
        bmi_val = 24.5

    payload = build_vitals_payload(
        age=age_val,
        sys_bp=sys_bp,
        dia_bp=dia_bp,
        bs_val=bs_val,
        hr_val=hr_val,
        temp_val=temp_val,
        bmi_val=bmi_val,
    )
    return payload, provided, assumed


def classify_vitals_priority(vitals: dict, api_result: dict) -> dict:
    """
    Classify physiological vitals + ML screening output into a 5-tier clinical priority:
    - normal (Green)
    - low (Blue)
    - moderate (Yellow)
    - high (Orange)
    - emergency (Red)
    """
    sys_bp = float(vitals.get("SystolicBP", 120.0))
    dia_bp = float(vitals.get("DiastolicBP", 80.0))
    bs_val = float(vitals.get("BS", 6.0))
    hr_val = float(vitals.get("HeartRate", 76.0))
    temp_val = float(vitals.get("Body Temp", 98.6))
    age_val = float(vitals.get("Age", 28.0))
    has_modifiers = any([
        vitals.get("Previous Complications", 0.0) > 0,
        vitals.get("Preexisting Diabetes", 0.0) > 0,
        vitals.get("Gestational Diabetes", 0.0) > 0,
    ])

    pred_label = api_result.get("prediction", "Low Risk")
    probas = api_result.get("class_probabilities", {})
    p_high = float(probas.get("High Risk (1)", 1.0 if pred_label == "High Risk" else 0.0))

    severe_bp = sys_bp >= 160 or dia_bp >= 110
    high_bp = sys_bp >= 140 or dia_bp >= 90
    elevated_bp = (120 <= sys_bp < 140) or (80 <= dia_bp < 90)
    high_bs = bs_val >= 7.8
    borderline_bs = 7.0 <= bs_val < 7.8
    high_fever = temp_val >= 100.4
    high_hr = hr_val >= 120
    elevated_hr = 100 < hr_val < 120

    reasons = []
    if severe_bp:
        reasons.append(f"Blood pressure ({int(sys_bp)}/{int(dia_bp)} mmHg) is in the severe hypertension range (>= 160/110 mmHg).")
    elif high_bp:
        reasons.append(f"Blood pressure ({int(sys_bp)}/{int(dia_bp)} mmHg) exceeds the pregnancy hypertension threshold (>= 140/90 mmHg).")
    elif elevated_bp:
        reasons.append(f"Blood pressure ({int(sys_bp)}/{int(dia_bp)} mmHg) is slightly elevated above the normal < 120/80 mmHg range.")

    if high_bs:
        reasons.append(f"Blood glucose ({bs_val:.1f} mmol/L) is above the standard post-meal pregnancy target (< 7.8 mmol/L).")
    elif borderline_bs:
        reasons.append(f"Blood glucose ({bs_val:.1f} mmol/L) is near the upper end of the expected pregnancy range.")

    if high_fever:
        reasons.append(f"Body temperature ({temp_val:.1f}°F) indicates a fever requiring urgent clinical review.")
    if high_hr:
        reasons.append(f"Resting heart rate ({int(hr_val)} bpm) is significantly elevated.")
    elif elevated_hr:
        reasons.append(f"Resting heart rate ({int(hr_val)} bpm) is mildly above the typical maternal resting range (70–100 bpm).")
    if age_val >= 35:
        reasons.append(f"Maternal age ({int(age_val)} years) benefits from closer routine antenatal monitoring.")
    if has_modifiers:
        reasons.append("Selected pregnancy history or diabetes factors call for closer personalized clinical follow-up.")

    # 5-tier Priority decision matrix
    if severe_bp or high_fever or high_hr or (pred_label == "High Risk" and p_high >= 0.75):
        priority = "emergency"
        is_emergency = True
    elif high_bp or (high_bs and pred_label == "High Risk") or (pred_label == "High Risk" and p_high >= 0.65):
        priority = "high"
        is_emergency = False
    elif elevated_bp or high_bs or borderline_bs or elevated_hr or (0.35 <= p_high < 0.65):
        priority = "moderate"
        is_emergency = False
    elif has_modifiers or age_val >= 35:
        priority = "low"
        is_emergency = False
    else:
        priority = "normal"
        is_emergency = False

    # Individual vital chips for clear scannability
    bp_status = "emergency" if severe_bp else ("high" if high_bp else ("moderate" if elevated_bp else "normal"))
    bs_status = "high" if high_bs else ("moderate" if borderline_bs else "normal")
    hr_status = "emergency" if high_hr else ("moderate" if elevated_hr else "normal")

    vital_chips = [
        {"label": "Blood Pressure", "value": f"{int(sys_bp)}/{int(dia_bp)} mmHg", "status": bp_status},
        {"label": "Blood Glucose", "value": f"{bs_val:.1f} mmol/L", "status": bs_status},
        {"label": "Maternal Age", "value": f"{int(age_val)} yrs", "status": "low" if age_val >= 35 else "normal"},
        {"label": "Heart Rate", "value": f"{int(hr_val)} bpm", "status": hr_status},
    ]

    return {
        "priority": priority,
        "is_emergency": is_emergency,
        "severe_bp": severe_bp,
        "reasons": reasons,
        "vital_chips": vital_chips,
    }


def build_vitals_response(
    vitals: dict,
    api_result: dict,
    provided_fields: list[str] | None = None,
    assumed_defaults: list[str] | None = None,
) -> tuple[dict, str]:
    """Build a structured clinical response dict and a clean plain-text export version for vitals."""
    cls = classify_vitals_priority(vitals, api_result)
    priority = cls["priority"]
    is_emergency = cls["is_emergency"]

    if priority == "emergency":
        title = "Emergency Maternal Vitals Alert — Immediate Obstetric Care Required"
        if cls["severe_bp"]:
            emergency_message = (
                "Your blood pressure reading is in the severe range (>= 160/110 mmHg). "
                "Please seek immediate emergency obstetric care or go to your nearest maternity triage unit right away."
            )
        else:
            emergency_message = (
                "Critical physiological readings were detected. "
                "Please contact your maternity triage unit, obstetrician, or local emergency services immediately—do not wait for a routine appointment."
            )
        summary = (
            "Based on the readings you shared, this screening indicates an **EMERGENCY (Red)** maternal risk profile. "
            + (" ".join(cls["reasons"]) if cls["reasons"] else "Readings fall in a critical range requiring immediate care.")
        )
        actions = [
            "Seek immediate in-person evaluation at your nearest maternity triage unit or emergency department.",
            "Do not drive yourself if you feel dizzy, short of breath, or have visual changes.",
            "Bring a record of your recent blood pressure, glucose, and temperature readings.",
        ]
        precautions = [
            "Do not take unprescribed medications to lower blood pressure or mask a severe headache before being evaluated.",
        ]
        warning_signs = [
            "Severe headache, blurry vision or flashing lights, upper right abdominal pain, chest pain, shortness of breath, or decreased fetal movement."
        ]
    elif priority == "high":
        title = "High Priority Vitals — Prompt Clinical Evaluation Recommended"
        emergency_message = None
        summary = (
            "Based on the readings you shared, this screening indicates a **HIGH (Orange)** maternal risk profile. "
            + (" ".join(cls["reasons"]) if cls["reasons"] else "Readings exceed standard pregnancy thresholds and need prompt obstetric review.")
        )
        actions = [
            "Contact your obstetrician, midwife, or maternity triage clinic promptly today to review these measurements.",
            "If checking blood pressure at home, rest quietly for 5 minutes and repeat once—do not delay urgent care if readings remain >= 140/90 mmHg or if you feel unwell.",
            "Keep a dated log of your readings to share with your care team.",
        ]
        precautions = [
            "Avoid strenuous exertion and monitor closely for any new symptoms while awaiting clinical review.",
        ]
        warning_signs = [
            "Blood pressure >= 160/110 mmHg, severe headache, vision changes, upper right abdominal pain, sudden swelling, or decreased fetal movement."
        ]
    elif priority == "moderate":
        title = "Moderate Priority — Closer Monitoring & Follow-Up Suggested"
        emergency_message = None
        summary = (
            "This screening indicates a **MODERATE (Yellow)** profile. While these readings do not immediately signal an emergency on their own, "
            + (" ".join(cls["reasons"]) if cls["reasons"] else "some indicators sit near clinical thresholds and merit closer attention.")
        )
        actions = [
            "Share these readings with your obstetrician or midwife so they can advise whether earlier follow-up or repeat testing is needed.",
            "Keep a brief daily log of blood pressure and/or blood glucose readings (with date and time) to help your clinician spot trends.",
            "Maintain steady hydration, balanced meals, and rest, and seek prompt care if readings rise into the high range (>= 140/90 mmHg or >= 7.8 mmol/L).",
        ]
        precautions = [
            "Use a properly sized upper-arm cuff after resting quietly for 5 minutes before re-checking blood pressure.",
        ]
        warning_signs = [
            "Readings rising to >= 140/90 mmHg, persistent headache, visual changes, or reduced fetal movement."
        ]
    elif priority == "low":
        title = "Low Priority — Routine Care With Personalized Monitoring"
        emergency_message = None
        summary = (
            "This screening indicates a **LOW (Blue)** profile. Your current vitals are within typical pregnancy ranges, "
            + (" ".join(cls["reasons"]) if cls["reasons"] else "with mild background factors that benefit from routine personalized follow-up.")
        )
        actions = [
            "Continue your scheduled antenatal visits and share any relevant medical or pregnancy history with your care team.",
            "Stay well hydrated, follow balanced pregnancy nutrition, and maintain your routine monitoring plan.",
        ]
        precautions = [
            "Do not skip scheduled screenings (such as glucose or blood pressure checks) even when you feel well.",
        ]
        warning_signs = [
            "Any new headache, vision changes, vaginal bleeding, fluid leakage, fever, or decreased fetal movement."
        ]
    else:
        title = "Normal Vitals — Within Typical Pregnancy Reference Ranges"
        emergency_message = None
        summary = (
            "Based on the readings you shared, this screening indicates a **NORMAL (Green)** profile. "
            "Your blood pressure and blood glucose sit within typical ACOG/WHO baseline targets for routine antenatal care."
        )
        actions = [
            "Continue your scheduled prenatal visits and routine antenatal screenings.",
            "Stay well hydrated, follow balanced pregnancy nutrition, and monitor your baby's regular movement pattern in the third trimester.",
            "Always reach out to your care team if you notice new symptoms, even when home vitals appear normal.",
        ]
        precautions = [
            "Home vitals are a helpful snapshot, not a substitute for routine clinic blood pressure, urine, and fetal growth checks.",
        ]
        warning_signs = []

    # Clear uncertainty & non-diagnostic disclosure
    uncertainty_parts = [
        "This screening provides general educational guidance—not a personal medical diagnosis or confirmed clinical validation. "
        "Please confirm all health decisions with a qualified obstetrician or midwife."
    ]
    if assumed_defaults:
        uncertainty_parts.append(
            "Because only partial vitals were entered, standard baseline values were assumed for: "
            + ", ".join(assumed_defaults)
            + ". For a more complete check, use the Direct Physiological Risk Calculator."
        )

    follow_up_questions = [] if is_emergency else [
        "How many weeks pregnant are you (or how recently did you give birth)?",
        "Are you having any symptoms such as headache, vision changes, swelling, or unusual pain?",
        "Do you have any medical history such as high blood pressure, diabetes, or pre-eclampsia in a past pregnancy?",
    ]

    structured = {
        "kind": "vitals",
        "priority": priority,
        "is_emergency": is_emergency,
        "emergency_message": emergency_message,
        "title": title,
        "stage": "Physiological Screening",
        "summary": summary,
        "vital_chips": cls["vital_chips"],
        "recommended_actions": actions,
        "precautions": precautions,
        "warning_signs": warning_signs,
        "when_to_seek_care": [
            "Blood pressure >= 160/110 mmHg, severe headache, vision changes, vaginal bleeding, fluid leakage, or noticeably decreased fetal movement."
        ] if priority != "normal" else [],
        "follow_up_questions": follow_up_questions,
        "source_org": "ACOG / NICE / WHO",
        "guideline_reference": "ACOG Practice Bulletin No. 222 (2020) & NICE NG133 Hypertension in Pregnancy (Updated 2023) / WHO Antenatal Standards",
        "publication_date": "ACOG 2020 / NICE Updated April 2023",
        "source_url": "https://www.nice.org.uk/guidance/ng133",
        "uncertainty_note": " ".join(uncertainty_parts),
    }

    structured, _ = verify_and_regenerate_response(structured, query="maternal vitals screening")

    plain_lines = [
        f"PRIORITY: {priority.upper()}",
        title,
        "",
        summary.replace("**", ""),
        "",
        "Vitals Reviewed: " + " | ".join(f"{c['label']}: {c['value']}" for c in cls["vital_chips"]),
        "",
        "Recommended Actions:",
        *[f"- {a}" for a in actions],
    ]
    if precautions:
        plain_lines.extend(["", "Precautions:", *[f"- {p}" for p in precautions]])
    if warning_signs:
        plain_lines.extend(["", "Warning Signs:", *[f"- {w}" for w in warning_signs]])
    plain_lines.extend([
        "",
        f"Reference: {structured['guideline_reference']}",
        f"Note: {structured['uncertainty_note']}",
    ])
    return structured, "\n".join(plain_lines)


def extract_patient_context(
    query: str,
    stage: str | None = None,
    gestational_weeks: int | None = None,
    risk_factors: list[str] | None = None,
) -> dict:
    """Extract gestational age, symptom severity, and medical history/risk factors from text and sidebar state."""
    q = (query or "").lower()

    weeks = gestational_weeks
    if weeks is None:
        m = re.search(r"\b(\d{1,2})\s*(?:weeks?|wks?)\s*(?:pregnant|gestation|along)?\b", q)
        if m:
            w_val = int(m.group(1))
            if 1 <= w_val <= 44:
                weeks = w_val

    severity = None
    if any(w in q for w in ("severe", "extreme", "unbearable", "worst", "heavy", "intense")):
        severity = "severe"
    elif any(w in q for w in ("moderate", "worsening", "persistent", "increasing")):
        severity = "moderate"
    elif any(w in q for w in ("mild", "slight", "occasional", "light")):
        severity = "mild"

    detected_risks: list[str] = list(risk_factors or [])
    risk_patterns = [
        ("Chronic high blood pressure (hypertension)", ("chronic hypertension", "high blood pressure before", "history of hypertension")),
        ("Prior pre-eclampsia", ("prior preeclampsia", "previous preeclampsia", "previous pre-eclampsia", "preeclampsia before")),
        ("Diabetes or gestational diabetes", ("gestational diabetes", "gdm", "type 1 diabetes", "type 2 diabetes", "diabetic")),
        ("Multiple pregnancy (twins or more)", ("twins", "triplets", "multiple pregnancy", "multiple gestation")),
        ("Age 35 or older", ("over 35", "age 35", "36 years", "37 years", "38 years", "39 years", "40 years", "41 years", "42 years")),
    ]
    for label, kws in risk_patterns:
        if any(k in q for k in kws) and label not in detected_risks:
            detected_risks.append(label)

    return {
        "stage": stage if stage and stage != "All / Unspecified" else None,
        "gestational_weeks": weeks,
        "severity": severity,
        "risk_factors": detected_risks,
    }


def build_guideline_response(
    rag_res: dict,
    patient_context: dict | None = None,
    query: str = "",
) -> tuple[dict, str]:
    """Convert RAG retriever output into a verified structured priority card and plain-text export."""
    status = rag_res.get("status", "low_confidence")
    ctx = patient_context or {}

    if status == "simple_greeting":
        msg = rag_res.get("message", "Hello! How can I help you today?")
        return {"kind": "greeting", "message": msg}, msg

    if status == "introduction":
        caps = rag_res.get("capabilities", [])
        structured = {
            "kind": "introduction",
            "title": rag_res.get("title", "Welcome to your Maternal & Family Health AI Assistant"),
            "intro": rag_res.get("intro", ""),
            "capabilities": caps,
        }
        plain = structured["title"] + "\n" + structured["intro"].replace("**", "")
        return structured, plain

    if status == "off_topic":
        msg = rag_res.get(
            "message",
            "I am dedicated exclusively to pregnancy and maternal healthcare guidance. Please ask a pregnancy or maternal health question.",
        )
        structured = {
            "kind": "off_topic",
            "priority": "normal",
            "is_emergency": False,
            "emergency_message": None,
            "title": "Pregnancy & Maternal Healthcare Scope",
            "stage": "Scope Redirect",
            "summary": msg,
            "recommended_actions": [
                "Ask about pregnancy symptoms, antenatal care, maternal nutrition, fetal development, labor, postpartum recovery, breastfeeding, or medication safety.",
                "Share physiological vitals (e.g., BP 125/82, Sugar 6.5) for a 5-tier maternal risk screening.",
            ],
            "uncertainty_note": "This assistant is dedicated exclusively to evidence-based pregnancy and maternal healthcare education.",
        }
        plain = f"PRIORITY: NORMAL\n{structured['title']}\n\n{msg}"
        return structured, plain

    if status in ("low_confidence", "fallback"):
        is_emg = bool(rag_res.get("is_emergency", False))
        priority = "emergency" if is_emg else "moderate"
        msg = rag_res.get(
            "message",
            "I do not have a verified WHO, ACOG, CDC, NHS, or UNICEF guideline closely matching this question. Please consult your obstetrician or midwife.",
        )
        structured = {
            "kind": "uncertainty",
            "priority": priority,
            "is_emergency": is_emg,
            "emergency_message": (
                "Your message mentions symptoms that may require urgent obstetric evaluation. "
                "Please contact your maternity triage unit or emergency services right away."
            ) if is_emg else None,
            "title": "Unable to Match a Verified Guideline With Confidence",
            "stage": "Guidance Scope Notice",
            "summary": msg,
            "recommended_actions": [
                "Try rephrasing your question around a specific pregnancy topic (e.g., preeclampsia signs, nutrition, iron intake, kick counts, or blood pressure).",
                "Browse the verified topics in the Clinical Knowledge Base from the sidebar.",
                "Discuss personalized symptoms or medication questions directly with your obstetrician or midwife.",
            ],
            "uncertainty_note": (
                "To keep maternal health guidance safe and accurate, this assistant avoids guessing when a topic is outside its verified WHO, ACOG, CDC, NHS & UNICEF guideline library."
            ),
        }
        plain = f"PRIORITY: {priority.upper()}\n{structured['title']}\n\n{msg}\n\nNote: {structured['uncertainty_note']}"
        return structured, plain

    # Verified clinical guideline match
    priority = rag_res.get("priority_level", "normal")
    is_emg = bool(rag_res.get("is_emergency", False)) or priority == "emergency"
    severity = ctx.get("severity")
    ctx_risks = list(ctx.get("risk_factors") or [])
    ga_weeks = ctx.get("gestational_weeks")
    ctx_stage = ctx.get("stage")

    # Adjust non-emergency urgency upward if severe symptoms or high-risk medical history are reported
    if not is_emg:
        if severity == "severe" and priority in ("normal", "low", "moderate"):
            priority = "high"
        elif (severity == "moderate" or ctx_risks) and priority == "normal":
            priority = "low"

    topic = rag_res.get("topic", "Clinical Guidance")
    subtopic = rag_res.get("subtopic", "")
    title = f"{subtopic}" if subtopic else topic
    summary = rag_res.get("summary") or rag_res.get("recommendation", "")
    detail = rag_res.get("recommendation", "")
    actions = list(rag_res.get("recommended_actions", []))
    precautions = list(rag_res.get("precautions", []))
    warning_signs = list(rag_res.get("warning_signs", []))
    seek_care = list(rag_res.get("when_to_seek_care", []))

    emergency_message = None
    if is_emg:
        emergency_message = (
            "Urgent pregnancy warning sign detected. Please contact your maternity triage unit, "
            "obstetrician, midwife, or local emergency services right away — do not wait."
        )

    # Emergency Non-Delay Rule: never delay emergency treatment with follow-up questions;
    # keep targeted triage questions in a clearly separated non-delaying section when urgent.
    follow_up_questions = [] if is_emg else list(rag_res.get("follow_up_questions", []))
    non_delaying_follow_ups = list(rag_res.get("non_delaying_follow_up_questions", []))
    if is_emg and not non_delaying_follow_ups and rag_res.get("follow_up_questions"):
        non_delaying_follow_ups = list(rag_res.get("follow_up_questions", []))
    if not is_emg and not follow_up_questions:
        follow_up_questions = [
            "How many weeks pregnant are you, and when did these symptoms start?",
            "Are your symptoms mild, moderate, or getting stronger?",
            "Do you have any medical history (such as high blood pressure, diabetes, or past pregnancy complications)?",
        ]

    stage_display = rag_res.get("pregnancy_stage", "All Trimesters")
    if ga_weeks is not None:
        stage_display = f"{stage_display} · {ga_weeks} weeks"
    elif ctx_stage:
        stage_display = f"{stage_display} · {ctx_stage}"

    possible_causes = rag_res.get("possible_causes", [])
    expected_assessment = list(rag_res.get("expected_assessment", []) or [])
    severity_distinction = rag_res.get("severity_distinction", "")
    clinical_references = list(rag_res.get("clinical_references", []) or [])
    evidence_level = rag_res.get("evidence_level", "")
    structured = {
        "kind": "guideline",
        "priority": priority,
        "is_emergency": is_emg,
        "emergency_message": emergency_message,
        "title": title,
        "topic": topic,
        "stage": stage_display,
        "evidence_level": evidence_level,
        "summary": summary,
        "severity_distinction": severity_distinction,
        "detail": detail if detail and detail != summary else "",
        "identified_risk_factors": ctx_risks,
        "possible_causes": possible_causes,
        "recommended_actions": actions,
        "precautions": precautions,
        "warning_signs": warning_signs,
        "expected_assessment": expected_assessment,
        "when_to_seek_care": seek_care,
        "follow_up_questions": follow_up_questions,
        "non_delaying_follow_up_questions": non_delaying_follow_ups,
        "clinical_references": clinical_references,
        "source_org": rag_res.get("source_org", "WHO / ACOG / NICE / RCOG / NHS"),
        "guideline_reference": rag_res.get("guideline_reference", ""),
        "publication_date": rag_res.get("publication_date", "Verified Official Guideline"),
        "source_url": rag_res.get("source_url", "#"),
        "uncertainty_note": (
            "This information shares general, evidence-based WHO, ACOG, NICE, RCOG, and NHS guidance in plain language "
            "for educational support—it is not a personal medical diagnosis and has not been independently validated for your individual case. "
            "Your obstetrician or midwife can tailor advice to your exact gestational age, symptoms, and medical history."
        ),
    }

    # Mandatory pre-display verification & regeneration gate
    structured, _ = verify_and_regenerate_response(
        structured,
        query=query,
        patient_context=patient_context,
    )

    plain_lines = [
        f"PRIORITY: {structured['priority'].upper()} | {structured.get('topic', topic)} — {structured['title']}",
        f"Stage: {structured['stage']}" + (f" | Source Basis: {structured['evidence_level']}" if structured.get("evidence_level") else ""),
        "",
        structured["summary"],
    ]
    if structured.get("severity_distinction"):
        plain_lines.extend(["", f"Severity & Triage Distinction: {structured['severity_distinction']}"])
    if structured.get("detail"):
        plain_lines.extend(["", structured["detail"]])
    if structured.get("possible_causes"):
        plain_lines.extend(["", "Possible Causes & Clinical Context:", *[f"- {c}" for c in structured["possible_causes"]]])
    if structured.get("recommended_actions"):
        plain_lines.extend(["", "Recommended Actions:", *[f"- {a}" for a in structured["recommended_actions"]]])
    if structured.get("precautions"):
        plain_lines.extend(["", "Precautions:", *[f"- {p}" for p in structured["precautions"]]])
    if structured.get("warning_signs"):
        plain_lines.extend(["", "Warning Signs:", *[f"- {w}" for w in structured["warning_signs"]]])
    if structured.get("expected_assessment"):
        plain_lines.extend(["", "Expected Clinical Assessment:", *[f"- {e}" for e in structured["expected_assessment"]]])
    if structured.get("when_to_seek_care"):
        plain_lines.extend(["", "When to Seek Immediate Care:", *[f"- {s}" for s in structured["when_to_seek_care"]]])
    if structured.get("follow_up_questions"):
        plain_lines.extend(["", "Helpful Follow-up Questions:", *[f"- {q}" for q in structured["follow_up_questions"]]])
    if structured.get("non_delaying_follow_up_questions"):
        plain_lines.extend([
            "",
            "Targeted Follow-Up Questions (Do Not Delay Emergency Care):",
            *[f"- {q}" for q in structured["non_delaying_follow_up_questions"]],
        ])
    if structured.get("clinical_references"):
        plain_lines.extend([
            "",
            "Clinical References:",
            *[f"- [{r['org']}] {r['title']} ({r.get('publication_date', '')}) — {r['url']}" for r in structured["clinical_references"]],
        ])
    else:
        plain_lines.extend([
            "",
            f"Source: {structured['guideline_reference']} ({structured['source_org']} — {structured['publication_date']})",
        ])
    plain_lines.append(f"Note: {structured['uncertainty_note']}")
    return structured, "\n".join(plain_lines)


# =========================================================
# Enhanced Direct Physiological Risk Calculator Engine
# =========================================================

GLUCOSE_MEASUREMENT_TYPES = [
    "Not specified / Unknown",
    "Fasting",
    "1-Hour Post-Meal",
    "2-Hour Post-Meal",
    "Random / Non-Fasting",
]

EMERGENCY_SYMPTOM_OPTIONS = {
    "severe_headache": "Severe persistent headache",
    "vision_changes": "Vision changes (blurry vision, flashing lights, spots)",
    "ruq_epigastric_pain": "Right upper quadrant or upper abdominal pain",
    "vaginal_bleeding": "Vaginal bleeding",
    "fluid_leakage": "Fluid leakage or suspected water breaking",
    "decreased_fetal_movement": "Decreased or absent fetal movement",
    "chest_pain_sob": "Chest pain or shortness of breath",
    "seizure_fainting": "Seizures, fainting, or severe dizziness",
    "preterm_contractions": "Severe abdominal pain or regular contractions (< 37 weeks)",
}

MONITORING_SYMPTOM_OPTIONS = {
    "sudden_swelling": "Sudden swelling of face, hands, or feet",
    "painful_urination": "Painful urination, urgency, or flank pain",
    "persistent_vomiting": "Persistent nausea/vomiting (trouble keeping fluids down)",
    "mild_headache": "Mild headache or unusual fatigue",
}

CLINICAL_HISTORY_OPTIONS = {
    "prev_complications": "Previous pregnancy complications",
    "prev_preeclampsia": "Previous preeclampsia or gestational hypertension",
    "chronic_htn": "Chronic / pre-existing hypertension",
    "pre_diabetes": "Pre-existing diabetes (Type 1 or Type 2)",
    "gest_diabetes": "Current gestational diabetes",
    "multiple_gestation": "Multiple gestation (twins or higher-order)",
    "kidney_autoimmune": "Kidney disease or autoimmune condition (e.g., SLE, APS)",
    "mental_health": "Perinatal mental health / mood concerns",
}

CLINICAL_REFERENCE_LIBRARY = {
    "hypertension": {
        "org": "ACOG",
        "title": "ACOG Practice Bulletin No. 222: Gestational Hypertension and Preeclampsia",
        "publication_date": "June 2020",
        "url": "https://www.acog.org/clinical/clinical-guidance/practice-bulletin/articles/2020/06/gestational-hypertension-and-preeclampsia",
    },
    "hypertension_nice": {
        "org": "NICE",
        "title": "NICE Guideline NG133: Hypertension in pregnancy: diagnosis and management",
        "publication_date": "Published June 25, 2019; Updated April 17, 2023",
        "url": "https://www.nice.org.uk/guidance/ng133",
    },
    "gdm": {
        "org": "ACOG",
        "title": "ACOG Practice Bulletin No. 190: Gestational Diabetes Mellitus",
        "publication_date": "February 2018 (Reaffirmed 2023)",
        "url": "https://www.acog.org/clinical/clinical-guidance/practice-bulletin/articles/2018/02/gestational-diabetes-mellitus",
    },
    "urgent_signs": {
        "org": "CDC / ACOG",
        "title": "CDC HEAR HER Campaign: Urgent Maternal Warning Signs",
        "publication_date": "Updated 2024",
        "url": "https://www.cdc.gov/hearher/maternal-warning-signs/index.html",
    },
    "reduced_movements_rcog": {
        "org": "RCOG",
        "title": "RCOG Green-top Guideline No. 57: Reduced Fetal Movements",
        "publication_date": "First Edition 2011; Second Edition April 2026",
        "url": "https://www.rcog.org.uk/guidance/browse-all-guidance/green-top-guidelines/reduced-fetal-movements-green-top-guideline-no-57/",
    },
    "antenatal_who": {
        "org": "WHO",
        "title": "WHO Recommendations on Antenatal Care for a Positive Pregnancy Experience",
        "publication_date": "2016",
        "url": "https://www.who.int/publications/i/item/9789241549912",
    },
    "antenatal_nice": {
        "org": "NICE",
        "title": "NICE Guideline NG201: Antenatal care",
        "publication_date": "Published August 19, 2021",
        "url": "https://www.nice.org.uk/guidance/ng201",
    },
    "postpartum_acog": {
        "org": "ACOG",
        "title": "ACOG Committee Opinion No. 736: Optimizing Postpartum Care",
        "publication_date": "May 2018",
        "url": "https://www.acog.org/clinical/clinical-guidance/committee-opinion/articles/2018/05/optimizing-postpartum-care",
    },
    "pph_rcog": {
        "org": "RCOG",
        "title": "RCOG Green-top Guideline No. 52: Prevention and Management of Postpartum Haemorrhage",
        "publication_date": "Published December 2016",
        "url": "https://www.rcog.org.uk/guidance/browse-all-guidance/green-top-guidelines/prevention-and-management-of-postpartum-haemorrhage-green-top-guideline-no-52/",
    },
    "nhs_pregnancy": {
        "org": "NHS",
        "title": "NHS Pregnancy Health & Antenatal Checks Guidance",
        "publication_date": "NHS Live Guidance",
        "url": "https://www.nhs.uk/pregnancy/",
    },
    "bleeding_nhs": {
        "org": "NHS",
        "title": "Vaginal bleeding in pregnancy",
        "publication_date": "Last reviewed: 17 February 2026",
        "url": "https://www.nhs.uk/pregnancy/related-conditions/common-symptoms/vaginal-bleeding/",
    },
    "bleeding_rcog_early": {
        "org": "RCOG",
        "title": "Bleeding and/or pain in early pregnancy",
        "publication_date": "Minor update: July 2025",
        "url": "https://www.rcog.org.uk/for-the-public/browse-our-patient-information/bleeding-and-or-pain-in-early-pregnancy/",
    },
    "bleeding_rcog_aph": {
        "org": "RCOG",
        "title": "RCOG Green-top Guideline No. 63: Antepartum Haemorrhage",
        "publication_date": "Published November 2011",
        "url": "https://www.rcog.org.uk/guidance/browse-all-guidance/green-top-guidelines/antepartum-haemorrhage-green-top-guideline-no-63/",
    },
}


def validate_calculator_inputs(inputs: dict) -> tuple[bool, list[str]]:
    """Validate physiological plausibility of provided calculator inputs without filling silent defaults."""
    errors: list[str] = []
    sys_bp = inputs.get("sys_bp")
    dia_bp = inputs.get("dia_bp")
    age = inputs.get("age")
    bs = inputs.get("blood_glucose")
    hr = inputs.get("heart_rate")
    temp = inputs.get("body_temp")
    bmi = inputs.get("bmi")
    ga = inputs.get("gestational_age_weeks")

    if (sys_bp is None) != (dia_bp is None):
        errors.append("Please enter both Systolic and Diastolic Blood Pressure together.")
    elif sys_bp is not None and dia_bp is not None:
        if sys_bp <= dia_bp:
            errors.append("Systolic Blood Pressure must be higher than Diastolic Blood Pressure.")
        if not (50 <= sys_bp <= 260):
            errors.append("Systolic Blood Pressure must be between 50 and 260 mmHg.")
        if not (30 <= dia_bp <= 160):
            errors.append("Diastolic Blood Pressure must be between 30 and 160 mmHg.")

    if age is not None and not (12 <= age <= 60):
        errors.append("Maternal Age must be between 12 and 60 years.")
    if bs is not None and not (1.0 <= bs <= 40.0):
        errors.append("Blood Glucose must be between 1.0 and 40.0 mmol/L.")
    if hr is not None and not (30 <= hr <= 220):
        errors.append("Resting Heart Rate must be between 30 and 220 bpm.")
    if temp is not None and not (93.0 <= temp <= 107.0):
        errors.append("Body Temperature must be between 93.0°F and 107.0°F.")
    if bmi is not None and not (12.0 <= bmi <= 70.0):
        errors.append("Body Mass Index (BMI) must be between 12.0 and 70.0.")
    if ga is not None and not (1 <= ga <= 42):
        errors.append("Gestational Age must be between 1 and 42 weeks.")

    return len(errors) == 0, errors


def _evaluate_glucose(bs_val: float | None, glucose_type: str) -> tuple[str, str, str | None]:
    """
    Evaluate blood glucose against ACOG/WHO/ADA pregnancy thresholds based on measurement timing.
    Returns (status, interpretation, risk_factor_or_none).
    """
    if bs_val is None:
        return "unprovided", "Not provided — blood glucose was not entered.", None

    gtype = glucose_type or "Not specified / Unknown"

    if bs_val < 3.0:
        return (
            "emergency",
            f"Critically low ({bs_val:.1f} mmol/L, < 3.0 mmol/L; severe hypoglycemia).",
            f"Severe hypoglycemia ({bs_val:.1f} mmol/L, {gtype})",
        )
    if bs_val >= 13.9:
        return (
            "emergency",
            f"Critically elevated ({bs_val:.1f} mmol/L, >= 13.9 mmol/L); urgent hyperglycemic evaluation needed.",
            f"Severe hyperglycemia ({bs_val:.1f} mmol/L, {gtype})",
        )
    if bs_val < 3.9:
        return (
            "moderate",
            f"Mildly low ({bs_val:.1f} mmol/L, < 3.9 mmol/L); monitor for hypoglycemia symptoms.",
            f"Low-range blood glucose ({bs_val:.1f} mmol/L, {gtype})",
        )

    if gtype == "Fasting":
        if bs_val >= 5.3:
            return (
                "high",
                f"Elevated fasting glucose ({bs_val:.1f} mmol/L vs ACOG target < 5.3 mmol/L).",
                f"Elevated fasting blood glucose ({bs_val:.1f} mmol/L)",
            )
        if bs_val >= 5.1:
            return (
                "moderate",
                f"Borderline fasting glucose ({bs_val:.1f} mmol/L; WHO/IADPSG threshold >= 5.1 mmol/L).",
                f"Borderline fasting blood glucose ({bs_val:.1f} mmol/L)",
            )
        return "normal", f"Within fasting pregnancy target (< 5.3 mmol/L).", None

    if gtype == "1-Hour Post-Meal":
        if bs_val >= 7.8:
            return (
                "high",
                f"Elevated 1-hour post-meal glucose ({bs_val:.1f} mmol/L vs ACOG target < 7.8 mmol/L).",
                f"Elevated 1-hour post-meal glucose ({bs_val:.1f} mmol/L)",
            )
        if bs_val >= 7.2:
            return (
                "moderate",
                f"Near upper 1-hour post-meal limit ({bs_val:.1f} mmol/L; target < 7.8 mmol/L).",
                f"Borderline 1-hour post-meal glucose ({bs_val:.1f} mmol/L)",
            )
        return "normal", f"Within 1-hour post-meal target (< 7.8 mmol/L).", None

    if gtype == "2-Hour Post-Meal":
        if bs_val >= 6.7:
            return (
                "high",
                f"Elevated 2-hour post-meal glucose ({bs_val:.1f} mmol/L vs ACOG target < 6.7 mmol/L).",
                f"Elevated 2-hour post-meal glucose ({bs_val:.1f} mmol/L)",
            )
        if bs_val >= 6.2:
            return (
                "moderate",
                f"Near upper 2-hour post-meal limit ({bs_val:.1f} mmol/L; target < 6.7 mmol/L).",
                f"Borderline 2-hour post-meal glucose ({bs_val:.1f} mmol/L)",
            )
        return "normal", f"Within 2-hour post-meal target (< 6.7 mmol/L).", None

    if gtype == "Random / Non-Fasting":
        if bs_val >= 11.1:
            return (
                "high",
                f"Markedly elevated random glucose ({bs_val:.1f} mmol/L, >= 11.1 mmol/L).",
                f"Elevated random blood glucose ({bs_val:.1f} mmol/L)",
            )
        if bs_val >= 7.8:
            return (
                "moderate",
                f"Above typical post-meal target ({bs_val:.1f} mmol/L); confirm timing relative to meals.",
                f"Borderline random blood glucose ({bs_val:.1f} mmol/L)",
            )
        return "normal", f"Within expected non-fasting range (< 7.8 mmol/L).", None

    # Unknown timing: never silently reassure 5.3–7.7 mmol/L since fasting target is < 5.3
    if bs_val >= 7.8:
        return (
            "high",
            f"Elevated ({bs_val:.1f} mmol/L, >= 7.8 mmol/L) regardless of meal timing.",
            f"Elevated blood glucose ({bs_val:.1f} mmol/L, timing unspecified)",
        )
    if bs_val >= 5.3:
        return (
            "moderate",
            f"{bs_val:.1f} mmol/L (timing unspecified) — exceeds fasting target (< 5.3) though below 1-hr post-meal (< 7.8).",
            f"Blood glucose ({bs_val:.1f} mmol/L) requires meal-timing context",
        )
    return "normal", f"Within typical baseline range (< 5.3 mmol/L) even if fasting.", None


def classify_clinical_risk(inputs: dict, api_result: dict | None = None) -> dict:
    """
    Deterministic, clinically validated 5-tier + insufficient-information classifier.
    Strictly separated from ML scoring and AI explanations.
    Emergency warning signs and critical vitals unconditionally override lower-risk predictions.
    """
    sys_bp = inputs.get("sys_bp")
    dia_bp = inputs.get("dia_bp")
    bs_val = inputs.get("blood_glucose")
    glucose_type = inputs.get("glucose_type", "Not specified / Unknown")
    hr_val = inputs.get("heart_rate")
    temp_val = inputs.get("body_temp")
    age_val = inputs.get("age")
    bmi_val = inputs.get("bmi")
    stage = inputs.get("pregnancy_stage", "All / Unspecified")
    ga_weeks = inputs.get("gestational_age_weeks")
    emergency_symptoms = list(inputs.get("emergency_symptoms") or [])
    monitoring_symptoms = list(inputs.get("monitoring_symptoms") or [])
    history_keys = list(inputs.get("clinical_history") or [])

    vital_assessments: list[dict] = []
    risk_factors: list[str] = []
    domains: set[str] = set()

    # Track missing core vitals
    missing_core: list[str] = []
    if sys_bp is None or dia_bp is None:
        missing_core.append("Blood Pressure (Systolic & Diastolic)")
    if bs_val is None:
        missing_core.append("Blood Glucose")

    missing_optional: list[str] = []
    if age_val is None:
        missing_optional.append("Maternal Age")
    if hr_val is None:
        missing_optional.append("Resting Heart Rate")
    if temp_val is None:
        missing_optional.append("Body Temperature")
    if bmi_val is None:
        missing_optional.append("BMI")

    # 1. Blood Pressure Assessment
    bp_status = "unprovided"
    if sys_bp is not None and dia_bp is not None:
        domains.add("hypertension")
        if sys_bp >= 160 or dia_bp >= 110:
            bp_status = "emergency"
            bp_interp = f"Severe hypertension ({int(sys_bp)}/{int(dia_bp)} mmHg >= 160/110); immediate obstetric evaluation required."
            risk_factors.append(f"Severe blood pressure elevation ({int(sys_bp)}/{int(dia_bp)} mmHg)")
        elif sys_bp < 85 or dia_bp < 50:
            bp_status = "emergency"
            bp_interp = f"Markedly low blood pressure ({int(sys_bp)}/{int(dia_bp)} mmHg); urgent evaluation for hypotension/dehydration."
            risk_factors.append(f"Severe hypotension ({int(sys_bp)}/{int(dia_bp)} mmHg)")
        elif sys_bp >= 140 or dia_bp >= 90:
            bp_status = "high"
            if ga_weeks is not None and ga_weeks >= 20:
                bp_interp = f"Hypertensive range ({int(sys_bp)}/{int(dia_bp)} mmHg) at {ga_weeks} weeks — warrants same-day evaluation for gestational hypertension or preeclampsia."
            elif ga_weeks is not None and ga_weeks < 20:
                bp_interp = f"Hypertensive range ({int(sys_bp)}/{int(dia_bp)} mmHg) before 20 weeks — warrants prompt evaluation for chronic hypertension in pregnancy."
            elif "Postpartum" in stage:
                bp_interp = f"Hypertensive range ({int(sys_bp)}/{int(dia_bp)} mmHg) postpartum — warrants same-day evaluation for postpartum preeclampsia."
            else:
                bp_interp = f"Hypertensive range ({int(sys_bp)}/{int(dia_bp)} mmHg >= 140/90); prompt clinical review needed."
            risk_factors.append(f"Elevated blood pressure in hypertensive range ({int(sys_bp)}/{int(dia_bp)} mmHg)")
        elif (120 <= sys_bp < 140) or (80 <= dia_bp < 90):
            bp_status = "moderate"
            bp_interp = f"Mildly elevated ({int(sys_bp)}/{int(dia_bp)} mmHg; normal < 120/80 mmHg) — monitor trends."
            risk_factors.append(f"Borderline/elevated blood pressure ({int(sys_bp)}/{int(dia_bp)} mmHg)")
        elif sys_bp < 90 or dia_bp < 60:
            bp_status = "moderate"
            bp_interp = f"Low-normal blood pressure ({int(sys_bp)}/{int(dia_bp)} mmHg) — monitor for dizziness."
            risk_factors.append(f"Low blood pressure ({int(sys_bp)}/{int(dia_bp)} mmHg)")
        else:
            bp_status = "normal"
            bp_interp = "Within normal pregnancy blood pressure range (< 120/80 mmHg)."

        vital_assessments.append({
            "label": "Blood Pressure",
            "value": f"{int(sys_bp)}/{int(dia_bp)} mmHg",
            "status": bp_status,
            "interpretation": bp_interp,
        })
    else:
        vital_assessments.append({
            "label": "Blood Pressure",
            "value": "Not provided",
            "status": "unprovided",
            "interpretation": "Blood pressure was not entered and could not be screened.",
        })

    # 2. Blood Glucose Assessment
    bs_status, bs_interp, bs_rf = _evaluate_glucose(bs_val, glucose_type)
    if bs_val is not None:
        domains.add("gdm")
        gtype_short = "Timing unspecified" if glucose_type == "Not specified / Unknown" else glucose_type
        vital_assessments.append({
            "label": f"Blood Glucose ({gtype_short})",
            "value": f"{bs_val:.1f} mmol/L",
            "status": bs_status,
            "interpretation": bs_interp,
        })
        if bs_rf:
            risk_factors.append(bs_rf)
    else:
        vital_assessments.append({
            "label": "Blood Glucose",
            "value": "Not provided",
            "status": "unprovided",
            "interpretation": bs_interp,
        })

    # 3. Resting Heart Rate Assessment
    hr_status = "unprovided"
    if hr_val is not None:
        if hr_val >= 120 or hr_val < 45:
            hr_status = "emergency"
            hr_interp = f"Critical heart rate ({int(hr_val)} bpm); immediate clinical assessment required."
            risk_factors.append(f"Critical resting heart rate ({int(hr_val)} bpm)")
        elif 101 <= hr_val < 120:
            hr_status = "moderate"
            hr_interp = f"Elevated ({int(hr_val)} bpm vs typical 70–100 bpm); check hydration, fever, or anemia."
            risk_factors.append(f"Elevated resting heart rate ({int(hr_val)} bpm)")
        elif 45 <= hr_val < 55:
            hr_status = "moderate"
            hr_interp = f"Mildly low ({int(hr_val)} bpm); review if experiencing dizziness or fatigue."
            risk_factors.append(f"Low resting heart rate ({int(hr_val)} bpm)")
        else:
            hr_status = "normal"
            hr_interp = "Within typical maternal resting range (55–100 bpm)."
        vital_assessments.append({
            "label": "Heart Rate",
            "value": f"{int(hr_val)} bpm",
            "status": hr_status,
            "interpretation": hr_interp,
        })
    else:
        vital_assessments.append({
            "label": "Heart Rate",
            "value": "Not provided",
            "status": "unprovided",
            "interpretation": "Optional measurement not entered.",
        })

    # 4. Body Temperature Assessment
    temp_status = "unprovided"
    if temp_val is not None:
        if temp_val >= 100.4:
            temp_status = "emergency"
            temp_interp = f"Fever ({temp_val:.1f}°F >= 100.4°F / 38.0°C); urgent infection evaluation required."
            risk_factors.append(f"Maternal fever ({temp_val:.1f}°F)")
        elif temp_val < 96.8:
            temp_status = "high"
            temp_interp = f"Low body temperature ({temp_val:.1f}°F < 96.8°F); prompt evaluation recommended."
            risk_factors.append(f"Low body temperature ({temp_val:.1f}°F)")
        elif temp_val >= 99.6:
            temp_status = "moderate"
            temp_interp = f"Mildly elevated ({temp_val:.1f}°F); recheck in 1–2 hours and monitor for fever."
            risk_factors.append(f"Low-grade temperature elevation ({temp_val:.1f}°F)")
        else:
            temp_status = "normal"
            temp_interp = "Within normal body temperature range (96.8°F–99.5°F)."
        vital_assessments.append({
            "label": "Body Temperature",
            "value": f"{temp_val:.1f}°F",
            "status": temp_status,
            "interpretation": temp_interp,
        })
    else:
        vital_assessments.append({
            "label": "Body Temperature",
            "value": "Not provided",
            "status": "unprovided",
            "interpretation": "Optional measurement not entered.",
        })

    # 5. Maternal Age & BMI Assessments
    age_status = "unprovided"
    if age_val is not None:
        if age_val >= 35:
            age_status = "low"
            age_interp = f"Advanced maternal age ({int(age_val)} yrs >= 35) — benefits from routine closer antenatal monitoring."
            risk_factors.append(f"Maternal age >= 35 years ({int(age_val)} yrs)")
        elif age_val < 18:
            age_status = "low"
            age_interp = f"Adolescent pregnancy ({int(age_val)} yrs < 18) — benefits from dedicated antenatal support."
            risk_factors.append(f"Maternal age < 18 years ({int(age_val)} yrs)")
        else:
            age_status = "normal"
            age_interp = "Within standard maternal age range (18–34 yrs)."
        vital_assessments.append({
            "label": "Maternal Age",
            "value": f"{int(age_val)} yrs",
            "status": age_status,
            "interpretation": age_interp,
        })
    else:
        vital_assessments.append({
            "label": "Maternal Age",
            "value": "Not provided",
            "status": "unprovided",
            "interpretation": "Not entered.",
        })

    bmi_status = "unprovided"
    if bmi_val is not None:
        if bmi_val >= 30.0:
            bmi_status = "low"
            bmi_interp = f"Elevated BMI ({bmi_val:.1f} >= 30.0) — associated with higher metabolic and blood pressure screening needs."
            risk_factors.append(f"Elevated BMI ({bmi_val:.1f} kg/m²)")
        elif bmi_val < 18.5:
            bmi_status = "low"
            bmi_interp = f"Underweight BMI ({bmi_val:.1f} < 18.5) — nutritional and fetal growth monitoring helpful."
            risk_factors.append(f"Low BMI ({bmi_val:.1f} kg/m²)")
        else:
            bmi_status = "normal"
            bmi_interp = "Within typical BMI range (18.5–29.9 kg/m²)."
        vital_assessments.append({
            "label": "BMI",
            "value": f"{bmi_val:.1f}",
            "status": bmi_status,
            "interpretation": bmi_interp,
        })

    # 6. Symptoms & Clinical History
    for sym_key in emergency_symptoms:
        label = EMERGENCY_SYMPTOM_OPTIONS.get(sym_key, sym_key)
        risk_factors.append(f"Urgent symptom reported: {label}")
        domains.add("urgent_signs")
        if sym_key in ("severe_headache", "vision_changes", "ruq_epigastric_pain"):
            domains.add("hypertension")

    for sym_key in monitoring_symptoms:
        label = MONITORING_SYMPTOM_OPTIONS.get(sym_key, sym_key)
        risk_factors.append(f"Current symptom reported: {label}")
        if sym_key in ("sudden_swelling", "mild_headache"):
            domains.add("hypertension")

    for hist_key in history_keys:
        label = CLINICAL_HISTORY_OPTIONS.get(hist_key, hist_key)
        risk_factors.append(f"Clinical history: {label}")
        if hist_key in ("prev_preeclampsia", "chronic_htn"):
            domains.add("hypertension")
        if hist_key in ("pre_diabetes", "gest_diabetes"):
            domains.add("gdm")

    if "Postpartum" in stage:
        domains.add("postpartum")

    # Auxiliary ML signal (never overrides emergency/high/insufficient)
    ml_note = None
    ml_high_signal = False
    if api_result and isinstance(api_result, dict):
        pred_label = api_result.get("prediction", "")
        probas = api_result.get("class_probabilities", {})
        p_high = float(probas.get("High Risk (1)", 0.0))
        if pred_label == "High Risk" or p_high >= 0.45:
            ml_high_signal = True
        ml_note = (
            f"Auxiliary statistical model output: {pred_label or 'N/A'} "
            f"(estimated high-risk probability {p_high * 100:.0f}%). "
            "Clinical classification above is governed by validated ACOG/WHO rules."
        )

    # 7. Deterministic Priority Matrix (Emergency ALWAYS overrides)
    has_emergency_vital = "emergency" in (bp_status, bs_status, hr_status, temp_status)
    has_high_vital = "high" in (bp_status, bs_status, hr_status, temp_status)
    has_moderate_vital = "moderate" in (bp_status, bs_status, hr_status, temp_status)
    has_low_modifier = ("low" in (age_status, bmi_status)) or bool(history_keys)

    high_symptom_cluster = (
        len(monitoring_symptoms) >= 2
        or ("sudden_swelling" in monitoring_symptoms and bp_status == "moderate")
        or (hr_val is not None and hr_val >= 110 and bool(monitoring_symptoms))
    )

    is_insufficient = False
    is_emergency = False

    if emergency_symptoms or has_emergency_vital:
        priority = "emergency"
        is_emergency = True
    elif has_high_vital or high_symptom_cluster:
        priority = "high"
    elif missing_core:
        priority = "insufficient"
        is_insufficient = True
    elif has_moderate_vital or monitoring_symptoms or ml_high_signal:
        priority = "moderate"
    elif has_low_modifier:
        priority = "low"
    else:
        priority = "normal"

    # Compatible vital chips for existing card UI
    vital_chips = [
        {"label": a["label"], "value": a["value"], "status": a["status"]}
        for a in vital_assessments
        if a["status"] != "unprovided" or a["label"] in ("Blood Pressure", "Blood Glucose")
    ]

    return {
        "priority": priority,
        "is_emergency": is_emergency,
        "is_insufficient": is_insufficient,
        "bp_status": bp_status,
        "bs_status": bs_status,
        "missing_core": missing_core,
        "missing_optional": missing_optional,
        "vital_assessments": vital_assessments,
        "vital_chips": vital_chips,
        "risk_factors": risk_factors,
        "domains": sorted(domains),
        "ml_note": ml_note,
    }


def _select_clinical_references(domains: list[str], priority: str) -> list[dict]:
    """Select genuine WHO/ACOG/NICE/RCOG/NHS clinical references relevant to the user's profile."""
    refs: list[dict] = []
    if priority == "emergency" or "urgent_signs" in domains:
        refs.append(CLINICAL_REFERENCE_LIBRARY["urgent_signs"])
    if "hypertension" in domains:
        refs.append(CLINICAL_REFERENCE_LIBRARY["hypertension"])
        refs.append(CLINICAL_REFERENCE_LIBRARY["hypertension_nice"])
    if "gdm" in domains:
        refs.append(CLINICAL_REFERENCE_LIBRARY["gdm"])
    if "postpartum" in domains:
        refs.append(CLINICAL_REFERENCE_LIBRARY["postpartum_acog"])
        refs.append(CLINICAL_REFERENCE_LIBRARY["pph_rcog"])
    if not refs or priority in ("normal", "low", "insufficient"):
        refs.append(CLINICAL_REFERENCE_LIBRARY["antenatal_who"])
        refs.append(CLINICAL_REFERENCE_LIBRARY["antenatal_nice"])
    if len(refs) < 2:
        refs.append(CLINICAL_REFERENCE_LIBRARY["nhs_pregnancy"])
    return refs[:4]


def build_calculator_response(inputs: dict, api_result: dict | None = None) -> tuple[dict, str]:
    """
    Build a complete, personalized, non-diagnostic screening response for the
    Direct Physiological Risk Calculator containing all 10 required clinical sections.
    """
    cls = classify_clinical_risk(inputs, api_result=api_result)
    priority = cls["priority"]
    is_emergency = cls["is_emergency"]
    is_insufficient = cls["is_insufficient"]
    stage = inputs.get("pregnancy_stage", "All / Unspecified")
    ga_weeks = inputs.get("gestational_age_weeks")
    glucose_type = inputs.get("glucose_type", "Not specified / Unknown")
    emergency_symptoms = list(inputs.get("emergency_symptoms") or [])
    monitoring_symptoms = list(inputs.get("monitoring_symptoms") or [])

    stage_label = stage if not ga_weeks else f"{stage} · {ga_weeks} weeks"

    # Build personalized medical explanation (strictly non-diagnostic)
    context_bits = []
    if ga_weeks is not None:
        context_bits.append(f"at {ga_weeks} weeks gestation")
    elif stage and stage != "All / Unspecified":
        context_bits.append(f"during {stage}")
    context_str = f" ({' '.join(context_bits)})" if context_bits else ""

    if priority == "emergency":
        title = "EMERGENCY (Red) — Immediate Obstetric Care Required"
        emergency_message = (
            "Emergency warning signs or critical vital readings were detected. "
            "Please seek immediate in-person evaluation at your nearest maternity triage unit, emergency department, or call local emergency services right away."
        )
        if emergency_symptoms:
            sym_names = [EMERGENCY_SYMPTOM_OPTIONS.get(k, k) for k in emergency_symptoms]
            summary = (
                f"Your screening{context_str} is classified as EMERGENCY (Red) because you reported urgent warning symptom(s): "
                f"{'; '.join(sym_names)}. These symptoms require immediate in-person obstetric assessment regardless of other readings."
            )
        else:
            summary = (
                f"Your screening{context_str} is classified as EMERGENCY (Red) due to critical physiological measurements. "
                "Immediate medical evaluation is required to protect maternal and fetal safety."
            )
        timeframe = "Immediate / Now — Contact emergency services or go to maternity triage immediately."
        actions = [
            "Go to your nearest maternity triage unit or emergency department now, or call emergency services.",
            "Do not drive yourself if you are experiencing dizziness, visual changes, chest pain, or severe pain.",
            "Share all current readings, gestational age, and symptom onset times with the triage team.",
        ]
        precautions = [
            "Do not take unprescribed blood pressure medication or pain relievers to mask severe headache or abdominal pain prior to evaluation.",
            "Avoid eating or drinking large amounts until evaluated if urgent obstetric intervention is possible.",
        ]
        warning_signs = [
            "Worsening headache, vision changes, chest pain, difficulty breathing, heavy bleeding, seizures, or absent fetal movement."
        ]

    elif priority == "high":
        title = "HIGH Priority (Orange) — Urgent Same-Day Clinical Evaluation"
        emergency_message = None
        summary = (
            f"Your screening{context_str} indicates a HIGH (Orange) priority profile. "
            "One or more vital readings or symptom combinations exceed standard pregnancy thresholds and require prompt same-day review by your obstetric care team."
        )
        timeframe = "Same-day / Urgent (within a few hours today) — Contact your obstetrician, midwife, or maternity triage."
        actions = [
            "Contact your obstetrician, midwife, or maternity triage clinic today to review these measurements.",
            "If checking blood pressure at home, rest quietly for 5 minutes and repeat once—seek urgent care if readings remain >= 140/90 mmHg.",
            "Bring a dated log of your blood pressure, blood glucose (with meal timing), and symptoms.",
        ]
        precautions = [
            "Rest and avoid strenuous physical activity while awaiting clinical evaluation.",
            "Do not adjust prescribed blood pressure or diabetes medications without clinician instruction.",
        ]
        warning_signs = [
            "Blood pressure >= 160/110 mmHg, severe headache, blurry vision/flashing lights, upper right abdominal pain, vaginal bleeding, or decreased fetal movement."
        ]

    elif priority == "insufficient":
        title = "Insufficient Information — Complete Core Measurements"
        emergency_message = None
        missing_str = ", ".join(cls["missing_core"])
        summary = (
            f"A safe risk classification cannot be completed because core physiological measurements are missing: {missing_str}. "
            "To avoid false reassurance, this calculator does not assume normal default values for unentered vitals."
        )
        timeframe = "Complete missing measurements first; contact your care team promptly if you feel unwell."
        actions = [
            f"Measure and enter your missing core vital(s): {missing_str}.",
            "Specify whether your blood glucose reading is Fasting, 1-Hour Post-Meal, 2-Hour Post-Meal, or Random.",
            "If you do not have access to a blood pressure cuff or glucometer, have these checked at your clinic or pharmacy.",
        ]
        precautions = [
            "Never assume readings are normal when measurements have not been taken.",
            "If you develop any symptoms while awaiting measurements, select them above or contact your obstetrician/midwife.",
        ]
        warning_signs = [
            "Severe headache, vision changes, upper abdominal pain, vaginal bleeding, fluid leakage, fever (>= 100.4°F), or decreased fetal movement."
        ]

    elif priority == "moderate":
        title = "MODERATE Priority (Yellow) — Closer Monitoring & Timely Follow-Up"
        emergency_message = None
        g_note = (
            " Because blood glucose meal timing was unspecified, this reading cannot be cleared as normal fasting."
            if glucose_type == "Not specified / Unknown" and cls["bs_status"] == "moderate"
            else ""
        )
        summary = (
            f"Your screening{context_str} indicates a MODERATE (Yellow) priority profile. "
            "While no immediate emergency thresholds were crossed, borderline readings or monitoring symptoms warrant closer tracking and timely clinical follow-up."
            + g_note
        )
        timeframe = "Within 24–72 hours — Contact your obstetrician or midwife for guidance and earlier follow-up."
        actions = [
            "Share these readings and any symptoms with your obstetrician or midwife within 24–72 hours.",
            "Keep a structured daily log of blood pressure and blood glucose (noting Fasting vs. 1-hr/2-hr Post-Meal).",
            "Maintain steady hydration and balanced meals, and re-evaluate promptly if readings rise.",
        ]
        precautions = [
            "For accurate home blood pressure, sit quietly for 5 minutes with feet flat and arm supported at heart level using a properly sized cuff.",
            "Do not ignore new or worsening symptoms even if a single home reading is borderline.",
        ]
        warning_signs = [
            "Blood pressure rising to >= 140/90 mmHg, persistent headache, visual changes, sudden facial/hand swelling, or reduced fetal movement."
        ]

    elif priority == "low":
        title = "LOW Priority (Blue) — Routine Care With Personalized Monitoring"
        emergency_message = None
        summary = (
            f"Your screening{context_str} indicates a LOW (Blue) priority profile. "
            "Your measured vitals sit within typical pregnancy reference targets, while your age, BMI, or clinical history factors benefit from tailored routine antenatal follow-up."
        )
        timeframe = "Next scheduled antenatal visit — Review your history and monitoring plan with your clinician."
        actions = [
            "Continue all scheduled antenatal appointments and routine laboratory/ultrasound screenings.",
            "Discuss your personal risk factors (such as age, BMI, or prior pregnancy history) with your obstetrician or midwife.",
            "Continue routine home tracking if advised by your care team.",
        ]
        precautions = [
            "Do not skip scheduled glucose or blood pressure screenings even when current readings are normal.",
        ]
        warning_signs = [
            "Any new headache, vision changes, sudden swelling, vaginal bleeding, fluid leakage, fever, or decreased fetal movement."
        ]

    else:
        title = "NORMAL (Green) — Within Typical Pregnancy Reference Ranges"
        emergency_message = None
        summary = (
            f"Your screening{context_str} indicates a NORMAL (Green) profile. "
            "All provided vital measurements sit within typical ACOG/WHO baseline targets, with no reported symptoms or risk-modifying history."
        )
        timeframe = "Routine antenatal schedule — Continue regular prenatal visits."
        actions = [
            "Continue your scheduled prenatal visits and routine antenatal screenings.",
            "Stay well hydrated, follow balanced pregnancy nutrition, and monitor fetal movement patterns in the third trimester (>= 28 weeks).",
        ]
        precautions = [
            "A single normal screening snapshot does not replace routine clinic blood pressure, urine protein, and fetal growth checks.",
        ]
        warning_signs = [
            "Seek immediate care if you ever develop severe headache, vision changes, upper abdominal pain, vaginal bleeding, fluid leakage, fever, or decreased fetal movement."
        ]

    if cls["missing_optional"]:
        optional_note = (
            " Optional vitals not entered ("
            + ", ".join(cls["missing_optional"])
            + ") were not assumed normal and remain unassessed."
        )
    else:
        optional_note = ""

    if cls["missing_core"] and priority in ("emergency", "high"):
        core_gap_note = (
            " Note: " + ", ".join(cls["missing_core"]) + " was not provided and should also be checked during your clinical evaluation."
        )
    else:
        core_gap_note = ""

    disclaimer_parts = [
        "Medical Disclaimer: This screening tool provides evidence-based educational guidance—not a medical diagnosis or treatment plan. Always confirm clinical decisions with a qualified obstetrician or midwife."
    ]
    if core_gap_note:
        disclaimer_parts.append(core_gap_note.strip())
    if optional_note:
        disclaimer_parts.append(optional_note.strip())
    if cls["ml_note"]:
        disclaimer_parts.append(cls["ml_note"])

    refs = _select_clinical_references(cls["domains"], priority)
    primary_ref = refs[0]

    structured = {
        "kind": "calculator_vitals",
        "priority": priority,
        "is_emergency": is_emergency,
        "is_insufficient": is_insufficient,
        "emergency_message": emergency_message,
        "title": title,
        "stage": stage_label,
        "summary": summary,
        "consultation_timeframe": timeframe,
        "vital_assessments": cls["vital_assessments"],
        "vital_chips": cls["vital_chips"],
        "identified_risk_factors": cls["risk_factors"],
        "recommended_actions": actions,
        "precautions": precautions,
        "warning_signs": warning_signs,
        "when_to_seek_care": [timeframe],
        "clinical_references": refs,
        "source_org": primary_ref["org"],
        "guideline_reference": primary_ref["title"],
        "source_url": primary_ref["url"],
        "uncertainty_note": " ".join(disclaimer_parts),
    }

    calc_ctx = {"stage": stage, "gestational_weeks": ga_weeks}
    structured, _ = verify_and_regenerate_response(
        structured,
        query=" ".join(emergency_symptoms + monitoring_symptoms),
        patient_context=calc_ctx,
    )

    plain_lines = [
        f"PRIORITY: {priority.upper()}",
        title,
        f"Consultation Timeframe: {timeframe}",
        "",
        summary,
        "",
        "Individual Vital Assessment:",
        *[f"- {v['label']}: {v['value']} ({v['status'].upper()}) — {v['interpretation']}" for v in cls["vital_assessments"]],
    ]
    if cls["risk_factors"]:
        plain_lines.extend(["", "Identified Risk Factors:", *[f"- {r}" for r in cls["risk_factors"]]])
    plain_lines.extend(["", "Recommended Actions:", *[f"- {a}" for a in actions]])
    if precautions:
        plain_lines.extend(["", "Precautions:", *[f"- {p}" for p in precautions]])
    if warning_signs:
        plain_lines.extend(["", "Warning Signs:", *[f"- {w}" for w in warning_signs]])
    plain_lines.extend([
        "",
        "Clinical References:",
        *[f"- [{r['org']}] {r['title']} ({r['url']})" for r in refs],
        "",
        structured["uncertainty_note"],
    ])
    return structured, "\n".join(plain_lines)
