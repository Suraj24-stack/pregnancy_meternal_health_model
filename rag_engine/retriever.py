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

def retrieve_clinical_guidance(query: str, top_k: int = 1) -> dict:
    query_lower = query.lower()
    is_emergency = any(kw in query_lower for kw in RED_FLAG_KEYWORDS)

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
