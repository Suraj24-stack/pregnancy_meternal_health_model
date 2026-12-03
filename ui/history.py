"""Multi-session Chat History, New Chat, Clear Chat, and Export Chat utilities."""

import uuid
from datetime import datetime
import streamlit as st


def _new_session_dict() -> dict:
    now = datetime.now()
    return {
        "id": uuid.uuid4().hex[:8],
        "title": "New Consultation",
        "created_at": now.strftime("%b %d, %I:%M %p"),
        "updated_at": now.strftime("%I:%M %p"),
        "messages": [],
    }


def init_chat_sessions() -> None:
    """Ensure chat session structures and active view exist in st.session_state."""
    if "chat_sessions" not in st.session_state or not st.session_state.chat_sessions:
        first = _new_session_dict()
        st.session_state.chat_sessions = {first["id"]: first}
        st.session_state.chat_order = [first["id"]]
        st.session_state.active_session_id = first["id"]

    if "active_view" not in st.session_state:
        st.session_state.active_view = "assistant"


def get_active_session() -> dict:
    init_chat_sessions()
    sid = st.session_state.active_session_id
    if sid not in st.session_state.chat_sessions:
        sid = st.session_state.chat_order[0]
        st.session_state.active_session_id = sid
    return st.session_state.chat_sessions[sid]


def create_new_chat() -> dict:
    """Create a fresh chat session and switch to the AI Health Assistant view."""
    init_chat_sessions()
    current = get_active_session()
    # Reuse current empty session instead of piling up blank chats
    if len(current["messages"]) == 0:
        st.session_state.active_view = "assistant"
        return current

    session = _new_session_dict()
    st.session_state.chat_sessions[session["id"]] = session
    st.session_state.chat_order.insert(0, session["id"])
    st.session_state.active_session_id = session["id"]
    st.session_state.active_view = "assistant"
    return session


def switch_chat(session_id: str) -> None:
    init_chat_sessions()
    if session_id in st.session_state.chat_sessions:
        st.session_state.active_session_id = session_id
        st.session_state.active_view = "assistant"


def clear_current_chat() -> None:
    session = get_active_session()
    session["messages"] = []
    session["title"] = "New Consultation"
    session["updated_at"] = datetime.now().strftime("%I:%M %p")


def append_message(role: str, content: str, structured: dict | None = None, plain_text: str | None = None) -> None:
    session = get_active_session()
    msg = {
        "role": role,
        "content": content,
        "structured": structured,
        "plain_text": plain_text or content,
        "timestamp": datetime.now().strftime("%I:%M %p"),
    }
    session["messages"].append(msg)
    session["updated_at"] = msg["timestamp"]

    # Auto-title the session from the first user prompt
    if role == "user" and session["title"] == "New Consultation":
        cleaned = " ".join(content.strip().split())
        session["title"] = (cleaned[:34] + "...") if len(cleaned) > 34 else cleaned


def export_chat_text(session: dict) -> str:
    """Format the consultation transcript as clean, readable plain text for download."""
    lines = [
        "MATERNAL & FAMILY HEALTH AI ASSISTANT — CONSULTATION SUMMARY",
        f"Session: {session.get('title', 'Consultation')}",
        f"Exported: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        "=" * 64,
        "",
    ]

    if not session.get("messages"):
        lines.append("No messages recorded in this session yet.")
    else:
        for msg in session["messages"]:
            speaker = "YOU" if msg["role"] == "user" else "MATERNAL HEALTH ASSISTANT"
            ts = msg.get("timestamp", "")
            lines.append(f"[{speaker} - {ts}]")
            lines.append(msg.get("plain_text", msg.get("content", "")))
            lines.append("")
            lines.append("-" * 48)
            lines.append("")

    lines.append(
        "MEDICAL DISCLAIMER: This summary is for educational and clinical decision-support "
        "purposes only. It is not a medical diagnosis. Always confirm clinical decisions with "
        "your obstetrician, midwife, or qualified healthcare provider."
    )
    return "\n".join(lines)
