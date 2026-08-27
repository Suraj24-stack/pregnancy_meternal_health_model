import chromadb
from chromadb.utils import embedding_functions

DB_DIR = "rag_engine/vectorstore"

# Initialize ChromaDB persistent client
client = chromadb.PersistentClient(path=DB_DIR)
embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)

collection = client.get_collection(
    name="maternal_clinical_knowledge",
    embedding_function=embedding_fn
)

RED_FLAG_KEYWORDS = [
    "heavy bleeding", "bright red blood", "seizure", "passed out", 
    "baby not moving", "no movement", "loss of fluid", "water broke early",
    "severe headache", "blurry vision", "unbearable pain"
]

def retrieve_clinical_guidance(query: str, top_k: int = 1) -> dict:
    """
    Retrieves evidence-based guidelines from ChromaDB with safety thresholds.
    """
    query_lower = query.lower()
    is_emergency = any(kw in query_lower for kw in RED_FLAG_KEYWORDS)

    results = collection.query(
        query_texts=[query],
        n_results=top_k,
        include=["documents", "metadatas", "distances"]
    )

    if not results or not results["documents"][0]:
        return {
            "status": "not_found",
            "is_emergency": is_emergency,
            "message": "No matching clinical guidelines found. Please consult your obstetric care provider."
        }

    best_doc = results["documents"][0][0]
    best_meta = results["metadatas"][0][0]
    cosine_dist = results["distances"][0][0]

    # Cosine distance > 0.65 indicates weak semantic relevance
    if cosine_dist > 0.65:
        return {
            "status": "low_confidence",
            "is_emergency": is_emergency,
            "message": "This question does not closely match verified ACOG/WHO guidelines in our database. Please consult your healthcare provider directly.",
            "distance": round(cosine_dist, 4)
        }

    return {
        "status": "success",
        "is_emergency": is_emergency,
        "topic": best_meta["topic"],
        "subtopic": best_meta["subtopic"],
        "pregnancy_stage": best_meta["pregnancy_stage"],
        "evidence_level": best_meta["evidence_level"],
        "recommendation": best_doc.split("Evidence Recommendation: ")[-1],
        "source_org": best_meta["source_org"],
        "guideline_reference": best_meta["guideline_reference"],
        "source_url": best_meta["source_url"],
        "confidence_score": round((1.0 - cosine_dist) * 100, 2)
    }
