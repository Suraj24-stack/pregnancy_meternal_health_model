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
    return _model, _store

RED_FLAG_KEYWORDS = [
    "heavy bleeding", "bright red blood", "seizure", "passed out", 
    "baby not moving", "no movement", "loss of fluid", "water broke early",
    "severe headache", "blurry vision", "unbearable pain"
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
        return "🌸 Good morning! How can I help you today?"
    elif "good afternoon" in query_clean:
        return "🌸 Good afternoon! How can I help you today?"
    elif "good evening" in query_clean:
        return "🌸 Good evening! How can I help you today?"
    return "🌸 Hello! How can I help you today?"

def retrieve_clinical_guidance(query: str, top_k: int = 1) -> dict:
    query_lower = query.lower().strip()
    is_emergency = any(kw in query_lower for kw in RED_FLAG_KEYWORDS)

    # 1. Check for casual simple greetings
    if is_simple_greeting(query_lower) and not is_emergency:
        return {
            "status": "simple_greeting",
            "is_emergency": False,
            "message": get_simple_greeting_response(query_lower),
            "confidence_score": 100.0
        }

    # 2. Check for explicit capability or intro questions
    if is_capability_query(query_lower) and not is_emergency:
        return {
            "status": "introduction",
            "is_emergency": False,
            "confidence_score": 100.0,
            "title": "Hello! I am Svasti AI Assistant, how can I help you today?",
            "intro": (
                "I am your dedicated **Maternal & Family Health AI Companion**, designed to provide clear, "
                "evidence-based prenatal guidance and real-time physiological risk evaluation to support you throughout pregnancy."
            ),
            "capabilities": [
                {
                    "icon": "🩺",
                    "title": "Physiological Risk Assessment",
                    "desc": "Input maternal vitals (BP, Blood Glucose, Age, etc.) for instant ML-driven risk evaluation."
                },
                {
                    "icon": "📋",
                    "title": "Verified Clinical Guidelines",
                    "desc": "Ask questions answered by evidence-based ACOG & WHO maternal health standards."
                },
                {
                    "icon": "🥗",
                    "title": "Nutrition & Lifestyle Advice",
                    "desc": "Get recommendations on safe prenatal foods, caffeine thresholds, vitamins, and wellness."
                },
                {
                    "icon": "⚠️",
                    "title": "Warning Signs & Red Flags",
                    "desc": "Detect crucial alert symptoms such as preeclampsia signs, severe headaches, or emergency indicators."
                }
            ],
            "sample_prompts": [
                "BP 140/90, Sugar 8.5, Age 32",
                "Can I drink coffee and what foods should I avoid?",
                "What are the warning signs of preeclampsia?"
            ]
        }

    model, store = get_rag_resources()
    if model is None or store is None:
        return {
            "status": "fallback",
            "is_emergency": is_emergency,
            "message": "Clinical guidance service is currently optimizing. For urgent symptoms, please contact your maternity provider immediately.",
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
            "message": "This question does not closely match verified ACOG/WHO guidelines in our database. Please consult your prenatal healthcare provider directly.",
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

    # If query matches emergency red flags or guideline status is emergency
    effective_emergency = is_emergency or (fresh_item.get("status_type") == "emergency")

    return {
        "status": "success",
        "is_emergency": effective_emergency,
        "status_type": fresh_item.get("status_type", "emergency" if effective_emergency else "routine"),
        "status_label": fresh_item.get("status_label", "🚨 Urgent Clinical Triage" if effective_emergency else "🟢 Routine Prenatal Care"),
        "topic": fresh_item.get("topic", "Clinical Guidance"),
        "subtopic": fresh_item.get("subtopic", ""),
        "pregnancy_stage": fresh_item.get("pregnancy_stage", "All Trimesters"),
        "evidence_level": fresh_item.get("evidence_level", "Level A"),
        "summary": fresh_item.get("summary", ""),
        "immediate_actions": fresh_item.get("immediate_actions", []),
        "warning_signs": fresh_item.get("warning_signs", []),
        "recommendations": fresh_item.get("recommendations", []),
        "recommendation": fresh_item.get("recommendation", ""),
        "source_org": fresh_item.get("source_org", "ACOG / WHO"),
        "guideline_reference": fresh_item.get("guideline_reference", ""),
        "source_url": fresh_item.get("source_url", "#"),
        "confidence_score": round(best_score * 100, 2)
    }


