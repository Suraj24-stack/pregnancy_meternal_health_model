import streamlit as st
import requests
import re
import uuid
import joblib
import pandas as pd
from rag_engine.retriever import retrieve_clinical_guidance

# --- Page Configuration ---
st.set_page_config(
    page_title="Maternal & Family Health AI Assistant",
    page_icon="🤰",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Dynamic Adaptive Theme CSS (Supports Light, Dark, & System Modes) ---
CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&family=Inter:wght@400;500;600&display=swap');

/* Apply clean modern typography */
html, body, [class*="css"], .stMarkdown, .stButton, .stTextInput, .stChatInput {
    font-family: 'Plus Jakarta Sans', 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
}

/* ====================================================================
   1. HIDE ONLY STREAMLIT DEPLOY BUTTON (KEEP 3-DOT THEME MENU ACCESSIBLE)
   ==================================================================== */
.stDeployButton,
[data-testid="stDeployButton"],
.stAppDeployButton,
button[data-testid="baseButton-header"]:has(span:contains("Deploy")),
div[data-testid="stDecoration"] {
    display: none !important;
}

/* Ensure 3-dot menu button is visible, sleek & accessible on top right */
header[data-testid="stHeader"] {
    background: transparent !important;
    z-index: 99 !important;
}

/* Main Container max width */
.main .block-container {
    max-width: 860px !important;
    padding-top: 2rem !important;
    padding-bottom: 6rem !important;
}

/* ====================================================================
   2. ADAPTIVE SIDEBAR STYLING (LIGHT & DARK MODE)
   ==================================================================== */
section[data-testid="stSidebar"] {
    border-right: 1px solid rgba(128, 128, 128, 0.2) !important;
}

/* Remove excessive top gap above sidebar brand / content */
section[data-testid="stSidebar"] div[data-testid="stSidebarHeader"] {
    padding: 0.35rem 0.75rem 0rem 0.75rem !important;
    min-height: unset !important;
    height: auto !important;
}

section[data-testid="stSidebar"] div[data-testid="stSidebarContent"] {
    padding-top: 0.1rem !important;
}

section[data-testid="stSidebar"] .block-container {
    padding-top: 0.25rem !important;
    padding-bottom: 1.5rem !important;
}

section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {
    padding-top: 0 !important;
}

/* Sidebar Brand Header */
.sidebar-brand {
    margin-top: 0 !important;
    margin-bottom: 0.85rem !important;
    padding-top: 0 !important;
}

.sidebar-brand-title {
    font-size: 1.2rem;
    font-weight: 700;
    line-height: 1.25;
    margin: 0 0 2px 0;
    display: flex;
    align-items: center;
    gap: 6px;
}

.sidebar-brand-sub {
    font-size: 0.76rem;
    opacity: 0.7;
    font-weight: 500;
    line-height: 1.2;
    margin: 0;
}

/* Sidebar Section Headers */
.sidebar-section-label {
    font-size: 0.75rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    opacity: 0.7;
    margin: 1.2rem 0 0.5rem 0.2rem;
}

/* History Item Button Styling */
div[data-testid="stSidebar"] div.stButton > button {
    border-radius: 8px !important;
    font-size: 0.85rem !important;
    padding: 0.5rem 0.75rem !important;
    text-align: left !important;
    justify-content: flex-start !important;
    transition: all 0.15s ease !important;
}

/* Primary "New Chat" and "Evaluate Vitals" button */
div[data-testid="stSidebar"] div.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #f97316 0%, #ea580c 100%) !important;
    color: #ffffff !important;
    border: none !important;
    font-weight: 600 !important;
    box-shadow: 0 2px 6px rgba(249, 115, 22, 0.25) !important;
}

div[data-testid="stSidebar"] div.stButton > button[kind="primary"]:hover {
    opacity: 0.92 !important;
    transform: translateY(-1px);
}

/* Sidebar Vitals Form Styling */
.vitals-form-box {
    background: rgba(128, 128, 128, 0.05);
    border: 1px solid rgba(128, 128, 128, 0.16);
    border-radius: 10px;
    padding: 10px;
    margin-top: 4px;
    margin-bottom: 6px;
}

div[data-testid="stSidebar"] div[data-testid="stNumberInput"] label {
    font-size: 0.78rem !important;
    font-weight: 600 !important;
    margin-bottom: 2px !important;
}

div[data-testid="stSidebar"] div[data-testid="stNumberInput"] input {
    font-size: 0.85rem !important;
    border-radius: 6px !important;
}

/* ====================================================================
   CLAUDE & CHATGPT STYLE: 3-DOTS (⋮) ACTION POPOVER MENU
   ==================================================================== */
div[data-testid="stSidebar"] div[data-testid="stPopover"] {
    width: 100% !important;
}

/* 3-Dots Trigger Button Styling */
div[data-testid="stSidebar"] div[data-testid="stPopover"] > button,
div[data-testid="stSidebar"] div[data-testid="stPopover"] > button[data-testid="stPopoverButton"] {
    opacity: 0 !important;
    visibility: hidden !important;
    background: transparent !important;
    border: 1px solid rgba(128, 128, 128, 0.25) !important;
    box-shadow: none !important;
    padding: 0.45rem 0.2rem !important;
    text-align: center !important;
    justify-content: center !important;
    font-size: 1.15rem !important;
    font-weight: 700 !important;
    line-height: 1 !important;
    border-radius: 8px !important;
    transition: opacity 0.15s ease, visibility 0.15s ease, background 0.15s ease, transform 0.15s ease !important;
}

/* Reveal 3-dots button on consultation row hover or when active/open */
div[data-testid="stSidebar"] div[data-testid="stHorizontalBlock"]:hover div[data-testid="stPopover"] > button,
div[data-testid="stSidebar"] div[data-testid="stPopover"] > button:focus,
div[data-testid="stSidebar"] div[data-testid="stPopover"] > button[aria-expanded="true"] {
    opacity: 0.8 !important;
    visibility: visible !important;
}

/* Hover directly on 3-dots button */
div[data-testid="stSidebar"] div[data-testid="stPopover"] > button:hover {
    opacity: 1 !important;
    visibility: visible !important;
    background: rgba(128, 128, 128, 0.18) !important;
    border-color: rgba(128, 128, 128, 0.45) !important;
    transform: scale(1.05) !important;
}

/* Popover Modal / Dropdown Card Styling */
div[data-testid="stPopoverBody"] {
    border-radius: 12px !important;
    padding: 12px !important;
    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.35) !important;
    border: 1px solid rgba(128, 128, 128, 0.22) !important;
}

/* Delete Action Button inside Popover (Red Danger Theme) */
div[data-testid="stPopoverBody"] div.stButton > button[kind="primary"] {
    background: #ef4444 !important;
    color: #ffffff !important;
    border: none !important;
    font-weight: 600 !important;
    margin-top: 4px !important;
    box-shadow: 0 2px 6px rgba(239, 68, 68, 0.3) !important;
}

div[data-testid="stPopoverBody"] div.stButton > button[kind="primary"]:hover {
    background: #dc2626 !important;
    transform: translateY(-1px);
}

div[data-testid="stSidebar"] div.stButton > button:has(p:contains("View all")),
div[data-testid="stSidebar"] div.stButton > button:has(p:contains("View less")),
div[data-testid="stSidebar"] div.stButton > button:has(span:contains("View all")),
div[data-testid="stSidebar"] div.stButton > button:has(span:contains("View less")) {
    font-size: 0.72rem !important;
    padding: 0.2rem 0.35rem !important;
    margin-top: 0.85rem !important;
    opacity: 0.85;
    border: 1px solid rgba(128, 128, 128, 0.2) !important;
}

/* Profile Card in Sidebar */
.profile-card {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 12px;
    background: rgba(128, 128, 128, 0.08);
    border: 1px solid rgba(128, 128, 128, 0.18);
    border-radius: 12px;
    margin-top: 1.5rem;
}

.profile-avatar {
    width: 36px;
    height: 36px;
    border-radius: 50%;
    background: linear-gradient(135deg, #f97316 0%, #ea580c 100%);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1rem;
    box-shadow: 0 2px 4px rgba(249, 115, 22, 0.25);
}

.profile-info {
    display: flex;
    flex-direction: column;
}

.profile-name {
    font-size: 0.88rem;
    font-weight: 600;
    line-height: 1.2;
}

.profile-role {
    font-size: 0.74rem;
    opacity: 0.7;
}

/* ====================================================================
   3. APP HEADER & BADGES
   ==================================================================== */
.chat-header-container {
    text-align: center;
    margin-bottom: 2rem;
    padding-bottom: 1.2rem;
    border-bottom: 1px solid rgba(128, 128, 128, 0.15);
}

.chat-header-title {
    font-size: 1.85rem;
    font-weight: 700;
    letter-spacing: -0.02em;
    margin-bottom: 0.35rem;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 10px;
}

.chat-header-subtitle {
    font-size: 0.92rem;
    opacity: 0.75;
    max-width: 580px;
    margin: 0 auto;
    line-height: 1.5;
}

.system-badge {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background: rgba(34, 197, 94, 0.12);
    border: 1px solid rgba(34, 197, 94, 0.3);
    color: #16a34a;
    font-size: 0.75rem;
    font-weight: 600;
    padding: 3px 10px;
    border-radius: 9999px;
    margin-top: 0.75rem;
}

.system-badge-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background-color: #22c55e;
}

/* ====================================================================
   4. CLAUDE & CHATGPT MESSAGE BUBBLE STYLING
   ==================================================================== */
[data-testid="stChatMessage"] {
    background: transparent !important;
    padding: 0.8rem 0 !important;
    border: none !important;
}

/* User Bubble */
[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]),
[data-testid="stChatMessage"][data-role="user"] {
    display: flex;
    justify-content: flex-end;
}

[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) [data-testid="stChatMessageContent"] {
    background: rgba(128, 128, 128, 0.08) !important;
    border: 1px solid rgba(128, 128, 128, 0.18) !important;
    border-radius: 18px 18px 4px 18px !important;
    padding: 0.8rem 1.1rem !important;
    box-shadow: 0 1px 2px rgba(0,0,0,0.04);
    max-width: 80% !important;
}

/* Assistant Bubble */
[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-assistant"]) [data-testid="stChatMessageContent"] {
    background: rgba(128, 128, 128, 0.03) !important;
    border: 1px solid rgba(128, 128, 128, 0.12) !important;
    border-radius: 18px 18px 18px 4px !important;
    padding: 1rem 1.25rem !important;
    box-shadow: 0 2px 6px rgba(0,0,0,0.03);
    line-height: 1.6;
}

/* ====================================================================
   5. CLINICAL RISK & GUIDELINE CARD COMPONENTS (THEME-ADAPTIVE)
   ==================================================================== */
.risk-card-high {
    background: rgba(239, 68, 68, 0.08);
    border: 1px solid rgba(239, 68, 68, 0.35);
    border-left: 4px solid #ef4444;
    border-radius: 10px;
    padding: 14px 18px;
    margin: 8px 0;
}

.risk-card-low {
    background: rgba(34, 197, 94, 0.08);
    border: 1px solid rgba(34, 197, 94, 0.35);
    border-left: 4px solid #22c55e;
    border-radius: 10px;
    padding: 14px 18px;
    margin: 8px 0;
}

.guideline-card {
    background: rgba(128, 128, 128, 0.05);
    border: 1px solid rgba(128, 128, 128, 0.18);
    border-radius: 12px;
    padding: 16px 20px;
    margin: 10px 0;
}

.badge-tag {
    display: inline-block;
    background: rgba(128, 128, 128, 0.12);
    font-size: 0.75rem;
    font-weight: 600;
    padding: 2px 8px;
    border-radius: 6px;
    margin-right: 6px;
}

/* Chat Input Styling */
[data-testid="stChatInput"] {
    border-radius: 16px !important;
    border: 1px solid rgba(128, 128, 128, 0.25) !important;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.06) !important;
}

[data-testid="stChatInput"]:focus-within {
    border-color: #f97316 !important;
    box-shadow: 0 4px 16px rgba(249, 115, 22, 0.2) !important;
}

.chat-footer-disclaimer {
    text-align: center;
    font-size: 0.76rem;
    opacity: 0.6;
    margin-top: 1rem;
}
</style>
"""

# --- Multi-Session & Theme State Initialization ---
if "theme_mode" not in st.session_state:
    st.session_state.theme_mode = "Dark"

if st.session_state.theme_mode == "Light":
    THEME_OVERRIDE_CSS = """
    <style>
    .stApp { background-color: #f8fafc !important; color: #0f172a !important; }
    section[data-testid="stSidebar"] { background-color: #f1f5f9 !important; border-right: 1px solid #e2e8f0 !important; }
    .sidebar-brand-title, .sidebar-section-label, .profile-name, .chat-header-title { color: #0f172a !important; }
    .chat-header-subtitle { color: #475569 !important; }
    .profile-card { background: #ffffff !important; border: 1px solid #e2e8f0 !important; box-shadow: 0 2px 8px rgba(0,0,0,0.04) !important; }
    .risk-card-low { background: rgba(34, 197, 94, 0.08) !important; color: #0f172a !important; border: 1px solid rgba(34, 197, 94, 0.3) !important; }
    .risk-card-high { background: rgba(239, 68, 68, 0.08) !important; color: #0f172a !important; border: 1px solid rgba(239, 68, 68, 0.3) !important; }
    .guideline-card { background: #ffffff !important; border: 1px solid #e2e8f0 !important; color: #0f172a !important; box-shadow: 0 2px 8px rgba(0,0,0,0.04) !important; }
    .badge-tag { background: #e2e8f0 !important; color: #334155 !important; }
    [data-testid="stChatInput"] { background-color: #ffffff !important; border: 1px solid #cbd5e1 !important; color: #0f172a !important; }
    </style>
    """
else:
    THEME_OVERRIDE_CSS = """
    <style>
    .stApp { background-color: #0e1117 !important; color: #f8fafc !important; }
    section[data-testid="stSidebar"] { background-color: #14171f !important; border-right: 1px solid rgba(255, 255, 255, 0.08) !important; }
    .profile-card { background: rgba(255, 255, 255, 0.04) !important; border: 1px solid rgba(255, 255, 255, 0.08) !important; }
    </style>
    """

st.markdown(CUSTOM_CSS + THEME_OVERRIDE_CSS, unsafe_allow_html=True)

INITIAL_ASSISTANT_MSG = {
    "role": "assistant",
    "content": "Hello! I am your maternal health assistant. You can ask any pregnancy-related questions or submit vitals (e.g., `BP 140/90, Sugar 8.5, Age 32`) for an instant clinical risk evaluation."
}

if "sessions" not in st.session_state:
    st.session_state.sessions = {
        "session_1": {
            "title": "🩺 Vitals Risk Assessment",
            "messages": [
                INITIAL_ASSISTANT_MSG,
                {"role": "user", "content": "My BP is 150/95, Sugar 9.2, Age 34"},
                {
                    "role": "assistant",
                    "content": """
<div class="risk-card-high">
    <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:8px;">
        <span style="font-weight:700; color:#ef4444; font-size:1.05rem;">⚠️ Clinical Risk Assessment: High Risk Profile</span>
        <span style="background:rgba(239,68,68,0.2); color:#ef4444; font-size:0.75rem; font-weight:700; padding:2px 8px; border-radius:12px;">75.94% Confidence</span>
    </div>
    <div style="font-size:0.9rem; margin-bottom:8px;">
        <strong>Identified Vitals:</strong> Blood Pressure: <code>150/95 mmHg</code> &nbsp;|&nbsp; Blood Sugar: <code>9.2 mmol/L</code> &nbsp;|&nbsp; Age: <code>34 yrs</code>
    </div>
    <div style="font-size:0.92rem; margin-bottom:10px;">
        <strong>Clinical Recommendation:</strong> Elevated maternal risk detected. Immediate clinical assessment and obstetric consultation recommended.
    </div>
    <div style="font-size:0.85rem; color:#ef4444; font-weight:600;">
        🚨 <em>Please contact your obstetrician or visit an emergency maternity clinic immediately.</em>
    </div>
</div>
"""
                }
            ]
        },
        "session_2": {
            "title": "🥗 Nutrition & Dietary Guidelines",
            "messages": [
                INITIAL_ASSISTANT_MSG,
                {"role": "user", "content": "Can I drink coffee and what foods should I avoid?"}
            ]
        },
        "session_3": {
            "title": "⚠️ Preeclampsia Warning Signs",
            "messages": [
                INITIAL_ASSISTANT_MSG,
                {"role": "user", "content": "I have severe headache and blurry vision"}
            ]
        }
    }

if "active_session_id" not in st.session_state:
    st.session_state.active_session_id = "session_1"

if "show_all_consultations" not in st.session_state:
    st.session_state.show_all_consultations = False

if "prompt_input" not in st.session_state:
    st.session_state.prompt_input = None

# Ensure active session exists
if st.session_state.active_session_id not in st.session_state.sessions:
    st.session_state.active_session_id = list(st.session_state.sessions.keys())[0]

# --- Sidebar UI (Claude & ChatGPT Multi-Session Layout) ---
with st.sidebar:
    st.markdown(
        """
        <div class="sidebar-brand">
            <div class="sidebar-brand-title">🤰 Maternal AI Assistant</div>
            <div class="sidebar-brand-sub">Clinical Decision Support & Risk Triage</div>
        </div>
        """,
        unsafe_allow_html=True
    )
    
    # ➕ New Consultation Button
    if st.button("➕  New Consultation", use_container_width=True, type="primary"):
        new_id = "session_" + str(uuid.uuid4())[:6]
        st.session_state.sessions[new_id] = {
            "title": "💬 New Consultation",
            "messages": [INITIAL_ASSISTANT_MSG]
        }
        st.session_state.active_session_id = new_id
        st.rerun()

    # Chat History List Header & View All Toggle
    h_col1, h_col2 = st.columns([0.62, 0.38])
    with h_col1:
        st.markdown('<div class="sidebar-section-label" style="margin-top:0.9rem;">Recent Consultations</div>', unsafe_allow_html=True)
    with h_col2:
        total_sessions = len(st.session_state.sessions)
        if total_sessions > 3:
            toggle_txt = "View less" if st.session_state.show_all_consultations else f"View all ({total_sessions})"
            if st.button(toggle_txt, key="toggle_show_all_sessions", use_container_width=True):
                st.session_state.show_all_consultations = not st.session_state.show_all_consultations
                st.rerun()
    
    all_sessions = list(st.session_state.sessions.items())
    display_sessions = all_sessions if st.session_state.show_all_consultations else all_sessions[:3]

    for s_id, s_data in display_sessions:
        is_active = (s_id == st.session_state.active_session_id)
        btn_label = f"● {s_data['title']}" if is_active else f"💬 {s_data['title']}"
        
        c_item, c_menu = st.columns([0.82, 0.18])
        with c_item:
            if st.button(btn_label, key=f"hist_btn_{s_id}", use_container_width=True, type="secondary" if not is_active else "primary"):
                st.session_state.active_session_id = s_id
                st.rerun()
        with c_menu:
            with st.popover("⋮", use_container_width=True, help="Consultation options"):
                st.markdown(f"<div style='font-size:0.85rem; font-weight:700; margin-bottom:6px;'>Consultation Settings</div>", unsafe_allow_html=True)
                
                # ✏️ Inline Rename
                clean_name = s_data['title'].replace("● ", "").replace("💬 ", "").replace("🩺 ", "")
                new_title = st.text_input("Edit Title", value=clean_name, key=f"rename_val_{s_id}")
                if st.button("✏️ Rename", key=f"rename_btn_{s_id}", use_container_width=True):
                    if new_title.strip():
                        s_data['title'] = f"{new_title.strip()}"
                        st.rerun()
                
                st.markdown("<hr style='margin: 8px 0; border: none; border-top: 1px solid rgba(128,128,128,0.2);'>", unsafe_allow_html=True)
                
                # 🗑️ Delete Option
                if st.button("🗑️ Delete Consultation", key=f"del_btn_{s_id}", use_container_width=True, type="primary"):
                    del st.session_state.sessions[s_id]
                    # If deleted session was active, switch to next available or create new
                    if st.session_state.active_session_id == s_id:
                        if st.session_state.sessions:
                            st.session_state.active_session_id = list(st.session_state.sessions.keys())[0]
                        else:
                            fresh_id = "session_" + str(uuid.uuid4())[:6]
                            st.session_state.sessions[fresh_id] = {
                                "title": "💬 New Consultation",
                                "messages": [INITIAL_ASSISTANT_MSG]
                            }
                            st.session_state.active_session_id = fresh_id
                    st.rerun()

    # Clinical Quick Prompts
    st.markdown('<div class="sidebar-section-label">Clinical Quick Prompts</div>', unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button("🩺 High BP", key="qp_high_bp", use_container_width=True):
            st.session_state.prompt_input = "My BP is 150/95, Sugar 9.2, Age 34"
        if st.button("☕ Nutrition", key="qp_nutrition", use_container_width=True):
            st.session_state.prompt_input = "Can I drink coffee and what foods should I avoid?"
    with col2:
        if st.button("🚨 Headache", key="qp_headache", use_container_width=True):
            st.session_state.prompt_input = "I have severe headache and blurry vision"
        if st.button("🟢 Normal", key="qp_normal", use_container_width=True):
            st.session_state.prompt_input = "BP 115/75, Sugar 5.2, Age 27"

    # Patient Vitals Input Section (Direct Triage)
    st.markdown('<div class="sidebar-section-label">Enter Patient Vitals</div>', unsafe_allow_html=True)
    
    v_col1, v_col2 = st.columns(2)
    with v_col1:
        input_sys = st.number_input("Systolic BP", min_value=60, max_value=240, value=140, step=5, key="sb_sys_bp")
    with v_col2:
        input_dia = st.number_input("Diastolic BP", min_value=40, max_value=160, value=90, step=5, key="sb_dia_bp")
        
    v_col3, v_col4 = st.columns(2)
    with v_col3:
        input_bs = st.number_input("Sugar (mmol/L)", min_value=2.0, max_value=30.0, value=8.5, step=0.1, format="%.1f", key="sb_sugar")
    with v_col4:
        input_age = st.number_input("Age (Years)", min_value=12, max_value=70, value=32, step=1, key="sb_age")

    if st.button("🩺 Evaluate Vitals", key="sb_eval_vitals", use_container_width=True, type="primary"):
        st.session_state.prompt_input = f"BP {int(input_sys)}/{int(input_dia)}, Sugar {input_bs}, Age {int(input_age)}"
        st.rerun()

    # Interface Theme Switcher
    st.markdown('<div class="sidebar-section-label">Interface Theme</div>', unsafe_allow_html=True)
    theme_options = ["🌙 Dark Mode", "☀️ Light Mode"]
    current_idx = 0 if st.session_state.theme_mode == "Dark" else 1
    selected_theme_label = st.radio(
        "Select Theme",
        options=theme_options,
        index=current_idx,
        horizontal=True,
        label_visibility="collapsed",
        key="theme_radio_select"
    )
    new_theme = "Dark" if "Dark" in selected_theme_label else "Light"
    if new_theme != st.session_state.theme_mode:
        st.session_state.theme_mode = new_theme
        st.rerun()

    # User / Clinician Profile Card
    st.markdown(
        """
        <div class="profile-card">
            <div class="profile-avatar">👩‍⚕️</div>
            <div class="profile-info">
                <span class="profile-name">Maternal Care Portal</span>
                <span class="profile-role">ACOG / WHO Aligned • Live Mode</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

# --- Main App Header ---
st.markdown(
    """
    <div class="chat-header-container">
        <div class="chat-header-title">
            🤰 Maternal & Family Health AI Assistant
        </div>
        <div class="chat-header-subtitle">
            Evidence-based clinical guidance and real-time physiological risk evaluation.
        </div>
        <div class="system-badge">
            <span class="system-badge-dot"></span>
            ACOG & WHO Aligned • ML Risk Engine Ready
        </div>
    </div>
    """,
    unsafe_allow_html=True
)

# --- Render Active Chat Messages ---
active_messages = st.session_state.sessions[st.session_state.active_session_id]["messages"]

for msg in active_messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"], unsafe_allow_html=True)

# --- Vitals Parser Logic ---
def parse_vitals_from_text(text: str):
    text_lower = text.lower()
    bp_match = re.search(r'(?:bp|blood pressure)?\s*(\d{2,3})\s*/\s*(\d{2,3})', text_lower)
    bs_match = re.search(r'(?:bs|blood sugar|sugar|glucose)\s*(?:is|=|:)?\s*(\d+(?:\.\d+)?)', text_lower)
    age_match = re.search(r'(?:age)\s*(?:is|=|:)?\s*(\d{1,2})', text_lower)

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

@st.cache_resource
def get_ml_pipeline():
    try:
        return joblib.load("final_tuned_pregnancy_pipeline.joblib")
    except Exception:
        return None

def evaluate_vitals_prediction(vitals_payload):
    # 1. Try local FastAPI microservice if running
    try:
        resp = requests.post("http://127.0.0.1:8000/predict", json=vitals_payload, timeout=1.5)
        if resp.status_code == 200:
            return resp.json()
    except Exception:
        pass

    # 2. In-Process Pipeline Inference (Production Cloud Mode)
    pipeline = get_ml_pipeline()
    if pipeline is not None:
        input_df = pd.DataFrame([vitals_payload])
        pred = int(pipeline.predict(input_df)[0])
        probas = pipeline.predict_proba(input_df)[0]
        risk_label = "High Risk" if pred == 1 else "Low Risk"
        confidence = round(float(probas[pred]) * 100, 2)
        if risk_label == "High Risk":
            guidance = "Elevated maternal risk detected. Immediate clinical assessment and obstetric consultation recommended."
        else:
            guidance = "Vitals are within expected ranges. Continue standard antenatal care routine."
        return {
            "prediction": risk_label,
            "confidence_pct": confidence,
            "clinical_guidance": guidance
        }
    return None

# --- User Input Handling (Chat Input or Quick Prompts) ---
user_input = st.chat_input("Ask a question or enter vitals (e.g., BP 140/90, Sugar 8.5)...")

active_prompt = None
if st.session_state.prompt_input:
    active_prompt = st.session_state.prompt_input
    st.session_state.prompt_input = None
elif user_input:
    active_prompt = user_input

if active_prompt:
    current_session = st.session_state.sessions[st.session_state.active_session_id]
    
    # Auto-rename session title if default
    if current_session["title"] == "💬 New Consultation":
        clean_title = active_prompt[:26] + "..." if len(active_prompt) > 26 else active_prompt
        current_session["title"] = f"🩺 {clean_title}"

    current_session["messages"].append({"role": "user", "content": active_prompt})
    with st.chat_message("user"):
        st.markdown(active_prompt)

    with st.chat_message("assistant"):
        vitals_payload = parse_vitals_from_text(active_prompt)

        if vitals_payload:
            with st.spinner("Evaluating physiological risk through ML Engine..."):
                data = evaluate_vitals_prediction(vitals_payload)
                if data:
                    risk = data.get("prediction", "Low Risk")
                    conf = data.get("confidence_pct", 95.0)
                    guidance = data.get("clinical_guidance", "")

                    if risk == "High Risk":
                        reply = f"""
<div class="risk-card-high">
    <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:8px;">
        <span style="font-weight:700; color:#ef4444; font-size:1.05rem;">⚠️ Clinical Risk Assessment: High Risk Profile</span>
        <span style="background:rgba(239,68,68,0.2); color:#ef4444; font-size:0.75rem; font-weight:700; padding:2px 8px; border-radius:12px;">{conf}% Confidence</span>
    </div>
    <div style="font-size:0.9rem; margin-bottom:8px;">
        <strong>Identified Vitals:</strong> Blood Pressure: <code>{int(vitals_payload['SystolicBP'])}/{int(vitals_payload['DiastolicBP'])} mmHg</code> &nbsp;|&nbsp; Blood Sugar: <code>{vitals_payload['BS']} mmol/L</code> &nbsp;|&nbsp; Age: <code>{int(vitals_payload['Age'])} yrs</code>
    </div>
    <div style="font-size:0.92rem; margin-bottom:10px;">
        <strong>Clinical Recommendation:</strong> {guidance}
    </div>
    <div style="font-size:0.85rem; color:#ef4444; font-weight:600;">
        🚨 <em>Please contact your obstetrician or visit an emergency maternity clinic immediately.</em>
    </div>
</div>
"""
                    else:
                        reply = f"""
<div class="risk-card-low">
    <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:8px;">
        <span style="font-weight:700; color:#22c55e; font-size:1.05rem;">🟢 Clinical Risk Assessment: Low Risk Profile</span>
        <span style="background:rgba(34,197,94,0.2); color:#22c55e; font-size:0.75rem; font-weight:700; padding:2px 8px; border-radius:12px;">{conf}% Confidence</span>
    </div>
    <div style="font-size:0.9rem; margin-bottom:8px;">
        <strong>Identified Vitals:</strong> Blood Pressure: <code>{int(vitals_payload['SystolicBP'])}/{int(vitals_payload['DiastolicBP'])} mmHg</code> &nbsp;|&nbsp; Blood Sugar: <code>{vitals_payload['BS']} mmol/L</code> &nbsp;|&nbsp; Age: <code>{int(vitals_payload['Age'])} yrs</code>
    </div>
    <div style="font-size:0.92rem; margin-bottom:10px;">
        <strong>Guidance:</strong> {guidance}
    </div>
    <div style="font-size:0.85rem; color:#22c55e; font-weight:600;">
        👉 <em>Continue routine antenatal checkups, balanced nutrition, and hydration.</em>
    </div>
</div>
"""
                else:
                    reply = "⚠️ **Unable to evaluate vitals.** Ensure the model pipeline file `final_tuned_pregnancy_pipeline.joblib` is present."
        else:
            with st.spinner("Searching verified ACOG & WHO guidelines..."):
                rag_res = retrieve_clinical_guidance(active_prompt)

                if rag_res["status"] == "success":
                    alert_banner = """
<div style="background:rgba(239,68,68,0.12); border:1px solid rgba(239,68,68,0.35); color:#ef4444; padding:10px 14px; border-radius:8px; margin-bottom:12px; font-weight:600; font-size:0.9rem;">
    🚨 <strong>EMERGENCY SYMPTOM DETECTED</strong> - Seek immediate maternal medical care!
</div>
""" if rag_res["is_emergency"] else ""
                    reply = f"""
{alert_banner}
<div class="guideline-card">
    <div style="font-size:1.12rem; font-weight:700; margin-bottom:6px;">
        📋 {rag_res['topic']} <span style="font-size:0.88rem; opacity:0.75; font-weight:500;">({rag_res['subtopic']})</span>
    </div>
    <div style="margin-bottom:12px;">
        <span class="badge-tag">Stage: {rag_res['pregnancy_stage']}</span>
        <span class="badge-tag">Evidence: {rag_res['evidence_level']}</span>
    </div>
    <div style="font-size:0.93rem; line-height:1.6; margin-bottom:14px;">
        {rag_res['recommendation']}
    </div>
    <div style="border-top:1px solid rgba(128,128,128,0.15); padding-top:10px; font-size:0.82rem; opacity:0.8; display:flex; justify-content:space-between; align-items:center;">
        <span><strong>Source:</strong> {rag_res['guideline_reference']} (<em>{rag_res['source_org']}</em>)</span>
        <a href="{rag_res['source_url']}" target="_blank" style="color:#f97316; text-decoration:none; font-weight:600;">View Guideline &rarr;</a>
    </div>
</div>
"""
                else:
                    reply = f"""
<div style="padding:10px; line-height:1.6;">
    💬 {rag_res['message']}<br><br>
    <small style="opacity:0.6;">⚠️ <em>Disclaimer: This assistant provides evidence-based educational information and does not replace personalized medical advice from your physician.</em></small>
</div>
"""

        st.markdown(reply, unsafe_allow_html=True)
        current_session["messages"].append({"role": "assistant", "content": reply})

st.markdown('<div class="chat-footer-disclaimer">Educational & clinical decision support only. Always consult a physician for emergency obstetric care.</div>', unsafe_allow_html=True)
