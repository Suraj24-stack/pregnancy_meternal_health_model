# Pregnancy & Maternal Healthcare AI Assistant (Option A — Deterministic RAG + Clinical Rule Engine)

## Core Clinical Specification
- **Role:** Specialized Pregnancy and Maternal Healthcare AI Assistant, dedicated exclusively to providing accurate, genuine, evidence-based, and personalized educational guidance on pregnancy, antenatal care, maternal nutrition, fetal development, pregnancy symptoms, maternal complications, physiological risk assessment, labor, childbirth, postpartum recovery, breastfeeding, medications, supplements, and maternal emergencies.
- **Core Principle:** `Patient Safety > Medical Accuracy > Clinical Evidence > Clarity > Personalization`
- **5-Tier Clinical Priority Classification:**
  - `NORMAL` (Green) — routine educational guidance / normal vitals
  - `LOW` (Blue) — mild contextual risk factors (e.g., age >= 35 or prior history with normal vitals)
  - `MODERATE` (Yellow) — borderline vitals or monitoring-required symptoms
  - `HIGH` (Orange) — elevated vitals (e.g., BP >= 140/90 mmHg, high glucose + ML High Risk) requiring prompt clinical evaluation
  - `EMERGENCY` (Red) — severe hypertension (>= 160/110 mmHg), high fever (>= 100.4°F), severe tachycardia (>= 120 bpm), or red-flag obstetric symptoms requiring immediate emergency care
- **Response Structure:** Direct explanations, relevant medical information, recommended actions, precautions, warning signs, when to seek professional care, and verified clinical references (WHO, ACOG, CDC, NHS, UNICEF).
- **Safety Guardrails:**
  - Never fabricate medical information, diagnoses, statistics, medication dosages, or references.
  - Recognize maternal emergencies immediately and prioritize urgent medical instructions without unnecessary questions or delays.
  - Politely redirect unrelated questions toward pregnancy and maternal healthcare topics.
  - Clearly communicate medical uncertainty and never replace professional diagnosis or treatment.

---

## Architecture Overview (Option A — 100% Local & Deterministic)
Option A keeps the application 100% local and deterministic (no external LLM API key required), ensuring zero hallucination while delivering structured, evidence-based guidance:

1. **Clinical Priority & Logic Layer (`ui/clinical_logic.py`)**
   - `SYSTEM_PROMPT` / clinical governance metadata constant documenting the core principle and 5-tier rules.
   - `classify_vitals_priority()` upgraded from 3 tiers to 5 tiers (`normal`, `low`, `moderate`, `high`, `emergency`).
   - `build_vitals_response()` and `build_guideline_response()` outputting `precautions`, `warning_signs`, `recommended_actions`, `when_to_seek_care`, and explicit `uncertainty_note` disclosures.
   - `build_off_topic_response()` for polite redirection of unrelated queries.

2. **RAG Engine & Verified Knowledge Base (`rag_engine/retriever.py`, `rag_engine/data/verified_clinical_guidelines.json`)**
   - Immediate `RED_FLAG_KEYWORDS` triage -> `emergency` (Red).
   - Maternal-domain check when similarity `< 0.35`: off-topic queries return `status: "off_topic"`; low-confidence maternal queries return `status: "low_confidence"` with uncertainty notice.
   - Stage-relevance boost using optional `stage` context (`Preconception`, `1st Trimester`, `2nd Trimester`, `3rd Trimester`, `Labor & Birth`, `Postpartum & Breastfeeding`).
   - Expanded verified guidelines citing **WHO, ACOG, CDC, NHS, and UNICEF** across antenatal care, nutrition, fetal development, labor/childbirth, postpartum recovery, breastfeeding, medications/supplements, and maternal emergencies.

3. **UI Styling & Components (`ui/styles.py`, `ui/components.py`)**
   - 5-tier color-coded cards, badges, and vital chips (Green, Blue, Yellow, Orange, Red).
   - Optional Pregnancy Stage selector in the sidebar (`st.session_state.pregnancy_stage`).
   - Structured card rendering for Precautions, Warning Signs, When to Seek Care, Citations, and Off-Topic Redirection.
   - Updated 5-level Clinical Vitals Reference view.

---

## Verification Plan
1. **Syntax & Import Check:**
   ```bash
   ./venv_new/bin/python -m py_compile chatbot_app.py app.py rag_engine/retriever.py ui/clinical_logic.py ui/components.py ui/styles.py
   ```
2. **Automated Logic & Retrieval Tests:**
   - Verify all 5 priority tiers in `classify_vitals_priority()`.
   - Verify `retrieve_clinical_guidance()` for emergency red flags, stage-filtered queries, low-confidence maternal queries, and off-topic redirection.
   - Validate `verified_clinical_guidelines.json` schema and 5-tier priority values.
3. **Manual UI Verification:**
   - Run FastAPI (`uvicorn app:app --port 8000`) and Streamlit (`streamlit run chatbot_app.py`).
   - Test representative prompts across all 5 priority tiers, Pregnancy Stage selector, and off-topic redirection.
