"""Backend integration, vitals parsing, 5-tier clinical priority classification, and response formatting."""

import re
import requests

BACKEND_BASE_URL = "http://127.0.0.1:8000"

SYSTEM_PROMPT = (
    "You are a specialized Pregnancy and Maternal Healthcare AI Assistant, dedicated exclusively to providing "
    "accurate, genuine, evidence-based, and personalized educational guidance on pregnancy, antenatal care, "
    "maternal nutrition, fetal development, pregnancy symptoms, maternal complications, physiological risk assessment, "
    "labor, childbirth, postpartum recovery, breastfeeding, medications, supplements, and maternal emergencies. "
    "Classify clinically relevant responses using NORMAL (Green), LOW (Blue), MODERATE (Yellow), HIGH (Orange), "
    "and EMERGENCY (Red) priority levels based on verified WHO, ACOG, CDC, NHS, and UNICEF guidelines. "
    "Core Principle: Patient Safety > Medical Accuracy > Clinical Evidence > Clarity > Personalization."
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
    high_age_flag = 1 if age >= 35 else 0
    htn_risk = 1.0 if (sys_bp >= 140 or dia_bp >= 90) else 0.0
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
        "This screening is an automated educational aid—not a confirmed medical diagnosis. Clinical decisions should always be confirmed by a qualified obstetrician or midwife."
    ]
    if assumed_defaults:
        uncertainty_parts.append(
            "Because only partial vitals were entered, standard baseline values were assumed for: "
            + ", ".join(assumed_defaults)
            + ". For a more complete check, use the Direct Physiological Risk Calculator."
        )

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
        "source_org": "ACOG & WHO",
        "guideline_reference": "ACOG Practice Bulletin No. 222 (Hypertension) & Practice Bulletin No. 190 (GDM) / WHO Antenatal Standards",
        "source_url": "https://www.acog.org/clinical/clinical-guidance/practice-bulletin/articles/2020/06/gestational-hypertension-and-preeclampsia",
        "uncertainty_note": " ".join(uncertainty_parts),
    }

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


def build_guideline_response(rag_res: dict) -> tuple[dict, str]:
    """Convert RAG retriever output into a structured priority card and plain-text export."""
    status = rag_res.get("status", "low_confidence")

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
    topic = rag_res.get("topic", "Clinical Guidance")
    subtopic = rag_res.get("subtopic", "")
    title = f"{subtopic}" if subtopic else topic
    summary = rag_res.get("summary") or rag_res.get("recommendation", "")
    detail = rag_res.get("recommendation", "")
    actions = rag_res.get("recommended_actions", [])
    precautions = rag_res.get("precautions", [])
    warning_signs = rag_res.get("warning_signs", [])
    seek_care = rag_res.get("when_to_seek_care", [])

    emergency_message = None
    if is_emg:
        emergency_message = (
            "Potential urgent obstetric warning sign detected. If you are currently experiencing these symptoms, "
            "please contact your maternity triage unit, obstetrician, or local emergency services immediately."
        )

    structured = {
        "kind": "guideline",
        "priority": priority,
        "is_emergency": is_emg,
        "emergency_message": emergency_message,
        "title": title,
        "topic": topic,
        "stage": rag_res.get("pregnancy_stage", "All Trimesters"),
        "summary": summary,
        "detail": detail if detail != summary else "",
        "recommended_actions": actions,
        "precautions": precautions,
        "warning_signs": warning_signs,
        "when_to_seek_care": seek_care,
        "source_org": rag_res.get("source_org", "WHO / ACOG"),
        "guideline_reference": rag_res.get("guideline_reference", ""),
        "source_url": rag_res.get("source_url", "#"),
        "uncertainty_note": (
            "This information summarizes general WHO/ACOG/CDC/NHS/UNICEF clinical guidance for educational support and is not a personal medical diagnosis. "
            "Your obstetrician or midwife can tailor advice to your specific medical history."
        ),
    }

    plain_lines = [
        f"PRIORITY: {priority.upper()} | {topic} — {title}",
        f"Stage: {structured['stage']}",
        "",
        summary,
    ]
    if structured["detail"]:
        plain_lines.extend(["", structured["detail"]])
    if actions:
        plain_lines.extend(["", "Recommended Actions:", *[f"- {a}" for a in actions]])
    if precautions:
        plain_lines.extend(["", "Precautions:", *[f"- {p}" for p in precautions]])
    if warning_signs:
        plain_lines.extend(["", "Warning Signs:", *[f"- {w}" for w in warning_signs]])
    if seek_care:
        plain_lines.extend(["", "When to Seek Immediate Care:", *[f"- {s}" for s in seek_care]])
    plain_lines.extend([
        "",
        f"Source: {structured['guideline_reference']} ({structured['source_org']})",
        f"Note: {structured['uncertainty_note']}",
    ])
    return structured, "\n".join(plain_lines)
