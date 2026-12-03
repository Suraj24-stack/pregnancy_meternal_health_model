# Enhanced Direct Physiological Risk Calculator — Implementation Plan

## Goal Description
Enhance the **Direct Physiological Risk Calculator** in `ui/components.py`, `ui/clinical_logic.py`, and `ui/styles.py` to deliver clinically appropriate, personalized, evidence-based maternal health screening across five priority levels—**NORMAL (Green)**, **LOW (Blue)**, **MODERATE (Yellow)**, **HIGH (Orange)**, and **EMERGENCY (Red)**—plus a dedicated **INSUFFICIENT INFORMATION** state so missing or default inputs can never create false reassurance.

The enhancement will:
1. Replace pre-filled normal slider defaults with explicit optional/nullable vital inputs so unentered measurements are never silently treated as normal.
2. Add context-specific clinical inputs: **Pregnancy Stage** (synced with sidebar or selectable in-form), **Gestational Age (weeks)**, **Blood Glucose Measurement Type** (Fasting, 1-hr Post-Meal, 2-hr Post-Meal, Random, Unknown), **Current Symptoms** (emergency red flags vs. monitoring symptoms), and **Expanded Clinical History**.
3. Strictly separate **deterministic clinical risk classification** from **ML risk scoring (`/predict`)** and **personalized educational explanation generation**, ensuring emergency warning signs always override lower-risk predictions and preventing unsupported diagnoses.
4. Render a clean, accessible, color-coded result card containing all 10 required clinical sections: Risk Classification, Personalized Medical Explanation, Individual Vital Assessment, Identified Risk Factors, Recommended Actions, Precautions, Warning Signs, Medical Consultation Timeframe, Genuine Clinical References, and Medical Disclaimer.

> **Scope Note:** This enhancement only modifies the **Direct Physiological Risk Calculator** view, its clinical logic, and additive card/badge CSS. All other sidebar pages (**AI Health Assistant**, **Clinical Knowledge Base**, **Emergency Guidance**, **Clinical Vitals Reference**), navigation, chat history, and chat export remain untouched.

---

## Architecture & Clinical Decision Flow

```mermaid
flowchart TD
    A["User Inputs: Vitals (nullable), Stage, Gestational Age,<br/>Glucose Type, Symptoms, Clinical History"] --> B{"Input Plausibility Check<br/>(e.g., SBP > DBP)"}
    B -- Invalid --> B1["Validation Error Prompt"]
    B -- Valid --> C["Deterministic Clinical Rule Engine<br/>classify_clinical_risk()"]
    C --> D{"Emergency Red-Flag<br/>Symptoms or Critical Vitals?"}
    D -- Yes --> E["EMERGENCY (Red)<br/>Overrides all lower tiers & missing data"]
    D -- No --> F{"Any HIGH-risk Vitals<br/>or High-risk Symptom Cluster?"}
    F -- Yes --> G["HIGH (Orange)<br/>Notes any unprovided vitals"]
    F -- No --> H{"Core Vitals Missing?<br/>(BP or Blood Glucose not entered)"}
    H -- Yes --> I["INSUFFICIENT INFORMATION<br/>Prevents false reassurance"]
    H -- No --> J{"MODERATE Vitals /<br/>Monitoring Symptoms / ML Signal?"}
    J -- Yes --> K["MODERATE (Yellow)"]
    J -- No --> L{"LOW Risk Modifiers?<br/>(Age >= 35, BMI, History)"}
    L -- Yes --> M["LOW (Blue)"]
    L -- No --> N["NORMAL (Green)"]
    E & G & I & K & M & N --> O["Personalized Explanation & Guidance Builder<br/>(Non-diagnostic educational output + References)"]
```

---

## Proposed Changes

### 1. Clinical Rule Engine & Personalized Guidance (`ui/clinical_logic.py`)

1. **Structured Clinical Input & Validation (`validate_calculator_inputs`)**
   - Validate physiological plausibility when values are provided (e.g., `SystolicBP > DiastolicBP`, values within plausible human ranges).
   - Track explicitly `provided_vitals` vs. `missing_vitals` rather than filling silent normal defaults.

2. **Deterministic Clinical Classification (`classify_clinical_risk`)**
   - **Emergency Override Rules (`emergency` / Red)**:
     - Any selected **Emergency Red-Flag Symptom**: severe persistent headache, vision changes (blurry vision/flashing lights), right upper quadrant/epigastric pain, vaginal bleeding, fluid leakage/water breaking, decreased/absent fetal movement (especially $\ge$ 28 weeks), chest pain/shortness of breath, seizures/fainting/severe dizziness, or severe abdominal pain / preterm contractions (< 37 weeks).
     - Critical Vitals: `BP >= 160/110 mmHg`, `Body Temp >= 100.4°F (38.0°C)`, `Heart Rate >= 120 bpm` (or `< 45 bpm`), or severe hypoglycemia (`Glucose < 3.0 mmol/L`) / severe hyperglycemia (`Glucose >= 13.9 mmol/L` with symptoms or `>= 16.7 mmol/L`).
     - Emergency rules execute **first** and unconditionally override ML predictions and missing non-emergency fields.
   - **High Priority Rules (`high` / Orange)**:
     - `BP 140–159 / 90–109 mmHg` (with gestational-age context: $\ge 20$ weeks raises preeclampsia/gestational hypertension evaluation priority; $< 20$ weeks raises chronic hypertension evaluation priority).
     - Context-aware **Blood Glucose** thresholds (ACOG/ADA/WHO):
       - **Fasting**: $\ge 5.3\text{ mmol/L}$ (95 mg/dL)
       - **1-Hour Post-Meal**: $\ge 7.8\text{ mmol/L}$ (140 mg/dL)
       - **2-Hour Post-Meal**: $\ge 6.7\text{ mmol/L}$ (120 mg/dL)
       - **Random / Non-Fasting**: $\ge 11.1\text{ mmol/L}$ (200 mg/dL)
       - **Unknown timing**: $\ge 7.8\text{ mmol/L}$ (flags timing ambiguity below 7.8).
     - Mildly low temperature (`< 96.8°F`) or tachycardia (`110–119 bpm`) with monitoring symptoms (e.g., persistent vomiting/dehydration, painful urination/flank pain, sudden facial/hand swelling).
   - **Insufficient Information Gate (`insufficient` / Neutral Warning)**:
     - Triggered when neither `emergency` nor `high` findings are present AND core screening vitals (**Systolic BP**, **Diastolic BP**, or **Blood Glucose**) are missing.
     - Explicitly lists missing measurements and explains why a `NORMAL` or `LOW` reassurance cannot be issued.
   - **Moderate Priority Rules (`moderate` / Yellow)**:
     - Elevated BP `120–139 / 80–89 mmHg`.
     - Borderline Blood Glucose (e.g., Fasting `5.1–5.2 mmol/L`; 1-hr Post-Meal `7.2–7.7 mmol/L`; 2-hr Post-Meal `6.2–6.6 mmol/L`; Random `7.8–11.0 mmol/L`; Unknown timing `5.3–7.7 mmol/L` where fasting status cannot be ruled out).
     - Mildly elevated Heart Rate (`101–119 bpm`) or low-grade Temp (`99.6–100.3°F`).
     - Monitoring symptoms present (e.g., sudden swelling, painful urination, persistent nausea/vomiting, mild headache) without red-flag severity.
     - Auxiliary ML `/predict` signal indicating elevated probability (`p_high >= 0.45`) when vitals are otherwise borderline.
   - **Low Priority Rules (`low` / Blue)**:
     - All provided core vitals within normal pregnancy targets, with one or more non-acute background risk modifiers: Maternal Age $\ge 35$ or $< 18$, BMI $\ge 30.0$ or $< 18.5$, or clinical history (previous complications, prior preeclampsia/GHTN, chronic hypertension, pre-existing/gestational diabetes, multiple gestation, kidney/autoimmune history, perinatal mental health).
   - **Normal Priority Rules (`normal` / Green)**:
     - Core vitals (BP, Blood Glucose, plus any provided HR/Temp/BMI) are all within normal pregnancy targets, no symptoms reported, and no risk-modifying clinical history.

3. **Separated Personalized Explanation & Guidance Builder (`build_calculator_response`)**
   - Consumes the deterministic classification output + optional ML auxiliary note (clearly separated and never altering the clinical tier).
   - Generates:
     - `personalized_explanation`: Tailored narrative referencing the user's actual readings, pregnancy stage, gestational age, glucose measurement type, symptoms, and history, using non-diagnostic phrasing.
     - `vital_assessments`: List of per-vital objects (`label`, `value`, `status`, `interpretation`) for BP, Blood Glucose (with measurement type), Maternal Age, Heart Rate, Body Temperature, and BMI—explicitly marking unentered optional vitals as *"Not provided"*.
     - `identified_risk_factors`: Explicit bullet list of physiological, symptom, gestational, and historical factors.
     - `consultation_timeframe`: Clear timeframe string per tier (Immediate / Now, Same-day urgent, Within 24–72 hours, Routine + personalized follow-up, Routine antenatal schedule, or Complete missing inputs).
     - `recommended_actions`, `precautions`, `warning_signs`: Context-specific, actionable lists.
     - `clinical_references`: Curated list of genuine ACOG, WHO, CDC, and NHS references dynamically selected based on triggered domains.
     - `medical_disclaimer`: Explicit non-diagnostic screening disclaimer + notice of any unprovided vitals or offline ML service.
   - Preserve existing `parse_vitals_from_text()`, `classify_vitals_priority()`, and `build_vitals_response()` so the AI Health Assistant chat flow continues to work without regression.

---

### 2. Calculator Input Form & Result Card UI (`ui/components.py`)

1. **Enhanced `render_calculator_view()`**:
   - **Pregnancy Context Section**:
     - Pregnancy Stage selector (synced with `st.session_state.pregnancy_stage`).
     - Gestational Age input (`1–42` weeks, optional/nullable).
   - **Primary Vitals (Nullable / No Silent Normal Defaults)**:
     - Maternal Age (Years)
     - Systolic Blood Pressure (mmHg)
     - Diastolic Blood Pressure (mmHg)
     - Blood Glucose Measurement Type (`Not specified / Unknown`, `Fasting`, `1-Hour Post-Meal`, `2-Hour Post-Meal`, `Random / Non-Fasting`)
     - Blood Glucose / Sugar (mmol/L)
   - **Additional Measurements (Optional / Nullable)**:
     - Resting Heart Rate (bpm), Body Temperature (°F), Body Mass Index (BMI)
   - **Current Symptoms**:
     - Grouped clearly into **Urgent / Red-Flag Symptoms** and **Other Current Symptoms**.
   - **Relevant Clinical History**:
     - Existing 3 checkboxes (`Previous pregnancy complications`, `Pre-existing diabetes`, `Current gestational diabetes`) + `Chronic / pre-existing hypertension`, `Previous preeclampsia / gestational hypertension`, `Multiple gestation (twins+)`, `Kidney or autoimmune condition`, `Perinatal mental health concerns`.
   - **Resilient Execution**:
     - Always runs deterministic `classify_clinical_risk(...)` first.
     - Optionally queries `call_predict_api(...)` when all numeric fields are available and backend is reachable, passing it strictly as an auxiliary signal.

2. **Enhanced `build_structured_card_html()` & `_priority_meta()`**:
   - Support `"insufficient"` priority badge (`badge-insufficient`, `"INSUFFICIENT INFORMATION"`) and card style (`clinical-card-insufficient`).
   - Render Consultation Timeframe, Individual Vital Assessments, Identified Risk Factors, Recommended Actions, Precautions, Warning Signs, Genuine Clinical References, and Medical Disclaimer.
   - Maintain full backward compatibility with existing chat guideline cards.

---

### 3. Accessible Color-Coded Styling (`ui/styles.py`)

- Add accessible styles for:
  - `.clinical-card-insufficient`, `.badge-insufficient`, `.vital-chip-status-insufficient` / `.vital-chip-status-unprovided`
  - `.timeframe-callout`
  - `.vital-assessment-row` / enhanced `.vital-chip` subtext
  - `.reference-list`

---

## Verification Plan

### Automated Tests
1. **Syntax & Import Check**:
   ```bash
   ./venv_new/bin/python -m py_compile chatbot_app.py app.py ui/clinical_logic.py ui/components.py ui/styles.py
   ```
2. **Unit Tests for Clinical Risk Engine** (`tests/test_calculator_clinical_logic.py`):
   - Verify all 5 priority levels (`normal`, `low`, `moderate`, `high`, `emergency`) + `insufficient`.
   - Verify **Insufficient Information** prevents false reassurance when core vitals are missing.
   - Verify **Emergency Override** supersedes missing vitals, normal vitals, or "Low Risk" ML predictions.
   - Verify **Context-Specific Glucose Rules** across Fasting, 1-Hour Post-Meal, 2-Hour Post-Meal, Random, and Unknown.
   - Verify **Gestational Age & Stage Context** and **Completeness of Output** (all 10 required sections).
   ```bash
   ./venv_new/bin/python -m unittest discover -s tests -v
   ```

### Manual Verification
1. Start the Streamlit app (`./venv_new/bin/streamlit run chatbot_app.py`) and optionally FastAPI (`./venv_new/bin/uvicorn app:app --port 8000`).
2. Test empty inputs, emergency overrides, glucose timing differences, and all 5 color-coded priority levels in **Direct Physiological Risk Calculator**.
3. Confirm all other sidebar pages continue working normally.

---

## Phase 2: Direct Physiological Risk Calculator — UI/UX Redesign Plan (UI-Only)

### Goal Description
Redesign **only the UI/UX** of the **Direct Physiological Risk Calculator** page (`render_calculator_view` in `ui/components.py` plus strictly scoped CSS in `ui/styles.py`) to make it clean, modern, professional, and easy to scan—while preserving **100%** of existing fields, labels, widget keys, defaults, tooltips, validation, ML integration, clinical logic, sidebar, and all other pages.

> **Strict Scope Guarantee:**
> - **Only** `render_calculator_view()` in `ui/components.py` and calculator-scoped CSS rules in `ui/styles.py` (scoped under `.st-key-calc_page` via `st.container(key="calc_page")`) are modified.
> - Zero changes to `ui/clinical_logic.py`, `chatbot_app.py`, `ui/history.py`, `ui/icons.py`, widget keys, field labels, validation rules, or clinical calculations.
> - The sidebar and all other views (**AI Health Assistant**, **Clinical Knowledge Base**, **Emergency Guidance**, **Clinical Vitals Reference**) remain completely unchanged.

### UI Issues Addressed
1. **Unbalanced layout & excess whitespace**: Replaces the uneven left/right column split (where `Relevant Clinical History` stacked beneath `Additional Measurements`, and 9 `Urgent / Red-Flag Symptoms` sat beside 4 `Other Current Symptoms`) with balanced 2-column grids that eliminate blank vertical voids.
2. **Clear section structure & visual hierarchy**: Organizes every input into clearly defined, hairline-bordered sections with consistent spacing, aligned input rows, and refined typography.
3. **Urgent / Red-Flag Symptom distinction**: Visually separates urgent/red-flag symptoms using subtle red accents (`#FFF9F9` surface, `#FECACA` border, `3px solid #DC2626` left accent bar, `#991B1B` header) so critical symptoms stand out immediately.
4. **Clean healthcare aesthetic**: Keeps the pure white background (`#FFFFFF`) and soft pink accents (`#C85A82`, `#FDF2F6`, `#EFE3E8`), removing gradients, excessive cards, heavy shadows, and unnecessary decorative elements.
5. **Accessible, prominent evaluation action**: Styles the `Evaluate Maternal Vitals` button with comfortable height (`48px`), crisp contrast, and clear separation above the non-diagnostic disclaimer.

### Proposed Layout Architecture

```mermaid
flowchart TD
    H["Clean Flat Page Header (Soft-Pink Icon + Title + Subtitle + Required Note)"]
    S1["Section 1: Pregnancy Context (2-col: Pregnancy Stage | Gestational Age)"]
    S2["Section 2: Primary Vitals (2-col: SBP | DBP, Glucose Type | Glucose, Maternal Age)"]
    S3["Section 3: Additional Measurements (2-col: Resting HR | Body Temp, BMI)"]
    S4["Section 4: Relevant Clinical History (Compact 2-col checkbox grid — 4×2)"]
    S5["Section 5: Current Symptoms"]
    S5A["Urgent / Red-Flag Symptoms — Subtle Red Accent Container (2-col grid — 5 + 4)"]
    S5B["Other Current Symptoms — Clean Neutral Container (2-col grid — 2×2)"]
    CTA["Prominent Full-Width 'Evaluate Maternal Vitals' Primary Button + Disclaimer"]

    H --> S1 --> S2 --> S3 --> S4 --> S5
    S5 --> S5A --> S5B --> CTA
```

### Visual Design Tokens
- **Canvas & Surfaces**: Pure white `#FFFFFF`; flat section borders `1px solid #EFE3E8`, `12px` radius, no gradients or heavy shadows.
- **Soft Pink Accents**: Primary CTA & input focus `#C85A82` (hover `#A63D65`), focus ring `rgba(200, 90, 130, 0.12)`, soft icon/hover tint `#FDF2F6` / `#FAF6F8`.
- **Urgent / Red-Flag Accents**: Surface `#FFF9F9`, border `1px solid #FECACA`, left bar `3px solid #DC2626`, heading `#991B1B`, hover `#FEF2F2`.
- **Responsive Behavior**: Balanced two-column layout (`st.columns(2, gap="medium")`) on desktop; clean single-column stacking with compact padding on mobile (`@media (max-width: 768px)`).

### Scoped Implementation Details

1. **`ui/components.py` (`render_calculator_view` only)**
   - Wrap the calculator view in `st.container(key="calc_page")`.
   - Replace the gradient header in this view with a clean, flat `.calc-header` block.
   - Structure the existing fields into five bordered containers (`border=True`) with dedicated keys:
     - `calc_sec_context`: `Pregnancy Stage` | `Gestational Age (Weeks)`
     - `calc_sec_primary`: `Systolic BP *` | `Diastolic BP *`, `Blood Glucose Measurement Type` | `Blood Glucose / Sugar *`, `Maternal Age (Years)`
     - `calc_sec_additional`: `Resting Heart Rate (bpm)` | `Body Temperature (°F)`, `Body Mass Index (BMI)`
     - `calc_sec_history`: 8 `CLINICAL_HISTORY_OPTIONS` in a balanced 2-column checkbox grid (4 left, 4 right)
     - `calc_sec_symptoms`:
       - `calc_urgent_group`: 9 `EMERGENCY_SYMPTOM_OPTIONS` in a 2-column checkbox grid (5 left, 4 right) with subtle red accents
       - `calc_other_group`: 4 `MONITORING_SYMPTOM_OPTIONS` in a 2-column checkbox grid (2 left, 2 right)
   - Wrap `Evaluate Maternal Vitals` (`key="calc_submit"`) in `st.container(key="calc_action_bar")`, keeping all validation, ML API, `build_calculator_response()`, and `render_structured_card()` logic verbatim.

2. **`ui/styles.py` (Scoped Calculator CSS only)**
   - Append a `.st-key-calc_page`-scoped CSS section for flat section borders, refined section headers, crisp `#FFFFFF` inputs with subtle `#DDD3D8` borders and `#C85A82` focus rings, compact scannable checkbox rows, subtle red-accented urgent symptom container (`.st-key-calc_urgent_group`), prominent primary CTA button (`.st-key-calc_action_bar`), and `@media (max-width: 768px)` mobile spacing rules.

### UI/UX Verification Checklist
- [ ] Run `./venv_new/bin/python -m py_compile ui/components.py ui/styles.py chatbot_app.py`.
- [ ] Run `./venv_new/bin/python -m unittest tests/test_calculator_clinical_logic.py -v` and confirm all tests pass.
- [ ] Verify desktop (~1280–1440px) balanced two-column layout, flat borders, white background, soft pink accents, red-accented urgent symptoms, and prominent CTA button.
- [ ] Verify mobile (~390px) single-column stacking with no overflow or clipped labels.
- [ ] Confirm sidebar and all other pages remain visually and functionally unchanged.
