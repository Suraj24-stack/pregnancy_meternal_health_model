# RAG Engine & Vector Database — Complete Architecture & Workflow

This document provides a complete, code-verified technical analysis of the `rag_engine/` module, its folder and file hierarchy, its verified clinical knowledge base, its vector database architecture (both the **active runtime vector store** and the **legacy persisted ChromaDB store**), its end-to-end retrieval and safety guardrail pipeline, and its integration with the Maternal & Family Health AI Assistant UI.

---

## Table of Contents

1. [Executive Overview](#1-executive-overview)
2. [Complete `rag_engine/` Directory & File Breakdown](#2-complete-rag_engine-directory--file-breakdown)
3. [Knowledge Base Data Layer (`data/verified_clinical_guidelines.json`)](#3-knowledge-base-data-layer-dataverified_clinical_guidelinesjson)
4. [Vector Database Architecture (`vectorstore/`)](#4-vector-database-architecture-vectorstore)
   - [4.1 Active Runtime Vector Store (`guidelines_embeddings.joblib`)](#41-active-runtime-vector-store-guidelines_embeddingsjoblib)
   - [4.2 Legacy Persisted ChromaDB Store (`chroma.sqlite3` + HNSW Segment)](#42-legacy-persisted-chromadb-store-chromasqlite3--hnsw-segment)
   - [4.3 Active vs. Legacy Vector Store Comparison](#43-active-vs-legacy-vector-store-comparison)
5. [End-to-End RAG Engine Workflow (`retriever.py`)](#5-end-to-end-rag-engine-workflow-retrieverpy)
   - [5.1 Retrieval & Guardrail Flowchart](#51-retrieval--guardrail-flowchart)
   - [5.2 End-to-End Sequence Diagram](#52-end-to-end-sequence-diagram)
   - [5.3 Step-by-Step Execution Pipeline](#53-step-by-step-execution-pipeline)
   - [5.4 Complete Function & Constant Reference](#54-complete-function--constant-reference)
6. [Downstream Application & UI Integration](#6-downstream-application--ui-integration)
7. [Operational Guide: Updating, Rebuilding & Extending](#7-operational-guide-updating-rebuilding--extending)
8. [Known Technical Considerations](#8-known-technical-considerations)

---

## 1. Executive Overview

The `rag_engine/` package powers **Route B (Clinical Medical Knowledge Retrieval)** of the Maternal & Family Health AI Assistant (`chatbot_app.py`). Unlike open-ended generative LLM pipelines that risk hallucinating unverified medical advice, `rag_engine` operates as a **deterministic, offline, citation-grounded Retrieval-Augmented system**:

- **Zero Hallucination Surface**: Every clinical answer is retrieved directly from a curated library of **20 verified guidelines (`KB-001`–`KB-020`)** sourced from **WHO, ACOG, CDC, NHS, and UNICEF**.
- **Dense Semantic Vector Search**: Encodes both guidelines and user queries using `sentence-transformers/all-MiniLM-L6-v2` (384-dimensional L2-normalized dense embeddings) and scores relevance with exact cosine similarity plus pregnancy-stage contextual boosting.
- **Safety-First Guardrails**: Runs an obstetric red-flag keyword scan before any short-circuiting, enforces a strict `0.35` cosine similarity threshold, separates off-topic queries from low-confidence maternal queries, and normalizes every clinical response into a **5-tier priority scale** (`normal`, `low`, `moderate`, `high`, `emergency`).
- **Self-Healing Embedding Store**: Automatically detects new/changed guideline IDs in `verified_clinical_guidelines.json` and rebuilds `guidelines_embeddings.joblib` on the fly without requiring an external vector database server.

### Dual-Route System Context

```mermaid
flowchart TD
    User["User Input in Streamlit UI"] --> Router["Intent & Entity Router (ui/components.py)"]
    Router -->|"Contains BP or Blood Sugar vitals"| RouteA["Route A: Physiological Risk ML API (app.py /predict)"]
    Router -->|"Conversational / Clinical Question"| RouteB["Route B: RAG Engine (rag_engine/retriever.py)"]

    subgraph RAG_Engine ["rag_engine/ Package"]
        RouteB --> Guard["Red-Flag Scan & Intent Fast-Paths"]
        Guard --> VecSearch["Semantic Vector Search (all-MiniLM-L6-v2 + Cosine Similarity)"]
        VecSearch <--> ActiveVS["Active Vector Store (vectorstore/guidelines_embeddings.joblib)"]
        VecSearch <--> KBData["Verified Guidelines JSON (data/verified_clinical_guidelines.json)"]
    end

    RouteA --> Synth["Response Synthesizer (ui/clinical_logic.py)"]
    RAG_Engine --> Synth
    Synth --> UI["Structured 5-Tier Priority Card in Streamlit UI"]
```

---

## 2. Complete `rag_engine/` Directory & File Breakdown

```text
rag_engine/
├── __init__.py                                      # Package marker (0 bytes)
├── retriever.py                                     # Core RAG engine, auto-sync, guardrails & retrieval API (14.7 KB, 324 lines)
├── RAG_ENGINE_WORKFLOW.md                           # This workflow & architecture documentation
├── data/
│   └── verified_clinical_guidelines.json            # Master verified clinical knowledge base: KB-001 to KB-020 (50.5 KB, 771 lines)
└── vectorstore/
    ├── guidelines_embeddings.joblib                 # [ACTIVE] Serialized NumPy/joblib vector store (85.3 KB, 20 guidelines)
    ├── chroma.sqlite3                               # [LEGACY] Persisted ChromaDB SQLite metadata/FTS DB (618.5 KB, 12 guidelines)
    └── 911e7231-2a47-4372-8812-e98e1d18a3e2/        # [LEGACY] Persisted ChromaDB HNSW vector index segment
        ├── data_level0.bin                          # HNSW level-0 graph + 384-d vector payload (167.6 KB)
        ├── header.bin                               # HNSW index header & configuration metadata (100 B)
        ├── length.bin                               # Element length / offset lookup table (400 B)
        └── link_lists.bin                           # Upper-layer HNSW neighbor link lists (0 B — single-level graph for 12 items)
```

### File Inventory & Runtime Status

| Path | Size | Format | Runtime Status | Responsibility |
| :--- | :--- | :--- | :--- | :--- |
| `rag_engine/__init__.py` | 0 B | Python | **Active** | Marks `rag_engine` as an importable Python package. |
| `rag_engine/retriever.py` | 14,684 B | Python | **Active** | Implements JSON caching, embedding generation, vector store auto-sync, red-flag detection, intent fast-paths, stage-boosted cosine search, safety guardrails, and 5-tier priority normalization. |
| `rag_engine/data/verified_clinical_guidelines.json` | 50,476 B | JSON | **Active (Source of Truth)** | Stores all 20 curated, structured maternal clinical guidelines (`KB-001`–`KB-020`) with citations, actions, precautions, warning signs, and priority metadata. |
| `rag_engine/vectorstore/guidelines_embeddings.joblib` | 85,314 B | Joblib (Pickle + NumPy) | **Active Vector Store** | Persisted dictionary holding serialized document texts, metadata dicts, and a `(20, 384)` L2-normalized float32 NumPy embedding matrix. Loaded and auto-rebuilt by `retriever.py`. |
| `rag_engine/vectorstore/chroma.sqlite3` | 618,496 B | SQLite 3 | **Legacy / Dormant** | Earlier ChromaDB metadata & full-text-search database for collection `maternal_clinical_knowledge` (contains 12 earlier entries `KB-001`–`KB-012`). Not imported by `retriever.py` or listed in `requirements.txt`. |
| `rag_engine/vectorstore/911e7231-2a47-4372-8812-e98e1d18a3e2/*` | 168,100 B | HNSW Binary (`hnswlib`) | **Legacy / Dormant** | Persisted HNSW vector segment (`urn:chroma:segment/vector/hnsw-local-persisted`) paired with `chroma.sqlite3` for the 12 legacy embeddings. |

---

## 3. Knowledge Base Data Layer (`data/verified_clinical_guidelines.json`)

`verified_clinical_guidelines.json` is the **single source of truth** for both vector indexing and runtime response rendering. Every entry conforms to a consistent **19-field clinical schema**:

### Record Schema

| Field | Type | Purpose in RAG & UI |
| :--- | :--- | :--- |
| `id` | `string` | Unique identifier (`KB-001` .. `KB-020`). Used for dynamic metadata re-binding and auto-sync drift detection. |
| `topic` | `string` | Broad clinical category (e.g., `Maternal Complications`, `Antenatal Care`). Indexed into embedding text. |
| `subtopic` | `string` | Specific guideline title (e.g., `Preeclampsia Warning Signs`). Indexed into embedding text and displayed as card title. |
| `user_intent` | `string` | Clinical intent classification (e.g., `Symptom Triage`, `Nutritional Guidance`, `Emergency Triage`). |
| `pregnancy_stage` | `string` | Target gestational window (e.g., `Second / Third Trimester (>20 weeks)`). Indexed into embedding text and matched for `+0.06` stage boosting. |
| `priority_level` | `string` | 5-tier urgency level: `normal`, `low`, `moderate`, `high`, or `emergency`. |
| `status_type` | `string` | Coarse clinical workflow tag: `routine`, `monitor`, or `emergency`. |
| `clinical_triggers` | `list[string]` | Natural-language symptom phrases and patient search terms. Joined and indexed into embedding text to boost semantic recall. |
| `summary` | `string` | Concise plain-language clinical overview. Indexed into embedding text. |
| `recommendation` | `string` | Core evidence-based clinical recommendation. Indexed into embedding text. |
| `recommended_actions` | `list[string]` | Concrete actionable steps for the patient. |
| `precautions` | `list[string]` | Safety cautions and contraindications ("what not to do"). |
| `warning_signs` | `list[string]` | Escalation indicators requiring clinical attention. |
| `when_to_seek_care` | `list[string]` | Explicit thresholds for contacting a provider or emergency triage. |
| `evidence_level` | `string` | Clinical evidence grade (e.g., `Level A`, `Level B`, `Strong Recommendation`). |
| `source_org` | `string` | Issuing health authority (`ACOG`, `WHO`, `CDC`, `NHS`, `UNICEF`, `USPSTF`). |
| `guideline_reference` | `string` | Full publication / practice bulletin citation. |
| `source_url` | `string` | Official verification link to the issuing authority. |
| `verified` | `boolean` | Clinical verification flag (`true` for all 20 entries). |

### Document Text Serialization (`_build_document_text`)

Before generating dense embeddings, `retriever.py` concatenates the highest-signal semantic fields of each JSON record into a single text document:

```python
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
```

> **Design Note**: Including `clinical_triggers` alongside `topic`, `subtopic`, `pregnancy_stage`, `summary`, and `recommendation` bridges colloquial patient phrasing (e.g., *"baby not moving"*, *"can I eat sushi"*, *"5-1-1 rule"*) with formal obstetric terminology.

### Complete Verified Knowledge Base Catalog (20 Entries)

Distribution by priority: **`emergency`: 4** | **`high`: 2** | **`moderate`: 4** | **`low`: 2** | **`normal`: 8**  
Distribution by status type: **`emergency`: 4** | **`monitor`: 6** | **`routine`: 10**

| ID | Topic | Subtopic | Pregnancy Stage | Priority | Status | Source Org | Evidence |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `KB-001` | Maternal Complications | Preeclampsia Warning Signs | Second / Third Trimester (>20 weeks) | `emergency` | `emergency` | ACOG | Level A |
| `KB-002` | Nutrition & Supplementation | Folic Acid & Neural Tube Defect Prevention | Preconception / First Trimester | `normal` | `routine` | ACOG / USPSTF / CDC | Level A |
| `KB-003` | Antenatal Care | Gestational Diabetes (GDM) Screening | Second Trimester (24–28 weeks) | `moderate` | `monitor` | ACOG | Level A |
| `KB-004` | Nutrition & Supplementation | Maternal Anemia & Iron Intake | All Trimesters / Antenatal | `moderate` | `monitor` | WHO | Strong Recommendation |
| `KB-005` | Fetal Development & Monitoring | Fetal Movement & Kick Counts | Third Trimester (>= 28 weeks) | `emergency` | `emergency` | ACOG / NHS | Level B |
| `KB-006` | Maternal Complications | Obstetric Vaginal Bleeding | All Trimesters | `emergency` | `emergency` | ACOG / WHO | Level A |
| `KB-007` | Labor & Delivery | True Labor vs. Braxton Hicks | Third Trimester / Full Term (37–41 weeks) | `moderate` | `monitor` | ACOG | Level B |
| `KB-008` | Postpartum Care | Postpartum Depression (PPD) & Mental Health | Postpartum (0–12 months) | `moderate` | `monitor` | ACOG / WHO | Level A |
| `KB-009` | Newborn Care & Feeding | Exclusive Breastfeeding Duration | Postpartum / Newborn (0–6 months) | `normal` | `routine` | WHO / UNICEF | Strong Recommendation |
| `KB-010` | Food Safety & Lifestyle | Dietary Restrictions & Caffeine Limits | All Trimesters | `normal` | `routine` | ACOG / NHS / CDC | Level A |
| `KB-011` | Pregnancy Milestones & Development | Early Pregnancy & First Weeks (Weeks 1 to 4) | First Trimester (Weeks 1–4) | `normal` | `routine` | ACOG | Level A |
| `KB-012` | Early Pregnancy Symptoms | Morning Sickness & Nausea | First Trimester (Weeks 4–12) | `low` | `routine` | ACOG | Level A |
| `KB-013` | Nutrition & Supplementation | Second Trimester Nutrition & Hydration | Second Trimester (Weeks 13–27) | `normal` | `routine` | ACOG / WHO | Level A |
| `KB-014` | Antenatal Care | Blood Pressure Monitoring & Gestational Hypertension | All Trimesters | `high` | `monitor` | ACOG / WHO | Level A |
| `KB-015` | Antenatal Care | Antenatal Care Visit Schedule & Routine Screenings | All Trimesters | `normal` | `routine` | WHO / ACOG / NHS | Strong Recommendation |
| `KB-016` | Medications & Supplements | Medication & Over-the-Counter Safety in Pregnancy | All Trimesters | `low` | `routine` | CDC / ACOG / NHS | Level A |
| `KB-017` | Postpartum Care | Postpartum Physical Recovery & Danger Signs | Postpartum (0–6 weeks) | `high` | `monitor` | WHO / ACOG / CDC | Level A |
| `KB-018` | Labor & Delivery | Water Breaking (Rupture of Membranes) & Preterm Labor | Second / Third Trimester | `emergency` | `emergency` | ACOG / NHS | Level A |
| `KB-019` | Antenatal Care | Recommended Maternal Vaccinations | All Trimesters / Third Trimester | `normal` | `routine` | CDC / ACOG / NHS | Level A |
| `KB-020` | Fetal Development & Monitoring | Fetal Development Milestones by Trimester | All Trimesters | `normal` | `routine` | ACOG / NHS | Level A |

---

## 4. Vector Database Architecture (`vectorstore/`)

The `rag_engine/vectorstore/` folder contains **two distinct vector persistence layers** reflecting the evolution of the system from an earlier ChromaDB prototype to a lightweight, zero-server `joblib` + NumPy vector store.

### 4.1 Active Runtime Vector Store (`guidelines_embeddings.joblib`)

All production queries run exclusively against `rag_engine/vectorstore/guidelines_embeddings.joblib`, managed by `rag_engine/retriever.py`.

#### Embedding Model & Vector Space
- **Model**: `sentence-transformers/all-MiniLM-L6-v2` (loaded lazily via `SentenceTransformer`)
- **Vector Dimensionality**: `384`
- **Normalization**: `normalize_embeddings=True` (unit L2 norm, so cosine similarity equals dot product)
- **Distance / Similarity Metric**: Exact Cosine Similarity (`sklearn.metrics.pairwise.cosine_similarity`)

#### Internal Serialized Payload Structure
`guidelines_embeddings.joblib` is a Python `dict` persisted with `joblib.dump()`:

```python
{
    "documents": list[str],         # Length 20: formatted strings from _build_document_text()
    "metadatas": list[dict],        # Length 20: snapshot of verified_clinical_guidelines.json items
    "embeddings": np.ndarray,       # Shape (20, 384), L2-normalized float32 matrix
}
```

#### Caching, `mtime` Invalidation & Auto-Sync Lifecycle

```mermaid
flowchart TD
    Call["get_rag_resources() called"] --> LoadModel{"_model is None?"}
    LoadModel -->|Yes| InitST["Load SentenceTransformer('all-MiniLM-L6-v2')"]
    LoadModel -->|No| CheckStore
    InitST --> CheckStore{"_store is None OR file mtime changed?"}
    CheckStore -->|Yes| LoadJoblib["joblib.load(guidelines_embeddings.joblib) & update _store_mtime"]
    CheckStore -->|No| CheckSync
    LoadJoblib --> CheckSync{"_model loaded AND guidelines JSON non-empty?"}
    CheckSync -->|No| ReturnRes["Return (_model, _store)"]
    CheckSync -->|Yes| CompareIDs{"_store is None OR store_ids != json_ids?"}
    CompareIDs -->|Yes| Rebuild["rebuild_embeddings_store(_model): encode all docs & joblib.dump()"]
    CompareIDs -->|No| ReturnRes
    Rebuild --> UpdateMtime["Refresh _store_mtime"] --> ReturnRes
```

1. **Module-level Singletons**: `_model`, `_store`, `_store_mtime`, `_guidelines_dict`, and `_guidelines_mtime` keep the model and vectors hot in memory across Streamlit reruns.
2. **Modification-Time (`mtime`) Reload**: Both `get_guidelines_data()` and `get_rag_resources()` compare `os.path.getmtime(...)` against cached timestamps so external file updates are picked up automatically.
3. **Automatic Drift Recovery**: If `verified_clinical_guidelines.json` has added, removed, or reordered IDs (`store_ids != json_ids`), `get_rag_resources()` automatically calls `rebuild_embeddings_store(_model)` and persists the refreshed `.joblib` file.
4. **Why Exact In-Memory Search**: For a curated clinical library of 20–500 guidelines, exact matrix cosine similarity executes in sub-millisecond time with 100% recall (zero ANN approximation error) and removes the heavy `chromadb` / SQLite / C++ `hnswlib` runtime dependency from `requirements.txt` and cloud deployments (e.g., Hugging Face Spaces / Streamlit).

---

### 4.2 Legacy Persisted ChromaDB Store (`chroma.sqlite3` + HNSW Segment)

Alongside `guidelines_embeddings.joblib`, `rag_engine/vectorstore/` retains persisted artifacts from an earlier ChromaDB implementation:

- **SQLite Database**: `rag_engine/vectorstore/chroma.sqlite3` (618,496 bytes)
- **Collection**: `maternal_clinical_knowledge` (UUID `54a7bba0-0220-4f83-9332-51b0597f8837`, dimension `384`)
- **Embedding Configuration**: `sentence-transformers/all-MiniLM-L6-v2` on `cpu`, `space: "cosine"`, `normalize_embeddings: false`
- **HNSW Parameters**: `ef_construction = 100`, `max_neighbors (M) = 16`, `ef_search = 100`, `batch_size = 100`, `sync_threshold = 1000`, `resize_factor = 1.2`
- **Segments Registered in SQLite**:
  1. **Vector Segment** (`911e7231-2a47-4372-8812-e98e1d18a3e2`): `urn:chroma:segment/vector/hnsw-local-persisted` → backed by the binary files in `rag_engine/vectorstore/911e7231-2a47-4372-8812-e98e1d18a3e2/` (`data_level0.bin`, `header.bin`, `length.bin`, `link_lists.bin`).
  2. **Metadata Segment** (`0f22fd5d-3ef3-423d-9a83-91433e9f2a5b`): `urn:chroma:segment/metadata/sqlite` → backed by SQLite tables (`embeddings`: **12 rows**, `embedding_metadata`: **120 rows**, `embedding_fulltext_search`: **12 rows**).
- **Indexed Coverage**: Contains only the original **12 entries (`KB-001`–`KB-012`)** from before the knowledge base was expanded to 20 entries.
- **Current Runtime Usage**: **None**. `chromadb` is neither imported in `rag_engine/retriever.py` nor installed in `requirements.txt`.

---

### 4.3 Active vs. Legacy Vector Store Comparison

| Dimension | Active Store (`guidelines_embeddings.joblib`) | Legacy Store (`chroma.sqlite3` + HNSW dir) |
| :--- | :--- | :--- |
| **Runtime Status** | **Active** (queried on every RAG request) | **Legacy / Dormant** (not referenced in code) |
| **Storage Footprint** | ~85.3 KB (1 file) | ~786.6 KB (SQLite DB + 4 HNSW binary files) |
| **Indexed Guidelines** | **20** (`KB-001`–`KB-020`) | **12** (`KB-001`–`KB-012`) |
| **Embedding Model** | `all-MiniLM-L6-v2` (384-d, L2-normalized) | `all-MiniLM-L6-v2` (384-d, unnormalized) |
| **Search Algorithm** | Exact Cosine Similarity (`scikit-learn`) | Approximate Nearest Neighbor (HNSW cosine) |
| **Auto-Sync with JSON** | Yes (`store_ids != json_ids` triggers rebuild) | No |
| **Dependencies** | `joblib`, `numpy`, `scikit-learn`, `sentence-transformers` | `chromadb` (removed from `requirements.txt`) |

---

## 5. End-to-End RAG Engine Workflow (`retriever.py`)

### 5.1 Retrieval & Guardrail Flowchart

```mermaid
flowchart TD
    Start(["retrieve_clinical_guidance(query, stage, top_k=1)"]) --> Clean["Normalize query: query_lower = query.lower().strip()"]
    Clean --> RedFlag["Scan RED_FLAG_KEYWORDS (24 emergency phrases) -> is_emergency"]

    RedFlag --> GreetCheck{"is_simple_greeting() AND NOT is_emergency?"}
    GreetCheck -->|Yes| RetGreet(["Return status: 'simple_greeting' (priority: normal, confidence: 100%)"])
    GreetCheck -->|No| CapCheck{"is_capability_query() AND NOT is_emergency?"}

    CapCheck -->|Yes| RetIntro(["Return status: 'introduction' (capabilities + sample prompts)"])
    CapCheck -->|No| LoadRes["model, store = get_rag_resources() (lazy-load + auto-sync)"]

    LoadRes --> ResAvail{"model is None OR store is None?"}
    ResAvail -->|Yes| RetFallback(["Return status: 'fallback' (emergency if red-flag else moderate)"])
    ResAvail -->|No| Encode["Encode query -> 384-d L2-normalized query_vec"]

    Encode --> CosSim["similarities = cosine_similarity(query_vec, store['embeddings'])[0]"]
    CosSim --> StageCheck{"stage provided AND not 'all' / 'unspecified'?"}
    StageCheck -->|Yes| Boost["Add +0.06 boost to items matching stage tokens in pregnancy_stage"]
    StageCheck -->|No| ArgMax
    Boost --> ArgMax["best_idx = argmax(similarities); best_score = similarities[best_idx]"]

    ArgMax --> Thresh{"best_score < 0.35?"}
    Thresh -->|Yes| DomainCheck{"NOT is_emergency AND NOT is_maternal_domain_query()?"}
    DomainCheck -->|Yes| RetOffTopic(["Return status: 'off_topic' (scope redirect, priority: normal)"])
    DomainCheck -->|No| RetLowConf(["Return status: 'low_confidence' (emergency if red-flag else moderate)"])

    Thresh -->|No| Rebind["Dynamically re-bind fresh_item from verified_clinical_guidelines.json by id/index"]
    Rebind --> Priority["Resolve effective_emergency & _normalize_priority_level() -> 5-tier priority"]
    Priority --> RetSuccess(["Return status: 'success' (structured guideline, citations, warning signs, confidence_score)"])
```

### 5.2 End-to-End Sequence Diagram

```mermaid
sequenceDiagram
    actor User
    participant UI as ui/components.py
    participant RAG as rag_engine/retriever.py
    participant VS as vectorstore/guidelines_embeddings.joblib
    participant JSON as data/verified_clinical_guidelines.json
    participant Logic as ui/clinical_logic.py

    User->>UI: Submits query (with optional pregnancy stage)
    UI->>RAG: retrieve_clinical_guidance(prompt, stage)
    RAG->>RAG: Red-flag scan + greeting/capability check
    RAG->>JSON: get_guidelines_data() (cached by mtime)
    RAG->>VS: get_rag_resources() (load/auto-sync embeddings)
    RAG->>RAG: Encode query with all-MiniLM-L6-v2
    RAG->>RAG: Cosine similarity + optional +0.06 stage boost
    RAG->>RAG: Guardrail check (best_score >= 0.35)
    RAG->>JSON: Re-bind fresh structured guideline by ID
    RAG->>RAG: Normalize 5-tier priority & emergency flag
    RAG-->>UI: Structured RAG result dict
    UI->>Logic: build_guideline_response(rag_res)
    Logic-->>UI: (structured_card_dict, plain_text_export)
    UI-->>User: Renders color-coded clinical card + official citations
```

### 5.3 Step-by-Step Execution Pipeline

1. **Step 1 — Emergency Red-Flag Pre-Screening**:
   - Scans `query_lower` against `RED_FLAG_KEYWORDS` (**24 phrases**, including `"heavy bleeding"`, `"vaginal bleeding"`, `"seizure"`, `"baby not moving"`, `"water broke"`, `"cord prolapse"`, `"severe headache"`, `"blurry vision"`, `"chest pain"`, `"shortness of breath"`, `"thoughts of harming"`).
   - Sets `is_emergency = True` if any phrase matches. Crucially, `is_emergency` **overrides** greeting/capability fast-paths and prevents off-topic suppression so urgent symptoms are never dismissed.

2. **Step 2 — Conversational Intent Fast-Paths**:
   - **Simple Greetings** (`SIMPLE_GREETING_PATTERNS`): Matches `"hi"`, `"hello"`, `"hey"`, `"namaste"`, `"good morning/afternoon/evening"`, `"hi svasti"`, etc. Returns `status: "simple_greeting"` immediately without running vector inference.
   - **Capability / Intro Queries** (`CAPABILITY_PATTERNS`): Matches `"who are you"`, `"what can you do"`, `"introduce yourself"`, `"help"`, etc. Returns `status: "introduction"` with structured capabilities and sample prompts.

3. **Step 3 — Lazy Resource Loading & Auto-Sync (`get_rag_resources`)**:
   - Loads `SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")` once into `_model`.
   - Loads `guidelines_embeddings.joblib` into `_store` (reloading if file `mtime` changed).
   - Compares `store_ids` against `json_ids` from `verified_clinical_guidelines.json`; if mismatched or missing, rebuilds and persists `guidelines_embeddings.joblib`.
   - If model or store cannot load, safely returns `status: "fallback"` (with `priority_level: "emergency"` if `is_emergency` is true, otherwise `"moderate"`).

4. **Step 4 — Query Encoding & Stage-Aware Similarity Scoring**:
   - Encodes `[query]` into a `(1, 384)` L2-normalized NumPy vector (`convert_to_numpy=True, normalize_embeddings=True`).
   - Computes exact cosine similarity across all 20 guideline vectors: `similarities = cosine_similarity(query_vec, store["embeddings"])[0].copy()`.
   - **Stage Relevance Boost (`+0.06`)**: If the user selected a specific pregnancy stage (e.g., `"Second Trimester"`, `"Postpartum"`) and it is not `"all"`, `"unspecified"`, or `"all trimesters"`, `retriever.py` tokenizes `stage` (splitting on spaces/`/`/`&`/`(`/`)`/`,` and keeping tokens with length > 2) and adds `+0.06` to the similarity score of any guideline whose `pregnancy_stage` contains a matching token.
   - Picks the highest-scoring candidate via `best_idx = int(np.argmax(similarities))`.

5. **Step 5 — Clinical Safety Guardrail (`best_score < 0.35`)**:
   - Scores below `0.35` are rejected to prevent forced, irrelevant medical matches:
     - **Off-Topic (`status: "off_topic"`)**: Triggered when `not is_emergency` and `not is_maternal_domain_query(query_lower)` (checked against `MATERNAL_DOMAIN_KEYWORDS` — 70+ obstetric/maternal terms). Returns a polite scope redirect.
     - **Low Confidence (`status: "low_confidence"`)**: Triggered when the query is maternal-domain or mentions a red-flag keyword, but no curated guideline reaches `0.35`. Advises consulting an obstetrician/midwife directly and preserves `priority_level: "emergency"` if a red flag was detected.

6. **Step 6 — Fresh Metadata Re-Binding & 5-Tier Priority Normalization**:
   - Looks up the latest full guideline dictionary from `verified_clinical_guidelines.json` (by `id`, falling back to list index or stored metadata) so any updated recommendations, precautions, or URLs appear immediately.
   - Computes `effective_emergency = is_emergency or (raw_priority == "emergency") or (status_type == "emergency")`.
   - Normalizes priority via `_normalize_priority_level()` into one of the 5 tiers: `normal`, `low`, `moderate` (also maps `"medium"` → `"moderate"`), `high`, or `emergency`.
   - Returns the complete structured payload (`status: "success"`, `confidence_score = round(best_score * 100, 2)`, clinical actions, precautions, warning signs, care thresholds, and official citations).

---

### 5.4 Complete Function & Constant Reference

| Symbol (`rag_engine/retriever.py`) | Type | Description |
| :--- | :--- | :--- |
| `STORE_PATH` | `str` | Absolute path to `rag_engine/vectorstore/guidelines_embeddings.joblib`. |
| `GUIDELINES_JSON_PATH` | `str` | Absolute path to `rag_engine/data/verified_clinical_guidelines.json`. |
| `RED_FLAG_KEYWORDS` | `list[str]` | 24 acute obstetric emergency symptom phrases. |
| `MATERNAL_DOMAIN_KEYWORDS` | `list[str]` | 70+ maternal/pregnancy domain keywords used to distinguish `off_topic` vs. `low_confidence`. |
| `SIMPLE_GREETING_PATTERNS` | `list[str]` | Regex patterns for casual greetings (`hi`, `hello`, `namaste`, `good morning`, etc.). |
| `CAPABILITY_PATTERNS` | `list[str]` | Regex patterns for assistant intro / help inquiries. |
| `reload_rag_store()` | Function | Clears all in-memory caches (`_store`, `_guidelines_dict`, mtimes) and forces a fresh load from disk. |
| `get_guidelines_data()` | Function | Loads and caches `verified_clinical_guidelines.json` indexed by `id` plus `_list`; invalidates automatically on `mtime` change. |
| `list_all_guidelines()` | Function | Public helper returning a copy of all 20 verified guideline dicts (used by the Knowledge Base UI). |
| `_build_document_text(item)` | Function | Formats a guideline dict into the dense-embedding text representation. |
| `rebuild_embeddings_store(model=None)` | Function | Encodes all guidelines with `all-MiniLM-L6-v2` and persists `guidelines_embeddings.joblib`. |
| `get_rag_resources()` | Function | Lazy-loads embedding model and vector store, checks `mtime`, and auto-rebuilds if JSON IDs differ from store IDs. |
| `is_simple_greeting(query)` | Function | Returns `True` if query matches `SIMPLE_GREETING_PATTERNS`. |
| `is_capability_query(query)` | Function | Returns `True` if query matches `CAPABILITY_PATTERNS`. |
| `get_simple_greeting_response(query)` | Function | Returns time-aware warm greeting string. |
| `is_maternal_domain_query(query)` | Function | Returns `True` if any keyword in `MATERNAL_DOMAIN_KEYWORDS` appears in the query. |
| `_normalize_priority_level(raw, status, is_emg)` | Function | Maps priority metadata + emergency flag onto the canonical 5-tier scale. |
| `retrieve_clinical_guidance(query, stage=None, top_k=1)` | Function | Main RAG entrypoint executing the full 6-step pipeline and returning a structured result dictionary. |

---

## 6. Downstream Application & UI Integration

`rag_engine` is consumed by two UI views in `ui/components.py` and formatted by `ui/clinical_logic.py`:

1. **AI Health Assistant Chat (`ui/components.py` → `_process_user_prompt`)**:
   - First runs `parse_vitals_from_text(prompt)`.
   - If **no** BP/glucose vitals are detected, reads `st.session_state["pregnancy_stage"]` and calls:
     ```python
     rag_res = retrieve_clinical_guidance(
         prompt,
         stage=None if stage_ctx == "All / Unspecified" else stage_ctx,
     )
     structured, plain = build_guideline_response(rag_res)
     ```
2. **Clinical Knowledge Base (`ui/components.py` → `render_knowledge_base_view`)**:
   - Calls `list_all_guidelines()` to populate the browsable 20-topic catalog (grouped across 7 clinical categories and filtered by pregnancy stage).
   - Whenever the user enters a search query in the Knowledge Base search bar, also invokes `retrieve_clinical_guidance(clean_query, stage=...)` to display a **"Best Verified Clinical Match"** semantic highlight banner linking directly to the full guideline detail view.
3. **Structured Card Formatting (`ui/clinical_logic.py` → `build_guideline_response`)**:
   - Translates every RAG status (`simple_greeting`, `introduction`, `off_topic`, `low_confidence`, `fallback`, `success`) into a consistent `(structured, plain_text)` tuple for both rich HTML card rendering and downloadable chat history export.
4. **Test Coverage (`tests/test_knowledge_base_ui.py`)**:
   - Validates that all 20 guidelines in `rag_engine/data/verified_clinical_guidelines.json` map cleanly to valid Knowledge Base UI categories and stage filters.

---

## 7. Operational Guide: Updating, Rebuilding & Extending

### Adding a New Verified Clinical Guideline
1. Append a new JSON object with the next sequential ID (e.g., `KB-021`) and all 19 schema fields to `rag_engine/data/verified_clinical_guidelines.json`.
2. **Automatic Vector Sync**: Because `json_ids` now differs from `store_ids` in `guidelines_embeddings.joblib`, the next call to `get_rag_resources()` / `retrieve_clinical_guidance()` will **automatically** re-encode all guidelines and overwrite `guidelines_embeddings.joblib`.

### Editing Text in an Existing Guideline
If you edit `summary`, `recommendation`, or `clinical_triggers` of an **existing** ID (without changing the list of IDs), dynamic metadata re-binding will immediately display the updated text, **but the stored embedding vector will not be regenerated automatically**. To refresh the vector embeddings after text-only edits, run:

```python
from rag_engine.retriever import rebuild_embeddings_store, reload_rag_store

rebuild_embeddings_store()
reload_rag_store()
```

---

## 8. Known Technical Considerations

1. **ID-Only Auto-Sync Check**: `get_rag_resources()` checks `store_ids != json_ids`. Adding/removing/reordering guidelines triggers automatic re-embedding; modifying text inside an existing ID requires calling `rebuild_embeddings_store()`.
2. **Top-1 Selection (`top_k` parameter)**: `retrieve_clinical_guidance(query, stage=None, top_k=1)` accepts `top_k` in its signature, but currently selects the single highest-scoring guideline via `np.argmax(similarities)`.
3. **Stage Boost Cap**: Adding `+0.06` to cosine similarity can theoretically push a score slightly above `1.0` (e.g., `confidence_score > 100.0`) on near-exact query matches when a stage filter is active.
4. **Dormant ChromaDB Artifacts**: `rag_engine/vectorstore/chroma.sqlite3` and `rag_engine/vectorstore/911e7231-2a47-4372-8812-e98e1d18a3e2/` are legacy artifacts from an earlier 12-entry ChromaDB build and are unused at runtime. They are preserved on disk unless explicitly scheduled for cleanup.
