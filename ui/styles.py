"""Soft pastel maternal healthcare CSS design system for Streamlit."""

import streamlit as st


def inject_custom_css() -> None:
    st.markdown(
        """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

:root {
    --bg-canvas: #FFFAF9;
    --bg-sidebar: #FDF3F7;
    --bg-blush: #F5DCE7;
    --bg-soft-rose: #F5DCE7;
    --bg-soft-lavender: #F1E7F7;
    --bg-soft-sage: #EDF3E9;
    --bg-soft-amber: #FFFBEB;
    --bg-soft-red: #FEF2F2;
    --accent-rose: #AE547C;
    --accent-rose-dark: #8C3D61;
    --border-subtle: #EEDCE5;
    --border-neutral: #E9DFE4;
    --text-primary: #2D2228;
    --text-secondary: #5C4D55;
    --text-muted: #76676F;
    --green-text: #2E5A36;
    --green-border: #C5DEC0;
    --amber-text: #92400E;
    --amber-border: #FCD34D;
    --red-text: #991B1B;
    --red-border: #FCA5A5;
    --shadow-soft: 0 6px 22px rgba(174, 84, 124, 0.08);
    --shadow-card: 0 2px 10px rgba(45, 34, 40, 0.04);
}

@keyframes fadeSlideUp {
    from {
        opacity: 0;
        transform: translateY(8px);
    }
    to {
        opacity: 1;
        transform: translateY(0);
    }
}

/* Global typography & warm cream background */
html, body, [class*="css"], .stApp {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
    color: var(--text-primary);
    background-color: var(--bg-canvas);
}

/* Hide Streamlit technical chrome while keeping sidebar toggle accessible */
#MainMenu { visibility: hidden; }
footer { visibility: hidden; }
.stDeployButton { display: none !important; }

/* Main container breathing room (reduced excessive empty space) */
.block-container {
    max-width: 980px !important;
    padding-top: 1.25rem !important;
    padding-bottom: 6.5rem !important;
    padding-left: 2rem !important;
    padding-right: 2rem !important;
}

/* Collapsible Sidebar styling */
[data-testid="stSidebar"] {
    background-color: var(--bg-sidebar) !important;
    border-right: 1px solid var(--border-subtle) !important;
}

[data-testid="stSidebar"] [data-testid="stSidebarContent"] {
    padding-top: 1.1rem !important;
    padding-left: 0.9rem !important;
    padding-right: 0.9rem !important;
}

.sidebar-brand {
    display: flex;
    align-items: center;
    gap: 11px;
    padding: 4px 4px 10px 4px;
}

.sidebar-brand-title {
    font-size: 0.98rem;
    font-weight: 700;
    color: var(--text-primary);
    line-height: 1.25;
    margin: 0;
}

.sidebar-brand-sub {
    font-size: 0.74rem;
    color: var(--text-muted);
    margin: 2px 0 0 0;
    display: flex;
    align-items: center;
    gap: 5px;
}

.care-dot-online {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background-color: #22C55E;
    display: inline-block;
}

.care-dot-offline {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background-color: #F59E0B;
    display: inline-block;
}

.sidebar-section-label {
    font-size: 0.70rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: #94828B;
    margin: 14px 4px 6px 4px;
}

/* Sidebar buttons */
[data-testid="stSidebar"] .stButton > button {
    border-radius: 12px !important;
    font-weight: 500 !important;
    font-size: 0.87rem !important;
    padding: 0.48rem 0.75rem !important;
    transition: all 0.16s ease !important;
    text-align: left !important;
    justify-content: flex-start !important;
}

[data-testid="stSidebar"] .stButton > button[kind="primary"] {
    background-color: var(--accent-rose) !important;
    color: #FFFFFF !important;
    border: 1px solid var(--accent-rose) !important;
    justify-content: center !important;
    font-weight: 600 !important;
    box-shadow: 0 4px 12px rgba(174, 84, 124, 0.24) !important;
}

[data-testid="stSidebar"] .stButton > button[kind="primary"]:hover {
    background-color: var(--accent-rose-dark) !important;
    border-color: var(--accent-rose-dark) !important;
    transform: translateY(-1px);
}

[data-testid="stSidebar"] .stButton > button[kind="secondary"] {
    background-color: transparent !important;
    color: var(--text-secondary) !important;
    border: 1px solid transparent !important;
}

[data-testid="stSidebar"] .stButton > button[kind="secondary"]:hover {
    background-color: #F5DCE7 !important;
    color: var(--text-primary) !important;
}

/* Prominent Emergency Guidance nav item in sidebar */
[data-testid="stSidebar"] .st-key-nav_emergency .stButton > button {
    background-color: #FCE9EB !important;
    color: #9F2D3B !important;
    border: 1px solid #F5C9CE !important;
    font-weight: 600 !important;
}

[data-testid="stSidebar"] .st-key-nav_emergency .stButton > button:hover {
    background-color: #FAD9DD !important;
    border-color: #E8A8B0 !important;
    color: #881E2B !important;
}

[data-testid="stSidebar"] .stDownloadButton > button {
    border-radius: 12px !important;
    font-size: 0.83rem !important;
    font-weight: 500 !important;
    background-color: #FFFFFF !important;
    color: var(--text-secondary) !important;
    border: 1px solid var(--border-subtle) !important;
}

[data-testid="stSidebar"] .stDownloadButton > button:hover {
    background-color: var(--bg-blush) !important;
    border-color: #DFB7C9 !important;
    color: var(--accent-rose-dark) !important;
}

/* Active nav marker */
.nav-active-pill {
    background-color: var(--bg-blush);
    color: #8C3D61;
    border: 1px solid #EBC5D7;
    border-radius: 12px;
    padding: 0.52rem 0.78rem;
    font-size: 0.87rem;
    font-weight: 600;
    margin-bottom: 4px;
    display: flex;
    align-items: center;
    gap: 8px;
    box-shadow: 0 2px 6px rgba(174, 84, 124, 0.08);
}

.nav-active-pill-emergency {
    background-color: #FCE4E7;
    color: #991B1B;
    border: 1px solid #F5BFC6;
}

/* Bottom Sage Green reassurance card in sidebar */
.sidebar-care-card {
    background-color: var(--bg-soft-sage);
    border: 1px solid var(--green-border);
    border-radius: 14px;
    padding: 12px 14px;
    margin-top: 12px;
    margin-bottom: 10px;
}

.sidebar-care-card-title {
    display: flex;
    align-items: center;
    gap: 6px;
    font-size: 0.85rem;
    font-weight: 700;
    color: var(--green-text);
    margin: 0 0 4px 0;
}

.sidebar-care-card p {
    font-size: 0.78rem;
    color: #3D5A43;
    line-height: 1.45;
    margin: 0;
}

.history-empty {
    font-size: 0.8rem;
    color: var(--text-muted);
    padding: 6px 8px;
    font-style: italic;
}

/* Top Companion Status Bar */
.top-companion-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    margin-bottom: 0.85rem;
    padding-bottom: 0.25rem;
}

.top-companion-title {
    font-size: 0.96rem;
    font-weight: 700;
    color: var(--text-primary);
    letter-spacing: -0.01em;
}

.status-pill-ready {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    background-color: var(--bg-soft-sage);
    color: var(--green-text);
    border: 1px solid var(--green-border);
    border-radius: 999px;
    padding: 5px 12px;
    font-size: 0.78rem;
    font-weight: 600;
}

.status-pill-guidance {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    background-color: var(--bg-soft-lavender);
    color: #5B3D78;
    border: 1px solid #DFCEF0;
    border-radius: 999px;
    padding: 5px 12px;
    font-size: 0.78rem;
    font-weight: 600;
}

/* New Chat Homepage (Scoped to .st-key-chat_home) */
.st-key-chat_home {
    max-width: 820px !important;
    margin: 0 auto !important;
    padding-top: 0.25rem !important;
    padding-bottom: 1rem !important;
    gap: 1rem !important;
    animation: fadeSlideUp 0.32s ease-out;
}

.st-key-chat_home > [data-testid="stVerticalBlock"] {
    gap: 1rem !important;
}

.st-key-chat_home .chat-welcome {
    display: flex;
    flex-direction: row;
    align-items: center;
    justify-content: space-between;
    gap: 24px;
    text-align: left;
    background: linear-gradient(135deg, #F5DCE7 0%, #F1E7F7 100%);
    border: 1px solid #EBD4E2;
    border-radius: 22px;
    padding: 26px 30px;
    box-shadow: var(--shadow-soft);
}

.st-key-chat_home .chat-welcome-copy {
    flex: 1 1 auto;
    min-width: 0;
}

.st-key-chat_home .chat-welcome-eyebrow {
    font-size: 0.72rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #8C3D61;
    margin-bottom: 8px;
}

.st-key-chat_home .chat-welcome-art {
    flex-shrink: 0;
    display: flex;
    align-items: center;
    justify-content: center;
}

.st-key-chat_home .chat-welcome h1 {
    font-size: 1.72rem !important;
    font-weight: 700 !important;
    color: var(--text-primary) !important;
    line-height: 1.24 !important;
    letter-spacing: -0.025em !important;
    margin: 0 0 10px 0 !important;
    padding: 0 !important;
}

.st-key-chat_home .chat-welcome p {
    font-size: 0.95rem;
    color: var(--text-secondary);
    line-height: 1.55;
    max-width: 470px;
    margin: 0;
}

/* Sage Green Stage Wellness Banner */
.stage-wellness-banner {
    display: flex;
    align-items: flex-start;
    gap: 12px;
    background-color: var(--bg-soft-sage);
    border: 1px solid var(--green-border);
    border-radius: 16px;
    padding: 14px 18px;
    box-shadow: var(--shadow-card);
}

.stage-wellness-icon {
    width: 34px;
    height: 34px;
    border-radius: 10px;
    background-color: #DCEAD5;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}

.stage-wellness-title {
    font-size: 0.92rem;
    font-weight: 700;
    color: var(--green-text);
    margin: 0 0 2px 0;
}

.stage-wellness-sub {
    font-size: 0.85rem;
    color: #3D5A43;
    margin: 0;
    line-height: 1.45;
}

.quick-actions-heading {
    font-size: 0.92rem;
    font-weight: 600;
    color: var(--text-secondary);
    margin: 4px 2px 0 2px;
}

.st-key-chat_home .st-key-chat_home_suggestions {
    gap: 0.75rem !important;
}

.st-key-chat_home .st-key-chat_home_suggestions > [data-testid="stVerticalBlock"] {
    gap: 0.75rem !important;
}

.st-key-chat_home .st-key-chat_home_suggestions .stButton > button,
.st-key-chat_home .st-key-chat_home_suggestions .stButton > button[kind="secondary"],
.st-key-chat_home .st-key-chat_home_suggestions .stButton > button[data-testid="stBaseButton-secondary"] {
    background-color: #FFFFFF !important;
    border: 1px solid var(--border-subtle) !important;
    border-radius: 16px !important;
    color: var(--text-primary) !important;
    font-size: 0.9rem !important;
    font-weight: 600 !important;
    padding: 0.95rem 1.15rem !important;
    min-height: 66px !important;
    height: auto !important;
    text-align: left !important;
    justify-content: flex-start !important;
    align-items: center !important;
    box-shadow: var(--shadow-card) !important;
    transition: background-color 0.2s ease, border-color 0.2s ease, color 0.2s ease, box-shadow 0.2s ease, transform 0.2s ease !important;
}

.st-key-chat_home .st-key-chat_home_suggestions .stButton > button > div {
    display: flex !important;
    align-items: center !important;
    gap: 0.7rem !important;
    width: 100% !important;
    justify-content: flex-start !important;
    text-align: left !important;
}

.st-key-chat_home .st-key-chat_home_suggestions .stButton > button p {
    margin: 0 !important;
    font-size: 0.9rem !important;
    font-weight: 600 !important;
    line-height: 1.38 !important;
    white-space: normal !important;
    text-align: left !important;
}

.st-key-chat_home .st-key-chat_home_suggestions .stButton > button [data-testid="stIconMaterial"] {
    color: var(--accent-rose) !important;
    background-color: var(--bg-blush) !important;
    padding: 7px !important;
    border-radius: 10px !important;
    font-size: 1.15rem !important;
    flex-shrink: 0 !important;
    transition: background-color 0.2s ease, color 0.2s ease !important;
}

.st-key-chat_home .st-key-chat_home_suggestions .stButton > button:hover,
.st-key-chat_home .st-key-chat_home_suggestions .stButton > button[kind="secondary"]:hover,
.st-key-chat_home .st-key-chat_home_suggestions .stButton > button[data-testid="stBaseButton-secondary"]:hover {
    background-color: #FDF7FA !important;
    border-color: #DFB5C8 !important;
    color: var(--accent-rose-dark) !important;
    box-shadow: 0 6px 18px rgba(174, 84, 124, 0.12) !important;
    transform: translateY(-2px);
}

.st-key-chat_home .st-key-chat_home_suggestions .stButton > button:hover [data-testid="stIconMaterial"] {
    background-color: var(--accent-rose) !important;
    color: #FFFFFF !important;
}

.st-key-chat_home .st-key-chat_home_suggestions .stButton > button:focus-visible {
    outline: 2px solid var(--accent-rose) !important;
    outline-offset: 2px !important;
}

/* Page Section Headers (Calculator, KB, Emergency, Vitals) */
.page-header-card {
    background: linear-gradient(135deg, #FFFFFF 0%, #FDF6F9 100%);
    border: 1px solid var(--border-subtle);
    border-radius: 18px;
    padding: 22px 26px;
    margin-bottom: 20px;
    display: flex;
    align-items: flex-start;
    gap: 14px;
}

.page-header-icon {
    width: 44px;
    height: 44px;
    border-radius: 14px;
    background-color: #FCE7F0;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}

.page-header-card h2 {
    font-size: 1.38rem !important;
    font-weight: 700 !important;
    color: var(--text-primary) !important;
    margin: 0 0 4px 0 !important;
}

.page-header-card p {
    font-size: 0.92rem;
    color: var(--text-secondary);
    margin: 0;
    line-height: 1.5;
}

/* Main Workspace Action Buttons */
.main-area-btn .stButton > button,
[data-testid="stMain"] .stButton > button[kind="secondary"] {
    background-color: #FFFFFF !important;
    border: 1px solid var(--border-subtle) !important;
    border-radius: 14px !important;
    color: var(--text-primary) !important;
    font-size: 0.86rem !important;
    font-weight: 500 !important;
    padding: 0.7rem 0.95rem !important;
    text-align: left !important;
    justify-content: flex-start !important;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.03) !important;
    transition: all 0.18s ease !important;
}

[data-testid="stMain"] .stButton > button[kind="secondary"]:hover {
    background-color: var(--bg-soft-rose) !important;
    border-color: #E6B7CA !important;
    color: var(--accent-rose-dark) !important;
    transform: translateY(-1px);
}

[data-testid="stMain"] .stButton > button[kind="primary"] {
    background-color: var(--accent-rose) !important;
    border: 1px solid var(--accent-rose) !important;
    border-radius: 14px !important;
    font-weight: 600 !important;
    padding: 0.65rem 1.2rem !important;
    box-shadow: 0 3px 10px rgba(200, 90, 130, 0.22) !important;
}

[data-testid="stMain"] .stButton > button[kind="primary"]:hover {
    background-color: var(--accent-rose-dark) !important;
    border-color: var(--accent-rose-dark) !important;
}

/* Chat Messages */
.chat-thread {
    display: flex;
    flex-direction: column;
    gap: 18px;
    margin-top: 6px;
    margin-bottom: 10px;
}

.chat-row {
    display: flex;
    align-items: flex-start;
    gap: 12px;
    width: 100%;
}

.chat-row-user {
    flex-direction: row-reverse;
    justify-content: flex-start;
}

.chat-row-assistant {
    flex-direction: row;
    justify-content: flex-start;
}

.chat-avatar {
    width: 38px;
    height: 38px;
    flex-shrink: 0;
    border-radius: 12px;
    display: flex;
    align-items: center;
    justify-content: center;
    box-shadow: 0 2px 6px rgba(15, 23, 42, 0.06);
}

.chat-bubble-col {
    display: flex;
    flex-direction: column;
    min-width: 0;
}

.chat-bubble-col-user {
    align-items: flex-end;
    max-width: 72%;
}

.chat-bubble-col-assistant {
    align-items: stretch;
    flex: 1;
    max-width: 88%;
}

.chat-sender-label {
    font-size: 0.74rem;
    font-weight: 600;
    color: var(--text-muted);
    margin: 0 4px 5px 4px;
    letter-spacing: 0.01em;
}

.clinical-preview-excerpt {
    color: var(--text-secondary) !important;
    margin-bottom: 0 !important;
}

[class*="st-key-chat_toggle_"] {
    margin-left: 50px !important;
    margin-top: 8px !important;
    margin-bottom: 18px !important;
}

[class*="st-key-chat_toggle_"] .stButton > button {
    background-color: var(--bg-blush) !important;
    color: #8C3D61 !important;
    border: 1px solid #E5C2D2 !important;
    border-radius: 999px !important;
    padding: 0.32rem 0.95rem !important;
    font-size: 0.82rem !important;
    font-weight: 600 !important;
    min-height: 32px !important;
    height: auto !important;
    box-shadow: 0 1px 4px rgba(174, 84, 124, 0.08) !important;
    transition: background-color 0.18s ease, border-color 0.18s ease, color 0.18s ease, transform 0.18s ease !important;
}

[class*="st-key-chat_toggle_"] .stButton > button:hover {
    background-color: var(--accent-rose) !important;
    border-color: var(--accent-rose) !important;
    color: #FFFFFF !important;
    transform: translateY(-1px);
}

.user-bubble {
    background: linear-gradient(135deg, #F5DCE7 0%, #F1E7F7 100%);
    border: 1px solid #F3C6D8;
    border-radius: 18px 4px 18px 18px;
    padding: 12px 16px;
    color: var(--text-primary);
    font-size: 0.95rem;
    line-height: 1.55;
    box-shadow: 0 2px 8px rgba(200, 90, 130, 0.08);
    max-width: 100%;
    word-wrap: break-word;
    overflow-wrap: break-word;
}

.chat-row-assistant .clinical-card {
    border-radius: 4px 18px 18px 18px;
}

/* Structured Clinical Priority Cards */
.clinical-card {
    background-color: #FFFFFF;
    border: 1px solid var(--border-neutral);
    border-radius: 18px;
    padding: 20px 22px;
    box-shadow: 0 2px 10px rgba(15, 23, 42, 0.04);
}

.clinical-card-normal {
    border-left: 4px solid #22C55E;
}

.clinical-card-low {
    border-left: 4px solid #3B82F6;
}

.clinical-card-moderate,
.clinical-card-medium {
    border-left: 4px solid #EAB308;
}

.clinical-card-high {
    border-left: 4px solid #F97316;
}

.clinical-card-emergency {
    border-left: 4px solid #EF4444;
}

.priority-header {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    margin-bottom: 12px;
}

.priority-badge {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 12px;
    border-radius: 999px;
    font-size: 0.78rem;
    font-weight: 700;
    letter-spacing: 0.01em;
}

.badge-normal {
    background-color: var(--bg-soft-sage);
    color: var(--green-text);
    border: 1px solid var(--green-border);
}

.badge-low {
    background-color: #EFF6FF;
    color: #1D4ED8;
    border: 1px solid #BFDBFE;
}

.badge-moderate,
.badge-medium {
    background-color: #FEFCE8;
    color: #854D0E;
    border: 1px solid #FDE047;
}

.badge-high {
    background-color: #FFF7ED;
    color: #C2410C;
    border: 1px solid #FDBA74;
}

.badge-emergency {
    background-color: var(--bg-soft-red);
    color: var(--red-text);
    border: 1px solid var(--red-border);
}

.stage-pill {
    font-size: 0.76rem;
    color: var(--text-muted);
    background-color: #F8FAFC;
    border: 1px solid var(--border-neutral);
    padding: 3px 10px;
    border-radius: 999px;
    font-weight: 500;
}

.clinical-title {
    font-size: 1.08rem;
    font-weight: 700;
    color: var(--text-primary);
    margin: 0 0 8px 0;
}

.clinical-body {
    font-size: 0.94rem;
    color: var(--text-secondary);
    line-height: 1.65;
    margin: 0 0 12px 0;
}

/* Prominent Emergency Alert Banner */
.emergency-banner {
    background-color: #FEF2F2;
    border: 1.5px solid #F87171;
    border-radius: 14px;
    padding: 14px 16px;
    margin-bottom: 14px;
    display: flex;
    align-items: flex-start;
    gap: 11px;
}

.emergency-banner-title {
    font-size: 0.92rem;
    font-weight: 700;
    color: #991B1B;
    margin: 0 0 4px 0;
}

.emergency-banner-text {
    font-size: 0.87rem;
    color: #7F1D1D;
    margin: 0;
    line-height: 1.5;
}

/* Structured Sections inside Clinical Card */
.clinical-section-title {
    font-size: 0.84rem;
    font-weight: 700;
    color: var(--text-primary);
    margin: 14px 0 6px 0;
    text-transform: uppercase;
    letter-spacing: 0.03em;
}

.clinical-list {
    margin: 0 0 10px 0;
    padding-left: 18px;
    color: var(--text-secondary);
    font-size: 0.91rem;
    line-height: 1.6;
}

.clinical-list li {
    margin-bottom: 5px;
}

/* Vital Summary Pills inside Response */
.vitals-grid {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin: 10px 0 14px 0;
}

.vital-chip {
    background-color: #FAF8FA;
    border: 1px solid var(--border-subtle);
    border-radius: 12px;
    padding: 7px 12px;
    font-size: 0.83rem;
    color: var(--text-primary);
}

.vital-chip strong {
    color: var(--text-primary);
}

.vital-chip-status-normal {
    border-color: var(--green-border);
    background-color: #F3FDF7;
}

.vital-chip-status-low {
    border-color: #BFDBFE;
    background-color: #EFF6FF;
}

.vital-chip-status-moderate,
.vital-chip-status-medium {
    border-color: #FDE047;
    background-color: #FEFCE8;
}

.vital-chip-status-high {
    border-color: #FDBA74;
    background-color: #FFF7ED;
}

.vital-chip-status-emergency {
    border-color: var(--red-border);
    background-color: #FFF5F5;
}

.vital-chip-status-unprovided,
.vital-chip-status-insufficient {
    border-color: #CBD5E1;
    background-color: #F8FAFC;
    color: #475569;
}

.clinical-card-insufficient {
    border-left: 4px solid #64748B;
}

.badge-insufficient {
    background-color: #F1F5F9;
    color: #334155;
    border: 1px solid #CBD5E1;
}

.timeframe-callout {
    margin: 12px 0 14px 0;
    padding: 10px 14px;
    border-radius: 12px;
    background-color: #F8FAFC;
    border: 1px solid #E2E8F0;
    font-size: 0.89rem;
    color: var(--text-primary);
    line-height: 1.5;
}

.timeframe-callout-emergency {
    background-color: #FEF2F2;
    border-color: #FCA5A5;
    color: #7F1D1D;
}

.timeframe-callout-high {
    background-color: #FFF7ED;
    border-color: #FDBA74;
    color: #9A3412;
}

.timeframe-callout-moderate {
    background-color: #FEFCE8;
    border-color: #FDE047;
    color: #713F12;
}

.timeframe-callout-low {
    background-color: #EFF6FF;
    border-color: #BFDBFE;
    color: #1E3A8A;
}

.timeframe-callout-normal {
    background-color: #ECFDF5;
    border-color: #86EFAC;
    color: #14532D;
}

.vital-assessment-list {
    display: flex;
    flex-direction: column;
    gap: 8px;
    margin: 8px 0 14px 0;
}

.vital-assessment-row {
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    justify-content: space-between;
    gap: 8px;
    padding: 9px 12px;
    border-radius: 10px;
    border: 1px solid var(--border-neutral);
    background-color: #FAFBFD;
    font-size: 0.86rem;
}

.vital-assessment-row-emergency {
    border-color: #FCA5A5;
    background-color: #FFF5F5;
}

.vital-assessment-row-high {
    border-color: #FDBA74;
    background-color: #FFF7ED;
}

.vital-assessment-row-moderate {
    border-color: #FDE047;
    background-color: #FEFCE8;
}

.vital-assessment-row-low {
    border-color: #BFDBFE;
    background-color: #EFF6FF;
}

.vital-assessment-row-normal {
    border-color: #86EFAC;
    background-color: #F3FDF7;
}

.vital-assessment-main {
    font-weight: 600;
    color: var(--text-primary);
}

.vital-assessment-interp {
    color: var(--text-secondary);
    font-size: 0.83rem;
    flex-basis: 100%;
    line-height: 1.45;
}

.reference-list {
    margin: 6px 0 0 0;
    padding-left: 18px;
    font-size: 0.84rem;
    color: var(--text-secondary);
}

.reference-list li {
    margin-bottom: 4px;
}

/* Source & Uncertainty Footer */
.source-footer {
    margin-top: 14px;
    padding-top: 12px;
    border-top: 1px solid #F1F5F9;
    font-size: 0.82rem;
    color: var(--text-muted);
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
}

.source-link {
    color: var(--accent-rose-dark) !important;
    text-decoration: none !important;
    font-weight: 600;
    display: inline-flex;
    align-items: center;
    gap: 4px;
}

.source-link:hover {
    text-decoration: underline !important;
}

.uncertainty-note {
    margin-top: 10px;
    background-color: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    padding: 9px 12px;
    font-size: 0.80rem;
    color: var(--text-muted);
    line-height: 1.5;
    display: flex;
    align-items: flex-start;
    gap: 8px;
}

/* Fixed Bottom Chat Input Styling */
[data-testid="stBottom"] {
    background: linear-gradient(180deg, rgba(255, 250, 249, 0) 0%, #FFFAF9 30%) !important;
    padding-top: 0.5rem !important;
    padding-bottom: 0.55rem !important;
}

[data-testid="stBottom"] > div {
    background: transparent !important;
}

[data-testid="stBottom"] [data-testid="stBottomBlockContainer"] {
    padding-top: 0.35rem !important;
    padding-bottom: 0.55rem !important;
    max-width: 980px !important;
}

[data-testid="stBottom"] [data-testid="stVerticalBlock"] {
    gap: 0.25rem !important;
}

.chat-bottom-disclaimer {
    font-size: 0.74rem;
    color: var(--text-muted);
    text-align: center;
    line-height: 1.4;
    margin-top: 6px;
    padding: 0 8px;
}

[data-testid="stChatInput"] {
    border: 1.5px solid #E8D2DC !important;
    border-radius: 18px !important;
    background-color: #FFFFFF !important;
    box-shadow: 0 4px 18px rgba(45, 34, 40, 0.06) !important;
    transition: border-color 0.2s ease, box-shadow 0.2s ease !important;
}

[data-testid="stChatInput"]:focus-within {
    border-color: var(--accent-rose) !important;
    box-shadow: 0 4px 20px rgba(174, 84, 124, 0.16) !important;
}

[data-testid="stChatInputSubmitButton"] {
    background-color: var(--accent-rose) !important;
    color: #FFFFFF !important;
    border-radius: 12px !important;
    transition: background-color 0.18s ease, transform 0.18s ease !important;
}

[data-testid="stChatInputSubmitButton"]:hover {
    background-color: var(--accent-rose-dark) !important;
    transform: scale(1.03);
}

/* Reference & Triage Cards */
.ref-card {
    background-color: #FFFFFF;
    border: 1px solid var(--border-subtle);
    border-radius: 16px;
    padding: 18px 20px;
    margin-bottom: 14px;
    box-shadow: 0 1px 4px rgba(15, 23, 42, 0.03);
}

.ref-card h4 {
    font-size: 1.0rem;
    font-weight: 700;
    color: var(--text-primary);
    margin: 0 0 10px 0;
}

.ref-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 8px 0;
    border-bottom: 1px solid #F4EEF1;
    font-size: 0.88rem;
    gap: 12px;
}

.ref-row:last-child {
    border-bottom: none;
}

.emergency-triage-card {
    background-color: #FFFFFF;
    border: 1px solid #FECACA;
    border-left: 4px solid #DC2626;
    border-radius: 16px;
    padding: 16px 20px;
    margin-bottom: 12px;
}

.emergency-triage-card h4 {
    color: #991B1B;
    font-size: 0.98rem;
    font-weight: 700;
    margin: 0 0 6px 0;
}

.emergency-triage-card p {
    color: var(--text-secondary);
    font-size: 0.89rem;
    margin: 0 0 6px 0;
    line-height: 1.55;
}

.subtle-disclaimer {
    font-size: 0.78rem;
    color: var(--text-muted);
    text-align: center;
    margin-top: 18px;
    padding: 10px 14px;
    background-color: #FAF8FA;
    border-radius: 12px;
    border: 1px solid var(--border-subtle);
}

/* Responsive adjustments */
@media (max-width: 768px) {
    .block-container {
        padding-left: 1rem !important;
        padding-right: 1rem !important;
        padding-top: 0.9rem !important;
    }
    .top-companion-bar {
        flex-wrap: wrap;
        gap: 8px;
    }
    .st-key-chat_home {
        padding-top: 0.5rem !important;
    }
    .st-key-chat_home .chat-welcome {
        flex-direction: column;
        text-align: center;
        padding: 20px 18px;
        gap: 14px;
    }
    .st-key-chat_home .chat-welcome p {
        margin: 0 auto;
        font-size: 0.9rem;
    }
    .st-key-chat_home .chat-welcome h1 {
        font-size: 1.35rem !important;
    }
    .st-key-chat_home .chat-welcome-art svg {
        width: 118px;
        height: 124px;
    }
    .st-key-chat_home .st-key-chat_home_suggestions .stButton > button,
    .st-key-chat_home .st-key-chat_home_suggestions .stButton > button[kind="secondary"],
    .st-key-chat_home .st-key-chat_home_suggestions .stButton > button[data-testid="stBaseButton-secondary"] {
        padding: 0.72rem 0.9rem !important;
        min-height: 48px !important;
    }
    .chat-bottom-disclaimer {
        font-size: 0.71rem;
    }
    .clinical-card {
        padding: 16px;
    }
    .chat-row {
        gap: 8px;
    }
    .chat-avatar {
        width: 32px;
        height: 32px;
    }
    .chat-avatar svg {
        width: 32px;
        height: 32px;
    }
    .chat-bubble-col-user {
        max-width: 86%;
    }
    .chat-bubble-col-assistant {
        max-width: 100%;
    }
    [class*="st-key-chat_toggle_"] {
        margin-left: 40px !important;
    }
}

/* =========================================================
   Direct Physiological Risk Calculator — Scoped UI Styles
   Strictly isolated to .st-key-calc_page
   ========================================================= */
.st-key-calc_page {
    display: flex;
    flex-direction: column;
    gap: 0.9rem;
}

.st-key-calc_page > [data-testid="stVerticalBlock"] {
    gap: 0.85rem !important;
}

/* Clean flat clinical header (no gradient, no heavy shadow) */
.st-key-calc_page .calc-header {
    display: flex;
    align-items: flex-start;
    gap: 14px;
    padding: 0 0 16px 0;
    margin-bottom: 4px;
    border-bottom: 1px solid var(--border-subtle);
    flex-wrap: wrap;
}

.st-key-calc_page .calc-header-icon {
    width: 40px;
    height: 40px;
    border-radius: 10px;
    background-color: var(--bg-soft-rose);
    border: 1px solid #F3D1DF;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    margin-top: 2px;
}

.st-key-calc_page .calc-header-text {
    flex: 1;
    min-width: 220px;
}

.st-key-calc_page .calc-header-text h2 {
    font-size: 1.32rem !important;
    font-weight: 700 !important;
    color: var(--text-primary) !important;
    margin: 0 0 4px 0 !important;
    letter-spacing: -0.015em;
    line-height: 1.25;
}

.st-key-calc_page .calc-header-text p {
    font-size: 0.88rem;
    color: var(--text-secondary);
    margin: 0;
    line-height: 1.5;
}

.st-key-calc_page .calc-required-note {
    font-size: 0.76rem;
    font-weight: 600;
    color: var(--accent-rose-dark);
    background-color: var(--bg-soft-rose);
    border: 1px solid #F3D1DF;
    border-radius: 999px;
    padding: 4px 10px;
    white-space: nowrap;
    align-self: center;
}

/* Flat hairline-bordered form sections */
.st-key-calc_sec_context,
.st-key-calc_sec_primary,
.st-key-calc_sec_symptoms {
    background-color: #FFFFFF !important;
    border: 1px solid var(--border-subtle) !important;
    border-radius: 12px !important;
    padding: 1.05rem 1.2rem 1.15rem 1.2rem !important;
    box-shadow: none !important;
}

.st-key-calc_sec_context > [data-testid="stVerticalBlock"],
.st-key-calc_sec_primary > [data-testid="stVerticalBlock"],
.st-key-calc_sec_symptoms > [data-testid="stVerticalBlock"] {
    gap: 0.7rem !important;
}

/* Section header typography */
.st-key-calc_page .calc-section-header {
    padding-bottom: 8px;
    margin-bottom: 2px;
    border-bottom: 1px solid #F5EDF1;
}

.st-key-calc_page .calc-section-title {
    font-size: 0.96rem;
    font-weight: 700;
    color: var(--text-primary);
    letter-spacing: -0.01em;
    line-height: 1.3;
}

.st-key-calc_page .calc-section-desc {
    font-size: 0.80rem;
    color: var(--text-muted);
    margin-top: 2px;
    line-height: 1.4;
}

/* Refined input labels & controls scoped strictly to calculator */
.st-key-calc_page [data-testid="stWidgetLabel"] p {
    font-size: 0.83rem !important;
    font-weight: 600 !important;
    color: #334155 !important;
}

.st-key-calc_page [data-testid="stNumberInputContainer"],
.st-key-calc_page [data-baseweb="select"] > div {
    background-color: #FFFFFF !important;
    border: 1px solid #DDD3D8 !important;
    border-radius: 9px !important;
    transition: border-color 0.15s ease, box-shadow 0.15s ease !important;
}

.st-key-calc_page [data-testid="stNumberInputContainer"]:focus-within,
.st-key-calc_page [data-baseweb="select"] > div:focus-within {
    border-color: var(--accent-rose) !important;
    box-shadow: 0 0 0 3px rgba(200, 90, 130, 0.12) !important;
}

.st-key-calc_page [data-testid="stNumberInput"] input {
    background-color: #FFFFFF !important;
    font-size: 0.90rem !important;
    color: var(--text-primary) !important;
}

.st-key-calc_page [data-testid="stNumberInputStepDown"],
.st-key-calc_page [data-testid="stNumberInputStepUp"] {
    background-color: transparent !important;
    color: var(--text-muted) !important;
    border-left: 1px solid #F1E8EC !important;
}

.st-key-calc_page [data-testid="stNumberInputStepDown"]:hover,
.st-key-calc_page [data-testid="stNumberInputStepUp"]:hover {
    background-color: var(--bg-soft-rose) !important;
    color: var(--accent-rose-dark) !important;
}

/* Compact, scannable checkbox groups */
.st-key-calc_urgent_group [data-testid="stVerticalBlock"],
.st-key-calc_other_group [data-testid="stVerticalBlock"] {
    gap: 0.28rem !important;
}

.st-key-calc_page .stCheckbox {
    margin: 0 !important;
}

.st-key-calc_page .stCheckbox label {
    padding: 5px 8px !important;
    border-radius: 8px !important;
    transition: background-color 0.14s ease !important;
    width: 100%;
    align-items: flex-start !important;
}

.st-key-calc_page .stCheckbox label:hover {
    background-color: #FAF6F8 !important;
}

.st-key-calc_page .stCheckbox label p {
    font-size: 0.855rem !important;
    font-weight: 500 !important;
    color: var(--text-primary) !important;
    line-height: 1.4 !important;
}

/* Urgent / Red-Flag Symptoms subtle red accent box */
.st-key-calc_urgent_group {
    background-color: #FFF9F9 !important;
    border: 1px solid #FECACA !important;
    border-left: 3.5px solid #DC2626 !important;
    border-radius: 10px !important;
    padding: 0.85rem 1rem 0.9rem 1rem !important;
    box-shadow: none !important;
}

.st-key-calc_urgent_group .stCheckbox label:hover {
    background-color: #FEF2F2 !important;
}

.st-key-calc_page .calc-urgent-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    flex-wrap: wrap;
    padding-bottom: 6px;
    margin-bottom: 4px;
    border-bottom: 1px solid #FEE2E2;
}

.st-key-calc_page .calc-urgent-title {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-size: 0.84rem;
    font-weight: 700;
    color: #991B1B;
}

.st-key-calc_page .calc-urgent-badge {
    font-size: 0.71rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: #991B1B;
    background-color: #FEE2E2;
    border: 1px solid #FECACA;
    border-radius: 999px;
    padding: 2px 8px;
}

/* Other Current Symptoms subtle neutral subgroup */
.st-key-calc_other_group {
    background-color: #FCFAFB !important;
    border: 1px solid #EFE3E8 !important;
    border-radius: 10px !important;
    padding: 0.85rem 1rem 0.9rem 1rem !important;
    box-shadow: none !important;
}

.st-key-calc_page .calc-subgroup-title {
    font-size: 0.84rem;
    font-weight: 700;
    color: var(--text-secondary);
    padding-bottom: 6px;
    margin-bottom: 4px;
    border-bottom: 1px solid #F3EAEF;
}

/* Prominent Evaluation Button */
.st-key-calc_action_bar {
    padding-top: 0.25rem;
}

.st-key-calc_action_bar .stButton > button[kind="primary"] {
    min-height: 48px !important;
    font-size: 0.95rem !important;
    font-weight: 600 !important;
    letter-spacing: 0.01em !important;
    border-radius: 12px !important;
    background-color: var(--accent-rose) !important;
    border: 1px solid var(--accent-rose) !important;
    box-shadow: 0 2px 6px rgba(200, 90, 130, 0.20) !important;
    transition: background-color 0.16s ease, box-shadow 0.16s ease !important;
}

.st-key-calc_action_bar .stButton > button[kind="primary"]:hover {
    background-color: var(--accent-rose-dark) !important;
    border-color: var(--accent-rose-dark) !important;
    box-shadow: 0 3px 10px rgba(166, 61, 101, 0.26) !important;
}

.st-key-calc_page .subtle-disclaimer {
    margin-top: 6px;
    background-color: #FFFFFF;
    border: 1px solid var(--border-subtle);
}

/* Calculator mobile responsiveness */
@media (max-width: 768px) {
    .st-key-calc_page .calc-header {
        padding-bottom: 12px;
        gap: 10px;
    }
    .st-key-calc_page .calc-header-text h2 {
        font-size: 1.18rem !important;
    }
    .st-key-calc_sec_context,
    .st-key-calc_sec_primary,
    .st-key-calc_sec_symptoms {
        padding: 0.85rem 0.9rem 0.95rem 0.9rem !important;
    }
    .st-key-calc_urgent_group,
    .st-key-calc_other_group {
        padding: 0.75rem 0.8rem !important;
    }
}

/* =========================================================
   Clinical Knowledge Base — Scoped UI Styles
   Strictly isolated to .st-key-kb_page
   ========================================================= */
.st-key-kb_page {
    display: flex;
    flex-direction: column;
    gap: 0.75rem;
}

.st-key-kb_page > [data-testid="stVerticalBlock"] {
    gap: 0.75rem !important;
}

/* Compact flat clinical header */
.st-key-kb_page .kb-header {
    display: flex;
    align-items: flex-start;
    gap: 14px;
    padding: 0 0 14px 0;
    margin-bottom: 2px;
    border-bottom: 1px solid var(--border-subtle);
    flex-wrap: wrap;
}

.st-key-kb_page .kb-header-icon {
    width: 40px;
    height: 40px;
    border-radius: 11px;
    background-color: var(--bg-soft-rose);
    border: 1px solid #F3D1DF;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    margin-top: 2px;
}

.st-key-kb_page .kb-header-text {
    flex: 1;
    min-width: 220px;
}

.st-key-kb_page .kb-header-text h2 {
    font-size: 1.32rem !important;
    font-weight: 700 !important;
    color: var(--text-primary) !important;
    margin: 0 0 4px 0 !important;
    letter-spacing: -0.015em;
    line-height: 1.25;
}

.st-key-kb_page .kb-header-text p {
    font-size: 0.88rem;
    color: var(--text-secondary);
    margin: 0;
    line-height: 1.5;
}

.st-key-kb_page .kb-count-pill {
    font-size: 0.76rem;
    font-weight: 600;
    color: var(--accent-rose-dark);
    background-color: var(--bg-soft-rose);
    border: 1px solid #F3D1DF;
    border-radius: 999px;
    padding: 4px 11px;
    white-space: nowrap;
    align-self: center;
}

/* Search & Filter Control Panel */
.st-key-kb_controls {
    background-color: #FCFAFB !important;
    border: 1px solid var(--border-subtle) !important;
    border-radius: 14px !important;
    padding: 0.9rem 1.05rem 0.95rem 1.05rem !important;
    box-shadow: none !important;
}

.st-key-kb_controls > [data-testid="stVerticalBlock"] {
    gap: 0.65rem !important;
}

.st-key-kb_page [data-testid="stTextInput"] > div > div {
    background-color: #FFFFFF !important;
    border: 1.5px solid #E5D3DC !important;
    border-radius: 11px !important;
    transition: border-color 0.16s ease, box-shadow 0.16s ease !important;
}

.st-key-kb_page [data-testid="stTextInput"] > div > div:focus-within {
    border-color: var(--accent-rose) !important;
    box-shadow: 0 0 0 3px rgba(200, 90, 130, 0.12) !important;
}

.st-key-kb_page [data-testid="stTextInput"] input {
    background-color: #FFFFFF !important;
    font-size: 0.92rem !important;
    color: var(--text-primary) !important;
    padding-top: 0.55rem !important;
    padding-bottom: 0.55rem !important;
}

.st-key-kb_page [data-baseweb="select"] > div {
    background-color: #FFFFFF !important;
    border: 1px solid #DDD3D8 !important;
    border-radius: 10px !important;
    transition: border-color 0.15s ease, box-shadow 0.15s ease !important;
}

.st-key-kb_page [data-baseweb="select"] > div:focus-within {
    border-color: var(--accent-rose) !important;
    box-shadow: 0 0 0 3px rgba(200, 90, 130, 0.12) !important;
}

.st-key-kb_page [data-testid="stWidgetLabel"] p {
    font-size: 0.78rem !important;
    font-weight: 600 !important;
    color: var(--text-muted) !important;
    text-transform: uppercase;
    letter-spacing: 0.04em;
}

/* Category Pills Styling */
.st-key-kb_page [data-testid="stButtonGroup"] button {
    border-radius: 999px !important;
    font-size: 0.81rem !important;
    font-weight: 500 !important;
    padding: 0.34rem 0.82rem !important;
    border: 1px solid #E8DCE2 !important;
    background-color: #FFFFFF !important;
    color: var(--text-secondary) !important;
    transition: all 0.15s ease !important;
}

.st-key-kb_page [data-testid="stButtonGroup"] button:hover {
    background-color: var(--bg-soft-rose) !important;
    border-color: #E5B9CA !important;
    color: var(--accent-rose-dark) !important;
}

.st-key-kb_page [data-testid="stButtonGroup"] button[aria-checked="true"],
.st-key-kb_page [data-testid="stButtonGroup"] button[kind="pillsActive"],
.st-key-kb_page [data-testid="stButtonGroup"] button[data-testid="stBaseButton-pillsActive"] {
    background-color: #FCE7F0 !important;
    border-color: #E5A6C0 !important;
    color: #9D2C56 !important;
    font-weight: 600 !important;
}

/* Results summary bar */
.st-key-kb_page .kb-results-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 8px;
    padding: 2px 2px 0 2px;
}

.st-key-kb_page .kb-results-count {
    font-size: 0.82rem;
    color: var(--text-muted);
    font-weight: 500;
}

.st-key-kb_page .kb-results-count strong {
    color: var(--text-primary);
}

/* Semantic RAG Search Highlight */
.st-key-kb_rag_highlight {
    background: linear-gradient(135deg, #FFFBFD 0%, #FDF4F8 100%) !important;
    border: 1px solid #F0CCD9 !important;
    border-left: 3.5px solid var(--accent-rose) !important;
    border-radius: 14px !important;
    padding: 0.9rem 1.05rem !important;
    box-shadow: none !important;
}

.st-key-kb_page .kb-rag-label {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-size: 0.72rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: var(--accent-rose-dark);
    margin-bottom: 4px;
}

/* Category Section Headings */
.st-key-kb_page .kb-category-heading {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    padding: 10px 0 6px 0;
    margin-top: 4px;
    border-bottom: 1px solid #F3EAEF;
}

.st-key-kb_page .kb-category-heading-left {
    display: flex;
    align-items: center;
    gap: 9px;
}

.st-key-kb_page .kb-category-icon {
    width: 30px;
    height: 30px;
    border-radius: 8px;
    background-color: var(--bg-soft-rose);
    border: 1px solid #F3D1DF;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}

.st-key-kb_page .kb-category-title {
    font-size: 0.98rem;
    font-weight: 700;
    color: var(--text-primary);
    letter-spacing: -0.01em;
}

.st-key-kb_page .kb-category-count {
    font-size: 0.74rem;
    font-weight: 600;
    color: var(--text-muted);
    background-color: #FAF6F8;
    border: 1px solid var(--border-subtle);
    border-radius: 999px;
    padding: 2px 9px;
}

/* Topic Cards */
.st-key-kb_page [class*="st-key-kb_card_"] {
    background-color: #FFFFFF !important;
    border: 1px solid var(--border-subtle) !important;
    border-radius: 14px !important;
    padding: 0.95rem 1.05rem 0.9rem 1.05rem !important;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.02) !important;
    transition: border-color 0.18s ease, box-shadow 0.18s ease, transform 0.18s ease !important;
}

.st-key-kb_page [class*="st-key-kb_card_"]:hover {
    border-color: #E5B9CA !important;
    box-shadow: 0 4px 14px rgba(200, 90, 130, 0.08) !important;
}

.st-key-kb_page [class*="st-key-kb_card_"] > [data-testid="stVerticalBlock"] {
    gap: 0.55rem !important;
}

.st-key-kb_page .kb-card-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    margin-bottom: 6px;
}

.st-key-kb_page .kb-card-icon-badge {
    width: 34px;
    height: 34px;
    border-radius: 9px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}

.st-key-kb_page .kb-card-priority-tag {
    font-size: 0.70rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.03em;
    padding: 2px 8px;
    border-radius: 999px;
    white-space: nowrap;
}

.st-key-kb_page .kb-card-priority-emergency {
    background-color: #FEF2F2;
    color: #991B1B;
    border: 1px solid #FECACA;
}

.st-key-kb_page .kb-card-priority-high {
    background-color: #FFF7ED;
    color: #C2410C;
    border: 1px solid #FED7AA;
}

.st-key-kb_page .kb-card-cat-tag {
    font-size: 0.71rem;
    font-weight: 600;
    color: var(--accent-rose-dark);
    background-color: var(--bg-soft-rose);
    border: 1px solid #F4D8E4;
    padding: 2px 8px;
    border-radius: 999px;
    white-space: nowrap;
}

.st-key-kb_page .kb-card-title {
    font-size: 0.96rem;
    font-weight: 700;
    color: var(--text-primary);
    line-height: 1.35;
    margin: 0 0 6px 0;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
    min-height: 2.55rem;
}

.st-key-kb_page .kb-card-desc {
    font-size: 0.84rem;
    color: var(--text-secondary);
    line-height: 1.5;
    margin: 0 0 10px 0;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
    min-height: 2.52rem;
}

.st-key-kb_page .kb-card-meta {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 6px;
    padding-top: 8px;
    border-top: 1px solid #F6EFF2;
}

.st-key-kb_page .kb-stage-chip {
    font-size: 0.74rem;
    font-weight: 500;
    color: #475569;
    background-color: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 999px;
    padding: 2px 9px;
    max-width: 100%;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}

.st-key-kb_page .kb-source-chip {
    font-size: 0.71rem;
    font-weight: 600;
    color: var(--text-muted);
    white-space: nowrap;
}

/* Read More button inside topic cards */
.st-key-kb_page [class*="st-key-kb_card_"] .stButton > button {
    background-color: #FDF7FA !important;
    border: 1px solid #F0D9E3 !important;
    border-radius: 10px !important;
    color: var(--accent-rose-dark) !important;
    font-size: 0.82rem !important;
    font-weight: 600 !important;
    padding: 0.42rem 0.85rem !important;
    justify-content: center !important;
    text-align: center !important;
    box-shadow: none !important;
}

.st-key-kb_page [class*="st-key-kb_card_"] .stButton > button:hover {
    background-color: #FCE7F0 !important;
    border-color: #DF9EB9 !important;
    color: #882348 !important;
    transform: none !important;
}

/* Reset filters & back buttons */
.st-key-kb_reset_wrap .stButton > button,
.st-key-kb_back_wrap .stButton > button {
    background-color: #FFFFFF !important;
    border: 1px solid var(--border-subtle) !important;
    border-radius: 10px !important;
    color: var(--text-secondary) !important;
    font-size: 0.82rem !important;
    font-weight: 600 !important;
    padding: 0.42rem 0.9rem !important;
    justify-content: center !important;
    box-shadow: none !important;
}

.st-key-kb_reset_wrap .stButton > button:hover,
.st-key-kb_back_wrap .stButton > button:hover {
    background-color: var(--bg-soft-rose) !important;
    border-color: #E5B9CA !important;
    color: var(--accent-rose-dark) !important;
    transform: none !important;
}

/* Detail View */
.st-key-kb_page .kb-detail-breadcrumb {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 0.81rem;
    color: var(--text-muted);
    padding: 6px 0 2px 0;
}

.st-key-kb_page .kb-detail-breadcrumb strong {
    color: var(--accent-rose-dark);
    font-weight: 600;
}

.st-key-kb_page .kb-detail-meta-bar {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 4px;
}

.st-key-kb_page .kb-related-heading {
    font-size: 0.92rem;
    font-weight: 700;
    color: var(--text-primary);
    margin: 12px 0 4px 0;
    padding-top: 10px;
    border-top: 1px solid var(--border-subtle);
}

/* Empty State */
.st-key-kb_page .kb-empty-state {
    text-align: center;
    background-color: #FCFAFB;
    border: 1px dashed #E5CED8;
    border-radius: 14px;
    padding: 28px 20px;
    margin-top: 6px;
}

.st-key-kb_page .kb-empty-state h4 {
    font-size: 1.0rem;
    font-weight: 700;
    color: var(--text-primary);
    margin: 0 0 6px 0;
}

.st-key-kb_page .kb-empty-state p {
    font-size: 0.86rem;
    color: var(--text-secondary);
    margin: 0;
}

/* Knowledge Base mobile responsiveness */
@media (max-width: 768px) {
    .st-key-kb_page .kb-header {
        padding-bottom: 10px;
        gap: 10px;
    }
    .st-key-kb_page .kb-header-text h2 {
        font-size: 1.18rem !important;
    }
    .st-key-kb_controls {
        padding: 0.75rem 0.85rem !important;
    }
    .st-key-kb_page .kb-card-title,
    .st-key-kb_page .kb-card-desc {
        min-height: auto;
    }
}

/* =========================================================
   Emergency Maternal Guidance Redesign (Scoped)
   ========================================================= */
.st-key-emg_page .emg-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 14px;
    padding: 2px 0 16px 0;
    margin-bottom: 18px;
    border-bottom: 1px solid var(--border-subtle);
}

.st-key-emg_page .emg-header-left {
    display: flex;
    align-items: center;
    gap: 14px;
    min-width: 0;
}

.st-key-emg_page .emg-header-icon {
    width: 44px;
    height: 44px;
    border-radius: 13px;
    background-color: var(--bg-soft-rose);
    border: 1px solid #F3D1DF;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}

.st-key-emg_page .emg-header-text h2 {
    font-size: 1.38rem !important;
    font-weight: 700 !important;
    color: var(--text-primary) !important;
    margin: 0 0 3px 0 !important;
    letter-spacing: -0.015em;
    line-height: 1.25;
}

.st-key-emg_page .emg-header-text p {
    font-size: 0.89rem;
    color: var(--text-secondary);
    margin: 0;
    line-height: 1.48;
}

.st-key-emg_page .emg-count-pill {
    font-size: 0.76rem;
    font-weight: 600;
    color: var(--accent-rose-dark);
    background-color: var(--bg-soft-rose);
    border: 1px solid #F3D1DF;
    border-radius: 999px;
    padding: 5px 12px;
    white-space: nowrap;
}

/* Prominent Top Emergency Alert Banner */
.st-key-emg_page .emg-alert-banner {
    display: flex;
    align-items: flex-start;
    gap: 14px;
    background: linear-gradient(135deg, #FEF2F2 0%, #FFF7F7 100%);
    border: 1px solid #FECACA;
    border-left: 4px solid #DC2626;
    border-radius: 16px;
    padding: 18px 20px;
    margin-bottom: 20px;
    box-shadow: 0 2px 10px rgba(220, 38, 38, 0.06);
}

.st-key-emg_page .emg-alert-icon {
    width: 40px;
    height: 40px;
    border-radius: 11px;
    background-color: #FEE2E2;
    border: 1px solid #FECACA;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    margin-top: 1px;
}

.st-key-emg_page .emg-alert-body {
    flex: 1;
    min-width: 0;
}

.st-key-emg_page .emg-alert-kicker {
    font-size: 0.73rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: #B91C1C;
    margin: 0 0 5px 0;
}

.st-key-emg_page .emg-alert-text {
    font-size: 0.93rem;
    font-weight: 500;
    color: #7F1D1D;
    line-height: 1.55;
    margin: 0 0 12px 0;
}

.st-key-emg_page .emg-alert-cues {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
}

.st-key-emg_page .emg-cue-chip {
    display: inline-flex;
    align-items: center;
    font-size: 0.76rem;
    font-weight: 600;
    color: #991B1B;
    background-color: #FFFFFF;
    border: 1px solid #FECACA;
    border-radius: 999px;
    padding: 4px 11px;
    line-height: 1.3;
}

/* 2-Column Interactive Emergency Guidance Cards */
.st-key-emg_page .emg-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 16px;
    align-items: stretch;
}

.st-key-emg_page .emg-card,
.st-key-emg_page [class*="st-key-emg_card_"] {
    background-color: #FFFFFF !important;
    border: 1px solid var(--border-subtle) !important;
    border-radius: 16px !important;
    padding: 18px 20px 18px 20px !important;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.03) !important;
    transition: border-color 0.18s ease, box-shadow 0.18s ease !important;
}

.st-key-emg_page .emg-card:hover,
.st-key-emg_page [class*="st-key-emg_card_"]:hover {
    border-color: #E5B9CA !important;
    box-shadow: 0 6px 18px rgba(200, 90, 130, 0.08) !important;
}

.st-key-emg_page [class*="st-key-emg_card_"] > [data-testid="stVerticalBlock"] {
    gap: 0.85rem !important;
}

.st-key-emg_page .emg-card-inner {
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 14px;
}

/* Clickable Recommended Action Button (replaces separate View Details button) */
.st-key-emg_page [class*="st-key-emg_card_"] .stButton > button {
    background-color: #FEF2F2 !important;
    border: 1px solid #FECACA !important;
    border-left: 3.5px solid #DC2626 !important;
    border-radius: 12px !important;
    padding: 12px 14px !important;
    text-align: left !important;
    justify-content: flex-start !important;
    align-items: flex-start !important;
    height: auto !important;
    min-height: 0 !important;
    box-shadow: none !important;
    cursor: pointer !important;
    transition: background-color 0.16s ease, border-color 0.16s ease, box-shadow 0.16s ease, transform 0.14s ease !important;
}

.st-key-emg_page [class*="st-key-emg_card_"] .stButton > button:hover {
    background-color: #FEE2E2 !important;
    border-color: #FCA5A5 !important;
    border-left-color: #B91C1C !important;
    box-shadow: 0 3px 10px rgba(220, 38, 38, 0.10) !important;
    transform: translateY(-1px);
}

.st-key-emg_page [class*="st-key-emg_card_"] .stButton > button:focus-visible {
    outline: 2px solid #DC2626 !important;
    outline-offset: 2px !important;
}

.st-key-emg_page [class*="st-key-emg_card_"] .stButton > button > div {
    width: 100% !important;
    text-align: left !important;
}

.st-key-emg_page [class*="st-key-emg_card_"] .stButton > button p:first-child {
    font-size: 0.72rem !important;
    font-weight: 700 !important;
    text-transform: uppercase !important;
    letter-spacing: 0.05em !important;
    color: #B91C1C !important;
    margin: 0 0 5px 0 !important;
    line-height: 1.3 !important;
}

.st-key-emg_page [class*="st-key-emg_card_"] .stButton > button p:last-child {
    font-size: 0.86rem !important;
    font-weight: 600 !important;
    color: #7F1D1D !important;
    line-height: 1.52 !important;
    margin: 0 !important;
    white-space: normal !important;
}

.st-key-emg_page .emg-card-body {
    display: flex;
    flex-direction: column;
    gap: 10px;
}

.st-key-emg_page .emg-card-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
}

.st-key-emg_page .emg-card-icon {
    width: 40px;
    height: 40px;
    border-radius: 11px;
    background-color: var(--bg-soft-rose);
    border: 1px solid #F3D1DF;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}

.st-key-emg_page .emg-urgency-pill {
    font-size: 0.71rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--accent-rose-dark);
    background-color: #FDF2F6;
    border: 1px solid #F3D1DF;
    border-radius: 999px;
    padding: 3px 10px;
    white-space: nowrap;
}

.st-key-emg_page .emg-card-title {
    font-size: 0.99rem !important;
    font-weight: 700 !important;
    color: var(--text-primary) !important;
    line-height: 1.38;
    margin: 2px 0 0 0 !important;
    letter-spacing: -0.01em;
}

.st-key-emg_page .emg-card-why {
    display: flex;
    flex-direction: column;
    gap: 3px;
}

.st-key-emg_page .emg-why-label {
    font-size: 0.72rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: var(--text-muted);
}

.st-key-emg_page .emg-why-text {
    font-size: 0.87rem;
    color: var(--text-secondary);
    line-height: 1.55;
    margin: 0;
}

/* Prominently Highlighted Recommended Action Box */
.st-key-emg_page .emg-action-box {
    background-color: #FEF2F2;
    border: 1px solid #FECACA;
    border-left: 3.5px solid #DC2626;
    border-radius: 12px;
    padding: 12px 14px;
    margin-top: auto;
}

.st-key-emg_page .emg-action-label {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    font-size: 0.72rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: #B91C1C;
    margin-bottom: 5px;
}

.st-key-emg_page .emg-action-text {
    font-size: 0.86rem;
    font-weight: 600;
    color: #7F1D1D;
    line-height: 1.52;
    margin: 0;
}

/* =========================================================
   Emergency Guidance Standalone Details Page (Scoped)
   ========================================================= */
.st-key-emg_back_wrap .stButton > button {
    background-color: #FFFFFF !important;
    border: 1px solid var(--border-subtle) !important;
    border-radius: 10px !important;
    color: var(--text-secondary) !important;
    font-size: 0.83rem !important;
    font-weight: 600 !important;
    padding: 0.44rem 0.9rem !important;
    justify-content: center !important;
    box-shadow: none !important;
}

.st-key-emg_back_wrap .stButton > button:hover {
    background-color: var(--bg-soft-rose) !important;
    border-color: #E5B9CA !important;
    color: var(--accent-rose-dark) !important;
}

.st-key-emg_page .emg-detail-breadcrumb {
    display: flex;
    align-items: center;
    font-size: 0.82rem;
    color: var(--text-muted);
    padding: 4px 0;
}

.st-key-emg_page .emg-detail-breadcrumb strong {
    color: var(--accent-rose-dark);
    font-weight: 600;
}

.st-key-emg_page .emg-detail-hero {
    display: flex;
    align-items: flex-start;
    gap: 16px;
    background: linear-gradient(135deg, #FFFFFF 0%, #FDF7FA 100%);
    border: 1px solid var(--border-subtle);
    border-radius: 18px;
    padding: 22px 24px;
    margin: 8px 0 18px 0;
}

.st-key-emg_page .emg-detail-icon {
    width: 48px;
    height: 48px;
    border-radius: 14px;
    background-color: var(--bg-soft-rose);
    border: 1px solid #F3D1DF;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}

.st-key-emg_page .emg-detail-hero-body {
    flex: 1;
    min-width: 0;
}

.st-key-emg_page .emg-detail-badges {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
    margin-bottom: 8px;
}

.st-key-emg_page .emg-stage-pill {
    font-size: 0.74rem;
    font-weight: 600;
    color: #475569;
    background-color: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 999px;
    padding: 3px 10px;
}

.st-key-emg_page .emg-detail-title {
    font-size: 1.32rem !important;
    font-weight: 700 !important;
    color: var(--text-primary) !important;
    line-height: 1.3;
    margin: 0 0 6px 0 !important;
    letter-spacing: -0.015em;
}

.st-key-emg_page .emg-detail-source {
    font-size: 0.80rem;
    color: var(--text-muted);
    margin: 0;
}

.st-key-emg_page .emg-detail-action-banner {
    display: flex;
    align-items: flex-start;
    gap: 14px;
    background: linear-gradient(135deg, #FEF2F2 0%, #FFF7F7 100%);
    border: 1px solid #FECACA;
    border-left: 4px solid #DC2626;
    border-radius: 16px;
    padding: 18px 20px;
    margin-bottom: 16px;
    box-shadow: 0 2px 10px rgba(220, 38, 38, 0.06);
}

.st-key-emg_page .emg-detail-action-text {
    font-size: 0.96rem;
    font-weight: 600;
    color: #7F1D1D;
    line-height: 1.58;
    margin: 0;
}

.st-key-emg_page .emg-detail-why-card {
    background-color: #FFFFFF;
    border: 1px solid var(--border-subtle);
    border-left: 3.5px solid var(--accent-rose);
    border-radius: 14px;
    padding: 16px 20px;
    margin-bottom: 18px;
}

.st-key-emg_page .emg-detail-section-kicker {
    font-size: 0.72rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: var(--accent-rose-dark);
    margin-bottom: 5px;
}

.st-key-emg_page .emg-detail-why-text {
    font-size: 0.92rem;
    color: var(--text-primary);
    line-height: 1.58;
    margin: 0;
}

.st-key-emg_page .emg-detail-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 16px;
}

.st-key-emg_page .emg-detail-section {
    background-color: #FFFFFF;
    border: 1px solid var(--border-subtle);
    border-radius: 16px;
    padding: 18px 20px;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.02);
}

.st-key-emg_page .emg-detail-section-caution {
    background-color: #FFFCFD;
    border-color: #F3D1DF;
}

.st-key-emg_page .emg-detail-section-title {
    font-size: 0.94rem !important;
    font-weight: 700 !important;
    color: var(--text-primary) !important;
    margin: 0 0 10px 0 !important;
    padding-bottom: 8px;
    border-bottom: 1px solid #F4EAEF;
}

.st-key-emg_page .emg-detail-list,
.st-key-emg_page .emg-detail-ordered-list {
    margin: 0;
    padding-left: 1.15rem;
    color: var(--text-secondary);
    font-size: 0.87rem;
    line-height: 1.58;
}

.st-key-emg_page .emg-detail-list li,
.st-key-emg_page .emg-detail-ordered-list li {
    margin-bottom: 7px;
}

.st-key-emg_page .emg-detail-list li:last-child,
.st-key-emg_page .emg-detail-ordered-list li:last-child {
    margin-bottom: 0;
}

/* Clinical Attribution Footer */
.st-key-emg_page .emg-disclaimer {
    font-size: 0.80rem;
    color: var(--text-muted);
    text-align: center;
    margin-top: 20px;
    padding: 12px 16px;
    background-color: #FAF6F8;
    border-radius: 12px;
    border: 1px solid var(--border-subtle);
    line-height: 1.5;
}

/* Emergency Guidance Responsive Breakpoint */
@media (max-width: 768px) {
    .st-key-emg_page .emg-header {
        padding-bottom: 12px;
        margin-bottom: 14px;
    }
    .st-key-emg_page .emg-header-text h2 {
        font-size: 1.2rem !important;
    }
    .st-key-emg_page .emg-alert-banner,
    .st-key-emg_page .emg-detail-action-banner,
    .st-key-emg_page .emg-detail-hero {
        flex-direction: column;
        padding: 15px 16px;
        gap: 10px;
    }
    .st-key-emg_page .emg-grid,
    .st-key-emg_page .emg-detail-grid {
        grid-template-columns: 1fr;
        gap: 12px;
    }
    .st-key-emg_page .emg-card,
    .st-key-emg_page [class*="st-key-emg_card_"],
    .st-key-emg_page .emg-detail-section {
        padding: 15px 16px !important;
    }
    .st-key-emg_page .emg-detail-title {
        font-size: 1.15rem !important;
    }
}
</style>
        """,
        unsafe_allow_html=True,
    )
