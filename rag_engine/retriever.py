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
    "water broke", "water breaking", "rupture of membranes", "cord prolapse",
    "severe headache", "blurry vision", "vision changes", "flashing lights",
    "unbearable pain", "chest pain", "trouble breathing", "shortness of breath",
    "soaking a pad", "soaking through", "thoughts of harming"
]

MATERNAL_DOMAIN_KEYWORDS = [
    "pregnan", "maternal", "trimester", "antenatal", "prenatal", "postpartum", "postnatal",
    "fetal", "fetus", "baby", "kick", "labor", "labour", "contraction", "delivery", "birth",
    "c-section", "cesarean", "breastfeed", "lactation", "milk", "colostrum", "newborn",
    "placenta", "amniotic", "cervix", "uterus", "uterine", "folic", "folate", "iron",
    "anemia", "preeclampsia", "eclampsia", "gestational", "hypertension", "blood pressure",
    "blood sugar", "glucose", "diabetes", "morning sickness", "nausea", "hyperemesis",
    "miscarriage", "ectopic", "bleeding", "spotting", "cramp", "swelling", "lochia",
    "midwife", "obstetric", "obgyn", "ob/gyn", "ultrasound", "vaccine", "tdap", "rsv",
    "supplement", "vitamin", "medication", "medicine", "ibuprofen", "acetaminophen",
    "paracetamol", "caffeine", "conception", "preconception", "ovulation", "implantation",
    "week", "weeks", "womb", "pelvic", "perineal", "mastitis", "episiotomy", "doula"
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


def is_maternal_domain_query(query: str) -> bool:
    query_clean = query.strip().lower()
    return any(kw in query_clean for kw in MATERNAL_DOMAIN_KEYWORDS)


def _normalize_priority_level(raw_priority: str | None, status_type: str | None, is_emergency: bool) -> str:
    if is_emergency or status_type == "emergency":
        return "emergency"
    mapping = {
        "normal": "normal",
        "low": "low",
        "moderate": "moderate",
        "medium": "moderate",
        "high": "high",
        "emergency": "emergency",
    }
    return mapping.get((raw_priority or "normal").lower(), "normal")


def retrieve_clinical_guidance(query: str, stage: str | None = None, top_k: int = 1) -> dict:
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
            "title": "Welcome to your Pregnancy & Maternal Healthcare AI Assistant",
            "intro": (
                "I provide clear, compassionate, evidence-based pregnancy and maternal healthcare guidance grounded in "
                "**WHO, ACOG, CDC, NHS, and UNICEF** guidelines, alongside physiological vitals screening classified across "
                "5 urgency levels (**NORMAL**, **LOW**, **MODERATE**, **HIGH**, **EMERGENCY**)."
            ),
            "capabilities": [
                {
                    "title": "5-Tier Physiological Vitals Screening",
                    "desc": "Share blood pressure, blood glucose, age, or heart rate for a color-coded screening summary."
                },
                {
                    "title": "Verified WHO, ACOG, CDC, NHS & UNICEF Guidelines",
                    "desc": "Ask antenatal, nutrition, fetal development, labor, postpartum, breastfeeding, or medication safety questions."
                },
                {
                    "title": "Immediate Emergency Recognition",
                    "desc": "Quickly identify obstetric red flags such as preeclampsia signs, heavy bleeding, water breaking, or reduced fetal movement."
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
            "priority_level": "emergency" if is_emergency else "moderate",
            "message": "Our clinical guideline library is temporarily unavailable. If you are experiencing urgent symptoms, please contact your maternity care team or emergency services right away.",
            "confidence_score": 0.0
        }

    # Generate query embedding
    query_vec = model.encode([query], convert_to_numpy=True, normalize_embeddings=True)

    # Calculate cosine similarities with optional stage relevance boost
    similarities = cosine_similarity(query_vec, store["embeddings"])[0].copy()
    if stage and stage.lower() not in ("all", "unspecified", "all trimesters"):
        stage_tokens = [tok for tok in re.split(r"[\s/&(),]+", stage.lower()) if len(tok) > 2]
        for idx, meta in enumerate(store.get("metadatas", [])):
            item_stage = meta.get("pregnancy_stage", "").lower()
            if any(tok in item_stage for tok in stage_tokens):
                similarities[idx] += 0.06

    best_idx = int(np.argmax(similarities))
    best_score = float(similarities[best_idx])

    # Guardrail threshold: similarity below 0.35 indicates low relevance or off-topic query
    if best_score < 0.35:
        if not is_emergency and not is_maternal_domain_query(query_lower):
            return {
                "status": "off_topic",
                "is_emergency": False,
                "priority_level": "normal",
                "message": (
                    "I am dedicated exclusively to pregnancy and maternal healthcare guidance. "
                    "I cannot answer unrelated topics, but I would be glad to help with questions about pregnancy, "
                    "antenatal care, maternal nutrition, fetal development, labor, postpartum recovery, breastfeeding, or maternal vitals."
                ),
                "confidence_score": round(best_score * 100, 2)
            }
        return {
            "status": "low_confidence",
            "is_emergency": is_emergency,
            "priority_level": "emergency" if is_emergency else "moderate",
            "message": (
                "I do not have a verified WHO, ACOG, CDC, NHS, or UNICEF guideline in my library that closely matches this specific question. "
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

    # Determine effective 5-tier priority level and emergency status
    raw_priority = fresh_item.get("priority_level")
    status_type = fresh_item.get("status_type")
    effective_emergency = is_emergency or (raw_priority == "emergency") or (status_type == "emergency")
    effective_priority = _normalize_priority_level(raw_priority, status_type, effective_emergency)

    return {
        "status": "success",
        "id": fresh_item.get("id", ""),
        "is_emergency": effective_emergency,
        "priority_level": effective_priority,
        "status_type": status_type or ("emergency" if effective_emergency else "routine"),
        "topic": fresh_item.get("topic", "Clinical Guidance"),
        "subtopic": fresh_item.get("subtopic", ""),
        "pregnancy_stage": fresh_item.get("pregnancy_stage", "All Trimesters"),
        "evidence_level": fresh_item.get("evidence_level", "Level A"),
        "summary": fresh_item.get("summary", ""),
        "recommendation": fresh_item.get("recommendation", ""),
        "recommended_actions": fresh_item.get("recommended_actions", []),
        "precautions": fresh_item.get("precautions", []),
        "warning_signs": fresh_item.get("warning_signs", []),
        "when_to_seek_care": fresh_item.get("when_to_seek_care", []),
        "source_org": fresh_item.get("source_org", "ACOG / WHO"),
        "guideline_reference": fresh_item.get("guideline_reference", ""),
        "source_url": fresh_item.get("source_url", "#"),
        "confidence_score": round(best_score * 100, 2)
    }
