import os
import json
import joblib
import numpy as np
import re
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

STORE_PATH = os.path.join(os.path.dirname(__file__), "vectorstore", "guidelines_embeddings.joblib")
GUIDELINES_JSON_PATH = os.path.join(os.path.dirname(__file__), "data", "verified_clinical_guidelines.json")

_model = None
_store = None
_store_mtime = None
_guidelines_dict = None
_guidelines_mtime = None


def reload_rag_store():
    global _store, _store_mtime, _guidelines_dict, _guidelines_mtime
    _store = None
    _store_mtime = None
    _guidelines_dict = None
    _guidelines_mtime = None
    get_guidelines_data()
    get_rag_resources()


def get_guidelines_data():
    global _guidelines_dict, _guidelines_mtime
    mtime = os.path.getmtime(GUIDELINES_JSON_PATH) if os.path.exists(GUIDELINES_JSON_PATH) else None
    if _guidelines_dict is None or _guidelines_mtime != mtime:
        try:
            with open(GUIDELINES_JSON_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                _guidelines_dict = {item.get("id", f"KB-{i+1:03d}"): item for i, item in enumerate(data)}
                _guidelines_dict["_list"] = data
                _guidelines_mtime = mtime
        except Exception as e:
            print(f"Warning loading guidelines json: {e}")
            _guidelines_dict = {}
    return _guidelines_dict


def list_all_guidelines() -> list:
    """Return all verified clinical guidelines for browsing in the Knowledge Base."""
    data = get_guidelines_data()
    return list(data.get("_list", []))


def _build_document_text(item: dict) -> str:
    triggers = ", ".join(item.get("clinical_triggers", []))
    return (
        f"Topic: {item.get('topic', '')}. "
        f"Subtopic: {item.get('subtopic', '')}. "
        f"Stage: {item.get('pregnancy_stage', '')}. "
        f"Triggers: {triggers}. "
        f"Summary: {item.get('summary', '')} "
        f"Recommendation: {item.get('recommendation', '')}"
    )


def rebuild_embeddings_store(model=None):
    """Rebuild and persist guidelines_embeddings.joblib from verified_clinical_guidelines.json."""
    items = list_all_guidelines()
    if not items:
        return None
    if model is None:
        model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    docs = [_build_document_text(item) for item in items]
    embeddings = model.encode(docs, convert_to_numpy=True, normalize_embeddings=True)
    store = {
        "documents": docs,
        "metadatas": items,
        "embeddings": embeddings,
    }
    os.makedirs(os.path.dirname(STORE_PATH), exist_ok=True)
    joblib.dump(store, STORE_PATH)
    return store


def get_rag_resources():
    global _model, _store, _store_mtime
    if _model is None:
        try:
            _model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
        except Exception as e:
            print(f"Warning loading embedding model: {e}")
            _model = None

    mtime = os.path.getmtime(STORE_PATH) if os.path.exists(STORE_PATH) else None
    if _store is None or _store_mtime != mtime:
        try:
            _store = joblib.load(STORE_PATH)
            _store_mtime = mtime
        except Exception as e:
            print(f"Warning loading store: {e}")
            _store = None

    # Auto-sync embeddings if verified_clinical_guidelines.json has new/updated entries
    guidelines_list = list_all_guidelines()
    if _model is not None and guidelines_list:
        store_ids = [m.get("id") for m in _store.get("metadatas", [])] if _store else []
        json_ids = [g.get("id") for g in guidelines_list]
        if _store is None or store_ids != json_ids:
            try:
                _store = rebuild_embeddings_store(_model)
                _store_mtime = os.path.getmtime(STORE_PATH) if os.path.exists(STORE_PATH) else None
            except Exception as e:
                print(f"Warning rebuilding embeddings store: {e}")

    return _model, _store


RED_FLAG_KEYWORDS = [
    "heavy bleeding", "bright red blood", "vaginal bleeding", "seizure", "passed out",
    "baby not moving", "no movement", "decreased fetal movement", "loss of fluid",
    "water broke early", "severe headache", "blurry vision", "vision changes",
    "unbearable pain", "chest pain", "trouble breathing", "shortness of breath"
]

SIMPLE_GREETING_PATTERNS = [
    r"^\s*(?:hello|hi|hey|heyy|heya|hiya|hlo|greetings|namaste|namaskar|good\s+(?:morning|afternoon|evening|day)|howdy)(?:\s+there|\s+svasti)?[\s!.,?]*$",
    r"^\s*(?:hi|hello|hey)\s+svasti[\s!.,?]*$"
]

CAPABILITY_PATTERNS = [
    r"^\s*(?:who\s+are\s+you|what\s+can\s+you\s+do|what\s+is\s+svasti|introduce\s+yourself|tell\s+me\s+about\s+yourself|help\b|help\s+me)\b"
]


def is_simple_greeting(query: str) -> bool:
    query_clean = query.strip().lower()
    return any(re.search(pattern, query_clean) for pattern in SIMPLE_GREETING_PATTERNS)


def is_capability_query(query: str) -> bool:
    query_clean = query.strip().lower()
    return any(re.search(pattern, query_clean) for pattern in CAPABILITY_PATTERNS)


def get_simple_greeting_response(query: str) -> str:
    query_clean = query.strip().lower()
    if "good morning" in query_clean:
        return "Good morning! I'm here to support you with evidence-based pregnancy guidance and maternal vitals checks. How can I help you today?"
    elif "good afternoon" in query_clean:
        return "Good afternoon! I'm here to support you with evidence-based pregnancy guidance and maternal vitals checks. How can I help you today?"
    elif "good evening" in query_clean:
        return "Good evening! I'm here to support you with evidence-based pregnancy guidance and maternal vitals checks. How can I help you today?"
    return "Hello! I'm here to support you with evidence-based pregnancy guidance and maternal vitals checks. How can I help you today?"


def retrieve_clinical_guidance(query: str, top_k: int = 1) -> dict:
    query_lower = query.lower().strip()
    is_emergency = any(kw in query_lower for kw in RED_FLAG_KEYWORDS)

    # 1. Check for casual simple greetings
    if is_simple_greeting(query_lower) and not is_emergency:
        return {
            "status": "simple_greeting",
            "is_emergency": False,
            "priority_level": "normal",
            "message": get_simple_greeting_response(query_lower),
            "confidence_score": 100.0
        }

    # 2. Check for explicit capability or intro questions
    if is_capability_query(query_lower) and not is_emergency:
        return {
            "status": "introduction",
            "is_emergency": False,
            "priority_level": "normal",
            "confidence_score": 100.0,
            "title": "Welcome to your Maternal & Family Health AI Assistant",
            "intro": (
                "I provide clear, compassionate, evidence-based pregnancy guidance grounded in **WHO and ACOG** clinical guidelines, "
                "alongside physiological vitals screening to help you know what is routine, what needs follow-up, and when to seek urgent care."
            ),
            "capabilities": [
                {
                    "title": "Physiological Vitals Check",
                    "desc": "Share blood pressure, blood glucose, age, or heart rate for a color-coded screening summary."
                },
                {
                    "title": "Verified WHO & ACOG Guidelines",
                    "desc": "Ask pregnancy, nutrition, milestone, labor, or postpartum questions backed by trusted obstetric references."
                },
                {
                    "title": "Warning Signs & Emergency Guidance",
                    "desc": "Quickly recognize red-flag symptoms such as preeclampsia signs, bleeding, or reduced fetal movement."
                }
            ],
            "sample_prompts": [
                "BP 145/95, Sugar 9.2, Age 33",
                "What is recommended for 2nd trimester nutrition and hydration?",
                "What are the early warning signs of preeclampsia?"
            ]
        }

    model, store = get_rag_resources()
    if model is None or store is None:
        return {
            "status": "fallback",
            "is_emergency": is_emergency,
            "priority_level": "high" if is_emergency else "medium",
            "message": "Our clinical guideline library is temporarily unavailable. If you are experiencing urgent symptoms, please contact your maternity care team or emergency services right away.",
            "confidence_score": 0.0
        }

    # Generate query embedding
    query_vec = model.encode([query], convert_to_numpy=True, normalize_embeddings=True)

    # Calculate cosine similarities
    similarities = cosine_similarity(query_vec, store["embeddings"])[0]
    best_idx = int(np.argmax(similarities))
    best_score = float(similarities[best_idx])

    # Guardrail threshold: similarity below 0.35 indicates low relevance
    if best_score < 0.35:
        return {
            "status": "low_confidence",
            "is_emergency": is_emergency,
            "priority_level": "high" if is_emergency else "medium",
            "message": (
                "I do not have a verified WHO or ACOG guideline in my library that closely matches this specific question. "
                "To avoid giving incomplete or inaccurate medical advice, please discuss this directly with your obstetrician, midwife, or healthcare provider."
            ),
            "confidence_score": round(best_score * 100, 2)
        }

    best_meta = store["metadatas"][best_idx]

    # Dynamically bind fresh structured data from verified_clinical_guidelines.json
    g_data = get_guidelines_data()
    meta_id = best_meta.get("id")
    if meta_id and meta_id in g_data:
        fresh_item = g_data[meta_id]
    elif "_list" in g_data and best_idx < len(g_data["_list"]):
        fresh_item = g_data["_list"][best_idx]
    else:
        fresh_item = best_meta

    # Determine effective priority level and emergency status
    raw_priority = fresh_item.get("priority_level")
    if not raw_priority:
        raw_priority = "high" if fresh_item.get("status_type") == "emergency" else "normal"

    effective_emergency = is_emergency or (raw_priority == "high") or (fresh_item.get("status_type") == "emergency")
    effective_priority = "high" if effective_emergency else raw_priority

    return {
        "status": "success",
        "id": fresh_item.get("id", ""),
        "is_emergency": effective_emergency,
        "priority_level": effective_priority,
        "status_type": fresh_item.get("status_type", "emergency" if effective_emergency else "routine"),
        "topic": fresh_item.get("topic", "Clinical Guidance"),
        "subtopic": fresh_item.get("subtopic", ""),
        "pregnancy_stage": fresh_item.get("pregnancy_stage", "All Trimesters"),
        "evidence_level": fresh_item.get("evidence_level", "Level A"),
        "summary": fresh_item.get("summary", ""),
        "recommendation": fresh_item.get("recommendation", ""),
        "recommended_actions": fresh_item.get("recommended_actions", []),
        "when_to_seek_care": fresh_item.get("when_to_seek_care", []),
        "source_org": fresh_item.get("source_org", "ACOG / WHO"),
        "guideline_reference": fresh_item.get("guideline_reference", ""),
        "source_url": fresh_item.get("source_url", "#"),
        "confidence_score": round(best_score * 100, 2)
    }
