import hashlib
import json
import os
import re
import joblib
import numpy as np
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


def compute_guidelines_content_hash(items: list[dict]) -> str:
    """Compute a deterministic SHA-256 hash over guideline IDs, content, and priority metadata."""
    payload = [
        {
            "id": item.get("id", ""),
            "doc": _build_document_text(item),
            "priority_level": item.get("priority_level", ""),
            "status_type": item.get("status_type", ""),
            "guideline_reference": item.get("guideline_reference", ""),
        }
        for item in items
    ]
    serialized = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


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
        "content_hash": compute_guidelines_content_hash(items),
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

    # Auto-sync embeddings whenever guideline content or IDs change
    guidelines_list = list_all_guidelines()
    if _model is not None and guidelines_list:
        expected_hash = compute_guidelines_content_hash(guidelines_list)
        store_hash = _store.get("content_hash") if _store else None
        store_ids = [m.get("id") for m in _store.get("metadatas", [])] if _store else []
        json_ids = [g.get("id") for g in guidelines_list]
        if _store is None or store_hash != expected_hash or store_ids != json_ids:
            try:
                _store = rebuild_embeddings_store(_model)
                _store_mtime = os.path.getmtime(STORE_PATH) if os.path.exists(STORE_PATH) else None
            except Exception as e:
                print(f"Warning rebuilding embeddings store: {e}")

    return _model, _store


RED_FLAG_KEYWORDS = [
    "heavy bleeding", "bleeding heavily", "bright red blood", "vaginal bleeding",
    "soaking a pad", "soaking through", "hemorrhage", "seizure", "seizures",
    "convulsion", "convulsions", "passed out", "fainted", "fainting", "unconscious",
    "baby not moving", "no movement", "no fetal movement", "decreased fetal movement",
    "reduced fetal movement", "stopped moving", "loss of fluid", "water broke",
    "water breaking", "rupture of membranes", "gush of fluid", "fluid leaking",
    "cord prolapse", "severe headache", "worst headache", "blurry vision",
    "blurred vision", "vision changes", "flashing lights", "seeing spots",
    "epigastric pain", "right upper quadrant pain", "unbearable pain",
    "severe abdominal pain", "chest pain", "chest tightness", "trouble breathing",
    "shortness of breath", "difficulty breathing", "thoughts of harming",
    "self-harm", "suicidal", "hurt myself",
]

RED_FLAG_PATTERNS = [
    r"\bbleed(?:ing)?\s+(?:heavily|a\s+lot|profusely)\b",
    r"\bbaby\s+(?:is\s+)?not\s+mov(?:e|ing)\b",
    r"\bcan(?:'t|not)\s+feel\s+(?:the\s+)?baby\s+mov(?:e|ing)\b",
    r"\bbaby\s+(?:has\s+)?stopped\s+mov(?:e|ing)\b",
    r"\b(?:less|reduced|decreased|fewer)\s+(?:baby|fetal)\s+(?:movement|movements|kicks)\b",
    r"\b(?:severe|intense|splitting)\s+headache\b",
    r"\b(?:hard|struggling)\s+to\s+breath(?:e|ing)\b",
    r"\b(?:thoughts?\s+of|thinking\s+about)\s+(?:harming|hurting)\s+(?:myself|my\s+baby)\b",
]

_COMPILED_RED_FLAG_PATTERNS = [
    *(re.compile(r"\b" + re.escape(kw) + r"\b", re.IGNORECASE) for kw in RED_FLAG_KEYWORDS),
    *(re.compile(pat, re.IGNORECASE) for pat in RED_FLAG_PATTERNS),
]

_NEGATION_CUE_RE = re.compile(
    r"\b(?:no|not|without|denies|denied|deny|negative\s+for|never\s+had|free\s+of|"
    r"absence\s+of|don't\s+have|do\s+not\s+have|haven't\s+had|have\s+not\s+had|neither)\b",
    re.IGNORECASE,
)
_CLAUSE_BREAK_RE = re.compile(r"[.;!?\n]|\b(?:but|however|except|yet|though)\b", re.IGNORECASE)

_MILD_BLEEDING_CUES_RE = re.compile(
    r"\b(?:light\s+(?:spotting|bleeding|pink|brown)|mild\s+(?:spotting|bleeding)|"
    r"slight\s+(?:spotting|bleeding)|tiny\s+bit\s+of\s+(?:blood|spotting)|"
    r"spotting\s+(?:only|without))\b",
    re.IGNORECASE,
)
_SEVERE_BLEEDING_CUES_RE = re.compile(
    r"\b(?:heavy|heavily|profuse|soak(?:ing|ed)?|clot|clots|hemorrhage|haemorrhage|"
    r"gush|severe\s+pain|cramps?|cramping|shoulder(?:\s*-?\s*tip)?\s+pain|"
    r"dizz(?:y|iness)|faint(?:ing|ed)?|lightheaded|clammy|shock|not\s+moving|reduced\s+movement)\b",
    re.IGNORECASE,
)
_POSTPARTUM_QUERY_RE = re.compile(
    r"\b(?:postpartum|postnatal|after\s+(?:birth|delivery|giving\s+birth|childbirth)|"
    r"breastfeed|newborn|lochia|pph|baby\s+blues)\b",
    re.IGNORECASE,
)
_ANTEPARTUM_QUERY_RE = re.compile(
    r"\b(?:pregnan|trimester|weeks?\s+(?:pregnant|along|gestation)|antepartum|antenatal|prenatal|spotting|ectopic|placenta|fetal)\b",
    re.IGNORECASE,
)


def is_mild_spotting_only(query: str) -> bool:
    """Return True when the user describes light/mild spotting without heavy bleeding, clots, pain, or shock."""
    if not query or not _MILD_BLEEDING_CUES_RE.search(query):
        return False
    for m in _SEVERE_BLEEDING_CUES_RE.finditer(query):
        if not _is_match_negated(query, m.start()):
            return False
    return True


def _is_match_negated(text: str, match_start: int) -> bool:
    """Check whether a symptom match is negated within the same local clause."""
    window_start = max(0, match_start - 60)
    prefix = text[window_start:match_start]
    # Trim prefix to the last clause/adversative boundary so prior negated clauses don't leak
    breaks = list(_CLAUSE_BREAK_RE.finditer(prefix))
    if breaks:
        prefix = prefix[breaks[-1].end():]
    return bool(_NEGATION_CUE_RE.search(prefix))


def detect_emergency_symptoms(query: str) -> tuple[bool, list[str]]:
    """
    Detect active (non-negated) obstetric emergency red flags in user text.
    Distinguishes light/mild spotting (urgent same-day review) from heavy bleeding/emergency.
    Returns (is_emergency, list_of_matched_phrases).
    """
    if not query or not query.strip():
        return False, []
    matched: list[str] = []
    for pattern in _COMPILED_RED_FLAG_PATTERNS:
        for m in pattern.finditer(query):
            if not _is_match_negated(query, m.start()):
                phrase = m.group(0).strip().lower()
                if phrase not in matched:
                    matched.append(phrase)
    # Light/mild spotting alone without severe cues warrants urgent same-day advice, not automatic ER escalation
    if matched and set(matched).issubset({"vaginal bleeding", "bright red blood"}) and is_mild_spotting_only(query):
        return False, []
    return len(matched) > 0, matched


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


def _similarity_to_relevance_tier(raw_similarity: float) -> str:
    if raw_similarity >= 0.65:
        return "high"
    if raw_similarity >= 0.45:
        return "moderate"
    if raw_similarity >= 0.35:
        return "low"
    return "below_threshold"


def _resolve_fresh_item(best_meta: dict, idx: int, g_data: dict) -> dict:
    meta_id = best_meta.get("id")
    if meta_id and meta_id in g_data:
        return g_data[meta_id]
    if "_list" in g_data and idx < len(g_data["_list"]):
        return g_data["_list"][idx]
    return best_meta


def _format_guideline_hit(
    fresh_item: dict,
    raw_sim: float,
    is_emergency: bool,
    mild_spotting_only: bool = False,
) -> dict:
    clamped_sim = float(np.clip(raw_sim, 0.0, 1.0))
    raw_priority = fresh_item.get("priority_level")
    status_type = fresh_item.get("status_type")
    if mild_spotting_only and fresh_item.get("id") == "KB-006" and not is_emergency:
        effective_emergency = False
        effective_priority = "high"
    else:
        effective_emergency = is_emergency or (raw_priority == "emergency") or (status_type == "emergency")
        effective_priority = _normalize_priority_level(raw_priority, status_type, effective_emergency)

    raw_follow_ups = list(fresh_item.get("follow_up_questions", []) or [])
    return {
        "id": fresh_item.get("id", ""),
        "is_emergency": effective_emergency,
        "priority_level": effective_priority,
        "status_type": status_type or ("emergency" if effective_emergency else "routine"),
        "topic": fresh_item.get("topic", "Clinical Guidance"),
        "subtopic": fresh_item.get("subtopic", ""),
        "pregnancy_stage": fresh_item.get("pregnancy_stage", "All Trimesters"),
        "evidence_level": fresh_item.get("evidence_level", ""),
        "summary": fresh_item.get("summary", ""),
        "severity_distinction": fresh_item.get("severity_distinction", ""),
        "possible_causes": fresh_item.get("possible_causes", []),
        "recommendation": fresh_item.get("recommendation", ""),
        "recommended_actions": fresh_item.get("recommended_actions", []),
        "precautions": fresh_item.get("precautions", []),
        "warning_signs": fresh_item.get("warning_signs", []),
        "expected_assessment": fresh_item.get("expected_assessment", []),
        "when_to_seek_care": fresh_item.get("when_to_seek_care", []),
        "source_org": fresh_item.get("source_org", "NHS / RCOG / ACOG / WHO"),
        "guideline_reference": fresh_item.get("guideline_reference", ""),
        "publication_date": fresh_item.get("publication_date", "Verified Official Guideline"),
        "source_url": fresh_item.get("source_url", "#"),
        "clinical_references": list(fresh_item.get("clinical_references", []) or []),
        "follow_up_questions": [] if effective_emergency else raw_follow_ups,
        "non_delaying_follow_up_questions": raw_follow_ups if effective_emergency else [],
        "similarity_score": round(clamped_sim, 4),
        "relevance_tier": _similarity_to_relevance_tier(clamped_sim),
        "confidence_score": round(clamped_sim * 100.0, 2),
    }


def _build_emergency_escalation_payload(matched_red_flags: list[str], raw_sim: float = 0.0) -> dict:
    clamped_sim = float(np.clip(raw_sim, 0.0, 1.0))
    flags_str = ", ".join(matched_red_flags) if matched_red_flags else "urgent obstetric warning signs"
    return {
        "status": "emergency_escalation",
        "id": "EMERGENCY-TRIAGE",
        "is_emergency": True,
        "priority_level": "emergency",
        "status_type": "emergency",
        "matched_red_flags": matched_red_flags,
        "topic": "Immediate Obstetric Emergency Triage",
        "subtopic": f"Red-Flag Symptoms Detected ({flags_str})",
        "pregnancy_stage": "All Trimesters & Postpartum",
        "evidence_level": "ACOG / WHO Emergency Protocol",
        "summary": (
            f"Urgent maternal warning signs were detected ({flags_str}). "
            "Please get checked by a doctor or midwife right away so you and your baby stay safe."
        ),
        "possible_causes": [
            "Sudden pregnancy symptoms (such as heavy bleeding, severe high blood pressure/pre-eclampsia, water breaking early, or reduced baby movements) can change quickly and need an in-person check."
        ],
        "recommendation": (
            "Please seek emergency maternity care or call local emergency services right away. "
            "Do not wait for a routine appointment or try to manage urgent symptoms at home."
        ),
        "recommended_actions": [
            "Call your maternity triage unit, obstetrician, midwife, or local emergency services (911 / 999 / 112) immediately.",
            "Tell the medical team right away that you are pregnant (or gave birth within the past year) and share how many weeks along you are.",
            "Ask someone else to drive you or call an ambulance if you feel dizzy, faint, have a severe headache, vision changes, or chest pain."
        ],
        "precautions": [
            "Do not wait to see if urgent symptoms go away on their own, and do not delay care to answer extra questions."
        ],
        "warning_signs": matched_red_flags,
        "when_to_seek_care": ["Immediately — go to the nearest emergency department or maternity triage unit right away."],
        "follow_up_questions": [],
        "source_org": "ACOG / CDC / WHO",
        "guideline_reference": "ACOG / CDC HEAR HER Urgent Maternal Warning Signs & WHO Emergency Guidance",
        "publication_date": "Updated 2024 (CDC HEAR HER / ACOG)",
        "source_url": "https://www.cdc.gov/hearher",
        "similarity_score": round(clamped_sim, 4),
        "relevance_tier": _similarity_to_relevance_tier(clamped_sim),
        "confidence_score": round(clamped_sim * 100.0, 2),
        "results": [],
    }


def retrieve_clinical_guidance(query: str, stage: str | None = None, top_k: int = 3) -> dict:
    query_lower = query.lower().strip()
    is_emergency, matched_red_flags = detect_emergency_symptoms(query)
    top_k = max(1, int(top_k or 1))

    # 1. Check for casual simple greetings (only when no emergency is detected)
    if is_simple_greeting(query_lower) and not is_emergency:
        return {
            "status": "simple_greeting",
            "is_emergency": False,
            "priority_level": "normal",
            "message": get_simple_greeting_response(query_lower),
            "similarity_score": 1.0,
            "relevance_tier": "high",
            "confidence_score": 100.0,
            "results": [],
        }

    # 2. Check for explicit capability or intro questions (only when no emergency is detected)
    if is_capability_query(query_lower) and not is_emergency:
        return {
            "status": "introduction",
            "is_emergency": False,
            "priority_level": "normal",
            "similarity_score": 1.0,
            "relevance_tier": "high",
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
            ],
            "results": [],
        }

    model, store = get_rag_resources()
    if model is None or store is None:
        if is_emergency:
            return _build_emergency_escalation_payload(matched_red_flags, raw_sim=0.0)
        return {
            "status": "fallback",
            "is_emergency": False,
            "priority_level": "moderate",
            "message": "Our clinical guideline library is temporarily unavailable. If you are experiencing urgent symptoms, please contact your maternity care team or emergency services right away.",
            "similarity_score": 0.0,
            "relevance_tier": "below_threshold",
            "confidence_score": 0.0,
            "results": [],
        }

    # Generate query embedding
    query_vec = model.encode([query], convert_to_numpy=True, normalize_embeddings=True)

    # Raw cosine similarities remain untouched for thresholding & confidence reporting
    raw_similarities = cosine_similarity(query_vec, store["embeddings"])[0]
    ranking_scores = raw_similarities.copy()

    query_is_postpartum = bool(_POSTPARTUM_QUERY_RE.search(query_lower)) or bool(
        stage and _POSTPARTUM_QUERY_RE.search(stage)
    )
    query_is_antepartum = (
        bool(_ANTEPARTUM_QUERY_RE.search(query_lower))
        or bool(stage and any(tok in stage.lower() for tok in ("trimester", "preconception", "labor")))
    ) and not query_is_postpartum

    for idx, meta in enumerate(store.get("metadatas", [])):
        item_stage = meta.get("pregnancy_stage", "").lower()
        item_is_postpartum_only = (
            ("postpartum" in item_stage or "newborn" in item_stage)
            and "trimester" not in item_stage
        )
        # Never rank postpartum-only guidelines above antepartum guidelines for antepartum symptoms
        if query_is_antepartum and item_is_postpartum_only:
            ranking_scores[idx] -= 0.25
        elif stage and stage.lower() not in ("all", "unspecified", "all trimesters", "all / unspecified"):
            stage_tokens = [tok for tok in re.split(r"[\s/&(),]+", stage.lower()) if len(tok) > 2]
            if any(tok in item_stage for tok in stage_tokens):
                ranking_scores[idx] += 0.06

    sorted_indices = np.argsort(ranking_scores)[::-1]
    best_idx = int(sorted_indices[0])
    best_raw_score = float(np.clip(raw_similarities[best_idx], 0.0, 1.0))

    # Guardrail threshold evaluated on RAW cosine similarity (never inflated by stage boost)
    if best_raw_score < 0.35:
        if is_emergency:
            return _build_emergency_escalation_payload(matched_red_flags, raw_sim=best_raw_score)
        if not is_maternal_domain_query(query_lower):
            return {
                "status": "off_topic",
                "is_emergency": False,
                "priority_level": "normal",
                "message": (
                    "I am dedicated exclusively to pregnancy and maternal healthcare guidance. "
                    "I cannot answer unrelated topics, but I would be glad to help with questions about pregnancy, "
                    "antenatal care, maternal nutrition, fetal development, labor, postpartum recovery, breastfeeding, or maternal vitals."
                ),
                "similarity_score": round(best_raw_score, 4),
                "relevance_tier": "below_threshold",
                "confidence_score": round(best_raw_score * 100.0, 2),
                "results": [],
            }
        return {
            "status": "low_confidence",
            "is_emergency": False,
            "priority_level": "moderate",
            "message": (
                "I do not have a verified WHO, ACOG, CDC, NHS, or UNICEF guideline in my library that closely matches this specific question. "
                "To avoid giving incomplete or inaccurate medical advice, please discuss this directly with your obstetrician, midwife, or healthcare provider."
            ),
            "similarity_score": round(best_raw_score, 4),
            "relevance_tier": "below_threshold",
            "confidence_score": round(best_raw_score * 100.0, 2),
            "results": [],
        }

    g_data = get_guidelines_data()
    mild_spotting = is_mild_spotting_only(query)
    results = []
    for idx in sorted_indices:
        idx = int(idx)
        raw_sim = float(np.clip(raw_similarities[idx], 0.0, 1.0))
        if raw_sim < 0.35 and len(results) > 0:
            break
        meta = store["metadatas"][idx]
        fresh_item = _resolve_fresh_item(meta, idx, g_data)
        results.append(
            _format_guideline_hit(
                fresh_item,
                raw_sim,
                is_emergency=is_emergency,
                mild_spotting_only=mild_spotting,
            )
        )
        if len(results) >= top_k:
            break

    top_hit = dict(results[0])
    top_hit["status"] = "success"
    top_hit["matched_red_flags"] = matched_red_flags
    top_hit["results"] = results
    return top_hit
