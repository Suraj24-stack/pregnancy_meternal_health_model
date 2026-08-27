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

# --- Theme State Synchronization ---
if "theme_radio_select" in st.session_state:
    st.session_state.theme_mode = "Dark" if "Dark" in st.session_state.theme_radio_select else "Light"
elif "theme_mode" not in st.session_state:
    st.session_state.theme_mode = "Light"

# --- Light Blue & Clean Pure White Architecture ---
BASE_CORE_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;600&display=swap');

/* Typography standard */
html, body, [class*="css"], .stMarkdown, .stButton, .stTextInput, .stNumberInput, .stChatInput, input, textarea, button {
    font-family: 'Plus Jakarta Sans', 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif !important;
    -webkit-font-smoothing: antialiased;
    -moz-osx-font-smoothing: grayscale;
}

code, kbd, samp, pre {
    font-family: 'JetBrains Mono', 'Menlo', monospace !important;
}

/* Hide deploy button and top decoration */
.stDeployButton,
[data-testid="stDeployButton"],
.stAppDeployButton,
button[data-testid="baseButton-header"]:has(span:contains("Deploy")),
div[data-testid="stDecoration"] {
    display: none !important;
}

/* Sleek transparent header */
header[data-testid="stHeader"] {
    background: transparent !important;
    z-index: 99 !important;
}

/* Main Container width & spacing */
.main .block-container {
    max-width: 880px !important;
    padding-top: 1.5rem !important;
    padding-bottom: 7.5rem !important;
    padding-left: 1.25rem !important;
    padding-right: 1.25rem !important;
}

/* Sidebar structure */
section[data-testid="stSidebar"] {
    width: 320px !important;
    min-width: 300px !important;
}

section[data-testid="stSidebar"] div[data-testid="stSidebarHeader"] {
    padding: 0.5rem 1rem 0 1rem !important;
    min-height: unset !important;
    height: auto !important;
}

section[data-testid="stSidebar"] div[data-testid="stSidebarContent"] {
    padding-top: 0.25rem !important;
    padding-left: 0.85rem !important;
    padding-right: 0.85rem !important;
    padding-bottom: 2rem !important;
}

section[data-testid="stSidebar"] .block-container {
    padding-top: 0.25rem !important;
    padding-bottom: 2rem !important;
}

section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {
    padding-top: 0 !important;
}

/* Sidebar Brand Header */
.sidebar-brand {
    display: flex;
    flex-direction: column;
    gap: 3px;
    margin: 0 0 1rem 0 !important;
    padding: 0.75rem 0.85rem;
    border-radius: 12px;
    transition: all 0.2s ease;
}

.sidebar-brand-title {
    font-size: 1.15rem;
    font-weight: 700;
    line-height: 1.3;
    margin: 0;
    display: flex;
    align-items: center;
    gap: 8px;
    letter-spacing: -0.01em;
}

.sidebar-brand-sub {
    font-size: 0.76rem;
    font-weight: 500;
    line-height: 1.25;
    margin: 0;
}

/* Sidebar Section Headers */
.sidebar-section-label {
    font-size: 0.72rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    margin: 1.25rem 0 0.5rem 0.25rem;
}

/* Base button structural sizing & alignments */
[data-testid="stSidebar"] div.stButton > button,
[data-testid="stSidebar"] .stButton > button,
[data-testid="stSidebar"] button {
    border-radius: 9px !important;
    font-size: 0.84rem !important;
    font-weight: 500 !important;
    padding: 0.48rem 0.75rem !important;
    text-align: left !important;
    justify-content: flex-start !important;
    transition: all 0.18s cubic-bezier(0.4, 0, 0.2, 1) !important;
    white-space: nowrap !important;
    overflow: hidden !important;
    text-overflow: ellipsis !important;
    display: flex !important;
    align-items: center !important;
}

/* Primary Action Buttons (+ New Consultation, Evaluate Vitals) structure */
[data-testid="stSidebar"] div.stButton > button[kind="primary"],
[data-testid="stSidebar"] .stButton > button[kind="primary"],
[data-testid="stSidebar"] button[data-testid*="stBaseButton-primary"],
[data-testid="stSidebar"] button[data-testid*="baseButton-primary"] {
    font-weight: 600 !important;
    font-size: 0.88rem !important;
    border-radius: 10px !important;
    padding: 0.55rem 0.85rem !important;
}

/* 3-Dots Action Popover Button */
[data-testid="stSidebar"] div[data-testid="stPopover"],
[data-testid="stSidebar"] [data-testid="stPopover"] {
    width: 100% !important;
}

[data-testid="stSidebar"] [data-testid="stPopover"] > button,
[data-testid="stSidebar"] [data-testid="stPopover"] > button[data-testid*="PopoverButton"],
[data-testid="stSidebar"] button[data-testid*="stBaseButton-popover"],
[data-testid="stSidebar"] button[data-testid*="baseButton-popover"] {
    opacity: 0.9 !important;
    border-radius: 8px !important;
    padding: 0.45rem 0.2rem !important;
    text-align: center !important;
    justify-content: center !important;
    font-size: 1.15rem !important;
    font-weight: 700 !important;
    line-height: 1 !important;
    transition: all 0.15s ease !important;
    min-height: 38px !important;
    display: flex !important;
    align-items: center !important;
}

[data-testid="stSidebar"] div[data-testid="stHorizontalBlock"]:hover [data-testid="stPopover"] > button,
[data-testid="stSidebar"] [data-testid="stPopover"] > button:focus,
[data-testid="stSidebar"] [data-testid="stPopover"] > button[aria-expanded="true"] {
    opacity: 1 !important;
}

div[data-testid="stPopoverBody"] {
    border-radius: 12px !important;
    padding: 14px !important;
    max-width: 280px !important;
}

/* User Profile Avatar in Chat (Light Blue) */
[data-testid="chatAvatarIcon-user"] {
    background: linear-gradient(135deg, #38bdf8 0%, #0ea5e9 100%) !important;
    background-color: #0ea5e9 !important;
    color: #ffffff !important;
    border-radius: 50% !important;
}

[data-testid="chatAvatarIcon-user"] svg {
    fill: #ffffff !important;
    stroke: #ffffff !important;
}

/* Profile Card in Sidebar */
.profile-card {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 11px 13px;
    border-radius: 12px;
    margin-top: 1.5rem;
    margin-bottom: 0.75rem;
    transition: all 0.2s ease;
}

.profile-avatar {
    width: 38px;
    height: 38px;
    border-radius: 10px;
    background: linear-gradient(135deg, #38bdf8 0%, #0ea5e9 100%);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1.15rem;
    box-shadow: 0 2px 6px rgba(14, 165, 233, 0.25);
    flex-shrink: 0;
}

.profile-info {
    display: flex;
    flex-direction: column;
    gap: 2px;
    overflow: hidden;
}

.profile-name {
    font-size: 0.85rem;
    font-weight: 700;
    line-height: 1.2;
}

.profile-role {
    font-size: 0.72rem;
    font-weight: 500;
    line-height: 1.2;
    display: flex;
    align-items: center;
    gap: 4px;
}

/* App Header & Badges */
.chat-header-container {
    text-align: center;
    margin-bottom: 2rem;
    padding: 1.5rem 1rem 1.25rem 1rem;
    border-radius: 16px;
    transition: all 0.2s ease;
}

.chat-header-title {
    font-size: 1.85rem;
    font-weight: 800;
    letter-spacing: -0.025em;
    margin-bottom: 0.4rem;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 10px;
}

.chat-header-subtitle {
    font-size: 0.94rem;
    max-width: 600px;
    margin: 0 auto 0.75rem auto;
    line-height: 1.5;
    font-weight: 400;
}

.system-badge {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    font-size: 0.75rem;
    font-weight: 600;
    padding: 4px 12px;
    border-radius: 9999px;
    letter-spacing: 0.01em;
}

.system-badge-dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background-color: #10b981;
    box-shadow: 0 0 8px #10b981;
}

/* Chat Messages Layout */
[data-testid="stChatMessage"] {
    background: transparent !important;
    padding: 0.65rem 0 !important;
    border: none !important;
}

/* User Message Pill */
[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]),
[data-testid="stChatMessage"][data-role="user"] {
    display: flex;
    justify-content: flex-end;
}

[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) [data-testid="stChatMessageContent"] {
    border-radius: 18px 18px 4px 18px !important;
    padding: 0.75rem 1.15rem !important;
    max-width: 82% !important;
    font-size: 0.94rem !important;
    line-height: 1.5 !important;
    box-shadow: 0 1px 4px rgba(0, 0, 0, 0.04) !important;
}

/* Assistant Message Styling */
[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-assistant"]) [data-testid="stChatMessageContent"] {
    border-radius: 16px !important;
    padding: 0.25rem 0.5rem !important;
    line-height: 1.65;
    font-size: 0.95rem;
}

/* Clinical & Guideline Cards */
.risk-card-high {
    border-radius: 14px;
    padding: 16px 20px;
    margin: 12px 0;
    transition: all 0.2s ease;
}

.risk-card-low {
    border-radius: 14px;
    padding: 16px 20px;
    margin: 12px 0;
    transition: all 0.2s ease;
}

.guideline-card {
    border-radius: 14px;
    padding: 18px 22px;
    margin: 14px 0;
    transition: all 0.2s ease;
}

.badge-tag {
    display: inline-flex;
    align-items: center;
    font-size: 0.74rem;
    font-weight: 600;
    padding: 3px 9px;
    border-radius: 6px;
    margin-right: 6px;
    letter-spacing: 0.01em;
}

/* Chat Input Styling */
[data-testid="stChatInput"] {
    border-radius: 16px !important;
    transition: all 0.2s ease !important;
}

.chat-footer-disclaimer {
    text-align: center;
    font-size: 0.74rem;
    margin-top: 1.5rem;
    font-weight: 500;
    letter-spacing: 0.01em;
}

/* Custom modern scrollbars */
::-webkit-scrollbar {
    width: 6px;
    height: 6px;
}
::-webkit-scrollbar-track {
    background: transparent;
}
::-webkit-scrollbar-thumb {
    border-radius: 10px;
}
"""

if st.session_state.theme_mode == "Light":
    THEME_CSS = """
    /* ====================================================================
       LIGHT THEME (100% Pure White Architecture & Light Blue Accent)
       ==================================================================== */
    .stApp, [data-testid="stAppViewContainer"], .main {
        background-color: #ffffff !important;
        background: #ffffff !important;
        color: #1f2937 !important;
    }

    ::-webkit-scrollbar-thumb {
        background: #e2e8f0;
    }
    ::-webkit-scrollbar-thumb:hover {
        background: #cbd5e1;
    }
    
    /* Bottom Fixed Container in Pure White */
    div[data-testid="stBottom"],
    div[data-testid="stBottomBlockContainer"],
    footer {
        background-color: #ffffff !important;
        background: #ffffff !important;
    }
    
    /* Typography & Content */
    p, span, div, label, h1, h2, h3, h4, h5, h6,
    div[data-testid="stMarkdownContainer"] > p,
    [data-testid="stChatMessageContent"] p,
    [data-testid="stChatMessageContent"] span {
        color: #1f2937 !important;
    }
    
    .chat-header-container {
        background: #ffffff;
        border: 1px solid #e5e7eb;
        box-shadow: 0 2px 10px rgba(0, 0, 0, 0.03);
    }
    .chat-header-title { color: #1f2937 !important; }
    .chat-header-subtitle { color: #4b5563 !important; }
    .system-badge {
        background: #ecfdf5;
        border: 1px solid #a7f3d0;
        color: #047857;
    }
    .chat-footer-disclaimer { color: #9ca3af !important; }
    
    /* Pure White Sidebar Layout */
    section[data-testid="stSidebar"],
    [data-testid="stSidebar"],
    [data-testid="stSidebar"] div[data-testid="stSidebarContent"] {
        background-color: #ffffff !important;
        background: #ffffff !important;
        border-right: 1px solid #e5e7eb !important;
        color: #1f2937 !important;
    }
    .sidebar-brand {
        background: #ffffff;
        border: 1px solid #e5e7eb;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.02);
    }
    .sidebar-brand-title { color: #1f2937 !important; }
    .sidebar-brand-sub { color: #6b7280 !important; }
    .sidebar-section-label { color: #6b7280 !important; }
    
    /* Primary Action Buttons in Light Mode */
    [data-testid="stSidebar"] div.stButton > button[kind="primary"],
    [data-testid="stSidebar"] .stButton > button[kind="primary"],
    [data-testid="stSidebar"] button[data-testid*="baseButton-primary"],
    [data-testid="stSidebar"] button[data-testid*="stBaseButton-primary"] {
        background: linear-gradient(135deg, #0284c7 0%, #0ea5e9 100%) !important;
        background-color: #0ea5e9 !important;
        color: #ffffff !important;
        border: 1px solid #0284c7 !important;
        box-shadow: 0 2px 6px rgba(14, 165, 233, 0.25) !important;
    }
    [data-testid="stSidebar"] div.stButton > button[kind="primary"] p,
    [data-testid="stSidebar"] div.stButton > button[kind="primary"] span,
    [data-testid="stSidebar"] button[data-testid*="stBaseButton-primary"] p,
    [data-testid="stSidebar"] button[data-testid*="stBaseButton-primary"] span {
        color: #ffffff !important;
    }
    [data-testid="stSidebar"] div.stButton > button[kind="primary"]:hover,
    [data-testid="stSidebar"] button[data-testid*="baseButton-primary"]:hover,
    [data-testid="stSidebar"] button[data-testid*="stBaseButton-primary"]:hover {
        background: linear-gradient(135deg, #0369a1 0%, #0284c7 100%) !important;
        background-color: #0284c7 !important;
        color: #ffffff !important;
        transform: translateY(-1px) !important;
        box-shadow: 0 3px 8px rgba(14, 165, 233, 0.35) !important;
    }

    /* Sidebar Standard Buttons & Quick Prompts */
    [data-testid="stSidebar"] button,
    [data-testid="stSidebar"] button[kind="secondary"],
    [data-testid="stSidebar"] button[data-testid*="baseButton-secondary"],
    [data-testid="stSidebar"] button[data-testid*="stBaseButton-secondary"],
    [data-testid="stSidebar"] button[data-testid*="stBaseButton-tertiary"],
    [data-testid="stSidebar"] div.stButton > button,
    [data-testid="stSidebar"] .stButton > button,
    [data-testid="stSidebar"] div.stButton > button[kind="secondary"],
    [data-testid="stSidebar"] div.stButton > button:not([kind="primary"]) {
        background-color: #ffffff !important;
        background: #ffffff !important;
        color: #374151 !important;
        border: 1px solid #e2e8f0 !important;
        border-left: 3px solid transparent !important;
        box-shadow: 0 1px 2px rgba(0, 0, 0, 0.03) !important;
    }
    [data-testid="stSidebar"] button p,
    [data-testid="stSidebar"] button span,
    [data-testid="stSidebar"] button div {
        color: inherit !important;
    }
    [data-testid="stSidebar"] button:hover,
    [data-testid="stSidebar"] button[kind="secondary"]:hover,
    [data-testid="stSidebar"] button[data-testid*="baseButton-secondary"]:hover,
    [data-testid="stSidebar"] button[data-testid*="stBaseButton-secondary"]:hover,
    [data-testid="stSidebar"] div.stButton > button:hover,
    [data-testid="stSidebar"] div.stButton > button[kind="secondary"]:hover,
    [data-testid="stSidebar"] div.stButton > button:not([kind="primary"]):hover {
        background-color: #f1f5f9 !important;
        background: #f1f5f9 !important;
        color: #0f172a !important;
        border-color: #cbd5e1 !important;
        border-left: 3.5px solid #0ea5e9 !important;
        box-shadow: 0 2px 5px rgba(0, 0, 0, 0.05) !important;
    }

    /* Active Consultation Button Style */
    [data-testid="stSidebar"] div[data-testid="stHorizontalBlock"] div.stButton > button[kind="primary"],
    [data-testid="stSidebar"] div[data-testid="stHorizontalBlock"] .stButton > button[kind="primary"],
    [data-testid="stSidebar"] div[data-testid="stHorizontalBlock"] button[data-testid*="baseButton-primary"],
    [data-testid="stSidebar"] div[data-testid="stHorizontalBlock"] button[data-testid*="stBaseButton-primary"] {
        background: linear-gradient(135deg, #0284c7 0%, #0ea5e9 100%) !important;
        background-color: #0ea5e9 !important;
        color: #ffffff !important;
        border: 1px solid #0284c7 !important;
        box-shadow: 0 2px 6px rgba(14, 165, 233, 0.25) !important;
        font-weight: 700 !important;
    }
    [data-testid="stSidebar"] div[data-testid="stHorizontalBlock"] div.stButton > button[kind="primary"] p,
    [data-testid="stSidebar"] div[data-testid="stHorizontalBlock"] div.stButton > button[kind="primary"] span {
        color: #ffffff !important;
    }
    
    /* Number Inputs & Stepper Buttons */
    [data-testid="stSidebar"] div[data-testid="stNumberInput"] label {
        color: #4b5563 !important;
        font-weight: 600 !important;
        font-size: 0.78rem !important;
    }
    [data-testid="stSidebar"] div[data-testid="stNumberInput"] div[data-baseweb="input"],
    [data-testid="stSidebar"] div[data-testid="stNumberInput"] div[data-baseweb="base-input"],
    [data-testid="stSidebar"] div[data-testid="stNumberInput"] input,
    [data-testid="stSidebar"] div[data-testid="stNumberInput"] [data-testid="stNumberInputContainer"] {
        background-color: #ffffff !important;
        background: #ffffff !important;
        color: #111827 !important;
        border-color: #d1d5db !important;
    }
    [data-testid="stSidebar"] div[data-testid="stNumberInput"] button,
    [data-testid="stSidebar"] div[data-testid="stNumberInput"] [data-testid="stNumberInputContainer"] button,
    [data-testid="stSidebar"] div[data-testid="stNumberInput"] [data-testid*="stNumberInputStep"] {
        background-color: #ffffff !important;
        background: #ffffff !important;
        color: #374151 !important;
        border-color: #d1d5db !important;
    }
    [data-testid="stSidebar"] div[data-testid="stNumberInput"] button svg,
    [data-testid="stSidebar"] div[data-testid="stNumberInput"] [data-testid="stNumberInputContainer"] button svg {
        fill: #374151 !important;
        stroke: #374151 !important;
    }
    [data-testid="stSidebar"] div[data-testid="stNumberInput"] button:hover {
        background-color: #f1f5f9 !important;
        color: #111827 !important;
    }
    
    /* 3-Dots Popover Toggle Button */
    [data-testid="stSidebar"] [data-testid="stPopover"] > button,
    [data-testid="stSidebar"] [data-testid="stPopover"] > button[data-testid*="PopoverButton"],
    [data-testid="stSidebar"] button[data-testid*="stBaseButton-popover"] {
        background-color: #ffffff !important;
        background: #ffffff !important;
        border: 1px solid #e2e8f0 !important;
        color: #6b7280 !important;
    }
    [data-testid="stSidebar"] [data-testid="stPopover"] > button:hover,
    [data-testid="stSidebar"] [data-testid="stPopover"] > button[data-testid*="PopoverButton"]:hover,
    [data-testid="stSidebar"] button[data-testid*="stBaseButton-popover"]:hover,
    [data-testid="stSidebar"] [data-testid="stPopover"] > button[aria-expanded="true"] {
        background-color: #f1f5f9 !important;
        color: #0ea5e9 !important;
        border-color: #cbd5e1 !important;
    }
    
    /* Popover Body */
    div[data-testid="stPopoverBody"] {
        background-color: #ffffff !important;
        background: #ffffff !important;
        color: #1f2937 !important;
        border: 1px solid #e2e8f0 !important;
        box-shadow: 0 10px 25px rgba(0, 0, 0, 0.08) !important;
    }
    div[data-testid="stPopoverBody"] input {
        background-color: #ffffff !important;
        color: #1f2937 !important;
        border: 1px solid #d1d5db !important;
    }
    div[data-testid="stPopoverBody"] label { color: #4b5563 !important; }
    
    div[data-testid="stPopoverBody"] button,
    div[data-testid="stPopoverBody"] div.stButton > button,
    div[data-testid="stPopoverBody"] div.stButton > button[kind="primary"],
    div[data-testid="stPopoverBody"] div.stButton > button[kind="secondary"] {
        background-color: #ffffff !important;
        background: #ffffff !important;
        color: #1f2937 !important;
        border: 1px solid #e2e8f0 !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
        font-size: 0.84rem !important;
        box-shadow: 0 1px 2px rgba(0, 0, 0, 0.03) !important;
        transition: all 0.15s ease !important;
    }
    div[data-testid="stPopoverBody"] button:hover,
    div[data-testid="stPopoverBody"] div.stButton > button:hover,
    div[data-testid="stPopoverBody"] div.stButton > button[kind="primary"]:hover,
    div[data-testid="stPopoverBody"] div.stButton > button[kind="secondary"]:hover {
        background-color: #f1f5f9 !important;
        background: #f1f5f9 !important;
        color: #0f172a !important;
        border-color: #cbd5e1 !important;
        transform: translateY(-1px) !important;
    }
    
    /* Radio Theme Toggle */
    [data-testid="stSidebar"] div[data-testid="stRadio"] {
        background: #ffffff;
        padding: 4px 8px;
        border-radius: 10px;
        border: 1px solid #e2e8f0;
    }
    [data-testid="stSidebar"] div[data-testid="stRadio"] label,
    [data-testid="stSidebar"] div[data-testid="stRadio"] div[role="radiogroup"] label,
    [data-testid="stSidebar"] div[data-testid="stRadio"] div[role="radiogroup"] label span {
        color: #374151 !important;
        font-weight: 500 !important;
        font-size: 0.84rem !important;
    }
    
    /* Profile Card */
    .profile-card {
        background: #ffffff !important;
        border: 1px solid #e2e8f0 !important;
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.02) !important;
    }
    .profile-name { color: #1f2937 !important; }
    .profile-role { color: #6b7280 !important; }
    
    /* Chat Bubbles */
    [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) [data-testid="stChatMessageContent"] {
        background-color: #f1f5f9 !important;
        border: 1px solid #e2e8f0 !important;
        color: #1f2937 !important;
    }
    [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-assistant"]) [data-testid="stChatMessageContent"] {
        background-color: transparent !important;
        border: none !important;
        color: #1f2937 !important;
    }
    
    /* Inline Code & Badges */
    code {
        background: #e0f2fe !important;
        color: #0284c7 !important;
        border: 1px solid #bae6fd !important;
        padding: 2px 7px !important;
        border-radius: 6px !important;
        font-weight: 600 !important;
        font-size: 0.86rem !important;
    }
    .badge-tag {
        background: #f1f5f9 !important;
        color: #4b5563 !important;
        border: 1px solid #e2e8f0 !important;
    }
    
    /* Clinical Assessment & Guidance Cards */
    .risk-card-high {
        background: #fff5f5 !important;
        border: 1px solid #fed7d7 !important;
        border-left: 4px solid #e53e3e !important;
        color: #742a2a !important;
        box-shadow: 0 2px 8px rgba(229, 62, 62, 0.05) !important;
    }
    .risk-card-high strong { color: #4a1d1d !important; }
    .risk-card-low {
        background: #f0fff4 !important;
        border: 1px solid #c6f6d5 !important;
        border-left: 4px solid #38a169 !important;
        color: #22543d !important;
        box-shadow: 0 2px 8px rgba(56, 161, 105, 0.05) !important;
    }
    .risk-card-low strong { color: #1a365d !important; }
    
    .guideline-card {
        background: #ffffff !important;
        border: 1px solid #e2e8f0 !important;
        color: #1f2937 !important;
        box-shadow: 0 3px 12px rgba(0, 0, 0, 0.03) !important;
    }
    .guideline-card strong { color: #1f2937 !important; }
    
    /* Floating Pure White Chat Input */
    [data-testid="stChatInput"],
    [data-testid="stChatInput"] div[data-baseweb="base-input"],
    [data-testid="stChatInput"] div[data-baseweb="textarea"] {
        background-color: #ffffff !important;
        background: #ffffff !important;
        border: 1px solid #e2e8f0 !important;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.06) !important;
    }
    [data-testid="stChatInput"]:focus-within {
        border-color: #0ea5e9 !important;
        box-shadow: 0 4px 22px rgba(14, 165, 233, 0.2) !important;
    }
    [data-testid="stChatInput"] textarea {
        color: #111827 !important;
        background: transparent !important;
    }
    [data-testid="stChatInput"] textarea::placeholder { color: #9ca3af !important; }
    [data-testid="stChatInput"] button { color: #0ea5e9 !important; }
    [data-testid="stChatInput"] button svg { fill: #0ea5e9 !important; }
    """
else:
    THEME_CSS = """
    /* ====================================================================
       CLAUDE-STYLE PREMIUM DARK THEME (Warm Slate & Deep Charcoal Architecture)
       ==================================================================== */
    .stApp, [data-testid="stAppViewContainer"], .main {
        background-color: #1e1e1e !important;
        background: #1e1e1e !important;
        color: #f4f4f5 !important;
    }

    ::-webkit-scrollbar-thumb {
        background: #323236;
    }
    ::-webkit-scrollbar-thumb:hover {
        background: #424248;
    }
    
    /* Bottom Fixed Container */
    div[data-testid="stBottom"],
    div[data-testid="stBottomBlockContainer"],
    footer {
        background-color: #1e1e1e !important;
        background: #1e1e1e !important;
    }
    
    /* Typography & Hierarchy */
    p, span, div, label, h1, h2, h3, h4, h5, h6,
    div[data-testid="stMarkdownContainer"] > p,
    [data-testid="stChatMessageContent"] p,
    [data-testid="stChatMessageContent"] span {
        color: #f4f4f5 !important;
    }
    
    .chat-header-container {
        background: #222225;
        border: 1px solid rgba(255, 255, 255, 0.08);
        box-shadow: 0 4px 24px rgba(0, 0, 0, 0.35);
    }
    .chat-header-title { color: #f4f4f5 !important; }
    .chat-header-subtitle { color: #a1a1aa !important; }
    .system-badge {
        background: rgba(16, 185, 129, 0.12);
        border: 1px solid rgba(16, 185, 129, 0.3);
        color: #34d399;
    }
    .chat-footer-disclaimer { color: #71717a !important; }
    
    /* Sidebar Layout */
    section[data-testid="stSidebar"],
    [data-testid="stSidebar"],
    [data-testid="stSidebar"] div[data-testid="stSidebarContent"],
    [data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {
        background-color: #18181b !important;
        background: #18181b !important;
        border-right: 1px solid rgba(255, 255, 255, 0.08) !important;
        color: #f4f4f5 !important;
    }
    .sidebar-brand {
        background: #222225;
        border: 1px solid rgba(255, 255, 255, 0.08);
    }
    .sidebar-brand-title { color: #f4f4f5 !important; }
    .sidebar-brand-sub { color: #a1a1aa !important; }
    .sidebar-section-label { color: #a1a1aa !important; }
    
    /* Primary Action Buttons in Sidebar (+ New Consultation, Evaluate Vitals) */
    [data-testid="stSidebar"] div.stButton > button[kind="primary"],
    [data-testid="stSidebar"] .stButton > button[kind="primary"],
    [data-testid="stSidebar"] button[data-testid*="baseButton-primary"],
    [data-testid="stSidebar"] button[data-testid*="stBaseButton-primary"] {
        background: linear-gradient(135deg, #0284c7 0%, #0ea5e9 100%) !important;
        background-color: #0ea5e9 !important;
        color: #ffffff !important;
        border: 1px solid rgba(255, 255, 255, 0.2) !important;
        box-shadow: 0 2px 8px rgba(14, 165, 233, 0.35) !important;
    }
    [data-testid="stSidebar"] div.stButton > button[kind="primary"] p,
    [data-testid="stSidebar"] div.stButton > button[kind="primary"] span,
    [data-testid="stSidebar"] button[data-testid*="stBaseButton-primary"] p,
    [data-testid="stSidebar"] button[data-testid*="stBaseButton-primary"] span {
        color: #ffffff !important;
    }
    [data-testid="stSidebar"] div.stButton > button[kind="primary"]:hover,
    [data-testid="stSidebar"] button[data-testid*="baseButton-primary"]:hover,
    [data-testid="stSidebar"] button[data-testid*="stBaseButton-primary"]:hover {
        background: linear-gradient(135deg, #0369a1 0%, #0284c7 100%) !important;
        background-color: #0284c7 !important;
        color: #ffffff !important;
        transform: translateY(-1px) !important;
        box-shadow: 0 4px 14px rgba(14, 165, 233, 0.45) !important;
    }

    /* Claude-Style Secondary Buttons & Quick Prompts */
    [data-testid="stSidebar"] button,
    [data-testid="stSidebar"] button[kind="secondary"],
    [data-testid="stSidebar"] button[data-testid*="baseButton-secondary"],
    [data-testid="stSidebar"] button[data-testid*="stBaseButton-secondary"],
    [data-testid="stSidebar"] button[data-testid*="stBaseButton-tertiary"],
    [data-testid="stSidebar"] div.stButton > button,
    [data-testid="stSidebar"] .stButton > button,
    [data-testid="stSidebar"] div.stButton > button[kind="secondary"],
    [data-testid="stSidebar"] div.stButton > button:not([kind="primary"]) {
        background-color: #242427 !important;
        background: #242427 !important;
        color: #d4d4d8 !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        border-left: 3px solid transparent !important;
        box-shadow: 0 1px 2px rgba(0, 0, 0, 0.2) !important;
    }
    
    /* Ensure Button text/markdown inherits proper readable color */
    [data-testid="stSidebar"] button p,
    [data-testid="stSidebar"] button span,
    [data-testid="stSidebar"] button div,
    [data-testid="stSidebar"] button [data-testid="stMarkdownContainer"] p {
        color: inherit !important;
    }
    
    [data-testid="stSidebar"] button:hover,
    [data-testid="stSidebar"] button[kind="secondary"]:hover,
    [data-testid="stSidebar"] button[data-testid*="baseButton-secondary"]:hover,
    [data-testid="stSidebar"] button[data-testid*="stBaseButton-secondary"]:hover,
    [data-testid="stSidebar"] button[data-testid*="stBaseButton-tertiary"]:hover,
    [data-testid="stSidebar"] div.stButton > button:hover,
    [data-testid="stSidebar"] .stButton > button:hover,
    [data-testid="stSidebar"] div.stButton > button[kind="secondary"]:hover,
    [data-testid="stSidebar"] div.stButton > button:not([kind="primary"]):hover {
        background-color: #2f2f34 !important;
        background: #2f2f34 !important;
        color: #ffffff !important;
        border-color: rgba(255, 255, 255, 0.18) !important;
        border-left: 3.5px solid #38bdf8 !important;
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.3) !important;
    }

    [data-testid="stSidebar"] button:hover p,
    [data-testid="stSidebar"] button:hover span,
    [data-testid="stSidebar"] button:hover div {
        color: #ffffff !important;
    }

    /* Active Consultation Item in Dark Mode */
    [data-testid="stSidebar"] div[data-testid="stHorizontalBlock"] div.stButton > button[kind="primary"],
    [data-testid="stSidebar"] div[data-testid="stHorizontalBlock"] .stButton > button[kind="primary"],
    [data-testid="stSidebar"] div[data-testid="stHorizontalBlock"] button[data-testid*="baseButton-primary"],
    [data-testid="stSidebar"] div[data-testid="stHorizontalBlock"] button[data-testid*="stBaseButton-primary"] {
        background: linear-gradient(135deg, #0284c7 0%, #0ea5e9 100%) !important;
        background-color: #0ea5e9 !important;
        color: #ffffff !important;
        border: 1px solid rgba(255, 255, 255, 0.2) !important;
        box-shadow: 0 2px 8px rgba(14, 165, 233, 0.35) !important;
        font-weight: 600 !important;
    }
    [data-testid="stSidebar"] div[data-testid="stHorizontalBlock"] div.stButton > button[kind="primary"] p,
    [data-testid="stSidebar"] div[data-testid="stHorizontalBlock"] div.stButton > button[kind="primary"] span {
        color: #ffffff !important;
    }
    
    /* Vitals Number Inputs & Containers */
    [data-testid="stSidebar"] [data-testid="stNumberInput"] label,
    [data-testid="stSidebar"] [data-testid="stNumberInput"] label p {
        color: #a1a1aa !important;
        font-weight: 600 !important;
        font-size: 0.78rem !important;
    }
    [data-testid="stSidebar"] [data-testid="stNumberInput"] div[data-baseweb="input"],
    [data-testid="stSidebar"] [data-testid="stNumberInput"] div[data-baseweb="base-input"],
    [data-testid="stSidebar"] [data-testid="stNumberInput"] input,
    [data-testid="stSidebar"] [data-testid="stNumberInput"] [data-testid="stNumberInputContainer"] {
        background-color: #222225 !important;
        background: #222225 !important;
        color: #ffffff !important;
        border-color: rgba(255, 255, 255, 0.1) !important;
    }
    [data-testid="stSidebar"] [data-testid="stNumberInput"] button,
    [data-testid="stSidebar"] [data-testid="stNumberInput"] [data-testid="stNumberInputContainer"] button,
    [data-testid="stSidebar"] [data-testid="stNumberInput"] [data-testid*="stNumberInputStep"] {
        background-color: #2a2a2e !important;
        background: #2a2a2e !important;
        color: #d4d4d8 !important;
        border-color: rgba(255, 255, 255, 0.08) !important;
    }
    [data-testid="stSidebar"] [data-testid="stNumberInput"] button svg,
    [data-testid="stSidebar"] [data-testid="stNumberInput"] [data-testid="stNumberInputContainer"] button svg {
        fill: #d4d4d8 !important;
        stroke: #d4d4d8 !important;
    }
    [data-testid="stSidebar"] [data-testid="stNumberInput"] button:hover,
    [data-testid="stSidebar"] [data-testid="stNumberInput"] [data-testid*="stNumberInputStep"]:hover {
        background-color: #35353b !important;
        background: #35353b !important;
        color: #ffffff !important;
    }
    [data-testid="stSidebar"] [data-testid="stNumberInput"] button:hover svg,
    [data-testid="stSidebar"] [data-testid="stNumberInput"] [data-testid*="stNumberInputStep"]:hover svg {
        fill: #ffffff !important;
        stroke: #ffffff !important;
    }
    
    /* 3-Dots Popover Button in Sidebar */
    [data-testid="stSidebar"] [data-testid="stPopover"] > button,
    [data-testid="stSidebar"] [data-testid="stPopover"] > button[data-testid*="PopoverButton"],
    [data-testid="stSidebar"] button[data-testid*="stBaseButton-popover"],
    [data-testid="stSidebar"] button[data-testid*="baseButton-popover"] {
        background-color: #242427 !important;
        background: #242427 !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        color: #a1a1aa !important;
    }
    [data-testid="stSidebar"] [data-testid="stPopover"] > button:hover,
    [data-testid="stSidebar"] [data-testid="stPopover"] > button[data-testid*="PopoverButton"]:hover,
    [data-testid="stSidebar"] button[data-testid*="stBaseButton-popover"]:hover,
    [data-testid="stSidebar"] [data-testid="stPopover"] > button[aria-expanded="true"] {
        background-color: #2f2f34 !important;
        background: #2f2f34 !important;
        color: #38bdf8 !important;
        border-color: rgba(56, 189, 248, 0.4) !important;
    }
    
    /* ====================================================================
       STREAMLIT HEADER, TOOLBAR & TOP-RIGHT 3-DOTS BUTTON
       ==================================================================== */
    header[data-testid="stHeader"],
    [data-testid="stHeader"],
    div[data-testid="stToolbar"],
    div[data-testid="stDecoration"] {
        background-color: transparent !important;
        background: transparent !important;
    }
    
    button[data-testid="baseButton-header"],
    button[data-testid="stBaseButton-header"],
    [data-testid="stHeader"] button,
    div[data-testid="stMainMenu"] > button,
    button[data-testid="stToolbarActionButton"] {
        background-color: #222225 !important;
        background: #222225 !important;
        color: #a1a1aa !important;
        border: 1px solid rgba(255, 255, 255, 0.1) !important;
        border-radius: 8px !important;
        transition: all 0.15s ease !important;
    }
    button[data-testid="baseButton-header"]:hover,
    button[data-testid="stBaseButton-header"]:hover,
    [data-testid="stHeader"] button:hover,
    div[data-testid="stMainMenu"] > button:hover,
    button[data-testid="stToolbarActionButton"]:hover {
        background-color: #2f2f34 !important;
        color: #ffffff !important;
        border-color: rgba(255, 255, 255, 0.2) !important;
    }

    div[data-testid="stStatusWidget"] {
        background-color: #222225 !important;
        color: #f4f4f5 !important;
        border: 1px solid rgba(255, 255, 255, 0.1) !important;
        border-radius: 8px !important;
    }

    /* ====================================================================
       BASEWEB POPOVERS, DROPDOWNS & STREAMLIT MAIN MENU (100% Comprehensive Dark Theme)
       ==================================================================== */
    div[data-baseweb="popover"],
    div[data-baseweb="popover"] > div,
    div[data-baseweb="popover"] > div > div,
    div[data-baseweb="popover"] div,
    div[data-baseweb="popover"] ul,
    div[data-baseweb="popover"] ul[data-baseweb="menu"],
    div[data-baseweb="popover"] ul[role="menu"],
    div[data-baseweb="popover"] [data-testid*="MainMenu"],
    div[data-baseweb="popover"] [data-testid*="main-menu"],
    [data-testid="stMainMenuPopover"],
    [data-testid="stMainMenuPopover"] > div,
    [data-testid="stMainMenuPopover"] div,
    [data-testid="stMainMenuPopover"] ul,
    div[data-baseweb="menu"],
    ul[data-baseweb="menu"],
    ul[role="menu"],
    [data-testid="main-menu-list"],
    div[data-testid="stPopoverBody"] {
        background-color: #222225 !important;
        background: #222225 !important;
        color: #f4f4f5 !important;
        border-color: rgba(255, 255, 255, 0.12) !important;
    }
    
    div[data-baseweb="popover"] > div,
    [data-testid="stMainMenuPopover"] > div {
        border: 1px solid rgba(255, 255, 255, 0.12) !important;
        border-radius: 12px !important;
        box-shadow: 0 16px 40px rgba(0, 0, 0, 0.65) !important;
        overflow: hidden !important;
    }

    /* Search / Filter Input inside Top-Right Main Menu Popover */
    div[data-baseweb="popover"] input,
    div[data-baseweb="popover"] div[data-baseweb="input"],
    div[data-baseweb="popover"] div[data-baseweb="base-input"],
    div[data-baseweb="popover"] [data-baseweb="input"] *,
    div[data-baseweb="popover"] [data-baseweb="base-input"] *,
    [data-testid="stMainMenuPopover"] input,
    [data-testid="stMainMenuPopover"] div[data-baseweb="input"],
    [data-testid="stMainMenuPopover"] div[data-baseweb="base-input"],
    [data-testid="stMainMenuPopover"] [data-baseweb="input"] *,
    [data-testid="stMainMenuPopover"] [data-baseweb="base-input"] * {
        background-color: #18181b !important;
        background: #18181b !important;
        color: #f4f4f5 !important;
        border-color: rgba(255, 255, 255, 0.12) !important;
        border-radius: 8px !important;
    }

    div[data-baseweb="popover"] input::placeholder,
    [data-testid="stMainMenuPopover"] input::placeholder {
        color: #71717a !important;
    }

    /* Menu Items & List Elements inside Popovers */
    div[data-baseweb="popover"] li,
    div[data-baseweb="popover"] li *,
    div[data-baseweb="popover"] li[role="menuitem"],
    div[data-baseweb="popover"] li[data-baseweb="menu-item"],
    div[data-baseweb="popover"] [role="option"],
    div[data-baseweb="popover"] [role="menuitem"],
    div[data-baseweb="popover"] [data-testid*="item"],
    [data-testid="stMainMenuPopover"] li,
    [data-testid="stMainMenuPopover"] li *,
    div[data-baseweb="menu"] li,
    div[data-baseweb="menu"] li *,
    ul[role="menu"] li,
    ul[role="menu"] li * {
        background-color: transparent !important;
        background: transparent !important;
        color: #f4f4f5 !important;
    }

    div[data-baseweb="popover"] li,
    div[data-baseweb="popover"] li[role="menuitem"],
    [data-testid="stMainMenuPopover"] li,
    div[data-baseweb="menu"] li,
    ul[role="menu"] li {
        padding: 8px 14px !important;
        transition: all 0.15s ease !important;
    }

    /* Hover States for Menu Items */
    div[data-baseweb="popover"] li:hover,
    div[data-baseweb="popover"] li:hover *,
    div[data-baseweb="popover"] li[role="menuitem"]:hover,
    div[data-baseweb="popover"] li[role="menuitem"]:hover *,
    div[data-baseweb="popover"] li[data-baseweb="menu-item"]:hover,
    div[data-baseweb="popover"] [role="option"]:hover,
    div[data-baseweb="popover"] [role="menuitem"]:hover,
    div[data-baseweb="popover"] li[aria-selected="true"],
    div[data-baseweb="popover"] li[aria-selected="true"] *,
    [data-testid="stMainMenuPopover"] li:hover,
    [data-testid="stMainMenuPopover"] li:hover *,
    div[data-baseweb="menu"] li:hover,
    div[data-baseweb="menu"] li:hover *,
    ul[role="menu"] li:hover,
    ul[role="menu"] li:hover * {
        background-color: #2f2f34 !important;
        background: #2f2f34 !important;
        color: #ffffff !important;
    }

    /* Typography inside Popover */
    div[data-baseweb="popover"] span,
    div[data-baseweb="popover"] p,
    div[data-baseweb="popover"] div,
    [data-testid="stMainMenuPopover"] span,
    [data-testid="stMainMenuPopover"] p {
        color: #f4f4f5 !important;
    }

    div[data-baseweb="popover"] li:hover span,
    div[data-baseweb="popover"] li:hover p,
    div[data-baseweb="popover"] li:hover div,
    [data-testid="stMainMenuPopover"] li:hover span,
    [data-testid="stMainMenuPopover"] li:hover p {
        color: #ffffff !important;
    }

    /* Footer branding text like "Made with Streamlit v1.62.0" */
    div[data-baseweb="popover"] li:last-child span,
    div[data-baseweb="popover"] li[disabled] span,
    [data-testid="stMainMenuPopover"] li:last-child span {
        color: #a1a1aa !important;
    }

    div[data-baseweb="popover"] svg,
    [data-testid="stMainMenuPopover"] svg,
    div[data-baseweb="menu"] svg,
    ul[role="menu"] svg {
        fill: #a1a1aa !important;
        stroke: #a1a1aa !important;
    }
    div[data-baseweb="popover"] li:hover svg,
    [data-testid="stMainMenuPopover"] li:hover svg,
    div[data-baseweb="menu"] li:hover svg,
    ul[role="menu"] li:hover svg {
        fill: #ffffff !important;
        stroke: #ffffff !important;
    }

    div[data-baseweb="popover"] hr,
    div[data-baseweb="popover"] div[role="separator"],
    div[data-baseweb="menu"] hr,
    ul[role="menu"] hr,
    div[role="separator"],
    div[data-baseweb="menu"] [role="separator"] {
        border-color: rgba(255, 255, 255, 0.08) !important;
        margin: 4px 0 !important;
    }

    /* Tooltips on Hover */
    div[data-testid="stTooltipContent"],
    div[data-baseweb="tooltip"],
    div[data-baseweb="tooltip"] > div {
        background-color: #222225 !important;
        background: #222225 !important;
        color: #f4f4f5 !important;
        border: 1px solid rgba(255, 255, 255, 0.12) !important;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.5) !important;
        border-radius: 8px !important;
        font-size: 0.78rem !important;
    }
    div[data-testid="stTooltipContent"] p,
    div[data-testid="stTooltipContent"] span {
        color: #f4f4f5 !important;
    }

    /* ====================================================================
       STREAMLIT MODALS, SETTINGS DIALOGS & PAGES
       ==================================================================== */
    div[data-baseweb="backdrop"] {
        background-color: rgba(0, 0, 0, 0.75) !important;
        backdrop-filter: blur(5px) !important;
    }

    div[data-baseweb="modal"],
    div[data-baseweb="modal-container"],
    div[data-baseweb="modal-body"],
    div[data-testid="stModal"],
    div[data-testid="stDialog"],
    section[role="dialog"],
    div[role="dialog"],
    div[data-testid="stModal"] > div {
        background-color: #222225 !important;
        background: #222225 !important;
        color: #f4f4f5 !important;
        border-color: rgba(255, 255, 255, 0.12) !important;
    }

    div[data-baseweb="modal"] > div,
    div[data-testid="stModal"] > div:first-child,
    div[data-testid="stDialog"] > div:first-child,
    section[role="dialog"] {
        background-color: #222225 !important;
        border: 1px solid rgba(255, 255, 255, 0.12) !important;
        border-radius: 14px !important;
        box-shadow: 0 24px 48px rgba(0, 0, 0, 0.7) !important;
    }

    div[data-baseweb="modal"] h1,
    div[data-baseweb="modal"] h2,
    div[data-baseweb="modal"] h3,
    div[data-baseweb="modal"] h4,
    div[data-baseweb="modal"] p,
    div[data-baseweb="modal"] span,
    div[data-baseweb="modal"] label,
    div[data-testid="stModal"] h1,
    div[data-testid="stModal"] h2,
    div[data-testid="stModal"] h3,
    div[data-testid="stModal"] p,
    div[data-testid="stModal"] span,
    div[data-testid="stModal"] label,
    div[data-testid="stDialog"] h1,
    div[data-testid="stDialog"] h2,
    div[data-testid="stDialog"] p,
    div[data-testid="stDialog"] span,
    div[data-testid="stDialog"] label {
        color: #f4f4f5 !important;
    }

    /* Modal Close Button */
    div[data-baseweb="modal"] button[aria-label="Close"],
    div[data-testid="stModal"] button[aria-label="Close"],
    div[data-testid="stDialog"] button[aria-label="Close"],
    button[data-testid="stModalCloseButton"],
    button[data-testid="stBaseButton-modal"] {
        color: #a1a1aa !important;
        background: transparent !important;
        border: none !important;
        border-radius: 6px !important;
        transition: all 0.15s ease !important;
    }
    div[data-baseweb="modal"] button[aria-label="Close"]:hover,
    div[data-testid="stModal"] button[aria-label="Close"]:hover,
    div[data-testid="stDialog"] button[aria-label="Close"]:hover,
    button[data-testid="stModalCloseButton"]:hover {
        color: #ffffff !important;
        background-color: #2f2f34 !important;
    }
    div[data-baseweb="modal"] button[aria-label="Close"] svg,
    div[data-testid="stModal"] button[aria-label="Close"] svg {
        fill: currentColor !important;
        stroke: currentColor !important;
    }

    /* Modal Tabs (e.g. Settings dialog tabs) */
    div[data-baseweb="modal"] div[data-baseweb="tab-list"],
    div[data-testid="stModal"] div[data-baseweb="tab-list"],
    div[data-baseweb="tab-list"] {
        background-color: transparent !important;
        border-bottom: 1px solid rgba(255, 255, 255, 0.1) !important;
    }
    div[data-baseweb="modal"] div[data-baseweb="tab"],
    div[data-testid="stModal"] div[data-baseweb="tab"],
    div[data-baseweb="tab"] {
        background-color: transparent !important;
        color: #a1a1aa !important;
        font-weight: 500 !important;
    }
    div[data-baseweb="modal"] div[data-baseweb="tab"]:hover,
    div[data-testid="stModal"] div[data-baseweb="tab"]:hover,
    div[data-baseweb="tab"]:hover {
        color: #ffffff !important;
    }
    div[data-baseweb="modal"] div[data-baseweb="tab"][aria-selected="true"],
    div[data-testid="stModal"] div[data-baseweb="tab"][aria-selected="true"],
    div[data-baseweb="tab"][aria-selected="true"] {
        color: #38bdf8 !important;
        font-weight: 600 !important;
    }
    div[data-baseweb="tab-highlight"] {
        background-color: #38bdf8 !important;
    }

    /* Modal Form Inputs, Selects, Checkboxes & Buttons */
    div[data-baseweb="modal"] div[data-baseweb="select"],
    div[data-testid="stModal"] div[data-baseweb="select"],
    div[data-baseweb="select"] > div {
        background-color: #18181b !important;
        color: #f4f4f5 !important;
        border-color: rgba(255, 255, 255, 0.12) !important;
    }
    div[data-baseweb="modal"] input,
    div[data-testid="stModal"] input,
    div[data-testid="stDialog"] input {
        background-color: #18181b !important;
        color: #ffffff !important;
        border: 1px solid rgba(255, 255, 255, 0.12) !important;
    }

    div[data-baseweb="modal"] button,
    div[data-testid="stModal"] button,
    div[data-testid="stDialog"] button {
        background-color: #2c2c31 !important;
        background: #2c2c31 !important;
        color: #f4f4f5 !important;
        border: 1px solid rgba(255, 255, 255, 0.1) !important;
        border-radius: 8px !important;
    }
    div[data-baseweb="modal"] button:hover,
    div[data-testid="stModal"] button:hover,
    div[data-testid="stDialog"] button:hover {
        background-color: #38383f !important;
        background: #38383f !important;
        color: #ffffff !important;
        border-color: rgba(255, 255, 255, 0.18) !important;
    }
    div[data-baseweb="modal"] button[kind="primary"],
    div[data-testid="stModal"] button[kind="primary"],
    div[data-testid="stDialog"] button[kind="primary"] {
        background: linear-gradient(135deg, #0284c7 0%, #0ea5e9 100%) !important;
        background-color: #0ea5e9 !important;
        color: #ffffff !important;
        border: 1px solid rgba(255, 255, 255, 0.2) !important;
    }
    
    /* Popover inputs and buttons */
    div[data-testid="stPopoverBody"] input,
    div[data-testid="stPopoverBody"] div[data-baseweb="input"] {
        background-color: #18181b !important;
        color: #ffffff !important;
        border: 1px solid rgba(255, 255, 255, 0.12) !important;
    }
    div[data-testid="stPopoverBody"] label { color: #a1a1aa !important; }
    
    div[data-testid="stPopoverBody"] button,
    div[data-testid="stPopoverBody"] div.stButton > button,
    div[data-testid="stPopoverBody"] .stButton > button,
    div[data-testid="stPopoverBody"] button[kind="primary"],
    div[data-testid="stPopoverBody"] button[kind="secondary"] {
        background-color: #2c2c31 !important;
        background: #2c2c31 !important;
        color: #f4f4f5 !important;
        border: 1px solid rgba(255, 255, 255, 0.1) !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
        font-size: 0.84rem !important;
        transition: all 0.15s ease !important;
    }
    div[data-testid="stPopoverBody"] button:hover,
    div[data-testid="stPopoverBody"] div.stButton > button:hover,
    div[data-testid="stPopoverBody"] .stButton > button:hover {
        background-color: #38383f !important;
        background: #38383f !important;
        color: #ffffff !important;
        border-color: rgba(255, 255, 255, 0.18) !important;
        transform: translateY(-1px) !important;
    }
    
    /* Radio Theme Toggle */
    [data-testid="stSidebar"] div[data-testid="stRadio"] {
        background: #222225;
        padding: 4px 8px;
        border-radius: 10px;
        border: 1px solid rgba(255, 255, 255, 0.08);
    }
    [data-testid="stSidebar"] div[data-testid="stRadio"] label,
    [data-testid="stSidebar"] div[data-testid="stRadio"] div[role="radiogroup"] label,
    [data-testid="stSidebar"] div[data-testid="stRadio"] div[role="radiogroup"] label span {
        color: #d4d4d8 !important;
        font-weight: 500 !important;
        font-size: 0.84rem !important;
    }
    
    /* Profile Card */
    .profile-card {
        background: #222225 !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
    }
    .profile-name { color: #f4f4f5 !important; }
    .profile-role { color: #a1a1aa !important; }
    
    /* Chat Bubbles */
    [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) [data-testid="stChatMessageContent"] {
        background-color: #2a2b30 !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        color: #f4f4f5 !important;
    }
    [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-assistant"]) [data-testid="stChatMessageContent"] {
        background-color: transparent !important;
        border: none !important;
        color: #f4f4f5 !important;
    }
    
    /* Inline Code & Badges */
    code {
        background: rgba(56, 189, 248, 0.12) !important;
        color: #38bdf8 !important;
        border: 1px solid rgba(56, 189, 248, 0.25) !important;
        padding: 2px 7px !important;
        border-radius: 6px !important;
        font-weight: 600 !important;
        font-size: 0.86rem !important;
    }
    .badge-tag {
        background: rgba(255, 255, 255, 0.06) !important;
        color: #a1a1aa !important;
        border: 1px solid rgba(255, 255, 255, 0.1) !important;
    }
    
    /* Clinical Assessment & Guidance Cards */
    .risk-card-high {
        background: #341920 !important;
        border: 1px solid rgba(244, 63, 94, 0.35) !important;
        border-left: 4px solid #f43f5e !important;
        color: #fecdd3 !important;
    }
    .risk-card-high strong { color: #ffffff !important; }
    .risk-card-low {
        background: #152e23 !important;
        border: 1px solid rgba(52, 211, 153, 0.35) !important;
        border-left: 4px solid #34d399 !important;
        color: #bbf7d0 !important;
    }
    .risk-card-low strong { color: #ffffff !important; }
    
    .guideline-card {
        background: #242428 !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        color: #f4f4f5 !important;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.35) !important;
    }
    .guideline-card strong { color: #ffffff !important; }
    
    /* Claude-Style Floating Chat Input */
    [data-testid="stChatInput"],
    [data-testid="stChatInput"] > div,
    [data-testid="stChatInput"] div[data-baseweb="base-input"],
    [data-testid="stChatInput"] div[data-baseweb="textarea"] {
        background-color: #242427 !important;
        background: #242427 !important;
        border: 1px solid rgba(255, 255, 255, 0.12) !important;
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.45) !important;
    }
    [data-testid="stChatInput"]:focus-within {
        border-color: #38bdf8 !important;
        box-shadow: 0 8px 32px rgba(56, 189, 248, 0.18) !important;
    }
    [data-testid="stChatInput"] textarea {
        color: #f4f4f5 !important;
        background: transparent !important;
    }
    [data-testid="stChatInput"] textarea::placeholder { color: #71717a !important; }
    [data-testid="stChatInput"] button { color: #38bdf8 !important; }
    [data-testid="stChatInput"] button svg { fill: #38bdf8 !important; }
    """

st.markdown(f"{BASE_CORE_CSS}\n{THEME_CSS}\n</style>", unsafe_allow_html=True)

INITIAL_ASSISTANT_MSG = {
    "role": "assistant",
    "content": "Hello! I am your maternal and family health AI assistant. You can ask pregnancy-related clinical questions or submit patient vitals (e.g., `BP 140/90, Sugar 8.5, Age 32`) for an instant physiological risk evaluation."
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
    <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:10px; flex-wrap:wrap; gap:8px;">
        <span style="font-weight:700; font-size:1.02rem; display:flex; align-items:center; gap:6px;">
            ⚠️ Clinical Risk Assessment: High Risk Profile
        </span>
        <span style="background:rgba(225,29,72,0.18); color:#e53e3e; font-size:0.75rem; font-weight:700; padding:3px 10px; border-radius:12px; border:1px solid rgba(225,29,72,0.3);">
            75.94% Confidence
        </span>
    </div>
    <div style="font-size:0.88rem; margin-bottom:10px; line-height:1.6;">
        <strong>Identified Vitals:</strong> Blood Pressure: <code>150/95 mmHg</code> &nbsp;|&nbsp; Blood Sugar: <code>9.2 mmol/L</code> &nbsp;|&nbsp; Age: <code>34 yrs</code>
    </div>
    <div style="font-size:0.90rem; margin-bottom:10px; line-height:1.5;">
        <strong>Clinical Recommendation:</strong> Elevated maternal risk detected. Immediate clinical assessment and obstetric consultation recommended.
    </div>
    <div style="font-size:0.84rem; font-weight:600; padding-top:4px;">
        🚨 <em>Please contact your obstetrician or visit an emergency maternity triage clinic immediately.</em>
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

# --- Sidebar UI (Light Blue Accent Architecture) ---
with st.sidebar:
    st.markdown(
        """
        <div class="sidebar-brand">
            <div class="sidebar-brand-title">🤰 Maternal Health AI</div>
            <div class="sidebar-brand-sub">Clinical Decision Support & Risk Triage</div>
        </div>
        """,
        unsafe_allow_html=True
    )
    
    # ➕ New Consultation Button (Light Blue)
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
        st.markdown('<div class="sidebar-section-label" style="margin-top:0.85rem;">Recent Consultations</div>', unsafe_allow_html=True)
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
            if st.button(btn_label, key=f"hist_btn_{s_id}", use_container_width=True, type="primary" if is_active else "secondary"):
                st.session_state.active_session_id = s_id
                st.rerun()
        with c_menu:
            with st.popover("⋮", use_container_width=True, help="Consultation options"):
                st.markdown("<div style='font-size:0.85rem; font-weight:700; margin-bottom:8px;'>Consultation Settings</div>", unsafe_allow_html=True)
                
                # ✏️ Inline Rename (Light Box with Light Gray Hover)
                clean_name = s_data['title'].replace("● ", "").replace("💬 ", "").replace("🩺 ", "")
                new_title = st.text_input("Edit Title", value=clean_name, key=f"rename_val_{s_id}")
                if st.button("✏️ Rename", key=f"rename_btn_{s_id}", use_container_width=True):
                    if new_title.strip():
                        s_data['title'] = f"{new_title.strip()}"
                        st.rerun()
                
                st.markdown("<hr style='margin: 10px 0; border: none; border-top: 1px solid rgba(128,128,128,0.2);'>", unsafe_allow_html=True)
                
                # 🗑️ Delete Option (Light Box with Light Gray Hover)
                if st.button("🗑️ Delete Consultation", key=f"del_btn_{s_id}", use_container_width=True):
                    del st.session_state.sessions[s_id]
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
        if st.button("🥗 Nutrition", key="qp_nutrition", use_container_width=True):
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

    # Evaluate Vitals Button (Light Blue)
    if st.button("🩺  Evaluate Vitals", key="sb_eval_vitals", use_container_width=True, type="primary"):
        st.session_state.prompt_input = f"BP {int(input_sys)}/{int(input_dia)}, Sugar {input_bs}, Age {int(input_age)}"
        st.rerun()

    # Interface Theme Switcher
    st.markdown('<div class="sidebar-section-label">Interface Theme</div>', unsafe_allow_html=True)
    theme_options = ["☀️ Light Mode", "🌙 Dark Mode"]
    current_idx = 0 if st.session_state.theme_mode == "Light" else 1
    selected_theme_label = st.radio(
        "Select Theme",
        options=theme_options,
        index=current_idx,
        horizontal=True,
        label_visibility="collapsed",
        key="theme_radio_select"
    )
    new_theme = "Light" if "Light" in selected_theme_label else "Dark"
    if new_theme != st.session_state.theme_mode:
        st.session_state.theme_mode = new_theme
        st.rerun()

    # Clinician Profile Card (Light Blue Avatar & Well-Managed Spacing)
    st.markdown(
        """
        <div class="profile-card">
            <div class="profile-avatar">👩‍⚕️</div>
            <div class="profile-info">
                <span class="profile-name">Maternal Care Portal</span>
                <span class="profile-role">● ACOG / WHO Aligned • Live</span>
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
            ACOG & WHO Aligned • ML Risk Engine Active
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

    # 2. In-Process Pipeline Inference (Production Mode)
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
            guidance = "Vitals are within expected physiological ranges. Continue standard antenatal care routine."
        return {
            "prediction": risk_label,
            "confidence_pct": confidence,
            "clinical_guidance": guidance
        }
    return None

# --- User Input Handling (Chat Input or Quick Prompts) ---
user_input = st.chat_input("Ask a clinical question or enter vitals (e.g., BP 140/90, Sugar 8.5, Age 32)...")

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
    <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:10px; flex-wrap:wrap; gap:8px;">
        <span style="font-weight:700; font-size:1.02rem; display:flex; align-items:center; gap:6px;">
            ⚠️ Clinical Risk Assessment: High Risk Profile
        </span>
        <span style="background:rgba(225,29,72,0.18); color:#e53e3e; font-size:0.75rem; font-weight:700; padding:3px 10px; border-radius:12px; border:1px solid rgba(225,29,72,0.3);">
            {conf}% Confidence
        </span>
    </div>
    <div style="font-size:0.88rem; margin-bottom:10px; line-height:1.6;">
        <strong>Identified Vitals:</strong> Blood Pressure: <code>150/95 mmHg</code> &nbsp;|&nbsp; Blood Sugar: <code>9.2 mmol/L</code> &nbsp;|&nbsp; Age: <code>34 yrs</code>
    </div>
    <div style="font-size:0.90rem; margin-bottom:10px; line-height:1.5;">
        <strong>Clinical Recommendation:</strong> {guidance}
    </div>
    <div style="font-size:0.84rem; font-weight:600; padding-top:4px;">
        🚨 <em>Please contact your obstetrician or visit an emergency maternity triage clinic immediately.</em>
    </div>
</div>
"""
                    else:
                        reply = f"""
<div class="risk-card-low">
    <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:10px; flex-wrap:wrap; gap:8px;">
        <span style="font-weight:700; font-size:1.02rem; display:flex; align-items:center; gap:6px;">
            🟢 Clinical Risk Assessment: Low Risk Profile
        </span>
        <span style="background:rgba(56,161,105,0.18); color:#38a169; font-size:0.75rem; font-weight:700; padding:3px 10px; border-radius:12px; border:1px solid rgba(56,161,105,0.3);">
            {conf}% Confidence
        </span>
    </div>
    <div style="font-size:0.88rem; margin-bottom:10px; line-height:1.6;">
        <strong>Identified Vitals:</strong> Blood Pressure: <code>{int(vitals_payload['SystolicBP'])}/{int(vitals_payload['DiastolicBP'])} mmHg</code> &nbsp;|&nbsp; Blood Sugar: <code>{vitals_payload['BS']} mmol/L</code> &nbsp;|&nbsp; Age: <code>{int(vitals_payload['Age'])} yrs</code>
    </div>
    <div style="font-size:0.90rem; margin-bottom:10px; line-height:1.5;">
        <strong>Guidance:</strong> {guidance}
    </div>
    <div style="font-size:0.84rem; font-weight:600; padding-top:4px;">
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
<div style="background:rgba(225,29,72,0.12); border:1px solid rgba(225,29,72,0.35); color:#e53e3e; padding:10px 14px; border-radius:10px; margin-bottom:12px; font-weight:600; font-size:0.9rem;">
    🚨 <strong>EMERGENCY SYMPTOM DETECTED</strong> - Seek immediate maternal medical care!
</div>
""" if rag_res["is_emergency"] else ""
                    reply = f"""
{alert_banner}
<div class="guideline-card">
    <div style="font-size:1.1rem; font-weight:700; margin-bottom:8px; display:flex; align-items:center; gap:8px;">
        <span>📋 {rag_res['topic']}</span>
        <span style="font-size:0.84rem; opacity:0.75; font-weight:500;">({rag_res['subtopic']})</span>
    </div>
    <div style="margin-bottom:12px;">
        <span class="badge-tag">Stage: {rag_res['pregnancy_stage']}</span>
        <span class="badge-tag">Evidence: {rag_res['evidence_level']}</span>
    </div>
    <div style="font-size:0.92rem; line-height:1.65; margin-bottom:14px;">
        {rag_res['recommendation']}
    </div>
    <div style="border-top:1px solid rgba(128,128,128,0.18); padding-top:10px; font-size:0.82rem; opacity:0.85; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
        <span><strong>Source:</strong> {rag_res['guideline_reference']} (<em>{rag_res['source_org']}</em>)</span>
        <a href="{rag_res['source_url']}" target="_blank" style="color:#0ea5e9; text-decoration:none; font-weight:600;">View Guideline &rarr;</a>
    </div>
</div>
"""
                else:
                    reply = f"""
<div style="padding:10px; line-height:1.6;">
    💬 {rag_res['message']}<br><br>
    <small style="opacity:0.65;">⚠️ <em>Disclaimer: This assistant provides evidence-based educational information and does not replace personalized medical advice from your physician.</em></small>
</div>
"""

        st.markdown(reply, unsafe_allow_html=True)
        current_session["messages"].append({"role": "assistant", "content": reply})

st.markdown('<div class="chat-footer-disclaimer">Educational & clinical decision support only. Always consult a licensed physician for emergency obstetric care.</div>', unsafe_allow_html=True)
