import streamlit as st
import requests
import re
import uuid
import joblib
import pandas as pd
from rag_engine.retriever import retrieve_clinical_guidance

# --- Page Configuration ---
st.set_page_config(
    page_title="Svasti Maternal AI — Clinical Assistant",
    page_icon="🌸",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Theme State Synchronization ---
if "theme_radio_select" in st.session_state:
    st.session_state.theme_mode = "Dark" if "Dark" in st.session_state.theme_radio_select else "Light"
elif "theme_mode" not in st.session_state:
    st.session_state.theme_mode = "Dark"

# --- Ultra-Polished Multi-Theme CSS Architecture ---
BASE_CORE_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');

/* Universal Font Standard */
html, body, [class*="css"], .stMarkdown, .stButton, .stTextInput, .stNumberInput, .stChatInput, input, textarea, button {
    font-family: 'Plus Jakarta Sans', 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif !important;
    -webkit-font-smoothing: antialiased;
    -moz-osx-font-smoothing: grayscale;
}

code, kbd, samp, pre {
    font-family: 'JetBrains Mono', 'Menlo', monospace !important;
}

/* Hide deploy button, viewer badge, and decoration */
.stDeployButton,
[data-testid="stDeployButton"],
.stAppDeployButton,
button[data-testid="baseButton-header"]:has(span:contains("Deploy")),
div[data-testid="stDecoration"],
footer,
[data-testid="stFooter"],
.stFooter,
div[data-testid="stViewerBadge"],
.viewerBadge_container__1QSob,
.viewerBadge_link__1S137,
div[class*="viewerBadge"],
button[data-testid="stFullScreenButton"],
[data-testid="stFullScreenButton"],
div:has(> button[data-testid="stFullScreenButton"]) {
    display: none !important;
    visibility: hidden !important;
    opacity: 0 !important;
    pointer-events: none !important;
    height: 0 !important;
    margin: 0 !important;
    padding: 0 !important;
}

/* ====================================================================
   DISABLE STREAMLIT RERUN DIMMING / FLASHING / STALE OPACITY ANIMATIONS
   ==================================================================== */
.stApp[data-test-script-state="running"],
.stApp[data-test-script-state="running"] > .main,
.stApp[data-test-script-state="running"] [data-testid="stSidebar"],
div[data-testid="stAppViewContainer"][data-test-script-state="running"],
div[data-testid="stAppViewContainer"] [data-test-script-state="running"],
section[data-testid="stSidebar"][data-test-script-state="running"],
.main[data-test-script-state="running"],
[data-testid="stMain"][data-test-script-state="running"],
div[data-testid="stApp"] [data-test-script-state="running"],
.element-container[data-test-script-state="running"],
div[data-stale="true"],
.element-container:has([data-stale="true"]),
.stMarkdown[data-stale="true"],
[data-testid="stChatMessage"][data-stale="true"],
[data-testid="stVerticalBlock"][data-stale="true"],
[data-testid="stHorizontalBlock"][data-stale="true"],
[data-testid="stButton"][data-stale="true"],
[data-testid="stSidebar"][data-stale="true"],
div[data-testid="stSkeleton"] {
    opacity: 1 !important;
    filter: none !important;
    transition: none !important;
}

/* Eliminate transitions on structural blocks to make tab/consultation switching instantaneous */
.stApp, .main, [data-testid="stAppViewContainer"], [data-testid="stSidebar"], [data-testid="stChatMessage"], [data-testid="stVerticalBlock"] {
    transition: none !important;
}

/* Header & Sidebar Controls (Always Prominent, Visible & Clickable) */
header[data-testid="stHeader"] {
    background: transparent !important;
    z-index: 99 !important;
    pointer-events: auto !important;
}

[data-testid="collapsedControl"],
[data-testid="stSidebarCollapsedControl"],
div[data-testid="collapsedControl"],
button[data-testid="stSidebarCollapseButton"],
[data-testid="stSidebarCollapseButton"] {
    display: flex !important;
    visibility: visible !important;
    opacity: 1 !important;
    pointer-events: auto !important;
    z-index: 999999 !important;
    cursor: pointer !important;
}

/* Main Chat Container - Ergonomic Max-Width & Generous Breathing Space */
.main .block-container {
    max-width: 820px !important;
    margin-left: auto !important;
    margin-right: auto !important;
    padding-top: 2rem !important;
    padding-bottom: 9rem !important;
    padding-left: 1.5rem !important;
    padding-right: 1.5rem !important;
}

/* Sidebar Structure & Sizing (Properly Scoped to Expanded State) */
section[data-testid="stSidebar"][aria-expanded="true"] {
    width: 310px !important;
    min-width: 290px !important;
    max-width: 330px !important;
    transform: none !important;
}

section[data-testid="stSidebar"] {
    transition: transform 0.3s ease, width 0.3s ease !important;
}

section[data-testid="stSidebar"] div[data-testid="stSidebarHeader"] {
    padding: 0.5rem 0.8rem 0 0.8rem !important;
    min-height: unset !important;
    height: auto !important;
    display: flex !important;
    align-items: center !important;
}

section[data-testid="stSidebar"] div[data-testid="stSidebarContent"] {
    padding-top: 0.4rem !important;
    padding-left: 0.85rem !important;
    padding-right: 0.85rem !important;
    padding-bottom: 2rem !important;
}

section[data-testid="stSidebar"] .block-container {
    padding-top: 0.25rem !important;
    padding-bottom: 2rem !important;
}

/* Sidebar Brand Header */
.sidebar-brand {
    display: flex;
    flex-direction: column;
    gap: 3px;
    margin: 0 0 1.1rem 0 !important;
    padding: 0.85rem 1rem;
    border-radius: 12px;
    transition: all 0.2s ease;
}

.sidebar-brand-title {
    font-size: 1.05rem;
    font-weight: 700;
    letter-spacing: -0.01em;
    display: flex;
    align-items: center;
    gap: 6px;
}

.sidebar-brand-sub {
    font-size: 0.76rem;
    font-weight: 500;
    letter-spacing: 0.01em;
}

/* Sidebar Section Headers */
.sidebar-section-label {
    font-size: 0.72rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    margin-top: 1.25rem !important;
    margin-bottom: 0.45rem !important;
    padding-left: 2px;
}

/* 3-Dots Action Popover Button in Sidebar */
[data-testid="stSidebar"] div[data-testid="stPopover"],
[data-testid="stSidebar"] [data-testid="stPopover"] {
    width: 100% !important;
}

div[data-testid="stPopoverBody"] {
    border-radius: 12px !important;
    padding: 14px !important;
    max-width: 280px !important;
}

/* Chat Messages Layout */
[data-testid="stChatMessage"] {
    background: transparent !important;
    padding: 0.65rem 0 !important;
    border: none !important;
    display: flex !important;
    gap: 0.85rem !important;
    align-items: flex-start !important;
    width: 100% !important;
}

/* User Message Layout - Right Aligned with Row-Reverse */
div[data-testid="stChatMessage"]:has(.user-msg-bubble),
div[data-testid="stChatMessage"][aria-label*="user"],
div[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]),
div[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) {
    flex-direction: row-reverse !important;
    justify-content: flex-start !important;
    align-self: flex-end !important;
    margin-left: auto !important;
    margin-right: 0 !important;
    max-width: 82% !important;
    width: auto !important;
    gap: 0.75rem !important;
}

/* User Message Streamlit Inner Container */
div[data-testid="stChatMessage"]:has(.user-msg-bubble) [data-testid="stChatMessageContent"],
div[data-testid="stChatMessage"][aria-label*="user"] [data-testid="stChatMessageContent"],
div[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"],
div[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) [data-testid="stChatMessageContent"] {
    background: transparent !important;
    padding: 0 !important;
    border: none !important;
    box-shadow: none !important;
    display: flex !important;
    justify-content: flex-end !important;
    width: 100% !important;
}

/* Assistant Message Layout - Left Aligned */
div[data-testid="stChatMessage"]:has(.assistant-msg-bubble),
div[data-testid="stChatMessage"]:has(.clinical-card),
div[data-testid="stChatMessage"]:has(.assistant-chat-card),
div[data-testid="stChatMessage"][aria-label*="assistant"],
div[data-testid="stChatMessage"]:not(:has(.user-msg-bubble)):not([aria-label*="user"]) {
    flex-direction: row !important;
    justify-content: flex-start !important;
    align-self: flex-start !important;
    margin-left: 0 !important;
    margin-right: auto !important;
    max-width: 100% !important;
    width: 100% !important;
    gap: 0.85rem !important;
}

/* Assistant Message Streamlit Inner Container */
div[data-testid="stChatMessage"]:has(.assistant-msg-bubble) [data-testid="stChatMessageContent"],
div[data-testid="stChatMessage"]:has(.clinical-card) [data-testid="stChatMessageContent"],
div[data-testid="stChatMessage"]:has(.assistant-chat-card) [data-testid="stChatMessageContent"],
div[data-testid="stChatMessage"][aria-label*="assistant"] [data-testid="stChatMessageContent"],
div[data-testid="stChatMessage"]:not(:has(.user-msg-bubble)):not([aria-label*="user"]) [data-testid="stChatMessageContent"] {
    background: transparent !important;
    padding: 0 !important;
    border: none !important;
    box-shadow: none !important;
    width: 100% !important;
    flex: 1 1 auto !important;
}

/* Chat Avatars Base Styling */
[data-testid="stChatMessageAvatarCustom"],
[data-testid="stChatMessageAvatar"],
div[data-testid="stChatMessageAvatarCustom"],
div[data-testid="stChatMessageAvatar"] {
    width: 36px !important;
    min-width: 36px !important;
    height: 36px !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    border-radius: 50% !important;
    font-size: 1.15rem !important;
    margin-top: 2px !important;
    box-shadow: 0 2px 6px rgba(0, 0, 0, 0.12) !important;
    flex-shrink: 0 !important;
}

/* Centered Header / Welcome Hero */
.chat-hero-container {
    text-align: center;
    padding: 1.8rem 1rem 2rem 1rem;
    margin-bottom: 1.5rem;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 0.5rem;
}

.chat-hero-badge {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 12px;
    border-radius: 20px;
    font-size: 0.76rem;
    font-weight: 600;
    letter-spacing: 0.02em;
    margin-bottom: 0.4rem;
}

.chat-hero-badge-dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background-color: #10b981;
    box-shadow: 0 0 6px rgba(16, 185, 129, 0.4);
}

.chat-hero-title {
    font-size: 1.55rem;
    font-weight: 700;
    letter-spacing: -0.02em;
    line-height: 1.3;
}

.chat-hero-subtitle {
    font-size: 0.92rem;
    max-width: 580px;
    line-height: 1.55;
}

/* Chat Input Bottom Dock */
div[data-testid="stBottom"],
div[data-testid="stBottom"] > div,
div[data-testid="stBottomBlockContainer"] {
    background: transparent !important;
    padding-bottom: 0.75rem !important;
}

/* Previous-Style Sleek Chat Input Composer Container */
[data-testid="stChatInput"] {
    max-width: 820px !important;
    margin-left: auto !important;
    margin-right: auto !important;
    border-radius: 14px !important;
    transition: all 0.2s ease !important;
}

[data-testid="stChatInput"] > div,
[data-testid="stChatInput"] div[data-baseweb="base-input"],
[data-testid="stChatInput"] div[data-baseweb="textarea"] {
    border-radius: 14px !important;
}

[data-testid="stChatInput"] textarea {
    font-size: 0.95rem !important;
    line-height: 1.5 !important;
    padding: 0.75rem 1.1rem !important;
}

/* Send Button */
[data-testid="stChatInput"] button {
    border-radius: 8px !important;
    width: 32px !important;
    height: 32px !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    margin-right: 6px !important;
    transition: all 0.15s ease !important;
}

/* Disclaimer Footer */
.chat-footer-disclaimer {
    text-align: center;
    font-size: 0.74rem;
    margin-top: 0.75rem;
    letter-spacing: 0.01em;
    opacity: 0.7;
}

/* Custom Minimal Scrollbars */
::-webkit-scrollbar {
    width: 5px;
    height: 5px;
}
::-webkit-scrollbar-track {
    background: transparent;
}
"""

if st.session_state.theme_mode == "Light":
    THEME_CSS = """
    /* ====================================================================
       LIGHT THEME — Healthcare-Friendly Soft & Clean White Interface
       ==================================================================== */
    .stApp, [data-testid="stAppViewContainer"], .main, html, body {
        background-color: #FAFBFC !important;
        background: #FAFBFC !important;
        color: #0F172A !important;
    }

    ::-webkit-scrollbar-thumb { background: #E2E8F0; border-radius: 4px; }
    ::-webkit-scrollbar-thumb:hover { background: #CBD5E1; }
    
    /* Fixed Bottom Dock in Warm Off-White Fade */
    div[data-testid="stBottom"],
    div[data-testid="stBottom"] > div,
    div[data-testid="stBottomBlockContainer"] {
        background: linear-gradient(180deg, rgba(250, 251, 252, 0) 0%, #FAFBFC 35%, #FAFBFC 100%) !important;
    }
    
    /* Typography & Headers */
    p, span, div, label, h1, h2, h3, h4, h5, h6,
    div[data-testid="stMarkdownContainer"] > p,
    [data-testid="stChatMessageContent"] p,
    [data-testid="stChatMessageContent"] span {
        color: #0F172A !important;
    }
    
    .chat-hero-title { color: #0F172A !important; }
    .chat-hero-subtitle { color: #64748B !important; }
    .chat-hero-badge {
        background: #F0FDF4 !important;
        color: #15803D !important;
        border: 1px solid #DCFCE7 !important;
        box-shadow: 0 1px 2px rgba(16, 185, 129, 0.06) !important;
    }
    
    .chat-footer-disclaimer { color: #94A3B8 !important; }
    
    /* Light Sidebar Layout */
    section[data-testid="stSidebar"],
    [data-testid="stSidebar"],
    [data-testid="stSidebar"] div[data-testid="stSidebarContent"],
    [data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {
        background-color: #F8FAFC !important;
        background: #F8FAFC !important;
        border-right: 1px solid #E5E7EB !important;
        color: #0F172A !important;
    }
    
    .sidebar-brand {
        background: #FFFFFF !important;
        border: 1px solid #E5E7EB !important;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.03) !important;
    }
    .sidebar-brand-title { color: #0F172A !important; }
    .sidebar-brand-sub { color: #64748B !important; }
    .sidebar-section-label { color: #64748B !important; }
    
    /* Primary Buttons (Reserved Clinical Blue for Key Actions) */
    button[kind="primary"],
    button[data-testid*="primary"],
    button[data-testid*="baseButton-primary"],
    button[data-testid*="stBaseButton-primary"],
    .stButton > button[kind="primary"],
    div[data-testid="stButton"] > button[kind="primary"],
    div[data-testid="stButton"] > button[data-testid*="primary"],
    [data-testid="stSidebar"] button[data-testid*="primary"],
    [data-testid="stSidebar"] button[kind="primary"] {
        background: linear-gradient(135deg, #0284C7 0%, #0EA5E9 100%) !important;
        background-color: #0EA5E9 !important;
        color: #FFFFFF !important;
        border: 1px solid #0284C7 !important;
        border-radius: 10px !important;
        box-shadow: 0 2px 6px rgba(14, 165, 233, 0.22) !important;
        font-weight: 600 !important;
    }
    button[kind="primary"] *,
    button[data-testid*="primary"] * {
        color: #FFFFFF !important;
    }
    button[kind="primary"]:hover,
    button[data-testid*="primary"]:hover {
        background: linear-gradient(135deg, #0369A1 0%, #0284C7 100%) !important;
        box-shadow: 0 4px 12px rgba(14, 165, 233, 0.32) !important;
        transform: translateY(-1px) !important;
    }

    /* Secondary Sidebar Buttons (Pure White with Light Gray Border) */
    [data-testid="stSidebar"] button:not([kind="primary"]):not([data-testid*="primary"]),
    [data-testid="stSidebar"] button[kind="secondary"],
    [data-testid="stSidebar"] button[data-testid*="secondary"],
    .stButton > button[kind="secondary"] {
        background-color: #FFFFFF !important;
        background: #FFFFFF !important;
        color: #334155 !important;
        border: 1px solid #E5E7EB !important;
        border-radius: 10px !important;
        border-left: 3px solid transparent !important;
        box-shadow: 0 1px 2px rgba(0, 0, 0, 0.02) !important;
        font-weight: 500 !important;
        font-size: 0.86rem !important;
    }
    [data-testid="stSidebar"] button:not([kind="primary"]):hover,
    [data-testid="stSidebar"] button[kind="secondary"]:hover {
        background-color: #F8FAFC !important;
        color: #0F172A !important;
        border-color: #CBD5E1 !important;
        border-left: 3px solid #0EA5E9 !important;
    }

    /* Number Inputs in Light Mode */
    [data-testid="stSidebar"] [data-testid="stNumberInput"] label p {
        color: #64748B !important;
        font-weight: 600 !important;
        font-size: 0.78rem !important;
    }
    [data-testid="stSidebar"] [data-testid="stNumberInput"] input,
    [data-testid="stSidebar"] div[data-baseweb="input"] {
        background-color: #FFFFFF !important;
        color: #0F172A !important;
        border: 1px solid #E5E7EB !important;
        border-radius: 8px !important;
    }
    [data-testid="stSidebar"] [data-testid*="stNumberInputStep"] {
        background-color: #FFFFFF !important;
        color: #475569 !important;
        border: 1px solid #E5E7EB !important;
    }
    [data-testid="stSidebar"] [data-testid*="stNumberInputStep"]:hover {
        background-color: #F8FAFC !important;
        color: #0F172A !important;
    }
    
    /* Sidebar Collapse/Expand Toggle Buttons in Light Mode */
    [data-testid="collapsedControl"],
    [data-testid="stSidebarCollapsedControl"],
    button[data-testid="stSidebarCollapseButton"],
    [data-testid="stSidebarCollapseButton"] {
        background-color: #FFFFFF !important;
        color: #0F172A !important;
        border: 1px solid #E5E7EB !important;
        border-radius: 8px !important;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05) !important;
    }
    [data-testid="collapsedControl"] svg,
    [data-testid="stSidebarCollapsedControl"] svg,
    button[data-testid="stSidebarCollapseButton"] svg {
        fill: #0F172A !important;
        stroke: #0F172A !important;
        color: #0F172A !important;
    }
    [data-testid="collapsedControl"]:hover,
    [data-testid="stSidebarCollapsedControl"]:hover,
    button[data-testid="stSidebarCollapseButton"]:hover {
        background-color: #F8FAFC !important;
        border-color: #0EA5E9 !important;
    }
    
    /* Popover Body in Light Mode */
    div[data-testid="stPopoverBody"] {
        background-color: #FFFFFF !important;
        color: #0F172A !important;
        border: 1px solid #E5E7EB !important;
        box-shadow: 0 10px 25px rgba(0, 0, 0, 0.06) !important;
    }
    
    /* Theme Radio Switcher */
    [data-testid="stSidebar"] div[data-testid="stRadio"] {
        background: #FFFFFF !important;
        padding: 4px 8px;
        border-radius: 10px;
        border: 1px solid #E5E7EB !important;
        box-shadow: 0 1px 2px rgba(0, 0, 0, 0.02);
    }
    
    /* Profile Card */
    .profile-card {
        background: #FFFFFF !important;
        border: 1px solid #E5E7EB !important;
        border-radius: 12px;
        padding: 0.75rem 0.9rem;
        display: flex;
        align-items: center;
        gap: 10px;
        margin-top: 1.5rem;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.03);
    }
    .profile-name { color: #0F172A !important; font-size: 0.84rem; font-weight: 700; }
    .profile-role { color: #64748B !important; font-size: 0.74rem; }
    
    /* User Message Bubble in Light Mode (Sleek Ocean Blue Gradient Pill on Right) */
    .user-msg-bubble {
        background: linear-gradient(135deg, #0284C7 0%, #0369A1 100%) !important;
        color: #FFFFFF !important;
        padding: 0.85rem 1.25rem !important;
        border-radius: 18px 18px 4px 18px !important;
        font-size: 0.94rem !important;
        font-weight: 500 !important;
        line-height: 1.55 !important;
        box-shadow: 0 4px 14px rgba(2, 132, 199, 0.22) !important;
        word-break: break-word !important;
        max-width: 100% !important;
        text-align: left !important;
        display: inline-block !important;
    }
    .user-msg-bubble p, .user-msg-bubble span {
        color: #FFFFFF !important;
        margin: 0 !important;
    }
    .user-msg-bubble code {
        background: rgba(255, 255, 255, 0.22) !important;
        color: #FFFFFF !important;
        border: 1px solid rgba(255, 255, 255, 0.35) !important;
    }

    /* User Avatar in Light Mode */
    div[data-testid="stChatMessage"]:has(.user-msg-bubble) [data-testid="stChatMessageAvatarCustom"],
    div[data-testid="stChatMessage"]:has(.user-msg-bubble) [data-testid="stChatMessageAvatar"],
    div[data-testid="stChatMessage"][aria-label*="user"] [data-testid="stChatMessageAvatarCustom"],
    div[data-testid="stChatMessage"][aria-label*="user"] [data-testid="stChatMessageAvatar"] {
        background: linear-gradient(135deg, #0284C7 0%, #0369A1 100%) !important;
        border: 2px solid #38BDF8 !important;
        box-shadow: 0 2px 8px rgba(2, 132, 199, 0.28) !important;
        order: 2 !important;
    }

    /* Assistant Avatar in Light Mode */
    div[data-testid="stChatMessage"]:has(.assistant-msg-bubble) [data-testid="stChatMessageAvatarCustom"],
    div[data-testid="stChatMessage"]:has(.assistant-msg-bubble) [data-testid="stChatMessageAvatar"],
    div[data-testid="stChatMessage"]:has(.clinical-card) [data-testid="stChatMessageAvatarCustom"],
    div[data-testid="stChatMessage"]:has(.clinical-card) [data-testid="stChatMessageAvatar"],
    div[data-testid="stChatMessage"]:has(.assistant-chat-card) [data-testid="stChatMessageAvatarCustom"],
    div[data-testid="stChatMessage"]:has(.assistant-chat-card) [data-testid="stChatMessageAvatar"],
    div[data-testid="stChatMessage"][aria-label*="assistant"] [data-testid="stChatMessageAvatarCustom"],
    div[data-testid="stChatMessage"][aria-label*="assistant"] [data-testid="stChatMessageAvatar"],
    div[data-testid="stChatMessage"]:not(:has(.user-msg-bubble)):not([aria-label*="user"]) [data-testid="stChatMessageAvatarCustom"],
    div[data-testid="stChatMessage"]:not(:has(.user-msg-bubble)):not([aria-label*="user"]) [data-testid="stChatMessageAvatar"] {
        background: #FDF2F8 !important;
        border: 1.5px solid #F472B6 !important;
        box-shadow: 0 2px 8px rgba(244, 114, 182, 0.22) !important;
        order: 1 !important;
    }

    /* Assistant Conversational Card in Light Mode */
    .assistant-chat-card {
        background: #FFFFFF !important;
        border: 1px solid #E2E8F0 !important;
        border-radius: 14px !important;
        padding: 14px 18px !important;
        color: #1E293B !important;
        box-shadow: 0 2px 10px rgba(0, 0, 0, 0.04) !important;
        line-height: 1.62 !important;
        font-size: 0.94rem !important;
        width: 100% !important;
    }
    .assistant-chat-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 8px;
        padding-bottom: 6px;
        border-bottom: 1px solid #F1F5F9;
    }
    .assistant-tag {
        font-size: 0.82rem;
        font-weight: 700;
        color: #DB2777;
        display: inline-flex;
        align-items: center;
        gap: 5px;
    }
    .assistant-chat-body {
        color: #1E293B !important;
        font-size: 0.94rem !important;
        line-height: 1.62 !important;
    }
    
    /* ====================================================================
       MESSAGE INPUT BOX IN LIGHT MODE (Pure White + Subtle Gray Border)
       ==================================================================== */
    [data-testid="stChatInput"],
    [data-testid="stChatInput"] > div,
    [data-testid="stChatInput"] div[data-baseweb="base-input"],
    [data-testid="stChatInput"] div[data-baseweb="textarea"] {
        background-color: #FFFFFF !important;
        background: #FFFFFF !important;
        border: 1px solid #E5E7EB !important;
        box-shadow: 0 2px 10px rgba(0, 0, 0, 0.04) !important;
    }
    [data-testid="stChatInput"]:focus-within,
    [data-testid="stChatInput"] > div:focus-within {
        border-color: #0EA5E9 !important;
        box-shadow: 0 2px 14px rgba(14, 165, 233, 0.16) !important;
    }
    [data-testid="stChatInput"] textarea {
        color: #0F172A !important;
        -webkit-text-fill-color: #0F172A !important;
        background-color: transparent !important;
        background: transparent !important;
    }
    [data-testid="stChatInput"] textarea::placeholder {
        color: #94A3B8 !important;
        -webkit-text-fill-color: #94A3B8 !important;
    }
    [data-testid="stChatInput"] button {
        background-color: #0EA5E9 !important;
        background: #0EA5E9 !important;
        color: #FFFFFF !important;
    }
    [data-testid="stChatInput"] button svg {
        fill: #FFFFFF !important;
        stroke: #FFFFFF !important;
    }
    
    /* Clinical Card & Healthcare Decision Support System */
    .clinical-card {
        background: #FFFFFF !important;
        border: 1px solid #E2E8F0 !important;
        border-radius: 14px;
        padding: 18px 20px;
        color: #1E293B !important;
        box-shadow: 0 2px 10px rgba(0, 0, 0, 0.04) !important;
        margin-bottom: 8px;
    }
    .clinical-card-urgent {
        border-left: 5px solid #EF4444 !important;
        background: linear-gradient(180deg, #FFF5F5 0%, #FFFFFF 14%) !important;
    }
    .clinical-card-caution {
        border-left: 5px solid #F59E0B !important;
        background: linear-gradient(180deg, #FFFDF5 0%, #FFFFFF 14%) !important;
    }
    .clinical-card-routine {
        border-left: 5px solid #10B981 !important;
        background: linear-gradient(180deg, #F0FDF4 0%, #FFFFFF 14%) !important;
    }
    
    .status-pill {
        font-size: 0.76rem;
        font-weight: 700;
        padding: 3px 10px;
        border-radius: 12px;
        display: inline-flex;
        align-items: center;
        gap: 4px;
    }
    .status-pill-urgent {
        background: #FEE2E2 !important;
        color: #B91C1C !important;
        border: 1px solid #FCA5A5 !important;
    }
    .status-pill-caution {
        background: #FEF3C7 !important;
        color: #B45309 !important;
        border: 1px solid #FCD34D !important;
    }
    .status-pill-routine {
        background: #DCFCE7 !important;
        color: #15803D !important;
        border: 1px solid #86EFAC !important;
    }
    
    .urgent-action-box {
        background: #FEF2F2 !important;
        border: 1.5px solid #F87171 !important;
        color: #991B1B !important;
        border-radius: 10px;
        padding: 12px 14px;
        margin-bottom: 12px;
        box-shadow: 0 2px 6px rgba(239,68,68,0.08) !important;
    }
    .urgent-action-title {
        font-size: 0.94rem;
        font-weight: 800;
        color: #DC2626 !important;
        margin-bottom: 6px;
        display: flex;
        align-items: center;
        gap: 6px;
    }
    .urgent-action-box strong { color: #7F1D1D !important; }
    
    .clinical-summary-box {
        font-size: 0.91rem;
        line-height: 1.6;
        margin-bottom: 12px;
        color: #334155 !important;
    }
    .clinical-summary-box strong { color: #0F172A !important; }
    
    .clinical-section {
        margin-bottom: 12px;
    }
    .clinical-section-title {
        font-size: 0.88rem;
        font-weight: 700;
        margin-bottom: 6px;
        display: flex;
        align-items: center;
        gap: 6px;
    }
    .clinical-bullets {
        margin: 0 0 10px 0;
        padding-left: 20px;
        font-size: 0.88rem;
        line-height: 1.55;
    }
    .clinical-bullets strong { color: #0F172A !important; }
    
    .clinical-source-footer {
        border-top: 1px solid #E2E8F0;
        padding-top: 10px;
        margin-top: 12px;
        font-size: 0.80rem;
        opacity: 0.85;
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 8px;
    }
    .guideline-link { color: #0284C7 !important; text-decoration: none; font-weight: 600; }
    .guideline-link:hover { text-decoration: underline; }
    
    .guideline-card {
        background: #FFFFFF !important;
        border: 1px solid #E5E7EB !important;
        border-left: 4px solid #0EA5E9 !important;
        border-radius: 14px;
        padding: 18px 20px;
        color: #1E293B !important;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.03) !important;
    }
    .guideline-card strong { color: #0F172A !important; }
    
    .emergency-alert-banner {
        background: #FEF2F2 !important;
        border: 1px solid #FECACA !important;
        color: #991B1B !important;
        padding: 10px 14px;
        border-radius: 10px;
        margin-bottom: 12px;
        font-weight: 600;
        font-size: 0.9rem;
    }
    
    code {
        background: #F0F9FF !important;
        color: #0369A1 !important;
        border: 1px solid #BAE6FD !important;
        padding: 2px 7px !important;
        border-radius: 6px !important;
        font-weight: 600 !important;
        font-size: 0.86rem !important;
    }
    
    .badge-tag {
        background: #F8FAFC !important;
        color: #475569 !important;
        border: 1px solid #E5E7EB !important;
        padding: 3px 10px;
        border-radius: 12px;
        font-size: 0.78rem;
        font-weight: 600;
    }
    """
else:
    THEME_CSS = """
    /* ====================================================================
       DARK THEME
       ==================================================================== */
    .stApp, [data-testid="stAppViewContainer"], .main, html, body {
        background-color: #111114 !important;
        background: #111114 !important;
        color: #f4f4f6 !important;
    }

    ::-webkit-scrollbar-thumb { background: #27272a; border-radius: 4px; }
    ::-webkit-scrollbar-thumb:hover { background: #3f3f46; }
    
    /* Fixed Bottom Dock in Deep Slate */
    div[data-testid="stBottom"],
    div[data-testid="stBottom"] > div,
    div[data-testid="stBottomBlockContainer"] {
        background: linear-gradient(180deg, rgba(17,17,20,0) 0%, #111114 30%, #111114 100%) !important;
    }
    
    /* Typography & Headers */
    p, span, div, label, h1, h2, h3, h4, h5, h6,
    div[data-testid="stMarkdownContainer"] > p,
    [data-testid="stChatMessageContent"] p,
    [data-testid="stChatMessageContent"] span {
        color: #f4f4f6 !important;
    }
    
    .chat-hero-title { color: #ffffff !important; }
    .chat-hero-subtitle { color: #a1a1aa !important; }
    .chat-hero-badge {
        background: rgba(16, 185, 129, 0.12) !important;
        color: #34d399 !important;
        border: 1px solid rgba(16, 185, 129, 0.25) !important;
    }
    
    .chat-footer-disclaimer { color: #71717a !important; }
    
    /* Refined Dark Sidebar Layout */
    section[data-testid="stSidebar"],
    [data-testid="stSidebar"],
    [data-testid="stSidebar"] div[data-testid="stSidebarContent"],
    [data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {
        background-color: #17171a !important;
        background: #17171a !important;
        border-right: 1px solid rgba(255, 255, 255, 0.07) !important;
        color: #f4f4f6 !important;
    }
    
    .sidebar-brand {
        background: #1e1e22;
        border: 1px solid rgba(255, 255, 255, 0.08);
    }
    .sidebar-brand-title { color: #ffffff !important; }
    .sidebar-brand-sub { color: #a1a1aa !important; }
    .sidebar-section-label { color: #71717a !important; }
    
    /* Primary Buttons */
    button[kind="primary"],
    button[data-testid*="primary"],
    button[data-testid*="baseButton-primary"],
    button[data-testid*="stBaseButton-primary"],
    .stButton > button[kind="primary"],
    div[data-testid="stButton"] > button[kind="primary"],
    div[data-testid="stButton"] > button[data-testid*="primary"],
    [data-testid="stSidebar"] button[data-testid*="primary"],
    [data-testid="stSidebar"] button[kind="primary"] {
        background: linear-gradient(135deg, #0284c7 0%, #0ea5e9 100%) !important;
        background-color: #0ea5e9 !important;
        color: #ffffff !important;
        border: 1px solid rgba(255, 255, 255, 0.15) !important;
        border-radius: 10px !important;
        box-shadow: 0 2px 8px rgba(14, 165, 233, 0.3) !important;
        font-weight: 600 !important;
    }
    button[kind="primary"] *,
    button[data-testid*="primary"] * {
        color: #ffffff !important;
    }
    button[kind="primary"]:hover,
    button[data-testid*="primary"]:hover {
        background: linear-gradient(135deg, #0369a1 0%, #0284c7 100%) !important;
        box-shadow: 0 4px 14px rgba(14, 165, 233, 0.45) !important;
        transform: translateY(-1px) !important;
    }

    /* Secondary Sidebar Buttons */
    [data-testid="stSidebar"] button:not([kind="primary"]):not([data-testid*="primary"]),
    [data-testid="stSidebar"] button[kind="secondary"],
    [data-testid="stSidebar"] button[data-testid*="secondary"],
    .stButton > button[kind="secondary"] {
        background-color: #1f1f23 !important;
        background: #1f1f23 !important;
        color: #d4d4d8 !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        border-radius: 10px !important;
        border-left: 3px solid transparent !important;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.2) !important;
        font-weight: 500 !important;
        font-size: 0.86rem !important;
    }
    [data-testid="stSidebar"] button:not([kind="primary"]):hover,
    [data-testid="stSidebar"] button[kind="secondary"]:hover {
        background-color: #27272b !important;
        color: #ffffff !important;
        border-color: rgba(255, 255, 255, 0.16) !important;
        border-left: 3px solid #38bdf8 !important;
    }

    /* Number Inputs in Dark Mode */
    [data-testid="stSidebar"] [data-testid="stNumberInput"] label p {
        color: #a1a1aa !important;
        font-weight: 600 !important;
        font-size: 0.78rem !important;
    }
    [data-testid="stSidebar"] [data-testid="stNumberInput"] input,
    [data-testid="stSidebar"] div[data-baseweb="input"] {
        background-color: #1e1e22 !important;
        color: #f4f4f6 !important;
        border: 1px solid rgba(255, 255, 255, 0.1) !important;
        border-radius: 8px !important;
    }
    [data-testid="stSidebar"] [data-testid*="stNumberInputStep"] {
        background-color: #1e1e22 !important;
        color: #a1a1aa !important;
        border: 1px solid rgba(255, 255, 255, 0.1) !important;
    }
    [data-testid="stSidebar"] [data-testid*="stNumberInputStep"]:hover {
        background-color: #27272b !important;
        color: #ffffff !important;
    }
    [data-testid="stSidebar"] [data-testid*="stNumberInputStep"] svg {
        fill: #a1a1aa !important;
    }
    [data-testid="stSidebar"] [data-testid*="stNumberInputStep"]:hover svg {
        fill: #ffffff !important;
    }
    
    /* Sidebar Collapse/Expand Toggle Buttons in Dark Mode */
    [data-testid="collapsedControl"],
    [data-testid="stSidebarCollapsedControl"],
    button[data-testid="stSidebarCollapseButton"],
    [data-testid="stSidebarCollapseButton"] {
        background-color: #1E1E22 !important;
        color: #F4F4F6 !important;
        border: 1px solid rgba(255, 255, 255, 0.12) !important;
        border-radius: 8px !important;
        box-shadow: 0 2px 10px rgba(0, 0, 0, 0.4) !important;
    }
    [data-testid="collapsedControl"] svg,
    [data-testid="stSidebarCollapsedControl"] svg,
    button[data-testid="stSidebarCollapseButton"] svg {
        fill: #F4F4F6 !important;
        stroke: #F4F4F6 !important;
        color: #F4F4F6 !important;
    }
    [data-testid="collapsedControl"]:hover,
    [data-testid="stSidebarCollapsedControl"]:hover,
    button[data-testid="stSidebarCollapseButton"]:hover {
        background-color: #27272B !important;
        border-color: #38BDF8 !important;
    }
    
    /* Popover Body in Dark Mode */
    div[data-testid="stPopoverBody"] {
        background-color: #1e1e22 !important;
        color: #f4f4f6 !important;
        border: 1px solid rgba(255, 255, 255, 0.12) !important;
        box-shadow: 0 12px 36px rgba(0, 0, 0, 0.6) !important;
    }
    div[data-testid="stPopoverBody"] input {
        background-color: #17171a !important;
        color: #ffffff !important;
        border: 1px solid rgba(255, 255, 255, 0.12) !important;
    }
    
    /* Theme Radio Switcher */
    [data-testid="stSidebar"] div[data-testid="stRadio"] {
        background: #1e1e22 !important;
        padding: 4px 8px;
        border-radius: 10px;
        border: 1px solid rgba(255, 255, 255, 0.08);
    }
    [data-testid="stSidebar"] div[data-testid="stRadio"] label span {
        color: #d4d4d8 !important;
        font-weight: 500 !important;
        font-size: 0.84rem !important;
    }
    
    /* Profile Card */
    .profile-card {
        background: #1e1e22 !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        border-radius: 12px;
        padding: 0.75rem 0.9rem;
        display: flex;
        align-items: center;
        gap: 10px;
        margin-top: 1.5rem;
    }
    .profile-name { color: #f4f4f6 !important; font-size: 0.84rem; font-weight: 700; }
    .profile-role { color: #a1a1aa !important; font-size: 0.74rem; }
    
    /* User Message Bubble in Dark Mode (Vibrant Cyan-Blue Pill on Right) */
    .user-msg-bubble {
        background: linear-gradient(135deg, #0284C7 0%, #0369A1 100%) !important;
        color: #FFFFFF !important;
        padding: 0.85rem 1.25rem !important;
        border-radius: 18px 18px 4px 18px !important;
        font-size: 0.94rem !important;
        font-weight: 500 !important;
        line-height: 1.55 !important;
        box-shadow: 0 4px 16px rgba(2, 132, 199, 0.3) !important;
        border: 1px solid rgba(56, 189, 248, 0.35) !important;
        word-break: break-word !important;
        max-width: 100% !important;
        text-align: left !important;
        display: inline-block !important;
    }
    .user-msg-bubble p, .user-msg-bubble span {
        color: #FFFFFF !important;
        margin: 0 !important;
    }
    .user-msg-bubble code {
        background: rgba(255, 255, 255, 0.2) !important;
        color: #FFFFFF !important;
        border: 1px solid rgba(255, 255, 255, 0.35) !important;
    }

    /* User Avatar in Dark Mode */
    div[data-testid="stChatMessage"]:has(.user-msg-bubble) [data-testid="stChatMessageAvatarCustom"],
    div[data-testid="stChatMessage"]:has(.user-msg-bubble) [data-testid="stChatMessageAvatar"],
    div[data-testid="stChatMessage"][aria-label*="user"] [data-testid="stChatMessageAvatarCustom"],
    div[data-testid="stChatMessage"][aria-label*="user"] [data-testid="stChatMessageAvatar"] {
        background: linear-gradient(135deg, #0284C7 0%, #0369A1 100%) !important;
        border: 2px solid #38BDF8 !important;
        box-shadow: 0 2px 8px rgba(2, 132, 199, 0.4) !important;
        order: 2 !important;
    }

    /* Assistant Avatar in Dark Mode */
    div[data-testid="stChatMessage"]:has(.assistant-msg-bubble) [data-testid="stChatMessageAvatarCustom"],
    div[data-testid="stChatMessage"]:has(.assistant-msg-bubble) [data-testid="stChatMessageAvatar"],
    div[data-testid="stChatMessage"]:has(.clinical-card) [data-testid="stChatMessageAvatarCustom"],
    div[data-testid="stChatMessage"]:has(.clinical-card) [data-testid="stChatMessageAvatar"],
    div[data-testid="stChatMessage"]:has(.assistant-chat-card) [data-testid="stChatMessageAvatarCustom"],
    div[data-testid="stChatMessage"]:has(.assistant-chat-card) [data-testid="stChatMessageAvatar"],
    div[data-testid="stChatMessage"][aria-label*="assistant"] [data-testid="stChatMessageAvatarCustom"],
    div[data-testid="stChatMessage"][aria-label*="assistant"] [data-testid="stChatMessageAvatar"],
    div[data-testid="stChatMessage"]:not(:has(.user-msg-bubble)):not([aria-label*="user"]) [data-testid="stChatMessageAvatarCustom"],
    div[data-testid="stChatMessage"]:not(:has(.user-msg-bubble)):not([aria-label*="user"]) [data-testid="stChatMessageAvatar"] {
        background: linear-gradient(135deg, rgba(219, 39, 119, 0.25) 0%, rgba(14, 165, 233, 0.15) 100%) !important;
        border: 1.5px solid rgba(244, 114, 182, 0.45) !important;
        box-shadow: 0 2px 8px rgba(244, 114, 182, 0.3) !important;
        order: 1 !important;
    }

    /* Assistant Conversational Card in Dark Mode */
    .assistant-chat-card {
        background: #18181B !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        border-radius: 14px !important;
        padding: 14px 18px !important;
        color: #F4F4F6 !important;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.35) !important;
        line-height: 1.62 !important;
        font-size: 0.94rem !important;
        width: 100% !important;
    }
    .assistant-chat-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 8px;
        padding-bottom: 6px;
        border-bottom: 1px solid rgba(255, 255, 255, 0.07);
    }
    .assistant-tag {
        font-size: 0.82rem;
        font-weight: 700;
        color: #F472B6;
        display: inline-flex;
        align-items: center;
        gap: 5px;
    }
    .assistant-chat-body {
        color: #F4F4F6 !important;
        font-size: 0.94rem !important;
        line-height: 1.62 !important;
    }
    
    /* ====================================================================
       MESSAGE INPUT BOX IN DARK MODE
       ==================================================================== */
    [data-testid="stChatInput"],
    [data-testid="stChatInput"] > div,
    [data-testid="stChatInput"] div[data-baseweb="base-input"],
    [data-testid="stChatInput"] div[data-baseweb="textarea"] {
        background-color: #222225 !important;
        background: #222225 !important;
        border: 1px solid rgba(255, 255, 255, 0.12) !important;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.35) !important;
    }
    [data-testid="stChatInput"]:focus-within,
    [data-testid="stChatInput"] > div:focus-within {
        border-color: #38bdf8 !important;
        box-shadow: 0 4px 24px rgba(56, 189, 248, 0.2) !important;
    }
    [data-testid="stChatInput"] textarea {
        color: #f4f4f6 !important;
        -webkit-text-fill-color: #f4f4f6 !important;
        background-color: transparent !important;
        background: transparent !important;
    }
    [data-testid="stChatInput"] textarea::placeholder {
        color: #71717a !important;
        -webkit-text-fill-color: #71717a !important;
    }
    [data-testid="stChatInput"] button {
        background-color: #0ea5e9 !important;
        background: #0ea5e9 !important;
        color: #ffffff !important;
    }
    [data-testid="stChatInput"] button svg {
        fill: #ffffff !important;
        stroke: #ffffff !important;
    }
    
    /* Inline Code & Badges in Dark Mode */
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
        background: rgba(255, 255, 255, 0.07) !important;
        color: #a1a1aa !important;
        border: 1px solid rgba(255, 255, 255, 0.1) !important;
        padding: 3px 10px;
        border-radius: 12px;
        font-size: 0.78rem;
        font-weight: 600;
    }
    
    /* Clinical Assessment & Guidance Cards in Dark Mode */
    .clinical-card {
        background: #18181b !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        border-radius: 14px;
        padding: 18px 20px;
        color: #f4f4f6 !important;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.35) !important;
        margin-bottom: 8px;
    }
    .clinical-card-urgent {
        border-left: 5px solid #ef4444 !important;
        background: linear-gradient(180deg, rgba(239, 68, 68, 0.1) 0%, #18181b 16%) !important;
    }
    .clinical-card-caution {
        border-left: 5px solid #f59e0b !important;
        background: linear-gradient(180deg, rgba(245, 158, 11, 0.1) 0%, #18181b 16%) !important;
    }
    .clinical-card-routine {
        border-left: 5px solid #10b981 !important;
        background: linear-gradient(180deg, rgba(16, 185, 129, 0.1) 0%, #18181b 16%) !important;
    }
    
    .status-pill {
        font-size: 0.76rem;
        font-weight: 700;
        padding: 3px 10px;
        border-radius: 12px;
        display: inline-flex;
        align-items: center;
        gap: 4px;
    }
    .status-pill-urgent {
        background: rgba(239, 68, 68, 0.22) !important;
        color: #fca5a5 !important;
        border: 1px solid rgba(239, 68, 68, 0.45) !important;
    }
    .status-pill-caution {
        background: rgba(245, 158, 11, 0.22) !important;
        color: #fcd34d !important;
        border: 1px solid rgba(245, 158, 11, 0.45) !important;
    }
    .status-pill-routine {
        background: rgba(16, 185, 129, 0.2) !important;
        color: #6ee7b7 !important;
        border: 1px solid rgba(16, 185, 129, 0.4) !important;
    }
    
    .urgent-action-box {
        background: rgba(239, 68, 68, 0.16) !important;
        border: 1.5px solid rgba(239, 68, 68, 0.5) !important;
        color: #fecdd3 !important;
        border-radius: 10px;
        padding: 12px 14px;
        margin-bottom: 12px;
        box-shadow: 0 4px 14px rgba(239, 68, 68, 0.15) !important;
    }
    .urgent-action-title {
        font-size: 0.94rem;
        font-weight: 800;
        color: #f87171 !important;
        margin-bottom: 6px;
        display: flex;
        align-items: center;
        gap: 6px;
    }
    .urgent-action-box strong { color: #ffffff !important; }
    
    .clinical-summary-box {
        font-size: 0.91rem;
        line-height: 1.6;
        margin-bottom: 12px;
        color: #e2e8f0 !important;
    }
    .clinical-summary-box strong { color: #ffffff !important; }
    
    .clinical-section {
        margin-bottom: 12px;
    }
    .clinical-section-title {
        font-size: 0.88rem;
        font-weight: 700;
        margin-bottom: 6px;
        display: flex;
        align-items: center;
        gap: 6px;
    }
    .clinical-bullets {
        margin: 0 0 10px 0;
        padding-left: 20px;
        font-size: 0.88rem;
        line-height: 1.55;
    }
    .clinical-bullets strong { color: #ffffff !important; }
    
    .clinical-source-footer {
        border-top: 1px solid rgba(255, 255, 255, 0.1);
        padding-top: 10px;
        margin-top: 12px;
        font-size: 0.80rem;
        opacity: 0.85;
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 8px;
    }
    .guideline-link { color: #38bdf8 !important; text-decoration: none; font-weight: 600; }
    .guideline-link:hover { text-decoration: underline; }
    
    .guideline-card {
        background: #1e1e22 !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        border-left: 4px solid #0ea5e9 !important;
        border-radius: 14px;
        padding: 18px 20px;
        color: #f4f4f6 !important;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.35) !important;
    }
    .guideline-card strong { color: #ffffff !important; }
    
    .emergency-alert-banner {
        background: rgba(225,29,72,0.14) !important;
        border: 1px solid rgba(225,29,72,0.35) !important;
        color: #fb7185 !important;
        padding: 10px 14px;
        border-radius: 10px;
        margin-bottom: 12px;
        font-weight: 600;
        font-size: 0.9rem;
    }
    """

st.markdown(f"{BASE_CORE_CSS}\n{THEME_CSS}\n</style>", unsafe_allow_html=True)

def sanitize_html(html_str: str) -> str:
    """Strips leading whitespace from every line so Markdown does not treat indented HTML as code blocks."""
    if not html_str or not isinstance(html_str, str):
        return html_str
    return "\n".join(line.strip() for line in html_str.strip().splitlines() if line.strip())

def format_assistant_chat_bubble(text: str) -> str:
    """Wraps text/markdown assistant replies in a sleek, structured clinical chat card."""
    if not text:
        return ""
    formatted_text = re.sub(r'\*\*(.*?)\*\*', r'<strong>\1</strong>', text)
    formatted_text = re.sub(r'`(.*?)`', r'<code>\1</code>', formatted_text)
    formatted_text = formatted_text.replace("\n\n", "<br><br>").replace("\n", "<br>")
    return sanitize_html(f"""
<div class="assistant-chat-card">
    <div class="assistant-chat-header">
        <span class="assistant-tag">🌸 Svasti Clinical AI</span>
        <span class="badge-tag" style="font-size:0.75rem;">Evidence Aligned</span>
    </div>
    <div class="assistant-chat-body">
        {formatted_text}
    </div>
</div>
""")

INITIAL_ASSISTANT_MSG = {
    "role": "assistant",
    "content": sanitize_html("""
<div class="assistant-chat-card">
    <div class="assistant-chat-header">
        <span class="assistant-tag">🌸 Svasti Maternal Health AI</span>
        <span class="badge-tag" style="font-size:0.75rem;">ACOG & WHO Aligned</span>
    </div>
    <div class="assistant-chat-body">
        Hello! I am <strong>Svasti AI Assistant</strong>, your dedicated maternal and family health companion. You can ask pregnancy-related clinical questions, explore nutrition guidelines, or submit patient vitals (e.g., <code>BP 140/90, Sugar 8.5, Age 32</code>) for an instant physiological risk evaluation.
    </div>
</div>
""")
}

if "sessions" not in st.session_state or not st.session_state.sessions:
    st.session_state.sessions = {
        "session_1": {
            "title": "💬 General Consultation",
            "messages": [INITIAL_ASSISTANT_MSG]
        }
    }

if "active_session_id" not in st.session_state or st.session_state.active_session_id not in st.session_state.sessions:
    st.session_state.active_session_id = list(st.session_state.sessions.keys())[0]

if "show_all_consultations" not in st.session_state:
    st.session_state.show_all_consultations = False

if "prompt_input" not in st.session_state:
    st.session_state.prompt_input = None

# Ensure active session exists
if st.session_state.active_session_id not in st.session_state.sessions:
    st.session_state.active_session_id = list(st.session_state.sessions.keys())[0]

# --- Sidebar UI (Clean, Low-Clutter Healthcare Navigation) ---
with st.sidebar:
    st.markdown(
        """
        <div class="sidebar-brand">
            <div class="sidebar-brand-title">🌸 Svasti Maternal AI</div>
            <div class="sidebar-brand-sub">Clinical Decision Support & Risk Triage</div>
        </div>
        """,
        unsafe_allow_html=True
    )
    
    # ➕ New Consultation Action Button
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
        st.markdown('<div class="sidebar-section-label">Consultations</div>', unsafe_allow_html=True)
    with h_col2:
        total_sessions = len(st.session_state.sessions)
        if total_sessions > 3:
            toggle_txt = "Less" if st.session_state.show_all_consultations else f"All ({total_sessions})"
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
                
                # Inline Rename
                clean_name = s_data['title'].replace("● ", "").replace("💬 ", "").replace("🩺 ", "")
                new_title = st.text_input("Edit Title", value=clean_name, key=f"rename_val_{s_id}")
                if st.button("✏️ Rename", key=f"rename_btn_{s_id}", use_container_width=True):
                    if new_title.strip():
                        s_data['title'] = f"{new_title.strip()}"
                        st.rerun()
                
                st.markdown("<hr style='margin: 10px 0; border: none; border-top: 1px solid rgba(128,128,128,0.2);'>", unsafe_allow_html=True)
                
                # Delete Option
                if st.button("🗑️ Delete", key=f"del_btn_{s_id}", use_container_width=True):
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
    st.markdown('<div class="sidebar-section-label">Quick Prompts</div>', unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button("🩺 High BP", key="qp_high_bp", use_container_width=True):
            st.session_state.prompt_input = "My BP is 150/95, Sugar 9.2, Age 34"
            st.rerun()
        if st.button("🥗 Nutrition", key="qp_nutrition", use_container_width=True):
            st.session_state.prompt_input = "Can I drink coffee and what foods should I avoid?"
            st.rerun()
    with col2:
        if st.button("🚨 Headache", key="qp_headache", use_container_width=True):
            st.session_state.prompt_input = "I have severe headache and blurry vision"
            st.rerun()
        if st.button("🟢 Normal", key="qp_normal", use_container_width=True):
            st.session_state.prompt_input = "BP 115/75, Sugar 5.2, Age 27"
            st.rerun()

    # Patient Vitals Input Section (Direct Triage)
    st.markdown('<div class="sidebar-section-label">Patient Vitals Triage</div>', unsafe_allow_html=True)
    
    v_col1, v_col2 = st.columns(2)
    with v_col1:
        input_sys = st.number_input("Systolic BP", min_value=60, max_value=240, value=130, step=5, key="sb_sys_bp")
    with v_col2:
        input_dia = st.number_input("Diastolic BP", min_value=40, max_value=160, value=80, step=5, key="sb_dia_bp")
        
    v_col3, v_col4 = st.columns(2)
    with v_col3:
        input_bs = st.number_input("Sugar (mmol/L)", min_value=2.0, max_value=30.0, value=8.5, step=0.1, format="%.1f", key="sb_sugar")
    with v_col4:
        input_age = st.number_input("Age (Years)", min_value=12, max_value=70, value=32, step=1, key="sb_age")

    # Evaluate Vitals Action Button
    if st.button("🩺  Evaluate Vitals", key="sb_eval_vitals", use_container_width=True, type="primary"):
        st.session_state.prompt_input = f"Patient Vitals: BP {int(input_sys)}/{int(input_dia)}, Sugar {input_bs}, Age {int(input_age)}"
        st.rerun()

    # Interface Theme Switcher
    st.markdown('<div class="sidebar-section-label">Appearance</div>', unsafe_allow_html=True)
    theme_options = ["☀️ Light", "🌙 Dark"]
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

    # Clinician Portal Status
    st.markdown(
        """
        <div class="profile-card">
            <div style="font-size:1.4rem;">👩‍⚕️</div>
            <div style="display:flex; flex-direction:column; gap:2px;">
                <span class="profile-name">Maternal Care Portal</span>
                <span class="profile-role">● ACOG / WHO Aligned • Live</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

# --- Direct Greeting Parser ---
GREETING_REGEX_PATTERNS = [
    r"^\s*(?:hello|hi|hey|heyy|heya|hiya|hlo|greetings|namaste|namaskar|good\s+(?:morning|afternoon|evening|day)|howdy)(?:\s+there|\s+svasti)?[\s!.,?]*$",
    r"^\s*(?:hi|hello|hey)\s+svasti[\s!.,?]*$"
]

def check_direct_greeting(text: str):
    text_clean = text.strip().lower()
    for pat in GREETING_REGEX_PATTERNS:
        if re.search(pat, text_clean):
            if "good morning" in text_clean:
                return "🌸 Good morning! How can I help you today?"
            elif "good afternoon" in text_clean:
                return "🌸 Good afternoon! How can I help you today?"
            elif "good evening" in text_clean:
                return "🌸 Good evening! How can I help you today?"
            return "🌸 Hello! How can I help you today?"
    return None

# --- Robust Vitals Parser Logic ---
def parse_vitals_from_text(text: str):
    text_lower = text.lower()
    
    # 1. Match BP: e.g. 140/90, BP 140/90, Systolic 140 Diastolic 90
    bp_match = re.search(r'(?:bp|blood pressure)?\s*(\d{2,3})\s*/\s*(\d{2,3})', text_lower)
    sys_match = re.search(r'(?:systolic|sys)\s*(?:bp)?\s*(?:is|=|:)?\s*(\d{2,3})', text_lower)
    dia_match = re.search(r'(?:diastolic|dia)\s*(?:bp)?\s*(?:is|=|:)?\s*(\d{2,3})', text_lower)
    
    # 2. Match Blood Sugar: e.g. Sugar 8.5, BS 8.5, Glucose 8.5, Blood Sugar 8.5
    bs_match = re.search(r'(?:bs|blood sugar|sugar|glucose)\s*(?:is|=|:)?\s*(\d+(?:\.\d+)?)', text_lower)
    
    # 3. Match Age: e.g. Age 32, 32 years old, 32 yrs
    age_match = re.search(r'(?:age)\s*(?:is|=|:)?\s*(\d{1,2})', text_lower)
    if not age_match:
        age_match = re.search(r'(\d{1,2})\s*(?:years old|yrs old|yrs|years)\b', text_lower)

    # 4. Check if vitals information is present
    has_bp = bp_match is not None or (sys_match is not None and dia_match is not None)
    has_bs = bs_match is not None

    if has_bp or has_bs:
        if bp_match:
            sys_bp = float(bp_match.group(1))
            dia_bp = float(bp_match.group(2))
        elif sys_match and dia_match:
            sys_bp = float(sys_match.group(1))
            dia_bp = float(dia_match.group(1))
        else:
            sys_bp = 120.0
            dia_bp = 80.0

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
            "MAP": round(dia_bp + (sys_bp - dia_bp) / 3.0, 2),
            "PulsePressure": round(sys_bp - dia_bp, 2),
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

def render_clinical_guidance_card(rag_res: dict) -> str:
    topic = rag_res.get("topic", "Clinical Guidance")
    subtopic = rag_res.get("subtopic", "")
    pregnancy_stage = rag_res.get("pregnancy_stage", "All Trimesters")
    evidence_level = rag_res.get("evidence_level", "Level A")
    summary = rag_res.get("summary", "")
    immediate_actions = rag_res.get("immediate_actions", [])
    warning_signs = rag_res.get("warning_signs", [])
    recommendations = rag_res.get("recommendations", [])
    source_org = rag_res.get("source_org", "ACOG")
    guideline_ref = rag_res.get("guideline_reference", "")
    source_url = rag_res.get("source_url", "#")
    
    is_emergency = rag_res.get("is_emergency", False)
    status_type = rag_res.get("status_type", "emergency" if is_emergency else "routine")
    status_label = rag_res.get("status_label", "🚨 Urgent Clinical Triage" if is_emergency else "🟢 Routine Prenatal Care")
    
    if status_type == "emergency" or is_emergency:
        card_class = "clinical-card clinical-card-urgent"
        pill_class = "status-pill status-pill-urgent"
    elif status_type == "caution":
        card_class = "clinical-card clinical-card-caution"
        pill_class = "status-pill status-pill-caution"
    else:
        card_class = "clinical-card clinical-card-routine"
        pill_class = "status-pill status-pill-routine"
        
    html_parts = []
    
    # 1. Emergency Top Banner (if emergency)
    if is_emergency:
        html_parts.append("""
<div class="emergency-alert-banner">
    🚨 <strong>EMERGENCY SYMPTOM DETECTED</strong> — Seek immediate maternal medical care!
</div>
""")
        
    html_parts.append(f'<div class="{card_class}">')
    
    # 2. Header: Title, Subtopic, Status Badge & Stage/Evidence Badges
    subtopic_span = f'<span style="font-size:0.86rem; opacity:0.8; font-weight:500;">({subtopic})</span>' if subtopic else ''
    html_parts.append(f"""
    <div style="display:flex; justify-content:space-between; align-items:flex-start; flex-wrap:wrap; gap:8px; margin-bottom:10px;">
        <div style="font-size:1.08rem; font-weight:700; display:flex; align-items:center; gap:6px;">
            <span>📋 {topic}</span> {subtopic_span}
        </div>
        <span class="{pill_class}">{status_label}</span>
    </div>
    <div style="display:flex; gap:6px; flex-wrap:wrap; margin-bottom:12px;">
        <span class="badge-tag">Stage: {pregnancy_stage}</span>
        <span class="badge-tag">Evidence: {evidence_level}</span>
    </div>
""")
    
    # 3. High-Priority Immediate Action Box (For emergency/urgent topics)
    if (is_emergency or status_type == "emergency") and immediate_actions:
        action_bullets = "".join([f'<li style="margin-bottom:6px; line-height:1.55;">{re.sub(r"\*\*(.*?)\*\*", r"<strong>\1</strong>", a)}</li>' for a in immediate_actions])
        html_parts.append(f"""
    <div class="urgent-action-box">
        <div class="urgent-action-title">
            🩺 What You Should Do Right Now:
        </div>
        <ul style="margin:0; padding-left:20px; font-size:0.89rem;">
            {action_bullets}
        </ul>
    </div>
""")
        
    # 4. Plain-Language Summary
    if summary:
        formatted_summary = re.sub(r'\*\*(.*?)\*\*', r'<strong>\1</strong>', summary)
        html_parts.append(f"""
    <div class="clinical-summary-box">
        {formatted_summary}
    </div>
""")
        
    # 5. Warning Signs Section (if any)
    if warning_signs:
        warn_bullets = "".join([f'<li style="margin-bottom:6px; line-height:1.55;">{re.sub(r"\*\*(.*?)\*\*", r"<strong>\1</strong>", w)}</li>' for w in warning_signs])
        html_parts.append(f"""
    <div class="clinical-section">
        <div class="clinical-section-title" style="color: #EF4444;">
            ⚠️ Warning Signs to Watch For:
        </div>
        <ul class="clinical-bullets">
            {warn_bullets}
        </ul>
    </div>
""")
        
    # 6. Recommendations / Guidance Section
    if recommendations:
        rec_bullets = "".join([f'<li style="margin-bottom:6px; line-height:1.55;">{re.sub(r"\*\*(.*?)\*\*", r"<strong>\1</strong>", r)}</li>' for r in recommendations])
        html_parts.append(f"""
    <div class="clinical-section">
        <div class="clinical-section-title" style="color: #0EA5E9;">
            🩺 Recommended Guidance & Safe Practices:
        </div>
        <ul class="clinical-bullets">
            {rec_bullets}
        </ul>
    </div>
""")
    elif not (is_emergency or status_type == "emergency") and immediate_actions:
        action_bullets = "".join([f'<li style="margin-bottom:6px; line-height:1.55;">{re.sub(r"\*\*(.*?)\*\*", r"<strong>\1</strong>", a)}</li>' for a in immediate_actions])
        html_parts.append(f"""
    <div class="clinical-section">
        <div class="clinical-section-title" style="color: #0EA5E9;">
            🩺 Recommended Next Steps:
        </div>
        <ul class="clinical-bullets">
            {action_bullets}
        </ul>
    </div>
""")
    elif rag_res.get("recommendation"):
        formatted_rec = re.sub(r'\*\*(.*?)\*\*', r'<strong>\1</strong>', rag_res["recommendation"])
        html_parts.append(f"""
    <div class="clinical-section">
        <div class="clinical-section-title" style="color: #0EA5E9;">
            🩺 Recommended Clinical Guidance:
        </div>
        <div class="clinical-summary-box">
            {formatted_rec}
        </div>
    </div>
""")
    elif rag_res.get("message") and not summary:
        formatted_msg = re.sub(r'\*\*(.*?)\*\*', r'<strong>\1</strong>', rag_res["message"])
        html_parts.append(f"""
    <div class="clinical-section">
        <div class="clinical-section-title" style="color: #0EA5E9;">
            🩺 Guidance Summary:
        </div>
        <div class="clinical-summary-box">
            {formatted_msg}
        </div>
    </div>
""")
        
    # 7. Clinical Source Footer
    html_parts.append(f"""
    <div class="clinical-source-footer">
        <span><strong>📚 Clinical Source:</strong> {guideline_ref} (<em>{source_org}</em>)</span>
        <a href="{source_url}" target="_blank" rel="noopener noreferrer" class="guideline-link">View Official Guideline &rarr;</a>
    </div>
</div>
""")
    
    return sanitize_html("\n".join(html_parts))

def render_vitals_risk_card(data: dict, vitals_payload: dict) -> str:
    risk = data.get("prediction", "Low Risk")
    conf = data.get("confidence_pct", 95.0)
    
    sys_bp = int(vitals_payload.get("SystolicBP", 120))
    dia_bp = int(vitals_payload.get("DiastolicBP", 80))
    bs = vitals_payload.get("BS", 6.5)
    age = int(vitals_payload.get("Age", 28))
    map_val = round(vitals_payload.get("MAP", dia_bp + (sys_bp - dia_bp) / 3.0), 1)
    
    if risk == "High Risk":
        return sanitize_html(f"""
<div class="emergency-alert-banner">
    🚨 <strong>ELEVATED PHYSIOLOGICAL RISK DETECTED</strong> — Clinical assessment recommended!
</div>
<div class="clinical-card clinical-card-urgent">
    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; margin-bottom:12px;">
        <div style="font-size:1.08rem; font-weight:700; display:flex; align-items:center; gap:6px;">
            <span>🩺 Maternal Vitals Risk Evaluation</span>
        </div>
        <span class="status-pill status-pill-urgent">🚨 High Risk Profile ({conf}% Confidence)</span>
    </div>
    
    <div class="urgent-action-box">
        <div class="urgent-action-title">
            🩺 What You Should Do Right Now:
        </div>
        <ul style="margin:0; padding-left:20px; font-size:0.89rem;">
            <li style="margin-bottom:6px; line-height:1.55;"><strong>Contact your obstetrician, midwife, or visit emergency maternity triage immediately</strong> for in-person evaluation.</li>
            <li style="margin-bottom:6px; line-height:1.55;"><strong>Rest quietly on your left side</strong> and re-verify blood pressure readings with a calibrated clinical monitor.</li>
        </ul>
    </div>
    
    <div style="margin-bottom:12px;">
        <div style="font-size:0.85rem; font-weight:700; margin-bottom:6px; opacity:0.9;">📊 Recorded Patient Vitals:</div>
        <div style="display:flex; gap:8px; flex-wrap:wrap;">
            <span class="badge-tag" style="font-weight:600;">Blood Pressure: <code style="color:#DC2626;">{sys_bp}/{dia_bp} mmHg</code></span>
            <span class="badge-tag" style="font-weight:600;">Blood Sugar: <code style="color:#DC2626;">{bs} mmol/L</code></span>
            <span class="badge-tag" style="font-weight:600;">Age: <code>{age} yrs</code></span>
            <span class="badge-tag" style="font-weight:600;">MAP: <code>{map_val} mmHg</code></span>
        </div>
    </div>
    
    <div class="clinical-section">
        <div class="clinical-section-title" style="color:#EF4444;">
            ⚠️ Identified Clinical Risk Flags:
        </div>
        <ul class="clinical-bullets">
            <li style="margin-bottom:6px; line-height:1.55;"><strong>Hypertension Risk:</strong> Systolic >= 140 mmHg or Diastolic >= 90 mmHg requires immediate rule-out of gestational hypertension / preeclampsia.</li>
            <li style="margin-bottom:6px; line-height:1.55;"><strong>Metabolic Risk:</strong> Blood glucose >= 7.8 mmol/L indicates potential gestational hyperglycemia.</li>
        </ul>
    </div>
    
    <div class="clinical-source-footer">
        <span><strong>📚 Clinical Protocol:</strong> ML Physiological Risk Classifier (ACOG & WHO Aligned)</span>
        <span style="opacity:0.8; font-size:0.78rem;">Model Confidence: {conf}%</span>
    </div>
</div>
""")
    else:
        return sanitize_html(f"""
<div class="clinical-card clinical-card-routine">
    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; margin-bottom:12px;">
        <div style="font-size:1.08rem; font-weight:700; display:flex; align-items:center; gap:6px;">
            <span>🩺 Maternal Vitals Risk Evaluation</span>
        </div>
        <span class="status-pill status-pill-routine">🟢 Low Risk Profile ({conf}% Confidence)</span>
    </div>
    
    <div class="clinical-summary-box">
        All recorded physiological parameters are within expected prenatal safety thresholds. Continue your routine prenatal schedule.
    </div>
    
    <div style="margin-bottom:12px;">
        <div style="font-size:0.85rem; font-weight:700; margin-bottom:6px; opacity:0.9;">📊 Recorded Patient Vitals:</div>
        <div style="display:flex; gap:8px; flex-wrap:wrap;">
            <span class="badge-tag" style="font-weight:600;">Blood Pressure: <code style="color:#10B981;">{sys_bp}/{dia_bp} mmHg</code></span>
            <span class="badge-tag" style="font-weight:600;">Blood Sugar: <code style="color:#10B981;">{bs} mmol/L</code></span>
            <span class="badge-tag" style="font-weight:600;">Age: <code>{age} yrs</code></span>
            <span class="badge-tag" style="font-weight:600;">MAP: <code>{map_val} mmHg</code></span>
        </div>
    </div>
    
    <div class="clinical-section">
        <div class="clinical-section-title" style="color:#10B981;">
            🩺 Recommended Care Routine:
        </div>
        <ul class="clinical-bullets">
            <li style="margin-bottom:6px; line-height:1.55;"><strong>Routine prenatal visits:</strong> Maintain your scheduled antenatal checkups and ultrasounds.</li>
            <li style="margin-bottom:6px; line-height:1.55;"><strong>Lifestyle & wellness:</strong> Maintain daily hydration (8–10 glasses), balanced whole foods, and daily prenatal vitamins.</li>
        </ul>
    </div>
    
    <div class="clinical-source-footer">
        <span><strong>📚 Clinical Protocol:</strong> ML Physiological Risk Classifier (ACOG & WHO Aligned)</span>
        <span style="opacity:0.8; font-size:0.78rem;">Model Confidence: {conf}%</span>
    </div>
</div>
""")

# --- Centered Welcome / Hero State ---
st.markdown(
    """
    <div class="chat-hero-container">
        <div class="chat-hero-badge">
            <span class="chat-hero-badge-dot"></span>
            ACOG & WHO Aligned • ML Risk Engine Active
        </div>
        <div class="chat-hero-title">
            🌸 Svasti AI — Maternal & Family Health Assistant
        </div>
        <div class="chat-hero-subtitle">
            Evidence-based clinical guidance and real-time physiological risk evaluation.
        </div>
    </div>
    """,
    unsafe_allow_html=True
)

# --- User Input Capture ---
user_input = st.chat_input("Ask a clinical question or enter vitals (e.g., BP 140/90, Sugar 8.5, Age 32)...")

prompt_to_process = None
if st.session_state.get("prompt_input"):
    prompt_to_process = st.session_state.prompt_input
    st.session_state.prompt_input = None
elif user_input:
    prompt_to_process = user_input

current_session = st.session_state.sessions[st.session_state.active_session_id]

# --- Prompt Execution Lifecycle ---
if prompt_to_process:
    # 1. Update Consultation Title if Default
    if current_session["title"] in ["💬 New Consultation", "💬 General Consultation"]:
        clean_title = prompt_to_process.replace("Patient Vitals: ", "").strip()
        short_title = clean_title[:24] + "..." if len(clean_title) > 24 else clean_title
        current_session["title"] = f"🩺 {short_title}"

    # 2. Append User Prompt
    current_session["messages"].append({"role": "user", "content": prompt_to_process})

    # 3. Evaluate Direct Greeting / Vitals Triage / Clinical Guidance
    direct_greeting = check_direct_greeting(prompt_to_process)
    vitals_payload = parse_vitals_from_text(prompt_to_process)

    if direct_greeting:
        reply = format_assistant_chat_bubble(direct_greeting)
    elif vitals_payload:
        data = evaluate_vitals_prediction(vitals_payload)
        if data:
            reply = render_vitals_risk_card(data, vitals_payload)
        else:
            reply = format_assistant_chat_bubble("⚠️ **Unable to evaluate vitals.** Ensure the model pipeline file `final_tuned_pregnancy_pipeline.joblib` is present.")
    else:
        rag_res = retrieve_clinical_guidance(prompt_to_process)
        if rag_res.get("status") == "simple_greeting":
            greeting_text = rag_res.get("message", "🌸 Hello! How can I help you today?")
            reply = format_assistant_chat_bubble(greeting_text)
        elif rag_res.get("status") == "introduction":
            caps_list = rag_res.get("capabilities", [])
            caps_html = "".join([
                f"""<div style="display:flex; align-items:flex-start; gap:10px; margin-bottom:9px;">
                    <span style="font-size:1.15rem; line-height:1.2;">{c['icon']}</span>
                    <div><strong>{c['title']}:</strong> <span style="opacity:0.92;">{c['desc']}</span></div>
                </div>"""
                for c in caps_list
            ])
            prompts_list = rag_res.get("sample_prompts", [])
            prompts_html = "".join([
                f"""<li style="margin-bottom:5px;"><code>{p}</code></li>"""
                for p in prompts_list
            ])
            reply = f"""
<div class="clinical-card clinical-card-routine">
    <div style="font-size:1.1rem; font-weight:700; margin-bottom:8px; display:flex; align-items:center; gap:8px;">
        <span>🌸 {rag_res.get('title', 'Hello! I am Svasti AI Assistant, how can I help you today?')}</span>
    </div>
    <div style="font-size:0.92rem; line-height:1.65; margin-bottom:12px;">
        {rag_res.get('intro', '')}
    </div>
    <div style="font-size:0.90rem; font-weight:700; margin-bottom:8px; opacity:0.95;">
        ✨ Key Capabilities:
    </div>
    <div style="font-size:0.88rem; line-height:1.55; margin-bottom:12px; padding-left:4px;">
        {caps_html}
    </div>
    <div style="font-size:0.88rem; font-weight:700; margin-bottom:6px; opacity:0.95;">
        💡 How you can get started:
    </div>
    <ul style="margin:0 0 12px 0; padding-left:22px; font-size:0.86rem; line-height:1.6;">
        {prompts_html}
    </ul>
    <div class="clinical-source-footer">
        <span>⚠️ <em>Educational Decision Support: Does not replace personalized clinical advice from your physician.</em></span>
    </div>
</div>
"""
        elif rag_res.get("status") == "success":
            reply = render_clinical_guidance_card(rag_res)
        else:
            reply = f"""
<div class="clinical-card clinical-card-caution" style="padding:14px 18px; line-height:1.6;">
    💬 {rag_res.get('message', 'No specific clinical guideline found for this query.')}<br><br>
    <small style="opacity:0.75;">⚠️ <em>Disclaimer: This assistant provides evidence-based educational information and does not replace personalized medical advice from your physician.</em></small>
</div>
"""

    clean_reply = sanitize_html(reply) if ("<div" in reply or "<span" in reply) else reply
    current_session["messages"].append({"role": "assistant", "content": clean_reply})
    st.rerun()

# --- Render Active Chat Messages in Chronological Order ---
for msg in current_session["messages"]:
    user_avatar = "👩" if msg["role"] == "user" else "👩‍⚕️"
    with st.chat_message(msg["role"], avatar=user_avatar):
        msg_content = msg["content"]
        if msg["role"] == "user":
            st.markdown(f'<div class="user-msg-bubble">{msg_content}</div>', unsafe_allow_html=True)
        else:
            if "<div" in msg_content or "<span" in msg_content:
                st.markdown(sanitize_html(msg_content), unsafe_allow_html=True)
            else:
                formatted_card = format_assistant_chat_bubble(msg_content)
                st.markdown(formatted_card, unsafe_allow_html=True)

st.markdown('<div class="chat-footer-disclaimer">Educational & clinical decision support only. Always consult a licensed physician for emergency obstetric care.</div>', unsafe_allow_html=True)


