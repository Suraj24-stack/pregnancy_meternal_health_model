import os
import joblib
import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

STORE_PATH = os.path.join(os.path.dirname(__file__), "vectorstore", "guidelines_embeddings.joblib")

_model = None
_store = None

def get_rag_resources():
    global _model, _store
    if _model is None:
        try:
            _model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
        except Exception as e:
            print(f"Warning loading embedding model: {e}")
            _model = None
    if _store is None:
        try:
            _store = joblib.load(STORE_PATH)
        except Exception as e:
            print(f"Warning loading store: {e}")
            _store = None
    return _model, _store

RED_FLAG_KEYWORDS = [
    "heavy bleeding", "bright red blood", "seizure", "passed out", 
    "baby not moving", "no movement", "loss of fluid", "water broke early",
    "severe headache", "blurry vision", "unbearable pain"
]

import re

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

    return {
        "status": "success",
        "is_emergency": is_emergency,
        "topic": best_meta["topic"],
        "subtopic": best_meta["subtopic"],
        "pregnancy_stage": best_meta["pregnancy_stage"],
        "evidence_level": best_meta["evidence_level"],
        "recommendation": best_meta["recommendation"],
        "source_org": best_meta["source_org"],
        "guideline_reference": best_meta["guideline_reference"],
        "source_url": best_meta["source_url"],
        "confidence_score": round(best_score * 100, 2)
    }
