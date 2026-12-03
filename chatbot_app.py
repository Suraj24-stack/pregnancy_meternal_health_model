"""Maternal & Family Health AI Assistant — Streamlit Application Entrypoint."""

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
    page_icon="🩷",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_custom_css()
init_chat_sessions()
render_sidebar()

active_view = st.session_state.get("active_view", "assistant")

if active_view == "assistant":
    render_chat_view()
elif active_view == "calculator":
    render_calculator_view()
elif active_view == "knowledge_base":
    render_knowledge_base_view()
elif active_view == "emergency":
    render_emergency_guidance_view()
elif active_view == "vitals_ref":
    render_vitals_reference_view()
else:
    render_chat_view()
