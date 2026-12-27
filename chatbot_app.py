import streamlit as st

from ui.components import (
    render_calculator_view,
    render_chat_view,
    render_emergency_guidance_view,
    render_knowledge_base_view,
    render_sidebar,
    render_vitals_reference_view,
)
from ui.history import init_chat_sessions
from ui.styles import inject_custom_css

st.set_page_config(
    page_title="Maternal & Family Health AI Assistant",
    page_icon="🤰",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_custom_css()
init_chat_sessions()

if "active_view" not in st.session_state:
    st.session_state.active_view = "assistant"
if "pregnancy_stage" not in st.session_state:
    st.session_state.pregnancy_stage = "All / Unspecified"
if "gestational_weeks" not in st.session_state:
    st.session_state.gestational_weeks = 0
if "sidebar_risk_factors" not in st.session_state:
    st.session_state.sidebar_risk_factors = []

render_sidebar()

view = st.session_state.active_view
if view == "assistant":
    render_chat_view()
elif view == "calculator":
    render_calculator_view()
elif view == "knowledge_base":
    render_knowledge_base_view()
elif view == "emergency":
    render_emergency_guidance_view()
elif view == "vitals_ref":
    render_vitals_reference_view()
else:
    render_chat_view()
