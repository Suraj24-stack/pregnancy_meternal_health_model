"""Reusable UI views and components for the Maternal & Family Health AI Assistant."""

from datetime import datetime
import html
import streamlit as st

from rag_engine.retriever import detect_emergency_symptoms, list_all_guidelines, retrieve_clinical_guidance
from ui.clinical_logic import (
    CLINICAL_HISTORY_OPTIONS,
    EMERGENCY_SYMPTOM_OPTIONS,
    GLUCOSE_MEASUREMENT_TYPES,
    MONITORING_SYMPTOM_OPTIONS,
    build_calculator_response,
    build_guideline_response,
    build_vitals_payload,
    build_vitals_response,
    call_predict_api,
    check_backend_health,
    extract_patient_context,
    parse_vitals_from_text,
    validate_calculator_inputs,
)
from ui.history import (
    append_message,
    clear_current_chat,
    create_new_chat,
    export_chat_text,
    get_active_session,
    switch_chat,
)
from ui.icons import (
    brand_logo,
    icon_alert_octagon,
    icon_alert_triangle,
    icon_arrow_right,
    icon_bleeding_alert,
    icon_blood_pressure,
    icon_book,
    icon_breastfeeding,
    icon_check_circle,
    icon_clock,
    icon_external_link,
    icon_fetal_health,
    icon_heart_outline,
    icon_heart_pulse,
    icon_info,
    icon_labor_delivery,
    icon_leaf,
    icon_maternal_user_avatar,
    icon_neuro_vision,
    icon_nutrition,
    icon_postpartum,
    icon_pregnancy_ai_avatar,
    icon_pregnancy_care,
    icon_respiratory_pain,
    icon_search,
    icon_shield_alert,
    icon_sparkles,
    icon_stethoscope,
    icon_urgent_crisis,
    illustration_maternal_hero,
)

NAV_ITEMS = [
    ("assistant", "AI Health Assistant"),
    ("calculator", "Health Risk Calculator"),
    ("knowledge_base", "Knowledge Base"),
    ("vitals_ref", "Vitals Reference"),
    ("emergency", "Emergency Guidance"),
]

NAV_ICONS = {
    "assistant": "✦ ",
    "calculator": "♡ ",
    "knowledge_base": "▤ ",
    "vitals_ref": "∿ ",
    "emergency": "✚ ",
}

CHAT_WELCOME_HEADING = "A healthier journey to motherhood."
CHAT_WELCOME_SUBTITLE = "Personalized support, gentle guidance, and answers for every stage of pregnancy."
CHAT_DISCLAIMER_TEXT = (
    "Educational & clinical decision-support guidance only. "
    "Always confirm medical assessments and care decisions with your obstetrician, midwife, or healthcare provider."
)

SUGGESTED_QUESTIONS = [
    (
        "Check Vitals (BP & Blood Sugar)",
        "Please evaluate these pregnancy vitals: BP 145/95, Sugar 9.2, Age 33.",
        ":material/monitor_heart:",
    ),
    (
        "Early Signs of Preeclampsia",
        "What are the early warning signs of preeclampsia?",
        ":material/health_and_safety:",
    ),
    (
        "Pregnancy Nutrition & Hydration",
        "What are the recommended nutrition and hydration guidelines for the 2nd trimester?",
        ":material/nutrition:",
    ),
    (
        "How to Track Fetal Kick Counts",
        "How should I track fetal movement and kick counts in the third trimester?",
        ":material/favorite:",
    ),
]


def build_chat_welcome_html() -> str:
    """Build the warm, comforting maternal welcome hero card for a new conversation."""
    return (
        '<div class="chat-welcome">'
        '<div class="chat-welcome-copy">'
        '<div class="chat-welcome-eyebrow">CARE FOR YOU &amp; YOUR BABY</div>'
        f'<h1>{html.escape(CHAT_WELCOME_HEADING)}</h1>'
        f'<p>{html.escape(CHAT_WELCOME_SUBTITLE)}</p>'
        '</div>'
        f'<div class="chat-welcome-art">{illustration_maternal_hero(148)}</div>'
        '</div>'
    )


def build_top_companion_bar_html(is_online: bool) -> str:
    """Build the compact top companion header with a Sage Green readiness pill."""
    if is_online:
        pill_cls = "status-pill-ready"
        dot_cls = "care-dot-online"
        pill_label = "Assistant ready"
    else:
        pill_cls = "status-pill-guidance"
        dot_cls = "care-dot-offline"
        pill_label = "Guidance mode active"
    return (
        '<div class="top-companion-bar">'
        '<div class="top-companion-title">Your maternal health companion</div>'
        f'<div class="{pill_cls}"><span class="{dot_cls}"></span> {pill_label}</div>'
        '</div>'
    )


def build_stage_wellness_banner_html(stage: str, gestational_weeks: int = 0) -> str:
    """Build the Sage Green wellness banner reflecting the selected pregnancy stage."""
    if stage and stage != "All / Unspecified":
        week_note = f" (Week {gestational_weeks})" if gestational_weeks and gestational_weeks > 0 else ""
        sub_text = f"Personalizing guidance for {stage}{week_note}. Update anytime in the sidebar."
    else:
        sub_text = "Select your pregnancy stage in the sidebar to personalize your experience."
    return (
        '<div class="stage-wellness-banner">'
        f'<div class="stage-wellness-icon">{icon_leaf(18, "#2E5A36")}</div>'
        '<div>'
        '<div class="stage-wellness-title">Every stage matters</div>'
        f'<p class="stage-wellness-sub">{html.escape(sub_text)}</p>'
        '</div>'
        '</div>'
    )


def build_chat_disclaimer_html() -> str:
    """Build the borderless, subtle clinical disclaimer rendered below the chat input."""
    return f'<div class="chat-bottom-disclaimer">{html.escape(CHAT_DISCLAIMER_TEXT)}</div>'


def _priority_meta(priority: str) -> tuple[str, str, str]:
    """Return (badge_class, label, svg_icon) for normal | low | moderate | high | emergency | insufficient."""
    p = (priority or "normal").lower()
    if p == "emergency":
        return "badge-emergency", "EMERGENCY", icon_alert_octagon(15, "#991B1B")
    if p == "high":
        return "badge-high", "HIGH Priority", icon_alert_octagon(15, "#C2410C")
    if p in ("moderate", "medium"):
        return "badge-moderate", "MODERATE Priority", icon_alert_triangle(15, "#854D0E")
    if p == "low":
        return "badge-low", "LOW Priority", icon_info(15, "#1D4ED8")
    if p == "insufficient":
        return "badge-insufficient", "INSUFFICIENT INFORMATION", icon_info(15, "#334155")
    return "badge-normal", "NORMAL", icon_check_circle(15, "#166534")


def _escape_html_lines(text: str) -> str:
    """Escape HTML special characters and convert line breaks to <br>."""
    return html.escape(text.replace("\r\n", "\n")).replace("\n", "<br>")


def _extract_compact_blocks(data: dict) -> list[str]:
    """Extract ordered paragraph/section HTML blocks for 5-paragraph chat previewing."""
    blocks: list[str] = []
    kind = data.get("kind", "guideline")
    priority = data.get("priority", "normal")

    summary_raw = (data.get("summary") or "").replace("**", "").strip()
    for para in summary_raw.replace("\r\n", "\n").split("\n"):
        if para.strip():
            blocks.append(f'<p class="clinical-body">{html.escape(para.strip())}</p>')

    detail_raw = (data.get("detail") or "").strip()
    for para in detail_raw.replace("\r\n", "\n").split("\n"):
        if para.strip():
            blocks.append(f'<p class="clinical-body">{html.escape(para.strip())}</p>')

    if data.get("severity_distinction"):
        blocks.append(
            f'<div class="timeframe-callout timeframe-callout-{html.escape(priority)}">'
            f'<strong>Severity &amp; Triage Distinction:</strong> '
            f'{_escape_html_lines(data["severity_distinction"])}'
            f'</div>'
        )

    if data.get("consultation_timeframe"):
        blocks.append(
            f'<div class="timeframe-callout timeframe-callout-{html.escape(priority)}">'
            f'<strong>Recommended Consultation Timeframe:</strong> '
            f'{_escape_html_lines(data["consultation_timeframe"])}'
            f'</div>'
        )

    vital_chips = data.get("vital_chips", [])
    if vital_chips and not data.get("vital_assessments"):
        chips_html = "".join(
            f'<div class="vital-chip vital-chip-status-{c.get("status", "normal")}">'
            f'{html.escape(c["label"])}: <strong>{html.escape(c["value"])}</strong></div>'
            for c in vital_chips
        )
        blocks.append(f'<div class="vitals-grid">{chips_html}</div>')

    list_sections = [
        ("identified_risk_factors", "Identified Risk Factors"),
        ("possible_causes", "Possible Causes &amp; Clinical Context"),
        ("recommended_actions", "Recommended Actions"),
        ("precautions", "Precautions"),
        ("warning_signs", "Warning Signs"),
        ("expected_assessment", "Expected Clinical Assessment"),
    ]
    for field_key, heading in list_sections:
        items = data.get(field_key) or []
        if items:
            items_html = "".join(f'<li>{_escape_html_lines(item)}</li>' for item in items)
            blocks.append(
                f'<div class="clinical-section-title">{heading}</div>'
                f'<ul class="clinical-list">{items_html}</ul>'
            )

    seek_care = data.get("when_to_seek_care") or []
    if seek_care and kind != "calculator_vitals":
        items_html = "".join(f'<li>{_escape_html_lines(s)}</li>' for s in seek_care)
        blocks.append(
            f'<div class="clinical-section-title">When to Seek Immediate Care</div>'
            f'<ul class="clinical-list">{items_html}</ul>'
        )

    follow_ups = data.get("follow_up_questions") or []
    if follow_ups and not data.get("is_emergency"):
        items_html = "".join(f'<li>{_escape_html_lines(q)}</li>' for q in follow_ups)
        blocks.append(
            f'<div class="clinical-section-title">Helpful Follow-up Questions</div>'
            f'<ul class="clinical-list">{items_html}</ul>'
        )

    if data.get("clinical_references") or data.get("source_title"):
        blocks.append('<div class="clinical-section-title">Clinical Reference</div>')

    return blocks


def structured_card_has_more(data: dict, max_blocks: int = 5) -> bool:
    """Return True when a structured response has more than max_blocks paragraphs/sections."""
    if not data or data.get("kind") in ("greeting", "introduction"):
        return False
    return len(_extract_compact_blocks(data)) > max_blocks


def build_structured_card_html(data: dict, compact_preview: bool = False) -> str:
    """Build structured clinical card HTML with color-coded Normal/Medium/High priority."""
    kind = data.get("kind", "guideline")

    if kind == "greeting":
        return (
            f'<div class="clinical-card clinical-card-normal">'
            f'<p class="clinical-body" style="margin-bottom:0;">{_escape_html_lines(data.get("message", ""))}</p>'
            f'</div>'
        )

    if kind == "introduction":
        caps_html = "".join(
            f'<li><strong>{html.escape(c.get("title", ""))}:</strong> {_escape_html_lines(c.get("desc", ""))}</li>'
            for c in data.get("capabilities", [])
        )
        return (
            f'<div class="clinical-card clinical-card-normal">'
            f'<div class="clinical-title">{html.escape(data.get("title", ""))}</div>'
            f'<p class="clinical-body">{_escape_html_lines(data.get("intro", "").replace("**", ""))}</p>'
            f'<div class="clinical-section-title">How I Can Support You</div>'
            f'<ul class="clinical-list">{caps_html}</ul>'
            f'</div>'
        )

    priority = data.get("priority", "normal")
    badge_cls, badge_label, badge_icon = _priority_meta(priority)
    card_cls = f"clinical-card clinical-card-{priority}"

    if compact_preview:
        preview_blocks = _extract_compact_blocks(data)[:5]
        return (
            f'<div class="clinical-card clinical-card-normal">'
            f'<div class="clinical-title">{html.escape(data.get("title", ""))}</div>'
            f'{"".join(preview_blocks)}'
            f'</div>'
        )

    parts = [f'<div class="{card_cls}">']

    # Prominent emergency alert banner when necessary
    if data.get("is_emergency") and data.get("emergency_message"):
        parts.append(
            f'<div class="emergency-banner">'
            f'{icon_shield_alert(22, "#DC2626")}'
            f'<div>'
            f'<div class="emergency-banner-title">Urgent Maternal Care Alert</div>'
            f'<p class="emergency-banner-text">{_escape_html_lines(data["emergency_message"])}</p>'
            f'</div></div>'
        )

    # Priority badge + stage pill + verified guideline-basis pill header
    stage_html = (
        f'<span class="stage-pill">{html.escape(data["stage"])}</span>'
        if data.get("stage")
        else ""
    )
    raw_ev = str(data.get("evidence_level") or "").strip()
    is_bare_level = raw_ev.lower() in ("level a", "level b", "level c", "level d")
    evidence_html = (
        f'<span class="stage-pill">{html.escape(raw_ev)}</span>'
        if raw_ev and not is_bare_level
        else ""
    )
    parts.append(
        f'<div class="priority-header">'
        f'<span class="priority-badge {badge_cls}">{badge_icon} {badge_label}</span>'
        f'{stage_html}{evidence_html}'
        f'</div>'
    )

    # Title & summary
    parts.append(f'<div class="clinical-title">{html.escape(data.get("title", ""))}</div>')
    summary_clean = _escape_html_lines(data.get("summary", "").replace("**", ""))
    parts.append(f'<p class="clinical-body">{summary_clean}</p>')

    if data.get("severity_distinction"):
        parts.append(
            f'<div class="timeframe-callout timeframe-callout-{html.escape(priority)}">'
            f'<strong>Severity &amp; Triage Distinction:</strong> '
            f'{_escape_html_lines(data["severity_distinction"])}'
            f'</div>'
        )

    if data.get("detail"):
        parts.append(f'<p class="clinical-body">{_escape_html_lines(data["detail"])}</p>')

    # Consultation timeframe callout (for calculator screenings)
    if data.get("consultation_timeframe"):
        parts.append(
            f'<div class="timeframe-callout timeframe-callout-{html.escape(priority)}">'
            f'<strong>Recommended Consultation Timeframe:</strong> '
            f'{_escape_html_lines(data["consultation_timeframe"])}'
            f'</div>'
        )

    # Detailed individual vital assessments (for calculator screenings) or vital chips (for chat)
    vital_assessments = data.get("vital_assessments", [])
    if vital_assessments:
        rows_html = []
        for v in vital_assessments:
            v_status = v.get("status", "unprovided")
            _, v_badge_label, _ = (
                ("badge-insufficient", "Not Provided", "")
                if v_status == "unprovided"
                else _priority_meta(v_status)
            )
            badge_cls_v = "badge-insufficient" if v_status == "unprovided" else f"badge-{v_status}"
            rows_html.append(
                f'<div class="vital-assessment-row vital-assessment-row-{html.escape(v_status)}">'
                f'<span class="vital-assessment-main">{html.escape(v["label"])}: {html.escape(v["value"])}</span>'
                f'<span class="priority-badge {badge_cls_v}" style="font-size:0.72rem;padding:2px 8px;">{html.escape(v_badge_label)}</span>'
                f'<div class="vital-assessment-interp">{_escape_html_lines(v.get("interpretation", ""))}</div>'
                f'</div>'
            )
        parts.append(
            f'<div class="clinical-section-title">Individual Vital Assessment</div>'
            f'<div class="vital-assessment-list">{"".join(rows_html)}</div>'
        )
    else:
        vital_chips = data.get("vital_chips", [])
        if vital_chips:
            chips_html = "".join(
                f'<div class="vital-chip vital-chip-status-{c.get("status", "normal")}">'
                f'{html.escape(c["label"])}: <strong>{html.escape(c["value"])}</strong></div>'
                for c in vital_chips
            )
            parts.append(f'<div class="vitals-grid">{chips_html}</div>')

    # Identified risk factors
    risk_factors = data.get("identified_risk_factors", [])
    if risk_factors:
        items_html = "".join(f'<li>{_escape_html_lines(rf)}</li>' for rf in risk_factors)
        parts.append(
            f'<div class="clinical-section-title">Identified Risk Factors</div>'
            f'<ul class="clinical-list">{items_html}</ul>'
        )

    # Possible causes & clinical context
    possible_causes = data.get("possible_causes", [])
    if possible_causes:
        items_html = "".join(f'<li>{_escape_html_lines(c)}</li>' for c in possible_causes)
        parts.append(
            f'<div class="clinical-section-title">Possible Causes &amp; Clinical Context</div>'
            f'<ul class="clinical-list">{items_html}</ul>'
        )

    # Recommended actions
    actions = data.get("recommended_actions", [])
    if actions:
        items_html = "".join(f'<li>{_escape_html_lines(a)}</li>' for a in actions)
        parts.append(
            f'<div class="clinical-section-title">Recommended Actions</div>'
            f'<ul class="clinical-list">{items_html}</ul>'
        )

    # Precautions
    precautions = data.get("precautions", [])
    if precautions:
        items_html = "".join(f'<li>{_escape_html_lines(p)}</li>' for p in precautions)
        parts.append(
            f'<div class="clinical-section-title">Precautions</div>'
            f'<ul class="clinical-list">{items_html}</ul>'
        )

    # Warning signs
    warning_signs = data.get("warning_signs", [])
    if warning_signs:
        items_html = "".join(f'<li>{_escape_html_lines(w)}</li>' for w in warning_signs)
        parts.append(
            f'<div class="clinical-section-title">Warning Signs</div>'
            f'<ul class="clinical-list">{items_html}</ul>'
        )

    # Expected clinical assessment
    expected_assessment = data.get("expected_assessment", [])
    if expected_assessment:
        items_html = "".join(f'<li>{_escape_html_lines(e)}</li>' for e in expected_assessment)
        parts.append(
            f'<div class="clinical-section-title">Expected Clinical Assessment</div>'
            f'<ul class="clinical-list">{items_html}</ul>'
        )

    # When to seek immediate care (skip duplicate when consultation_timeframe is already shown)
    seek_care = data.get("when_to_seek_care", [])
    if seek_care and kind != "calculator_vitals":
        items_html = "".join(f'<li>{_escape_html_lines(s)}</li>' for s in seek_care)
        parts.append(
            f'<div class="clinical-section-title">When to Seek Immediate Care</div>'
            f'<ul class="clinical-list">{items_html}</ul>'
        )

    # Helpful follow-up questions (non-emergency) or clearly separated non-delaying triage questions (emergency)
    follow_ups = data.get("follow_up_questions", [])
    non_delaying_follow_ups = data.get("non_delaying_follow_up_questions", [])
    if follow_ups and not data.get("is_emergency"):
        items_html = "".join(f'<li>{_escape_html_lines(q)}</li>' for q in follow_ups)
        parts.append(
            f'<div class="clinical-section-title">Helpful Follow-up Questions</div>'
            f'<ul class="clinical-list">{items_html}</ul>'
        )
    elif non_delaying_follow_ups and data.get("is_emergency"):
        items_html = "".join(f'<li>{_escape_html_lines(q)}</li>' for q in non_delaying_follow_ups)
        parts.append(
            f'<div class="clinical-section-title">Targeted Follow-Up Questions (Do Not Delay Emergency Care)</div>'
            f'<p class="clinical-body" style="font-size:0.86rem;color:#64748B;margin-bottom:6px;">'
            f'Do not wait to answer these before seeking emergency care—share them with your medical team when safe.'
            f'</p>'
            f'<ul class="clinical-list">{items_html}</ul>'
        )

    # Verified clinical source attribution (supports multi-reference list or single footer)
    clinical_refs = data.get("clinical_references", [])
    if clinical_refs:
        ref_items = "".join(
            f'<li><strong>{html.escape(r["org"])}:</strong> '
            f'<a class="source-link" href="{html.escape(r["url"])}" target="_blank" rel="noopener noreferrer">'
            f'{html.escape(r["title"])} {icon_external_link(12, "#A63D65")}</a>'
            + (f' <span style="color:#64748B;font-size:0.82em;">({html.escape(r["publication_date"])})</span>' if r.get("publication_date") else "")
            + f'</li>'
            for r in clinical_refs
        )
        parts.append(
            f'<div class="clinical-section-title">Clinical References</div>'
            f'<ul class="reference-list">{ref_items}</ul>'
        )
    elif data.get("guideline_reference"):
        source_org = html.escape(data.get("source_org", "WHO / ACOG / NICE / RCOG / NHS"))
        ref = html.escape(data["guideline_reference"])
        pub_date = html.escape(data.get("publication_date", ""))
        date_badge = f" · {pub_date}" if pub_date else ""
        url = data.get("source_url", "#")
        link_html = (
            f'<a class="source-link" href="{html.escape(url)}" target="_blank" rel="noopener noreferrer">'
            f'View Official Guideline {icon_external_link(13, "#A63D65")}</a>'
            if url and url != "#"
            else ""
        )
        parts.append(
            f'<div class="source-footer">'
            f'<span><strong>Clinical Source ({source_org}{date_badge}):</strong> {ref}</span>'
            f'{link_html}'
            f'</div>'
        )

    # Uncertainty & non-diagnostic notice
    if data.get("uncertainty_note"):
        parts.append(
            f'<div class="uncertainty-note">'
            f'{icon_info(15, "#64748B")}'
            f'<span>{_escape_html_lines(data["uncertainty_note"])}</span>'
            f'</div>'
        )

    parts.append("</div>")
    return "".join(parts)


def render_structured_card(data: dict) -> None:
    """Render a structured clinical card with color-coded Normal/Medium/High priority."""
    st.markdown(build_structured_card_html(data), unsafe_allow_html=True)


# ---------------------------------------------------------
# Collapsible Sidebar (All 9 Required Items)
# ---------------------------------------------------------
def render_sidebar() -> None:
    is_online, _ = check_backend_health()
    active_view = st.session_state.active_view
    active_session = get_active_session()

    with st.sidebar:
        # Brand header
        st.markdown(
            f'<div class="sidebar-brand">'
            f'{brand_logo(40)}'
            f'<div>'
            f'<div class="sidebar-brand-title">BloomCare</div>'
            f'<div class="sidebar-brand-sub">Maternal &amp; Family Health</div>'
            f'</div></div>',
            unsafe_allow_html=True,
        )

        # 1. New Consultation
        if st.button("＋  New consultation", type="primary", use_container_width=True, key="sidebar_new_chat"):
            create_new_chat()
            st.rerun()

        # 2–6. Main Navigation
        st.markdown('<div class="sidebar-section-label">Your Care Workspace</div>', unsafe_allow_html=True)
        for view_key, label in NAV_ITEMS:
            icon_prefix = NAV_ICONS.get(view_key, "")
            if active_view == view_key:
                pill_extra = " nav-active-pill-emergency" if view_key == "emergency" else ""
                st.markdown(
                    f'<div class="nav-active-pill{pill_extra}">{html.escape(icon_prefix + label)}</div>',
                    unsafe_allow_html=True,
                )
            else:
                if st.button(f"{icon_prefix}{label}", key=f"nav_{view_key}", use_container_width=True):
                    st.session_state.active_view = view_key
                    st.rerun()

        # Pregnancy Stage Context Selector
        st.markdown('<div class="sidebar-section-label">Pregnancy Journey</div>', unsafe_allow_html=True)
        stage_options = [
            "All / Unspecified",
            "Preconception",
            "First Trimester (1–12 wks)",
            "Second Trimester (13–27 wks)",
            "Third Trimester (28–40+ wks)",
            "Labor & Delivery",
            "Postpartum & Breastfeeding",
        ]
        st.selectbox(
            "Select your stage",
            options=stage_options,
            key="pregnancy_stage",
            label_visibility="collapsed",
            help="Helps tailor retrieved clinical guidance to your current stage without guessing.",
        )
        with st.expander("Personalize care details (optional)", expanded=False):
            st.number_input(
                "Gestational age in weeks (0 = unspecified)",
                min_value=0,
                max_value=44,
                step=1,
                key="gestational_weeks",
                help="Optional: enter your current pregnancy week for more tailored guidance.",
            )
            st.multiselect(
                "Relevant medical history (optional)",
                options=[
                    "Chronic high blood pressure (hypertension)",
                    "Prior pre-eclampsia",
                    "Diabetes or gestational diabetes",
                    "Multiple pregnancy (twins or more)",
                    "Age 35 or older",
                ],
                key="sidebar_risk_factors",
                help="Optional context to personalize urgency and safety precautions.",
            )

        # 7. Recent Consultations
        st.markdown('<div class="sidebar-section-label">Recent Consultations</div>', unsafe_allow_html=True)
        has_any_history = False
        for sid in st.session_state.chat_order[:8]:
            sess = st.session_state.chat_sessions.get(sid)
            if not sess or (len(sess["messages"]) == 0 and sid != active_session["id"]):
                continue
            has_any_history = True
            is_current = sid == active_session["id"] and active_view == "assistant"
            prefix = "● " if is_current else "◷ "
            btn_label = f"{prefix}{sess['title']}"
            if st.button(btn_label, key=f"hist_{sid}", use_container_width=True):
                switch_chat(sid)
                st.rerun()

        if not has_any_history:
            st.markdown('<div class="history-empty">Your conversations will appear here.</div>', unsafe_allow_html=True)

        # Sage Green reassurance card
        st.markdown(
            f'<div class="sidebar-care-card">'
            f'<div class="sidebar-care-card-title">{icon_heart_outline(15, "#2E5A36")} Here for you</div>'
            f'<p>Supporting you through every stage of motherhood.</p>'
            f'</div>',
            unsafe_allow_html=True,
        )

        # 8 & 9. Clear Chat and Export Chat
        col_clear, col_export = st.columns(2)
        with col_clear:
            if st.button("Clear Chat", key="sidebar_clear_chat", use_container_width=True):
                clear_current_chat()
                st.session_state.active_view = "assistant"
                st.rerun()

        with col_export:
            export_content = export_chat_text(active_session)
            st.download_button(
                label="Export Chat",
                data=export_content,
                file_name=f"maternal_health_chat_{datetime.now().strftime('%Y%m%d_%H%M')}.txt",
                mime="text/plain",
                use_container_width=True,
                key="sidebar_export_chat",
            )


# ---------------------------------------------------------
# View 1: AI Health Assistant (Chat)
# ---------------------------------------------------------
def _process_user_prompt(prompt: str) -> None:
    """Process a user prompt, prioritizing emergency escalation over vitals or routine RAG."""
    append_message("user", prompt)

    stage_ctx = st.session_state.get("pregnancy_stage", "All / Unspecified")
    ga_weeks_raw = st.session_state.get("gestational_weeks", 0)
    ga_weeks = int(ga_weeks_raw) if ga_weeks_raw and int(ga_weeks_raw) > 0 else None
    risk_factors = list(st.session_state.get("sidebar_risk_factors") or [])
    patient_ctx = extract_patient_context(
        prompt,
        stage=stage_ctx,
        gestational_weeks=ga_weeks,
        risk_factors=risk_factors,
    )

    is_emergency, _ = detect_emergency_symptoms(prompt)
    if is_emergency:
        rag_res = retrieve_clinical_guidance(prompt, stage=None if stage_ctx == "All / Unspecified" else stage_ctx)
        structured, plain = build_guideline_response(rag_res, patient_context=patient_ctx, query=prompt)
        append_message("assistant", plain, structured=structured, plain_text=plain)
        return

    vitals_payload, provided, assumed = parse_vitals_from_text(prompt)
    if vitals_payload:
        try:
            api_res = call_predict_api(vitals_payload)
            structured, plain = build_vitals_response(vitals_payload, api_res, provided, assumed)
        except Exception:
            structured = {
                "kind": "uncertainty",
                "priority": "medium",
                "is_emergency": False,
                "title": "Vitals Screening Temporarily Unavailable",
                "stage": "Service Notice",
                "summary": (
                    "The physiological vitals screening service is currently unavailable. "
                    "You can review the standard ACOG/WHO/NICE ranges in Clinical Vitals Reference, or contact your obstetrician or midwife directly if you are concerned about your readings."
                ),
                "recommended_actions": [
                    "If your blood pressure is >= 140/90 mmHg or you feel unwell, contact your maternity care provider right away.",
                    "Open Clinical Vitals Reference in the sidebar to compare your readings against WHO/ACOG/NICE thresholds.",
                ],
                "uncertainty_note": "Never wait on an automated tool if you feel unwell or notice urgent pregnancy symptoms.",
            }
            plain = structured["summary"]
    else:
        rag_res = retrieve_clinical_guidance(prompt, stage=None if stage_ctx == "All / Unspecified" else stage_ctx)
        structured, plain = build_guideline_response(rag_res, patient_context=patient_ctx, query=prompt)

    append_message("assistant", plain, structured=structured, plain_text=plain)


def render_chat_view() -> None:
    session = get_active_session()
    messages = session["messages"]
    is_online, _ = check_backend_health()
    stage_ctx = st.session_state.get("pregnancy_stage", "All / Unspecified")
    ga_weeks_raw = st.session_state.get("gestational_weeks", 0)
    ga_weeks = int(ga_weeks_raw) if ga_weeks_raw and int(ga_weeks_raw) > 0 else 0

    st.markdown(build_top_companion_bar_html(is_online), unsafe_allow_html=True)

    # Warm, welcoming dashboard when starting a fresh conversation
    if not messages:
        with st.container(key="chat_home"):
            st.markdown(build_chat_welcome_html(), unsafe_allow_html=True)
            st.markdown(build_stage_wellness_banner_html(stage_ctx, ga_weeks), unsafe_allow_html=True)
            st.markdown('<div class="quick-actions-heading">How can we help you today?</div>', unsafe_allow_html=True)
            with st.container(key="chat_home_suggestions"):
                for row_idx in range(0, len(SUGGESTED_QUESTIONS), 2):
                    cols = st.columns(2, gap="small")
                    for col_idx in range(2):
                        item_idx = row_idx + col_idx
                        if item_idx < len(SUGGESTED_QUESTIONS):
                            label, prompt_text, icon_name = SUGGESTED_QUESTIONS[item_idx]
                            with cols[col_idx]:
                                if st.button(
                                    label,
                                    icon=icon_name,
                                    key=f"suggest_{item_idx}",
                                    use_container_width=True,
                                ):
                                    with st.spinner("Reviewing clinical guidance..."):
                                        _process_user_prompt(prompt_text)
                                    st.rerun()
    else:
        # Compact header during active conversation
        st.markdown(
            f'<div style="display:flex;align-items:center;gap:10px;margin-bottom:14px;">'
            f'{icon_pregnancy_ai_avatar(30)}'
            f'<span style="font-size:1.1rem;font-weight:700;color:#2D2228;">AI Health Assistant</span>'
            f'</div>',
            unsafe_allow_html=True,
        )

    # Render conversation history
    if messages:
        expanded_cards = st.session_state.setdefault("expanded_chat_cards", set())
        session_id = session["id"]
        for idx, msg in enumerate(messages):
            if msg["role"] == "user":
                user_content_html = _escape_html_lines(msg["content"])
                st.markdown(
                    f'<div class="chat-row chat-row-user">'
                    f'<div class="chat-avatar" aria-hidden="true">{icon_maternal_user_avatar(38)}</div>'
                    f'<div class="chat-bubble-col chat-bubble-col-user">'
                    f'<div class="chat-sender-label">You</div>'
                    f'<div class="user-bubble">{user_content_html}</div>'
                    f'</div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
            else:
                structured_data = msg.get("structured")
                is_collapsible = bool(
                    structured_data and structured_card_has_more(structured_data, max_blocks=5)
                )
                msg_key = f"{session_id}_{idx}"
                is_expanded = msg_key in expanded_cards

                if structured_data:
                    card_html = build_structured_card_html(
                        structured_data,
                        compact_preview=is_collapsible and not is_expanded,
                    )
                else:
                    assistant_content_html = _escape_html_lines(msg["content"])
                    card_html = (
                        f'<div class="clinical-card clinical-card-normal">'
                        f'<p class="clinical-body" style="margin-bottom:0;">{assistant_content_html}</p>'
                        f'</div>'
                    )

                st.markdown(
                    f'<div class="chat-row chat-row-assistant">'
                    f'<div class="chat-avatar" aria-hidden="true">{icon_pregnancy_ai_avatar(38)}</div>'
                    f'<div class="chat-bubble-col chat-bubble-col-assistant">'
                    f'<div class="chat-sender-label">Maternal Care AI</div>'
                    f'{card_html}'
                    f'</div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )

                if is_collapsible:
                    with st.container(key=f"chat_toggle_{idx}"):
                        if is_expanded:
                            if st.button("Show less", key=f"view_less_{msg_key}"):
                                expanded_cards.discard(msg_key)
                                st.rerun()
                        else:
                            if st.button("View more", key=f"view_more_{msg_key}"):
                                expanded_cards.add(msg_key)
                                st.rerun()

    # Root-level chat input -> stays genuinely fixed at the bottom of the viewport
    user_prompt = st.chat_input("Ask a pregnancy question or enter vitals (e.g., BP 120/78, Sugar 5.5, Age 29)...")
    bottom_container = st.bottom if hasattr(st, "bottom") else st._bottom
    with bottom_container:
        st.markdown(build_chat_disclaimer_html(), unsafe_allow_html=True)

    if user_prompt and user_prompt.strip():
        with st.spinner("Reviewing clinical guidance..."):
            _process_user_prompt(user_prompt.strip())
        st.rerun()


# ---------------------------------------------------------
# View 2: Direct Physiological Risk Calculator
# ---------------------------------------------------------
def render_calculator_view() -> None:
    with st.container(key="calc_page"):
        st.markdown(
            f'<div class="calc-header">'
            f'<div class="calc-header-icon">{icon_stethoscope(20, "#C85A82")}</div>'
            f'<div class="calc-header-text">'
            f'<h2>Direct Physiological Risk Calculator</h2>'
            f'<p>Enter your actual vital measurements, pregnancy context, symptoms, and history for a 5-tier evidence-based screening aligned with ACOG, WHO, CDC, and NHS guidelines.</p>'
            f'</div>'
            f'<span class="calc-required-note">* Required for core screening</span>'
            f'</div>',
            unsafe_allow_html=True,
        )

        stage_options = [
            "All / Unspecified",
            "Preconception",
            "First Trimester (1–12 wks)",
            "Second Trimester (13–27 wks)",
            "Third Trimester (28–40+ wks)",
            "Labor & Delivery",
            "Postpartum & Breastfeeding",
        ]
        sidebar_stage = st.session_state.get("pregnancy_stage", "All / Unspecified")
        default_stage_idx = stage_options.index(sidebar_stage) if sidebar_stage in stage_options else 0

        # Section 1: Pregnancy Context
        with st.container(border=True, key="calc_sec_context"):
            st.markdown(
                '<div class="calc-section-header">'
                '<div class="calc-section-title">Pregnancy Context</div>'
                '<div class="calc-section-desc">Tailors blood pressure, fetal movement, and stage-specific screening thresholds.</div>'
                '</div>',
                unsafe_allow_html=True,
            )
            ctx_col1, ctx_col2 = st.columns(2, gap="medium")
            with ctx_col1:
                calc_stage = st.selectbox(
                    "Pregnancy Stage",
                    options=stage_options,
                    index=default_stage_idx,
                    key="calc_pregnancy_stage",
                    help="Contextualizes blood pressure, fetal movement, and postpartum screening rules.",
                )
            with ctx_col2:
                calc_ga = st.number_input(
                    "Gestational Age (Weeks)",
                    min_value=1,
                    max_value=42,
                    value=None,
                    step=1,
                    placeholder="Optional (1–42 wks)",
                    key="calc_gestational_age",
                )

        # Section 2: Primary Vitals
        with st.container(border=True, key="calc_sec_primary"):
            st.markdown(
                '<div class="calc-section-header">'
                '<div class="calc-section-title">Primary Vitals</div>'
                '<div class="calc-section-desc">Core blood pressure, blood glucose, heart rate, temperature, and maternal age readings.</div>'
                '</div>',
                unsafe_allow_html=True,
            )
            bp_col1, bp_col2 = st.columns(2, gap="medium")
            with bp_col1:
                calc_sys = st.number_input(
                    "Systolic Blood Pressure (mmHg) *",
                    min_value=50,
                    max_value=260,
                    value=None,
                    step=1,
                    placeholder="Enter reading, e.g. 118",
                    key="calc_sys_bp",
                )
            with bp_col2:
                calc_dia = st.number_input(
                    "Diastolic Blood Pressure (mmHg) *",
                    min_value=30,
                    max_value=160,
                    value=None,
                    step=1,
                    placeholder="Enter reading, e.g. 76",
                    key="calc_dia_bp",
                )

            glu_col1, glu_col2 = st.columns(2, gap="medium")
            with glu_col1:
                calc_glucose_type = st.selectbox(
                    "Blood Glucose Measurement Type",
                    options=GLUCOSE_MEASUREMENT_TYPES,
                    index=0,
                    key="calc_glucose_type",
                    help="ACOG targets differ for Fasting (< 5.3), 1-hr Post-Meal (< 7.8), and 2-hr Post-Meal (< 6.7 mmol/L).",
                )
            with glu_col2:
                calc_bs = st.number_input(
                    "Blood Glucose / Sugar (mmol/L) *",
                    min_value=1.0,
                    max_value=40.0,
                    value=None,
                    step=0.1,
                    format="%.1f",
                    placeholder="Enter reading, e.g. 5.4",
                    key="calc_bs",
                )

            vitals_col1, vitals_col2 = st.columns(2, gap="medium")
            with vitals_col1:
                calc_hr = st.number_input(
                    "Resting Heart Rate (bpm)",
                    min_value=30,
                    max_value=220,
                    value=None,
                    step=1,
                    placeholder="Optional, e.g. 76",
                    key="calc_hr",
                )
            with vitals_col2:
                calc_temp = st.number_input(
                    "Body Temperature (°F)",
                    min_value=93.0,
                    max_value=107.0,
                    value=None,
                    step=0.1,
                    format="%.1f",
                    placeholder="Optional, e.g. 98.6",
                    key="calc_temp",
                )

            age_col1, _ = st.columns(2, gap="medium")
            with age_col1:
                calc_age = st.number_input(
                    "Maternal Age (Years)",
                    min_value=12,
                    max_value=60,
                    value=None,
                    step=1,
                    placeholder="Optional, e.g. 29",
                    key="calc_age",
                )

        # BMI & clinical history omitted from UI (kept empty for downstream logic compatibility)
        calc_bmi = None
        selected_history: list[str] = []

        # Section 3: Current Symptoms
        with st.container(border=True, key="calc_sec_symptoms"):
            st.markdown(
                '<div class="calc-section-header">'
                '<div class="calc-section-title">Current Symptoms</div>'
                '<div class="calc-section-desc">Indicate any symptoms you are currently experiencing.</div>'
                '</div>',
                unsafe_allow_html=True,
            )
            selected_emergency_symptoms: list[str] = []
            selected_monitoring_symptoms: list[str] = []

            with st.container(border=True, key="calc_urgent_group"):
                st.markdown(
                    f'<div class="calc-urgent-header">'
                    f'<span class="calc-urgent-title">{icon_alert_triangle(15, "#DC2626")} Urgent / Red-Flag Symptoms (immediate evaluation)</span>'
                    f'<span class="calc-urgent-badge">Priority Check</span>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
                emg_items = list(EMERGENCY_SYMPTOM_OPTIONS.items())
                emg_mid = (len(emg_items) + 1) // 2
                emg_col1, emg_col2 = st.columns(2, gap="medium")
                with emg_col1:
                    for s_key, s_label in emg_items[:emg_mid]:
                        if st.checkbox(s_label, value=False, key=f"calc_emg_{s_key}"):
                            selected_emergency_symptoms.append(s_key)
                with emg_col2:
                    for s_key, s_label in emg_items[emg_mid:]:
                        if st.checkbox(s_label, value=False, key=f"calc_emg_{s_key}"):
                            selected_emergency_symptoms.append(s_key)

            with st.container(border=True, key="calc_other_group"):
                st.markdown(
                    '<div class="calc-subgroup-title">Other Current Symptoms</div>',
                    unsafe_allow_html=True,
                )
                mon_items = list(MONITORING_SYMPTOM_OPTIONS.items())
                mon_mid = (len(mon_items) + 1) // 2
                mon_col1, mon_col2 = st.columns(2, gap="medium")
                with mon_col1:
                    for m_key, m_label in mon_items[:mon_mid]:
                        if st.checkbox(m_label, value=False, key=f"calc_mon_{m_key}"):
                            selected_monitoring_symptoms.append(m_key)
                with mon_col2:
                    for m_key, m_label in mon_items[mon_mid:]:
                        if st.checkbox(m_label, value=False, key=f"calc_mon_{m_key}"):
                            selected_monitoring_symptoms.append(m_key)

        # Action Bar
        with st.container(key="calc_action_bar"):
            submitted = st.button("Evaluate Maternal Vitals", type="primary", use_container_width=True, key="calc_submit")

        if submitted:
            inputs = {
                "age": calc_age,
                "sys_bp": calc_sys,
                "dia_bp": calc_dia,
                "blood_glucose": calc_bs,
                "glucose_type": calc_glucose_type,
                "heart_rate": calc_hr,
                "body_temp": calc_temp,
                "bmi": calc_bmi,
                "pregnancy_stage": calc_stage,
                "gestational_age_weeks": calc_ga,
                "emergency_symptoms": selected_emergency_symptoms,
                "monitoring_symptoms": selected_monitoring_symptoms,
                "clinical_history": selected_history,
            }

            is_valid, validation_errors = validate_calculator_inputs(inputs)
            if not is_valid:
                for err in validation_errors:
                    st.error(err)
            else:
                api_res = None
                # Only query auxiliary ML model when all required ML features were actually entered
                if all(v is not None for v in (calc_age, calc_sys, calc_dia, calc_bs, calc_hr, calc_temp, calc_bmi)):
                    try:
                        payload = build_vitals_payload(
                            age=calc_age,
                            sys_bp=calc_sys,
                            dia_bp=calc_dia,
                            bs_val=calc_bs,
                            hr_val=calc_hr,
                            temp_val=calc_temp,
                            bmi_val=calc_bmi,
                            prev_comp=("prev_complications" in selected_history or "prev_preeclampsia" in selected_history),
                            pre_diab=("pre_diabetes" in selected_history),
                            gest_diab=("gest_diabetes" in selected_history),
                        )
                        api_res = call_predict_api(payload)
                    except Exception:
                        api_res = None

                with st.spinner("Evaluating physiological profile..."):
                    structured, _ = build_calculator_response(inputs, api_result=api_res)
                    st.write("")
                    render_structured_card(structured)

        st.markdown(
            '<div class="subtle-disclaimer">'
            'Screening results highlight potential risk patterns based on physiological inputs and do not replace an in-person clinical examination or diagnosis.'
            '</div>',
            unsafe_allow_html=True,
        )


# ---------------------------------------------------------
# View 3: Clinical Knowledge Base
# ---------------------------------------------------------
KB_CATEGORIES: list[str] = [
    "Pregnancy Care",
    "Maternal Nutrition",
    "Maternal Complications",
    "Fetal Health",
    "Labor & Delivery",
    "Postpartum Care",
    "Breastfeeding",
]

KB_STAGE_OPTIONS: list[str] = [
    "All Stages",
    "Preconception",
    "First Trimester",
    "Second Trimester",
    "Third Trimester",
    "Postpartum & Newborn",
    "All Trimesters",
]

_KB_ID_CATEGORY_MAP: dict[str, str] = {
    "KB-001": "Maternal Complications",
    "KB-002": "Maternal Nutrition",
    "KB-003": "Maternal Complications",
    "KB-004": "Maternal Nutrition",
    "KB-005": "Fetal Health",
    "KB-006": "Maternal Complications",
    "KB-007": "Labor & Delivery",
    "KB-008": "Postpartum Care",
    "KB-009": "Breastfeeding",
    "KB-010": "Maternal Nutrition",
    "KB-011": "Pregnancy Care",
    "KB-012": "Pregnancy Care",
    "KB-013": "Maternal Nutrition",
    "KB-014": "Maternal Complications",
    "KB-015": "Pregnancy Care",
    "KB-016": "Pregnancy Care",
    "KB-017": "Postpartum Care",
    "KB-018": "Labor & Delivery",
    "KB-019": "Pregnancy Care",
    "KB-020": "Fetal Health",
}

_KB_TOPIC_FALLBACK_MAP: dict[str, str] = {
    "Antenatal Care": "Pregnancy Care",
    "Early Pregnancy Symptoms": "Pregnancy Care",
    "Pregnancy Milestones & Development": "Pregnancy Care",
    "Medications & Supplements": "Pregnancy Care",
    "Nutrition & Supplementation": "Maternal Nutrition",
    "Food Safety & Lifestyle": "Maternal Nutrition",
    "Maternal Complications": "Maternal Complications",
    "Fetal Development & Monitoring": "Fetal Health",
    "Labor & Delivery": "Labor & Delivery",
    "Postpartum Care": "Postpartum Care",
    "Newborn Care & Feeding": "Breastfeeding",
}

_KB_CATEGORY_STYLE: dict[str, tuple] = {
    "Pregnancy Care": (icon_pregnancy_care, "#C85A82", "#FDF2F6", "#F3D1DF"),
    "Maternal Nutrition": (icon_nutrition, "#15803D", "#ECFDF5", "#BBF7D0"),
    "Maternal Complications": (icon_shield_alert, "#DC2626", "#FEF2F2", "#FECACA"),
    "Fetal Health": (icon_fetal_health, "#7C5CBF", "#F6F4FF", "#E2D9FA"),
    "Labor & Delivery": (icon_labor_delivery, "#B45309", "#FFFBEB", "#FDE68A"),
    "Postpartum Care": (icon_postpartum, "#A63D65", "#FDF2F6", "#F3C6D8"),
    "Breastfeeding": (icon_breastfeeding, "#0F766E", "#F0FDFA", "#99F6E4"),
}


def map_guideline_category(item: dict) -> str:
    """Map a clinical guideline record into one of the 7 maternal care categories."""
    gid = item.get("id", "")
    if gid in _KB_ID_CATEGORY_MAP:
        return _KB_ID_CATEGORY_MAP[gid]
    raw_topic = item.get("topic", "")
    if raw_topic in _KB_TOPIC_FALLBACK_MAP:
        return _KB_TOPIC_FALLBACK_MAP[raw_topic]
    return "Pregnancy Care"


def matches_pregnancy_stage(item: dict, stage_filter: str) -> bool:
    """Return True if a guideline matches the selected pregnancy-stage filter."""
    if not stage_filter or stage_filter == "All Stages":
        return True
    stage_text = (item.get("pregnancy_stage") or "").lower()
    if stage_filter == "Preconception":
        return "preconception" in stage_text
    if stage_filter == "First Trimester":
        return "first trimester" in stage_text
    if stage_filter == "Second Trimester":
        return "second" in stage_text
    if stage_filter == "Third Trimester":
        return "third" in stage_text or "full term" in stage_text
    if stage_filter == "Postpartum & Newborn":
        return "postpartum" in stage_text or "newborn" in stage_text
    if stage_filter == "All Trimesters":
        return "all trimesters" in stage_text
    return True


def filter_guidelines(
    guidelines: list[dict],
    query: str = "",
    category: str = "All Categories",
    stage: str = "All Stages",
) -> list[dict]:
    """Filter clinical guidelines by search query, category, and pregnancy stage."""
    q = (query or "").strip().lower()
    active_cat = category or "All Categories"
    active_stage = stage or "All Stages"

    results: list[dict] = []
    for item in guidelines:
        if active_cat != "All Categories" and map_guideline_category(item) != active_cat:
            continue
        if not matches_pregnancy_stage(item, active_stage):
            continue
        if q:
            haystack = " ".join(
                [
                    str(item.get("subtopic", "")),
                    str(item.get("topic", "")),
                    map_guideline_category(item),
                    str(item.get("summary", "")),
                    str(item.get("recommendation", "")),
                    str(item.get("pregnancy_stage", "")),
                    str(item.get("source_org", "")),
                    " ".join(item.get("clinical_triggers", []) or []),
                ]
            ).lower()
            if q not in haystack:
                continue
        results.append(item)
    return results


def _kb_category_icon_html(category: str, size: int = 18) -> tuple[str, str, str]:
    """Return (svg_html, bg_color, border_color) for a Knowledge Base category."""
    icon_fn, color, bg, border = _KB_CATEGORY_STYLE.get(
        category, (icon_book, "#C85A82", "#FDF2F6", "#F3D1DF")
    )
    return icon_fn(size, color), bg, border


def _reset_kb_filters() -> None:
    st.session_state["kb_search_query"] = ""
    st.session_state["kb_category_filter"] = "All Categories"
    st.session_state["kb_stage_filter"] = "All Stages"


def _open_kb_detail(gid: str) -> None:
    st.session_state["kb_selected_id"] = gid


def _close_kb_detail() -> None:
    st.session_state["kb_selected_id"] = None


def _render_kb_topic_card(item: dict, key_prefix: str = "kb") -> None:
    """Render a single responsive Knowledge Base topic card with Read More button."""
    gid = item.get("id", item.get("subtopic", "item"))
    safe_key = "".join(ch if ch.isalnum() else "_" for ch in str(gid))
    category = map_guideline_category(item)
    icon_svg, icon_bg, icon_border = _kb_category_icon_html(category, size=18)

    title = item.get("subtopic") or item.get("topic") or "Clinical Guideline"
    summary = (item.get("summary") or item.get("recommendation") or "").strip()
    stage = item.get("pregnancy_stage") or "All Trimesters"
    source_org = item.get("source_org") or "WHO / ACOG"
    priority = (item.get("priority_level") or "normal").lower()

    if priority == "emergency":
        top_tag = '<span class="kb-card-priority-tag kb-card-priority-emergency">Urgent Guidance</span>'
    elif priority == "high":
        top_tag = '<span class="kb-card-priority-tag kb-card-priority-high">High Priority</span>'
    else:
        top_tag = f'<span class="kb-card-cat-tag">{html.escape(category)}</span>'

    with st.container(border=True, key=f"{key_prefix}_card_{safe_key}"):
        st.markdown(
            f'<div class="kb-card-top">'
            f'<div class="kb-card-icon-badge" style="background-color:{icon_bg};border:1px solid {icon_border};">{icon_svg}</div>'
            f'{top_tag}'
            f'</div>'
            f'<div class="kb-card-title">{html.escape(title)}</div>'
            f'<p class="kb-card-desc">{html.escape(summary)}</p>'
            f'<div class="kb-card-meta">'
            f'<span class="kb-stage-chip">{html.escape(stage)}</span>'
            f'<span class="kb-source-chip">{html.escape(source_org)}</span>'
            f'</div>',
            unsafe_allow_html=True,
        )
        st.button(
            "Read More →",
            key=f"{key_prefix}_read_{safe_key}",
            use_container_width=True,
            on_click=_open_kb_detail,
            args=(gid,),
        )


def _render_kb_detail_view(item: dict, all_guidelines: list[dict]) -> None:
    """Render the full structured detail view for a selected clinical guideline."""
    category = map_guideline_category(item)
    icon_svg, icon_bg, icon_border = _kb_category_icon_html(category, size=16)

    nav_col1, nav_col2 = st.columns([1.2, 3.8], vertical_alignment="center")
    with nav_col1:
        with st.container(key="kb_back_wrap"):
            st.button(
                "← Back to Knowledge Base",
                key="kb_back_btn",
                use_container_width=True,
                on_click=_close_kb_detail,
            )
    with nav_col2:
        st.markdown(
            f'<div class="kb-detail-breadcrumb">'
            f'<span class="kb-category-icon" style="width:24px;height:24px;background-color:{icon_bg};border-color:{icon_border};">{icon_svg}</span>'
            f'<span>Clinical Knowledge Base &nbsp;/&nbsp; <strong>{html.escape(category)}</strong></span>'
            f'</div>',
            unsafe_allow_html=True,
        )

    structured, _ = build_guideline_response({**item, "status": "success"})
    render_structured_card(structured)

    # Related topics in the same category for quick navigation
    current_id = item.get("id")
    related = [
        g for g in all_guidelines
        if map_guideline_category(g) == category and g.get("id") != current_id
    ][:2]
    if related:
        st.markdown(
            f'<div class="kb-related-heading">Related Topics in {html.escape(category)}</div>',
            unsafe_allow_html=True,
        )
        rel_cols = st.columns(2, gap="medium")
        for idx, rel_item in enumerate(related):
            with rel_cols[idx]:
                _render_kb_topic_card(rel_item, key_prefix="kb_rel")

    st.markdown(
        '<div class="subtle-disclaimer">'
        'Verified educational guidance grounded in WHO, ACOG, CDC, NHS, and UNICEF clinical publications. Always consult your obstetrician or midwife for personalized care.'
        '</div>',
        unsafe_allow_html=True,
    )


def render_knowledge_base_view() -> None:
    guidelines = list_all_guidelines()
    guidelines_by_id = {g.get("id", g.get("subtopic", "")): g for g in guidelines}

    if "kb_selected_id" not in st.session_state:
        st.session_state["kb_selected_id"] = None

    with st.container(key="kb_page"):
        # Compact flat header consistent with the modern healthcare theme
        st.markdown(
            f'<div class="kb-header">'
            f'<div class="kb-header-icon">{icon_book(20, "#C85A82")}</div>'
            f'<div class="kb-header-text">'
            f'<h2>Clinical Knowledge Base</h2>'
            f'<p>Explore verified maternal and family health guidance grounded in WHO, ACOG, CDC, NHS, and UNICEF clinical publications.</p>'
            f'</div>'
            f'<span class="kb-count-pill">{len(guidelines)} Verified Topics</span>'
            f'</div>',
            unsafe_allow_html=True,
        )

        # If a guideline is open, show its neatly structured detail view
        selected_id = st.session_state.get("kb_selected_id")
        if selected_id and selected_id in guidelines_by_id:
            _render_kb_detail_view(guidelines_by_id[selected_id], guidelines)
            return

        # Prominent Search Bar + Category & Pregnancy Stage Filters
        with st.container(border=True, key="kb_controls"):
            search_col, stage_col = st.columns([2.2, 1.1], gap="medium")
            with search_col:
                search_query = st.text_input(
                    "Search clinical topics",
                    placeholder="Search preeclampsia, gestational diabetes, iron, kick counts, caffeine...",
                    key="kb_search_query",
                )
            with stage_col:
                selected_stage = st.selectbox(
                    "Pregnancy Stage",
                    options=KB_STAGE_OPTIONS,
                    key="kb_stage_filter",
                )

            category_options = ["All Categories", *KB_CATEGORIES]
            st.session_state.setdefault("kb_category_filter", "All Categories")
            if hasattr(st, "pills"):
                selected_cat = st.pills(
                    "Clinical Category",
                    options=category_options,
                    selection_mode="single",
                    key="kb_category_filter",
                )
            else:
                selected_cat = st.selectbox(
                    "Clinical Category",
                    options=category_options,
                    key="kb_category_filter",
                )

        active_category = selected_cat or "All Categories"
        active_stage = selected_stage or "All Stages"
        clean_query = (search_query or "").strip()

        # Semantic RAG clinical search highlight (preserves existing backend search)
        if clean_query:
            with st.spinner("Searching verified WHO & ACOG guidelines..."):
                rag_res = retrieve_clinical_guidance(
                    clean_query,
                    stage=None if active_stage in ("All Stages", "All Trimesters") else active_stage,
                )
            with st.container(border=True, key="kb_rag_highlight"):
                st.markdown(
                    f'<div class="kb-rag-label">{icon_search(13, "#A63D65")} Best Verified Clinical Match</div>',
                    unsafe_allow_html=True,
                )
                if rag_res.get("status") == "success":
                    matched_id = rag_res.get("id")
                    matched_item = guidelines_by_id.get(matched_id) if matched_id else None
                    priority = rag_res.get("priority_level", "normal")
                    badge_cls, badge_label, badge_icon = _priority_meta(priority)
                    match_title = rag_res.get("subtopic") or rag_res.get("topic") or "Clinical Guidance"
                    match_stage = rag_res.get("pregnancy_stage") or "All Trimesters"
                    match_summary = rag_res.get("summary") or rag_res.get("recommendation") or ""
                    st.markdown(
                        f'<div class="priority-header" style="margin-bottom:6px;">'
                        f'<span class="priority-badge {badge_cls}">{badge_icon} {badge_label}</span>'
                        f'<span class="stage-pill">{html.escape(match_stage)}</span>'
                        f'</div>'
                        f'<div class="clinical-title" style="margin-bottom:4px;">{html.escape(match_title)}</div>'
                        f'<p class="clinical-body" style="margin-bottom:6px;">{_escape_html_lines(match_summary)}</p>',
                        unsafe_allow_html=True,
                    )
                    if matched_item is not None:
                        st.button(
                            "Read Full Guideline →",
                            key="kb_rag_open_detail",
                            type="primary",
                            on_click=_open_kb_detail,
                            args=(matched_id,),
                        )
                    else:
                        structured, _ = build_guideline_response(rag_res)
                        render_structured_card(structured)
                else:
                    structured, _ = build_guideline_response(rag_res)
                    render_structured_card(structured)

        # Filtered Topic Cards
        filtered = filter_guidelines(
            guidelines,
            query=clean_query,
            category=active_category,
            stage=active_stage,
        )

        filters_active = bool(clean_query) or active_category != "All Categories" or active_stage != "All Stages"
        res_col1, res_col2 = st.columns([3.5, 1.0], vertical_alignment="center")
        with res_col1:
            st.markdown(
                f'<div class="kb-results-bar">'
                f'<span class="kb-results-count">Showing <strong>{len(filtered)}</strong> of {len(guidelines)} clinical topics</span>'
                f'</div>',
                unsafe_allow_html=True,
            )
        with res_col2:
            if filters_active:
                with st.container(key="kb_reset_wrap"):
                    st.button(
                        "Reset Filters",
                        key="kb_reset_btn",
                        use_container_width=True,
                        on_click=_reset_kb_filters,
                    )

        if not filtered:
            st.markdown(
                '<div class="kb-empty-state">'
                '<h4>No matching clinical topics found</h4>'
                '<p>Try broadening your search terms, choosing a different pregnancy stage, or viewing all categories.</p>'
                '</div>',
                unsafe_allow_html=True,
            )
        elif active_category == "All Categories":
            # Group cards neatly into meaningful clinical categories
            for cat in KB_CATEGORIES:
                cat_items = [g for g in filtered if map_guideline_category(g) == cat]
                if not cat_items:
                    continue
                cat_svg, cat_bg, cat_border = _kb_category_icon_html(cat, size=16)
                topic_word = "topic" if len(cat_items) == 1 else "topics"
                st.markdown(
                    f'<div class="kb-category-heading">'
                    f'<div class="kb-category-heading-left">'
                    f'<span class="kb-category-icon" style="background-color:{cat_bg};border-color:{cat_border};">{cat_svg}</span>'
                    f'<span class="kb-category-title">{html.escape(cat)}</span>'
                    f'</div>'
                    f'<span class="kb-category-count">{len(cat_items)} {topic_word}</span>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
                for row_start in range(0, len(cat_items), 2):
                    cols = st.columns(2, gap="medium")
                    for col_idx in range(2):
                        idx = row_start + col_idx
                        if idx < len(cat_items):
                            with cols[col_idx]:
                                _render_kb_topic_card(cat_items[idx], key_prefix="kb")
        else:
            # Single selected category — clean 2-column card grid
            for row_start in range(0, len(filtered), 2):
                cols = st.columns(2, gap="medium")
                for col_idx in range(2):
                    idx = row_start + col_idx
                    if idx < len(filtered):
                        with cols[col_idx]:
                            _render_kb_topic_card(filtered[idx], key_prefix="kb")

        st.markdown(
            '<div class="subtle-disclaimer">'
            'All topics are curated from verified WHO, ACOG, CDC, NHS, and UNICEF maternal health guidelines for educational support — not a substitute for clinical diagnosis.'
            '</div>',
            unsafe_allow_html=True,
        )


# ---------------------------------------------------------
# View 4: Emergency Guidance
# ---------------------------------------------------------
EMERGENCY_BANNER_MESSAGE = (
    "If you or someone with you is experiencing any of the warning signs below, "
    "contact your maternity triage unit, obstetrician, or local emergency services immediately. "
    "Do not wait for a routine appointment."
)

EMERGENCY_DISCLAIMER_TEXT = (
    "Aligned with ACOG Urgent Maternal Warning Signs and WHO Emergency Obstetric Care Guidance. "
    "Always trust your instincts—when in doubt, call your care team."
)

EMERGENCY_WARNING_SIGNS: tuple[dict, ...] = (
    {
        "id": "severe-high-bp",
        "icon_key": "blood_pressure",
        "urgency_label": "Emergency Triage",
        "pregnancy_stage": "Second / Third Trimester (>20 weeks) & Postpartum",
        "source_reference": "ACOG Practice Bulletin No. 222 & WHO Emergency Obstetric Care",
        "title": "Severe High Blood Pressure (>= 160/110 mmHg)",
        "why": "May signal severe gestational hypertension, severe preeclampsia, or risk of stroke/eclampsia.",
        "action": "Go directly to an emergency department or labor & delivery triage unit immediately for urgent blood pressure management and fetal monitoring.",
        "symptoms_to_watch": (
            "Systolic blood pressure >= 160 mmHg or diastolic blood pressure >= 110 mmHg.",
            "Sudden swelling of the face, around the eyes, or in the hands.",
            "Accompanying severe headache, visual disturbances, or upper right abdominal pain.",
            "Shortness of breath, chest tightness, or feeling suddenly unwell.",
        ),
        "step_by_step_actions": (
            "Go immediately to your nearest emergency department or labor & delivery triage unit.",
            "If possible, have a family member, partner, or emergency services transport you safely.",
            "Bring a record of your recent blood pressure readings and current medications if readily available.",
            "Alert triage staff upon arrival that you are pregnant or recently postpartum with severe high blood pressure.",
        ),
        "precautions": (
            "Do not wait to see if the blood pressure comes down on its own or wait for a routine appointment.",
            "Do not take unprescribed blood pressure medications or double a dose without clinician direction.",
            "Avoid driving yourself if you feel dizzy, have vision changes, or have a severe headache.",
        ),
        "what_to_tell_team": (
            "Your exact blood pressure reading(s) and the time they were measured.",
            "How many weeks pregnant you are (or how many days/weeks postpartum).",
            "Any accompanying symptoms (headache, vision changes, upper abdominal pain, swelling).",
            "Any history of chronic hypertension, preeclampsia, or current blood pressure prescriptions.",
        ),
    },
    {
        "id": "headache-vision",
        "icon_key": "neuro_vision",
        "urgency_label": "Urgent Evaluation",
        "pregnancy_stage": "Second / Third Trimester (>20 weeks) & Postpartum",
        "source_reference": "ACOG Practice Bulletin No. 222 (Gestational Hypertension & Preeclampsia)",
        "title": "Severe Unrelenting Headache or Vision Changes",
        "why": "Persistent headache, blurry vision, seeing spots, flashing lights, or light sensitivity can be neurological warning signs of preeclampsia.",
        "action": "Seek immediate obstetric evaluation even if you do not have a blood pressure cuff at home.",
        "symptoms_to_watch": (
            "Throbbing or severe headache that does not improve with rest or usual safe remedies.",
            "Blurred vision, double vision, or temporary loss of vision.",
            "Seeing spots, floaters, flashing lights, or sudden sensitivity to light.",
            "Confusion, dizziness, or sudden swelling in the face or hands.",
        ),
        "step_by_step_actions": (
            "Contact your obstetrician, midwife, or maternity triage unit right away for urgent evaluation.",
            "If you have a validated home blood pressure cuff, rest quietly for 5 minutes and note one reading—do not delay care if you do not have one.",
            "Arrange safe transportation to maternity triage or the emergency department.",
            "Mention both your pregnancy/postpartum status and the exact neurological symptoms at triage.",
        ),
        "precautions": (
            "Do not take unprescribed pain relievers to mask a severe pregnancy headache before being evaluated.",
            "Do not drive yourself while experiencing blurred vision, flashing lights, or dizziness.",
            "Do not assume a normal earlier prenatal visit rules out sudden-onset preeclampsia.",
        ),
        "what_to_tell_team": (
            "When the headache or vision changes started and whether they are worsening.",
            "Your gestational age or postpartum timeline.",
            "Any recent blood pressure readings or prior history of elevated blood pressure.",
            "Whether you have noticed swelling, upper abdominal pain, or changes in baby's movement.",
        ),
    },
    {
        "id": "bleeding-fluid",
        "icon_key": "bleeding_alert",
        "urgency_label": "Emergency Triage",
        "pregnancy_stage": "All Trimesters",
        "source_reference": "NHS Vaginal Bleeding in Pregnancy (2026) & RCOG Antepartum Haemorrhage (Green-top No. 63)",
        "title": "Heavy or Bright Red Vaginal Bleeding / Fluid Leakage",
        "why": "May indicate placental abruption, placenta praevia, ectopic pregnancy, preterm rupture of membranes, or early pregnancy complications. Light spotting still needs prompt same-day advice, while heavy bleeding or shock signs are an emergency.",
        "action": "Use a clean pad (never a tampon), avoid driving yourself, and call an ambulance or go to maternity emergency triage right away for heavy bleeding, pain, or fluid leakage.",
        "symptoms_to_watch": (
            "Heavy vaginal bleeding (soaking through a pad or passing blood clots/tissue).",
            "Signs of circulatory shock: dizziness, fainting, pale/cold/clammy skin, rapid heartbeat, or shortness of breath.",
            "Severe abdominal, one-sided pelvic, or shoulder-tip pain, or reduced baby movements (>= 24–28 weeks).",
            "A sudden gush or continuous trickle of clear, pink, blood-tinged, or greenish/brownish amniotic fluid.",
        ),
        "step_by_step_actions": (
            "Place a clean sanitary pad to monitor the volume, colour, and odour of bleeding or fluid, and note when it started.",
            "Call an ambulance or have someone drive you—do NOT drive yourself if bleeding heavily, dizzy, or in severe pain.",
            "Go directly to maternity emergency triage or the nearest emergency department immediately for heavy bleeding, pain, or fluid leakage.",
            "For light spotting without pain, clots, or dizziness, contact your midwife, Early Pregnancy Assessment Unit, or maternity triage the same day.",
        ),
        "precautions": (
            "Never insert a tampon, douche, or anything into the vagina.",
            "Do not take tub baths or have sexual intercourse after fluid leakage or bleeding.",
            "Do not drive yourself or delay emergency care even if heavy bleeding temporarily slows down.",
        ),
        "what_to_tell_team": (
            "The exact time bleeding or fluid leakage began and how many pads have been soaked (or if clots were passed).",
            "Your gestational age in weeks, blood group/Rh status (if known), and known placental location.",
            "Any abdominal, one-sided, or shoulder-tip pain, dizziness/fainting, fever, or reduced baby movements.",
        ),
    },
    {
        "id": "fetal-movement",
        "icon_key": "fetal_health",
        "urgency_label": "Prompt Monitoring",
        "pregnancy_stage": "Third Trimester (>= 28 weeks)",
        "source_reference": "ACOG Fetal Movement Assessment & WHO Antenatal Care Guidance",
        "title": "Noticeable Decrease or Absence of Fetal Movement (>= 28 Weeks)",
        "why": "Fewer than 10 movements in 2 hours or a sudden change from your baby's normal pattern warrants prompt fetal well-being assessment.",
        "action": "Contact your labor & delivery unit immediately for fetal heart rate monitoring (Non-Stress Test).",
        "symptoms_to_watch": (
            "Fewer than 10 distinct movements (kicks, rolls, or flutters) within a 2-hour rest period.",
            "A sudden decrease in how strongly or how frequently your baby normally moves.",
            "Complete absence of fetal movement compared to your baby's usual daily rhythm.",
            "Reduced movement accompanied by bleeding, fluid leakage, or abdominal pain.",
        ),
        "step_by_step_actions": (
            "Contact your labor & delivery unit or maternity triage immediately—do not wait until the next day.",
            "If you are starting a kick count, rest quietly on your left side and count every distinct kick, roll, or flutter.",
            "If you do not reach 10 movements in 2 hours, or if movement feels noticeably weaker than usual, go in for a Non-Stress Test (NST).",
            "Trust your instincts: any sudden change from your baby's normal pattern deserves prompt in-person monitoring.",
        ),
        "precautions": (
            "Do not rely on home Doppler devices or phone apps to reassure yourself when movements decrease.",
            "Do not wait overnight or until your next scheduled prenatal visit to report reduced movement.",
            "Do not assume babies naturally slow down dramatically at the end of pregnancy—movement patterns should stay consistent.",
        ),
        "what_to_tell_team": (
            "When you last felt your baby's normal movement pattern.",
            "How many movements you counted and over what time period.",
            "Your current gestational week and any pregnancy risk factors (such as high blood pressure or diabetes).",
            "Any other symptoms such as contractions, cramping, bleeding, or fluid leakage.",
        ),
    },
    {
        "id": "abdominal-chest-breathing",
        "icon_key": "respiratory_pain",
        "urgency_label": "Call Emergency",
        "pregnancy_stage": "All Trimesters & Postpartum",
        "source_reference": "ACOG Urgent Maternal Warning Signs & CDC HEAR HER Guidance",
        "title": "Severe Upper Right Abdominal Pain, Chest Pain, or Trouble Breathing",
        "why": "Can be associated with HELLP syndrome (liver involvement), severe preeclampsia, or blood clots.",
        "action": "Call emergency services or go to the nearest emergency hospital immediately.",
        "symptoms_to_watch": (
            "Severe or worsening pain under the ribs on the right side (upper right abdomen) or in the upper center of the stomach.",
            "Chest pain, chest pressure, or pain that radiates to the back, neck, or shoulder.",
            "Sudden shortness of breath, difficulty catching your breath, or rapid heartbeat.",
            "Nausea/vomiting with upper abdominal pain, or one-sided leg swelling, redness, or warmth.",
        ),
        "step_by_step_actions": (
            "Call local emergency services immediately if you have chest pain, severe trouble breathing, or feel faint.",
            "Otherwise, go immediately to the nearest emergency hospital or maternity emergency department.",
            "Sit upright in a comfortable position that eases breathing while awaiting help.",
            "Inform responders and triage staff immediately that you are pregnant or recently postpartum.",
        ),
        "precautions": (
            "Do not dismiss severe upper right abdominal pain as routine heartburn or indigestion.",
            "Do not attempt to drive yourself if you are short of breath or having chest pain.",
            "Do not wait for symptoms to pass—blood clots (pulmonary embolism) and HELLP syndrome require urgent hospital care.",
        ),
        "what_to_tell_team": (
            "Exact location and severity of the pain (upper right abdomen, chest, shoulder) and when it began.",
            "Whether breathing feels labored, painful, or accompanied by dizziness or racing heart.",
            "Your gestational age or how recently you gave birth.",
            "Any history of blood clots, preeclampsia, elevated blood pressure, or recent surgery/cesarean delivery.",
        ),
    },
    {
        "id": "seizure-fever-crisis",
        "icon_key": "urgent_crisis",
        "urgency_label": "Call Emergency",
        "pregnancy_stage": "All Trimesters & Postpartum (0–12 weeks)",
        "source_reference": "WHO Emergency Obstetric Care, ACOG & CDC Maternal Safety Guidance",
        "title": "Seizure, Fainting, High Fever (>= 100.4°F / 38°C), or Thoughts of Self-Harm",
        "why": "Requires immediate medical or crisis intervention to protect maternal and fetal safety.",
        "action": "Call local emergency services immediately and inform responders that you are pregnant or recently postpartum.",
        "symptoms_to_watch": (
            "Any seizure activity, sudden loss of consciousness, fainting, or extreme confusion.",
            "High fever >= 100.4°F (38.0°C), shaking chills, or foul-smelling discharge/incision redness.",
            "Overwhelming thoughts of harming yourself or your baby, or feeling unsafe to be alone.",
            "Severe weakness, stiff neck, or rapid deterioration in alertness.",
        ),
        "step_by_step_actions": (
            "Call local emergency services immediately and clearly state that the person is pregnant or recently postpartum.",
            "If someone is having a seizure, gently help them onto their left side, clear nearby hazards, and do not place anything in their mouth.",
            "If experiencing thoughts of self-harm or crisis, stay with a trusted person and contact emergency services or a local crisis helpline immediately.",
            "Keep medication lists and recent maternity records ready for emergency responders if available.",
        ),
        "precautions": (
            "Never leave someone experiencing a seizure, fainting, confusion, or self-harm thoughts alone.",
            "Do not restrain a person during a seizure or give food, drink, or oral medication while drowsy.",
            "Do not ignore a high fever during pregnancy or postpartum—infections can progress rapidly.",
        ),
        "what_to_tell_team": (
            "That you (or the patient) are pregnant or recently postpartum and the approximate week/delivery date.",
            "What happened (duration of seizure or fainting, measured temperature, or mental health crisis details).",
            "Any recent delivery, cesarean incision, water breaking, or elevated blood pressure history.",
            "Current medications and known drug allergies.",
        ),
    },
)


def get_emergency_warning_by_id(item_id: str | None) -> dict | None:
    """Return the emergency warning sign dictionary matching item_id, or None."""
    if not item_id:
        return None
    for item in EMERGENCY_WARNING_SIGNS:
        if item["id"] == item_id:
            return item
    return None


def _open_emergency_detail(item_id: str) -> None:
    st.session_state["emg_selected_id"] = item_id


def _close_emergency_detail() -> None:
    st.session_state["emg_selected_id"] = None


def get_emergency_warning_icon(icon_key: str, size: int = 20) -> str:
    """Return the themed inline SVG icon for an emergency maternal warning card."""
    icon_map = {
        "blood_pressure": lambda: icon_blood_pressure(size, "#A63D65"),
        "neuro_vision": lambda: icon_neuro_vision(size, "#A63D65"),
        "bleeding_alert": lambda: icon_bleeding_alert(size, "#A63D65"),
        "fetal_health": lambda: icon_fetal_health(size, "#A63D65"),
        "respiratory_pain": lambda: icon_respiratory_pain(size, "#A63D65"),
        "urgent_crisis": lambda: icon_urgent_crisis(size, "#A63D65"),
    }
    factory = icon_map.get(icon_key, lambda: icon_shield_alert(size, "#A63D65"))
    return factory()


def build_emergency_overview_header_html() -> str:
    """Build the clean header and prominent top emergency alert banner for the overview mode."""
    header_html = (
        '<div class="emg-header">'
        '<div class="emg-header-left">'
        f'<div class="emg-header-icon">{icon_shield_alert(22, "#C85A82")}</div>'
        '<div class="emg-header-text">'
        '<h2>Emergency Maternal Guidance</h2>'
        '<p>Recognize urgent pregnancy and postpartum warning signs quickly. Click Recommended Action on any card for full details.</p>'
        '</div>'
        '</div>'
        f'<span class="emg-count-pill">{len(EMERGENCY_WARNING_SIGNS)} Urgent Warning Signs</span>'
        '</div>'
    )

    banner_html = (
        '<section class="emg-alert-banner" role="alert" aria-label="Immediate maternal emergency instructions">'
        f'<div class="emg-alert-icon">{icon_alert_octagon(22, "#DC2626")}</div>'
        '<div class="emg-alert-body">'
        '<div class="emg-alert-kicker">Immediate Care Required</div>'
        f'<p class="emg-alert-text">{html.escape(EMERGENCY_BANNER_MESSAGE)}</p>'
        '<div class="emg-alert-cues">'
        '<span class="emg-cue-chip">Contact Maternity Triage / L&amp;D</span>'
        '<span class="emg-cue-chip">Call Local Emergency Services</span>'
        '<span class="emg-cue-chip">Mention Pregnancy or Postpartum Status</span>'
        '</div>'
        '</div>'
        '</section>'
    )
    return f"{header_html}{banner_html}"


def build_emergency_card_html(item: dict, include_action_box: bool = True) -> str:
    """Build the HTML body for an Emergency Maternal Guidance card."""
    svg_icon = get_emergency_warning_icon(item["icon_key"], size=20)
    action_html = ""
    if include_action_box:
        arrow_svg = icon_arrow_right(13, "#B91C1C")
        action_html = (
            '<div class="emg-action-box">'
            f'<div class="emg-action-label">{arrow_svg}<span>Recommended Action</span></div>'
            f'<p class="emg-action-text">{html.escape(item["action"])}</p>'
            '</div>'
        )
    return (
        f'<div class="emg-card-inner" id="{html.escape(item["id"])}">'
        '<div class="emg-card-body">'
        '<div class="emg-card-top">'
        f'<span class="emg-card-icon">{svg_icon}</span>'
        f'<span class="emg-urgency-pill">{html.escape(item["urgency_label"])}</span>'
        '</div>'
        f'<h3 class="emg-card-title">{html.escape(item["title"])}</h3>'
        '<div class="emg-card-why">'
        '<span class="emg-why-label">Why it matters</span>'
        f'<p class="emg-why-text">{html.escape(item["why"])}</p>'
        '</div>'
        '</div>'
        f'{action_html}'
        '</div>'
    )


def build_emergency_action_button_label(item: dict) -> str:
    """Build the Markdown label for the clickable Recommended Action button on each card."""
    return f"**→ RECOMMENDED ACTION**\n\n{item['action']}"


def build_emergency_guidance_html() -> str:
    """Build the full overview HTML (header, alert banner, 6 cards, and disclaimer)."""
    cards_html = "".join(
        f'<article class="emg-card">{build_emergency_card_html(item)}</article>'
        for item in EMERGENCY_WARNING_SIGNS
    )
    return (
        f"{build_emergency_overview_header_html()}"
        f'<div class="emg-grid">{cards_html}</div>'
        f'<div class="emg-disclaimer">{html.escape(EMERGENCY_DISCLAIMER_TEXT)}</div>'
    )


def build_emergency_detail_html(item: dict) -> str:
    """Build the standalone, single-topic details page HTML for a selected emergency warning sign."""
    svg_icon = get_emergency_warning_icon(item["icon_key"], size=24)
    arrow_svg = icon_arrow_right(14, "#B91C1C")

    def _bullet_list(items: tuple[str, ...] | list[str]) -> str:
        return "".join(f"<li>{html.escape(entry)}</li>" for entry in items)

    def _ordered_list(items: tuple[str, ...] | list[str]) -> str:
        return "".join(f"<li>{html.escape(entry)}</li>" for entry in items)

    hero_html = (
        '<div class="emg-detail-hero">'
        f'<div class="emg-detail-icon">{svg_icon}</div>'
        '<div class="emg-detail-hero-body">'
        '<div class="emg-detail-badges">'
        f'<span class="emg-urgency-pill">{html.escape(item["urgency_label"])}</span>'
        f'<span class="emg-stage-pill">{html.escape(item["pregnancy_stage"])}</span>'
        '</div>'
        f'<h2 class="emg-detail-title">{html.escape(item["title"])}</h2>'
        f'<p class="emg-detail-source">Clinical Reference: {html.escape(item["source_reference"])}</p>'
        '</div>'
        '</div>'
    )

    immediate_action_html = (
        '<section class="emg-detail-action-banner" role="alert" aria-label="Recommended immediate action">'
        f'<div class="emg-alert-icon">{icon_alert_octagon(22, "#DC2626")}</div>'
        '<div class="emg-alert-body">'
        f'<div class="emg-action-label">{arrow_svg}<span>Immediate Recommended Action</span></div>'
        f'<p class="emg-detail-action-text">{html.escape(item["action"])}</p>'
        '</div>'
        '</section>'
    )

    why_html = (
        '<section class="emg-detail-why-card">'
        '<div class="emg-detail-section-kicker">Why It Matters</div>'
        f'<p class="emg-detail-why-text">{html.escape(item["why"])}</p>'
        '</section>'
    )

    sections_grid_html = (
        '<div class="emg-detail-grid">'
        '<section class="emg-detail-section">'
        '<h3 class="emg-detail-section-title">Symptoms &amp; Signs to Watch For</h3>'
        f'<ul class="emg-detail-list">{_bullet_list(item["symptoms_to_watch"])}</ul>'
        '</section>'
        '<section class="emg-detail-section">'
        '<h3 class="emg-detail-section-title">Step-by-Step Immediate Actions</h3>'
        f'<ol class="emg-detail-ordered-list">{_ordered_list(item["step_by_step_actions"])}</ol>'
        '</section>'
        '<section class="emg-detail-section emg-detail-section-caution">'
        '<h3 class="emg-detail-section-title">Important Precautions (What to Avoid)</h3>'
        f'<ul class="emg-detail-list">{_bullet_list(item["precautions"])}</ul>'
        '</section>'
        '<section class="emg-detail-section">'
        '<h3 class="emg-detail-section-title">What to Tell Your Care Team / Responders</h3>'
        f'<ul class="emg-detail-list">{_bullet_list(item["what_to_tell_team"])}</ul>'
        '</section>'
        '</div>'
    )

    disclaimer_html = (
        '<div class="emg-disclaimer">'
        f'{html.escape(EMERGENCY_DISCLAIMER_TEXT)}'
        '</div>'
    )

    return f"{hero_html}{immediate_action_html}{why_html}{sections_grid_html}{disclaimer_html}"


def _render_emergency_card(item: dict) -> None:
    """Render a single Emergency Guidance card where clicking Recommended Action opens its details page."""
    safe_key = "".join(ch if ch.isalnum() else "_" for ch in item["id"])
    with st.container(border=True, key=f"emg_card_{safe_key}"):
        st.markdown(build_emergency_card_html(item, include_action_box=False), unsafe_allow_html=True)
        st.button(
            build_emergency_action_button_label(item),
            key=f"emg_action_{safe_key}",
            use_container_width=True,
            on_click=_open_emergency_detail,
            args=(item["id"],),
        )


def _render_emergency_detail_view(item: dict) -> None:
    """Render ONLY the dedicated details page for the selected emergency warning sign."""
    nav_col1, nav_col2 = st.columns([1.35, 3.65], vertical_alignment="center")
    with nav_col1:
        with st.container(key="emg_back_wrap"):
            st.button(
                "← Back to Emergency Guidance",
                key="emg_back_btn",
                use_container_width=True,
                on_click=_close_emergency_detail,
            )
    with nav_col2:
        st.markdown(
            f'<div class="emg-detail-breadcrumb">'
            f'<span>Emergency Guidance &nbsp;/&nbsp; <strong>{html.escape(item["urgency_label"])}</strong></span>'
            f'</div>',
            unsafe_allow_html=True,
        )

    st.markdown(build_emergency_detail_html(item), unsafe_allow_html=True)


def render_emergency_guidance_view() -> None:
    if "emg_selected_id" not in st.session_state:
        st.session_state["emg_selected_id"] = None

    with st.container(key="emg_page"):
        selected_item = get_emergency_warning_by_id(st.session_state.get("emg_selected_id"))
        if selected_item is not None:
            _render_emergency_detail_view(selected_item)
            return

        st.markdown(build_emergency_overview_header_html(), unsafe_allow_html=True)

        for row_start in range(0, len(EMERGENCY_WARNING_SIGNS), 2):
            cols = st.columns(2, gap="medium")
            for col_idx in range(2):
                idx = row_start + col_idx
                if idx < len(EMERGENCY_WARNING_SIGNS):
                    with cols[col_idx]:
                        _render_emergency_card(EMERGENCY_WARNING_SIGNS[idx])

        st.markdown(
            f'<div class="emg-disclaimer">{html.escape(EMERGENCY_DISCLAIMER_TEXT)}</div>',
            unsafe_allow_html=True,
        )


# ---------------------------------------------------------
# View 5: Clinical Vitals Reference
# ---------------------------------------------------------
def render_vitals_reference_view() -> None:
    st.markdown(
        f'<div class="page-header-card">'
        f'<div class="page-header-icon">{icon_heart_pulse(22, "#C85A82")}</div>'
        f'<div><h2>Clinical Vitals Reference (WHO & ACOG)</h2>'
        f'<p>Understand standard maternal physiological reference ranges using our 5-level priority guide: Normal (Green), Low (Blue), Moderate (Yellow), High (Orange), and Emergency (Red).</p>'
        f'</div></div>',
        unsafe_allow_html=True,
    )

    col1, col2 = st.columns(2, gap="medium")

    with col1:
        st.markdown(
            '<div class="ref-card">'
            '<h4>Blood Pressure (mmHg)</h4>'
            '<div class="ref-row"><span><strong>Below 120 / 80</strong></span><span class="priority-badge badge-normal">Normal</span></div>'
            '<div class="ref-row"><span><strong>120–139 / 80–89</strong> (Elevated)</span><span class="priority-badge badge-moderate">Moderate</span></div>'
            '<div class="ref-row"><span><strong>140–159 / 90–109</strong> (Hypertension)</span><span class="priority-badge badge-high">High</span></div>'
            '<div class="ref-row"><span><strong>>= 160 / >= 110</strong> (Severe Emergency)</span><span class="priority-badge badge-emergency">Emergency</span></div>'
            '</div>',
            unsafe_allow_html=True,
        )

        st.markdown(
            '<div class="ref-card">'
            '<h4>Resting Maternal Heart Rate</h4>'
            '<div class="ref-row"><span><strong>70–100 bpm</strong> (Expected pregnancy range)</span><span class="priority-badge badge-normal">Normal</span></div>'
            '<div class="ref-row"><span><strong>101–119 bpm</strong> (Mildly elevated)</span><span class="priority-badge badge-moderate">Moderate</span></div>'
            '<div class="ref-row"><span><strong>>= 120 bpm</strong> or with dizziness/chest pain</span><span class="priority-badge badge-emergency">Emergency</span></div>'
            '</div>',
            unsafe_allow_html=True,
        )

    with col2:
        st.markdown(
            '<div class="ref-card">'
            '<h4>Blood Glucose (mmol/L)</h4>'
            '<div class="ref-row"><span><strong>Fasting &lt; 5.3</strong> · 1-hr post-meal &lt; 7.8</span><span class="priority-badge badge-normal">Normal</span></div>'
            '<div class="ref-row"><span><strong>7.0 – 7.7 mmol/L</strong> (Borderline)</span><span class="priority-badge badge-moderate">Moderate</span></div>'
            '<div class="ref-row"><span><strong>>= 7.8 mmol/L</strong> (Elevated / GDM alert)</span><span class="priority-badge badge-high">High</span></div>'
            '</div>',
            unsafe_allow_html=True,
        )

        st.markdown(
            '<div class="ref-card">'
            '<h4>Body Temperature & Fetal Movement</h4>'
            '<div class="ref-row"><span><strong>Temp 97.0°F – 99.5°F</strong> (36.1°C – 37.5°C)</span><span class="priority-badge badge-normal">Normal</span></div>'
            '<div class="ref-row"><span><strong>Temp >= 100.4°F</strong> (38.0°C Fever)</span><span class="priority-badge badge-emergency">Emergency</span></div>'
            '<div class="ref-row"><span><strong>Kick Counts (>= 28 wks):</strong> >= 10 in 2 hrs</span><span class="priority-badge badge-normal">Normal</span></div>'
            '<div class="ref-row"><span><strong>Decreased / Absent Kicks</strong></span><span class="priority-badge badge-emergency">Emergency</span></div>'
            '</div>',
            unsafe_allow_html=True,
        )

    st.markdown(
        '<div class="subtle-disclaimer">'
        'Reference thresholds summarize general ACOG and WHO clinical guidance. Individual target ranges may differ based on your personal health history—always confirm your personal targets with your clinician.'
        '</div>',
        unsafe_allow_html=True,
    )
