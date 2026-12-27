# RAG Engine & Vector Database — Complete Architecture & Workflow

This document provides a complete, code-verified technical analysis of the `rag_engine/` module, its folder and file hierarchy, its verified clinical knowledge base, its vector database architecture (both the **active runtime vector store** and the **legacy persisted ChromaDB store**), its end-to-end retrieval and safety guardrail pipeline (`retriever.py`), its mandatory pre-display clinical source verification & regeneration engine (`verifier.py`), its integration with the Maternal & Family Health AI Assistant UI, and its automated test and evaluation suite.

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
   - [5.4 Complete Function & Constant Reference (`retriever.py`)](#54-complete-function--constant-reference-retrieverpy)
6. [Pre-Display Clinical Verification & Regeneration Gate (`verifier.py`)](#6-pre-display-clinical-verification--regeneration-gate-verifierpy)
   - [6.1 Canonical Verified Source Registry](#61-canonical-verified-source-registry)
   - [6.2 Validation Checks & Violation Codes](#62-validation-checks--violation-codes)
   - [6.3 Regeneration Loop & Safety Fallback](#63-regeneration-loop--safety-fallback)
7. [Downstream Application, UI Integration, Testing & Evaluation](#7-downstream-application-ui-integration-testing--evaluation)
   - [7.1 Application & UI Integration](#71-application--ui-integration)
   - [7.2 Automated Test Suites](#72-automated-test-suites)
   - [7.3 Quantitative Evaluation Benchmark (`eval/rag_eval.py`)](#73-quantitative-evaluation-benchmark-evalrag_evalpy)
8. [Operational Guide: Updating, Rebuilding & Extending](#8-operational-guide-updating-rebuilding--extending)
9. [Known Technical Considerations](#9-known-technical-considerations)

---

## 1. Executive Overview

The `rag_engine/` package powers **Route B (Clinical Medical Knowledge Retrieval)** and the **mandatory pre-display clinical verification gate** of the Maternal & Family Health AI Assistant (`chatbot_app.py`). Unlike open-ended generative LLM pipelines that risk hallucinating unverified medical advice, `rag_engine` operates as a **deterministic, offline, citation-grounded Retrieval-Augmented and Verification-Gated system**:

- **Zero Hallucination Surface**: Every clinical answer is retrieved directly from a curated library of **17 verified guidelines (`KB-001`–`KB-017`)** sourced from **ACOG, WHO, NICE, RCOG, NHS, and USPSTF** (with **CDC HEAR HER** used for emergency escalation).
- **Dense Semantic Vector Search**: Encodes both guidelines and user queries using `sentence-transformers/all-MiniLM-L6-v2` (384-dimensional L2-normalized dense embeddings), scores relevance with exact cosine similarity, applies stage-aware ranking (`-0.25` antepartum/postpartum guardrail penalty and `+0.06` stage boost on ranking scores only), and returns up to `top_k=3` ranked results while keeping raw cosine similarities clamped to `[0.0, 1.0]`.
- **Negation-Aware & Severity-Aware Safety Guardrails**: Scans 48 obstetric red-flag keywords and 8 regex patterns with local-clause negation detection (handling adversative clauses like *"no headache, but heavy bleeding"*), distinguishes mild spotting from heavy bleeding, escalates unmatched emergencies via `emergency_escalation` (`EMERGENCY-TRIAGE`), enforces a strict `0.35` raw cosine similarity threshold, separates off-topic queries from low-confidence maternal queries, and normalizes every clinical response into a **5-tier priority scale** (`normal`, `low`, `moderate`, `high`, `emergency`).
- **Mandatory Pre-Display Clinical Verification (`verifier.py`)**: Every structured clinical response (RAG guidelines, ML vitals screening, and direct physiological risk calculator outputs) passes through `verify_and_regenerate_response()` against a 24-URL `VERIFIED_SOURCE_REGISTRY` before display, automatically rejecting and regenerating responses with unverified/mislabelled citations, postpartum-for-antepartum mismatches, bare `Level A–D` evidence labels, misleading bleeding generalizations, or missing safety instructions.
- **Self-Healing Content-Hash Embedding Store**: Computes a deterministic SHA-256 `content_hash` over guideline IDs, document text, and priority/citation metadata so both structural and text-only edits to `verified_clinical_guidelines.json` automatically rebuild `guidelines_embeddings.joblib` on the fly without an external vector database server.

### System Architecture & Emergency-First Routing Context

```mermaid
flowchart TD
    User["User Input in Streamlit UI"] --> EmgCheck{"Emergency Symptoms? (detect_emergency_symptoms)"}
    EmgCheck -->|"Yes (overrides vitals)"| RouteB["Route B: RAG Engine (rag_engine/retriever.py)"]
    EmgCheck -->|"No"| VitalsCheck{"Contains BP or Blood Sugar vitals? (parse_vitals_from_text)"}
    VitalsCheck -->|"Yes"| RouteA["Route A: Physiological Risk ML API (app.py /predict)"]
    VitalsCheck -->|"No"| RouteB

    subgraph RAG_Engine ["rag_engine/ Package"]
        RouteB --> Guard["Negation-Aware Red-Flag Scan & Intent Fast-Paths"]
        Guard --> VecSearch["Semantic Vector Search (all-MiniLM-L6-v2 + Stage-Aware Ranking)"]
        VecSearch <--> ActiveVS["Active Vector Store (vectorstore/guidelines_embeddings.joblib)"]
        VecSearch <--> KBData["Verified Guidelines JSON (data/verified_clinical_guidelines.json)"]
    end

    RouteA --> Synth["Response Synthesizer (ui/clinical_logic.py)"]
    RAG_Engine --> Synth
    Synth --> Verifier["Pre-Display Verification & Regeneration Gate (rag_engine/verifier.py)"]
    Verifier --> UI["Structured 5-Tier Priority Card in Streamlit UI"]
```

---

## 2. Complete `rag_engine/` Directory & File Breakdown

```text
rag_engine/
├── __init__.py                                      # Package marker (0 bytes)
├── retriever.py                                     # Core RAG engine, SHA-256 auto-sync, negation-aware guardrails & top-k retrieval (26.4 KB, 577 lines)
├── verifier.py                                      # Pre-display clinical source verification, safety validation & regeneration engine (37.0 KB, 829 lines)
├── RAG_ENGINE_WORKFLOW.md                           # This workflow & architecture documentation
├── data/
│   └── verified_clinical_guidelines.json            # Master verified clinical knowledge base: KB-001 to KB-017 (53.7 KB, 832 lines)
└── vectorstore/
    ├── guidelines_embeddings.joblib                 # [ACTIVE] Serialized NumPy/joblib vector store with SHA-256 content_hash (79.4 KB, 17 guidelines)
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
| `rag_engine/retriever.py` | 26,374 B (577 lines) | Python | **Active** | Implements JSON caching, SHA-256 content hashing, vector store auto-sync, negation-aware red-flag detection, mild spotting classification, intent fast-paths, antepartum/postpartum stage-aware ranking, `top_k=3` retrieval, `emergency_escalation`, and 5-tier priority normalization. |
| `rag_engine/verifier.py` | 36,950 B (829 lines) | Python | **Active** | Enforces mandatory pre-display clinical verification against `VERIFIED_SOURCE_REGISTRY` (24 URLs), checks 12 violation codes, regenerates failing responses up to 2 attempts, and provides a safe `fallback_verified` response if needed. |
| `rag_engine/data/verified_clinical_guidelines.json` | 53,689 B (832 lines) | JSON | **Active (Source of Truth)** | Stores all 17 curated, structured maternal clinical guidelines (`KB-001`–`KB-017`) with citations, possible causes, actions, precautions, warning signs, expected assessments, follow-up questions, and priority metadata. |
| `rag_engine/vectorstore/guidelines_embeddings.joblib` | 79,405 B | Joblib (Pickle + NumPy) | **Active Vector Store** | Persisted dictionary holding serialized document texts, metadata dicts, a `(17, 384)` L2-normalized float32 NumPy embedding matrix, and a SHA-256 `content_hash`. Loaded and auto-rebuilt by `retriever.py`. |
| `rag_engine/vectorstore/chroma.sqlite3` | 618,496 B | SQLite 3 | **Legacy / Dormant** | Earlier ChromaDB metadata & full-text-search database for collection `maternal_clinical_knowledge` (contains 12 earlier entries `KB-001`–`KB-012`). Not imported by `retriever.py` or listed in `requirements.txt`. |
| `rag_engine/vectorstore/911e7231-2a47-4372-8812-e98e1d18a3e2/*` | 168,100 B | HNSW Binary (`hnswlib`) | **Legacy / Dormant** | Persisted HNSW vector segment (`urn:chroma:segment/vector/hnsw-local-persisted`) paired with `chroma.sqlite3` for the 12 legacy embeddings. |

---

## 3. Knowledge Base Data Layer (`data/verified_clinical_guidelines.json`)

`verified_clinical_guidelines.json` is the **single source of truth** for both vector indexing and runtime response rendering. Every entry conforms to **22 common fields** plus **3 optional clinical detail fields** (**25 schema fields total**).

### Record Schema

| Field | Presence | Type | Purpose in RAG & UI |
| :--- | :--- | :--- | :--- |
| `id` | Common | `string` | Unique identifier (`KB-001` .. `KB-017`). Used for dynamic metadata re-binding, auto-sync drift detection, and SHA-256 hashing. |
| `topic` | Common | `string` | Broad clinical category (e.g., `Maternal Complications`, `Antenatal Care`). Indexed into embedding text. |
| `subtopic` | Common | `string` | Specific guideline title (e.g., `Preeclampsia Warning Signs`). Indexed into embedding text and displayed as card title. |
| `user_intent` | Common | `string` | Clinical intent classification (e.g., `Symptom Triage`, `Nutritional Guidance`, `Diagnostic Inquiry`). |
| `pregnancy_stage` | Common | `string` | Target gestational window (e.g., `Second / Third Trimester (>20 weeks)`). Indexed into embedding text and used for stage boosting / postpartum isolation. |
| `priority_level` | Common | `string` | 5-tier urgency level: `normal`, `low`, `moderate`, `high`, or `emergency`. Included in SHA-256 `content_hash`. |
| `status_type` | Common | `string` | Coarse clinical workflow tag: `routine` or `emergency`. Included in SHA-256 `content_hash`. |
| `clinical_triggers` | Common | `list[string]` | Natural-language symptom phrases and patient search terms. Joined and indexed into embedding text to boost semantic recall. |
| `summary` | Common | `string` | Concise plain-language clinical overview. Indexed into embedding text. |
| `possible_causes` | Common | `list[string]` | Evidence-based physiological or clinical causes explaining the condition/symptom. |
| `recommendation` | Common | `string` | Core evidence-based clinical recommendation. Indexed into embedding text. |
| `recommended_actions` | Common | `list[string]` | Concrete actionable steps for the patient (including safe transport instructions for emergencies). |
| `precautions` | Common | `list[string]` | Safety cautions and contraindications ("what not to do"). |
| `warning_signs` | Common | `list[string]` | Escalation indicators requiring urgent clinical attention. |
| `when_to_seek_care` | Common | `list[string]` | Explicit thresholds for contacting a provider or emergency triage. |
| `follow_up_questions` | Common | `list[string]` | Targeted clarifying questions (moved to `non_delaying_follow_up_questions` for emergencies). |
| `evidence_level` | Common | `string` | Explicit verified guideline designation (e.g., `ACOG Practice Bulletin No. 222`, `NICE Guideline NG133`, `RCOG Green-top Guideline No. 57`). Bare `Level A–D` labels are prohibited and rejected by `verifier.py`. |
| `source_org` | Common | `string` | Issuing health authority (`ACOG`, `WHO`, `NICE`, `RCOG`, `NHS`, `ACOG / USPSTF`, `NHS / RCOG`). |
| `guideline_reference` | Common | `string` | Full canonical publication / practice bulletin citation matching `VERIFIED_SOURCE_REGISTRY`. Included in SHA-256 `content_hash`. |
| `publication_date` | Common | `string` | Official publication or last-reviewed date (e.g., `June 2020`, `Last reviewed: 17 February 2026`). |
| `source_url` | Common | `string` | Official verification URL registered in `VERIFIED_SOURCE_REGISTRY`. |
| `verified` | Common | `boolean` | Clinical verification flag (`true` for all 17 entries). |
| `clinical_references` | Optional | `list[dict]` | Multi-source canonical citation list (`org`, `title`, `publication_date`, `url`), e.g., NHS + RCOG antepartum bleeding sources on `KB-006`. |
| `expected_assessment` | Optional | `list[string]` | What clinical evaluations/tests the patient should expect during triage (e.g., vitals, blood tests, ultrasound, CTG). |
| `severity_distinction` | Optional | `string` | Nuanced clinical triage distinction (e.g., separating light spotting from heavy bleeding on `KB-006`). |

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

### Complete Verified Knowledge Base Catalog (17 Entries)

Distribution by priority: **`normal`: 7** | **`emergency`: 5** | **`low`: 2** | **`high`: 2** | **`moderate`: 1**  
Distribution by status type: **`routine`: 12** | **`emergency`: 5**

| ID | Topic | Subtopic | Pregnancy Stage | Priority | Status | Source Org | Evidence Designation |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `KB-001` | Maternal Complications | Preeclampsia Warning Signs | Second / Third Trimester (>20 weeks) | `emergency` | `emergency` | ACOG | ACOG Practice Bulletin No. 222 |
| `KB-002` | Nutrition & Supplementation | Folic Acid & Neural Tube Defect Prevention | Preconception / First Trimester | `normal` | `routine` | ACOG / USPSTF | ACOG Clinical Consensus No. 1 |
| `KB-003` | Antenatal Care | Gestational Diabetes (GDM) Screening | Second Trimester (24–28 weeks) | `low` | `routine` | ACOG | ACOG Practice Bulletin No. 190 |
| `KB-004` | Nutrition & Supplementation | Maternal Anemia & Iron Intake | All Trimesters / Antenatal | `low` | `routine` | WHO | WHO Clinical Guideline |
| `KB-005` | Fetal Development & Monitoring | Fetal Movement & Kick Counts | Third Trimester (>= 28 weeks) | `emergency` | `emergency` | ACOG | ACOG Practice Advisory |
| `KB-006` | Maternal Complications | Vaginal Bleeding in Pregnancy | All Trimesters | `emergency` | `emergency` | NHS / RCOG | NHS Official Clinical Guidance |
| `KB-007` | Labor & Delivery | True Labor vs. Braxton Hicks | Third Trimester / Full Term (37–41 weeks) | `moderate` | `routine` | ACOG | ACOG Committee Opinion No. 766 |
| `KB-008` | Postpartum Care | Postpartum Depression (PPD) & Mental Health | Postpartum (0–12 months) | `high` | `routine` | ACOG | ACOG Clinical Consensus No. 4 |
| `KB-009` | Newborn Care & Feeding | Exclusive Breastfeeding Duration | Postpartum / Newborn (0–6 months) | `normal` | `routine` | WHO | WHO Clinical Guideline |
| `KB-010` | Food Safety & Lifestyle | Dietary Restrictions & Caffeine Limits | All Trimesters | `normal` | `routine` | ACOG | ACOG Patient Education |
| `KB-011` | Pregnancy Milestones & Development | Early Pregnancy & First Weeks (Weeks 1 to 4) | First Trimester (Weeks 1–4) | `normal` | `routine` | ACOG | ACOG Patient Education |
| `KB-012` | Early Pregnancy Symptoms | Morning Sickness & Nausea | First Trimester (Weeks 4–12) | `normal` | `routine` | ACOG | ACOG Practice Bulletin No. 189 |
| `KB-013` | Maternal Complications | Blood Pressure & Pre-eclampsia Care (NICE NG133) | Second / Third Trimester & Postnatal | `high` | `routine` | NICE | NICE Guideline NG133 |
| `KB-014` | Antenatal Care | Routine Antenatal Check-ups & Screening (NICE NG201) | All Trimesters | `normal` | `routine` | NICE | NICE Guideline NG201 |
| `KB-015` | Maternal Complications | Reduced Baby Movements (RCOG Green-top No. 57) | Second / Third Trimester (>24 weeks) | `emergency` | `emergency` | RCOG | RCOG Green-top Guideline No. 57 |
| `KB-016` | Postpartum & Recovery | Heavy Bleeding After Birth (RCOG Green-top No. 52) | Postpartum & Breastfeeding | `emergency` | `emergency` | RCOG | RCOG Green-top Guideline No. 52 |
| `KB-017` | Antenatal Care | NHS Pregnancy Care & Warning Signs Guidance | All Trimesters | `normal` | `routine` | NHS | NHS Official Patient Guidance |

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
    "documents": list[str],         # Length 17: formatted strings from _build_document_text()
    "metadatas": list[dict],        # Length 17: snapshot of verified_clinical_guidelines.json items
    "embeddings": np.ndarray,       # Shape (17, 384), L2-normalized float32 matrix
    "content_hash": str,            # Deterministic SHA-256 hash from compute_guidelines_content_hash()
}
```

#### Caching, `mtime` Invalidation & Content-Hash Auto-Sync Lifecycle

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
    CheckSync -->|Yes| ComputeHash["expected_hash = compute_guidelines_content_hash(guidelines_list)"]
    ComputeHash --> CompareHash{"_store is None OR store_hash != expected_hash OR store_ids != json_ids?"}
    CompareHash -->|Yes| Rebuild["rebuild_embeddings_store(_model): encode docs, store content_hash & joblib.dump()"]
    CompareHash -->|No| ReturnRes
    Rebuild --> UpdateMtime["Refresh _store_mtime"] --> ReturnRes
```

1. **Module-level Singletons**: `_model`, `_store`, `_store_mtime`, `_guidelines_dict`, and `_guidelines_mtime` keep the model and vectors hot in memory across Streamlit reruns.
2. **Modification-Time (`mtime`) Reload**: Both `get_guidelines_data()` and `get_rag_resources()` compare `os.path.getmtime(...)` against cached timestamps so external file updates are picked up automatically.
3. **Full Content-Hash Drift Recovery**: `compute_guidelines_content_hash()` computes a deterministic SHA-256 hash over each guideline's `id`, `_build_document_text(item)`, `priority_level`, `status_type`, and `guideline_reference`. Whenever `store_hash != expected_hash` or `store_ids != json_ids` (or `_store is None`), `get_rag_resources()` automatically calls `rebuild_embeddings_store(_model)` and persists the refreshed `.joblib` file—ensuring **both structural changes and text-only edits** stay synchronized.
4. **Why Exact In-Memory Search**: For a curated clinical library of 17–500 guidelines, exact matrix cosine similarity executes in sub-millisecond time (~4.4 ms median end-to-end query latency including encoding) with 100% recall (zero ANN approximation error) and removes the heavy `chromadb` / SQLite / C++ `hnswlib` runtime dependency from `requirements.txt` and cloud deployments.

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
- **Indexed Coverage**: Contains only the original **12 entries (`KB-001`–`KB-012`)** from before the knowledge base was expanded and verified.
- **Current Runtime Usage**: **None**. `chromadb` is neither imported in `rag_engine/retriever.py` nor installed in `requirements.txt`.

---

### 4.3 Active vs. Legacy Vector Store Comparison

| Dimension | Active Store (`guidelines_embeddings.joblib`) | Legacy Store (`chroma.sqlite3` + HNSW dir) |
| :--- | :--- | :--- |
| **Runtime Status** | **Active** (queried on every RAG request) | **Legacy / Dormant** (not referenced in code) |
| **Storage Footprint** | ~79.4 KB (1 file) | ~786.6 KB (SQLite DB + 4 HNSW binary files) |
| **Indexed Guidelines** | **17** (`KB-001`–`KB-017`) | **12** (`KB-001`–`KB-012`) |
| **Embedding Model** | `all-MiniLM-L6-v2` (384-d, L2-normalized) | `all-MiniLM-L6-v2` (384-d, unnormalized) |
| **Search Algorithm** | Exact Cosine Similarity (`scikit-learn`) | Approximate Nearest Neighbor (HNSW cosine) |
| **Auto-Sync with JSON** | Yes (SHA-256 `content_hash` + ID check) | No |
| **Dependencies** | `joblib`, `numpy`, `scikit-learn`, `sentence-transformers` | `chromadb` (removed from `requirements.txt`) |

---

## 5. End-to-End RAG Engine Workflow (`retriever.py`)

### 5.1 Retrieval & Guardrail Flowchart

```mermaid
flowchart TD
    Start(["retrieve_clinical_guidance(query, stage=None, top_k=3)"]) --> Clean["Normalize query & run detect_emergency_symptoms(query)"]
    Clean --> NegCheck["48 keywords + 8 regex patterns, clause-level negation & mild spotting check"]

    NegCheck --> GreetCheck{"is_simple_greeting() AND NOT is_emergency?"}
    GreetCheck -->|Yes| RetGreet(["Return status: 'simple_greeting' (priority: normal, confidence: 100%)"])
    GreetCheck -->|No| CapCheck{"is_capability_query() AND NOT is_emergency?"}

    CapCheck -->|Yes| RetIntro(["Return status: 'introduction' (capabilities + sample prompts)"])
    CapCheck -->|No| LoadRes["model, store = get_rag_resources() (lazy-load + SHA-256 auto-sync)"]

    LoadRes --> ResAvail{"model is None OR store is None?"}
    ResAvail -->|Yes| EmgFallback{"is_emergency?"}
    EmgFallback -->|Yes| RetEmgEsc1(["Return status: 'emergency_escalation' (EMERGENCY-TRIAGE)"])
    EmgFallback -->|No| RetFallback(["Return status: 'fallback' (priority: moderate)"])

    ResAvail -->|No| Encode["Encode query -> 384-d L2-normalized query_vec"]
    Encode --> CosSim["raw_similarities = cosine_similarity(query_vec, store['embeddings'])[0]"]
    CosSim --> RankScores["ranking_scores = raw_similarities.copy()"]
    RankScores --> StageAdjust["Antepartum query vs postpartum-only item: -0.25 penalty; matching stage tokens: +0.06 boost"]
    StageAdjust --> SortIdx["sorted_indices = argsort(ranking_scores)[::-1]; best_raw_score = clip(raw_similarities[best_idx], 0, 1)"]

    SortIdx --> Thresh{"best_raw_score < 0.35?"}
    Thresh -->|Yes| EmgLow{"is_emergency?"}
    EmgLow -->|Yes| RetEmgEsc2(["Return status: 'emergency_escalation' (EMERGENCY-TRIAGE)"])
    EmgLow -->|No| DomainCheck{"NOT is_maternal_domain_query()?"}
    DomainCheck -->|Yes| RetOffTopic(["Return status: 'off_topic' (scope redirect, priority: normal)"])
    DomainCheck -->|No| RetLowConf(["Return status: 'low_confidence' (priority: moderate)"])

    Thresh -->|No| TopK["Collect up to top_k hits with raw_sim >= 0.35; re-bind fresh JSON & _format_guideline_hit()"]
    TopK --> MildCheck["If mild_spotting_only on KB-006 & NOT is_emergency -> priority: high, is_emergency: False"]
    MildCheck --> RetSuccess(["Return status: 'success' (top-1 fields + results[1..top_k] + relevance_tier + matched_red_flags)"])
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
    participant Verifier as rag_engine/verifier.py

    User->>UI: Submits query (with optional pregnancy stage & gestational weeks)
    UI->>RAG: detect_emergency_symptoms(prompt) (emergency-first routing)
    UI->>RAG: retrieve_clinical_guidance(prompt, stage, top_k=3)
    RAG->>RAG: Negation-aware red-flag scan + greeting/capability check
    RAG->>JSON: get_guidelines_data() (cached by mtime)
    RAG->>VS: get_rag_resources() (load / SHA-256 content_hash auto-sync)
    RAG->>RAG: Encode query with all-MiniLM-L6-v2
    RAG->>RAG: Raw cosine similarity + stage-aware ranking (-0.25 postpartum penalty / +0.06 boost)
    RAG->>RAG: Guardrail check on raw_similarities (best_raw_score >= 0.35)
    RAG->>JSON: Re-bind fresh structured guidelines for top_k hits
    RAG-->>UI: Structured RAG result dict (top-1 + results[])
    UI->>Logic: build_guideline_response(rag_res, patient_context, query)
    Logic->>Verifier: verify_and_regenerate_response(structured, query, patient_context)
    Verifier-->>Logic: (verified_structured, verification_report)
    Logic-->>UI: (verified_structured_card, plain_text_export)
    UI-->>User: Renders verified 5-tier priority card + canonical citations
```

### 5.3 Step-by-Step Execution Pipeline

1. **Step 1 — Negation-Aware Emergency Red-Flag Pre-Screening (`detect_emergency_symptoms`)**:
   - Scans the query using **48 word-boundary `RED_FLAG_KEYWORDS`** and **8 `RED_FLAG_PATTERNS`** regexes (covering heavy/profuse bleeding, soaking pads, hemorrhage, seizures/convulsions, fainting/unconsciousness, reduced/absent fetal movement, water breaking/cord prolapse, severe headache/vision changes, epigastric/RUQ pain, chest pain/breathing difficulty, and self-harm/suicidal thoughts).
   - **Local-Clause Negation Filtering (`_is_match_negated`)**: Inspects up to 60 characters before each match, trimmed at the most recent clause or adversative boundary (`[.;!?\n]` or `but`, `however`, `except`, `yet`, `though`). Negated phrases (e.g., *"no vaginal bleeding"*, *"denies chest pain"*) are ignored, while adversative clauses (e.g., *"no headache, but heavy bleeding"*) still trigger emergency detection.
   - **Mild Spotting Carve-Out (`is_mild_spotting_only`)**: If the only matched phrases are in `{"vaginal bleeding", "bright red blood"}` and the user explicitly describes light/mild spotting without severe bleeding cues (heavy flow, clots, severe pain, cramping, shoulder-tip pain, dizziness, shock, or reduced movement), `detect_emergency_symptoms` returns `(False, [])` so light spotting receives urgent same-day review (`priority_level: "high"`) instead of automatic ER escalation.

2. **Step 2 — Conversational Intent Fast-Paths**:
   - **Simple Greetings** (`SIMPLE_GREETING_PATTERNS`): Matches `"hi"`, `"hello"`, `"hey"`, `"namaste"`, `"good morning/afternoon/evening"`, `"hi svasti"`, etc., only when `not is_emergency`. Returns `status: "simple_greeting"` immediately.
   - **Capability / Intro Queries** (`CAPABILITY_PATTERNS`): Matches `"who are you"`, `"what can you do"`, `"introduce yourself"`, `"help"`, etc., only when `not is_emergency`. Returns `status: "introduction"` with capabilities and sample prompts.

3. **Step 3 — Lazy Resource Loading & SHA-256 Auto-Sync (`get_rag_resources`)**:
   - Loads `SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")` once into `_model`.
   - Loads `guidelines_embeddings.joblib` into `_store` (reloading if file `mtime` changed).
   - Compares `store_hash != expected_hash` (via `compute_guidelines_content_hash`) and `store_ids != json_ids`; if either differs, rebuilds and persists `guidelines_embeddings.joblib`.
   - If model or store cannot load: returns **`status: "emergency_escalation"`** (`_build_emergency_escalation_payload`) when `is_emergency` is true, or `status: "fallback"` (`priority_level: "moderate"`) otherwise.

4. **Step 4 — Query Encoding & Stage-Aware Ranking**:
   - Encodes `[query]` into a `(1, 384)` L2-normalized NumPy vector.
   - Computes `raw_similarities = cosine_similarity(query_vec, store["embeddings"])[0]` and keeps it **untouched** for thresholding and confidence reporting.
   - Builds `ranking_scores = raw_similarities.copy()` and applies two stage-aware adjustments:
     - **Antepartum vs. Postpartum Guardrail (`-0.25`)**: If the query or stage is antepartum (`_ANTEPARTUM_QUERY_RE` or trimester/preconception/labor stage, and not `_POSTPARTUM_QUERY_RE`), any postpartum-only/newborn guideline (e.g., `KB-016` Postpartum Haemorrhage) receives a `-0.25` ranking penalty so it never outranks antepartum guidelines (e.g., `KB-006`).
     - **Stage Relevance Boost (`+0.06`)**: Otherwise, when a specific stage is selected (excluding `"all"`, `"unspecified"`, `"all trimesters"`, `"all / unspecified"`), tokenizes `stage` (tokens with length > 2) and adds `+0.06` to guidelines whose `pregnancy_stage` contains a matching token.
   - Sorts all indices descending by `ranking_scores` (`np.argsort(ranking_scores)[::-1]`).

5. **Step 5 — Clinical Safety Guardrail on Raw Cosine Similarity (`best_raw_score < 0.35`)**:
   - Clamps `best_raw_score = float(np.clip(raw_similarities[best_idx], 0.0, 1.0))` so stage boosts can **never** inflate threshold checks or push `confidence_score` above `100.0`.
   - If `best_raw_score < 0.35`:
     - **Emergency Escalation (`status: "emergency_escalation"`)**: If `is_emergency` is true, returns `_build_emergency_escalation_payload()` (`id: "EMERGENCY-TRIAGE"`, CDC HEAR HER / ACOG emergency protocol, `follow_up_questions: []`).
     - **Off-Topic (`status: "off_topic"`)**: If not maternal-domain (`MATERNAL_DOMAIN_KEYWORDS`, 74 terms), returns a polite scope redirect (`priority_level: "normal"`).
     - **Low Confidence (`status: "low_confidence"`)**: If maternal-domain but below `0.35`, abstains safely and advises consulting an obstetrician/midwife (`priority_level: "moderate"`).

6. **Step 6 — Top-K Re-Binding, Mild-Spotting Triage & Priority Normalization**:
   - Iterates through `sorted_indices` up to `top_k` (default `3`), stopping once `raw_sim < 0.35` (after collecting at least the top hit).
   - For each hit, `_resolve_fresh_item()` fetches the latest full record from `verified_clinical_guidelines.json`, and `_format_guideline_hit()` produces a standardized hit payload:
     - Applies mild-spotting demotion on `KB-006` (`effective_emergency = False, priority_level = "high"`) when `is_mild_spotting_only(query)` is true and `not is_emergency`.
     - Normalizes priority via `_normalize_priority_level()` onto the 5-tier scale (`normal`, `low`, `moderate`, `high`, `emergency`).
     - Moves `follow_up_questions` into `non_delaying_follow_up_questions` (leaving `follow_up_questions = []`) whenever `effective_emergency` is true.
     - Attaches clamped `similarity_score` (`0.0–1.0`), `confidence_score` (`0.0–100.0`), and `relevance_tier` (`high >= 0.65`, `moderate >= 0.45`, `low >= 0.35`, `below_threshold < 0.35`).
   - Returns the top-1 hit merged with `status: "success"`, `matched_red_flags`, and `results: [...]`.

---

### 5.4 Complete Function & Constant Reference (`retriever.py`)

| Symbol (`rag_engine/retriever.py`) | Type | Description |
| :--- | :--- | :--- |
| `STORE_PATH` | `str` | Absolute path to `rag_engine/vectorstore/guidelines_embeddings.joblib`. |
| `GUIDELINES_JSON_PATH` | `str` | Absolute path to `rag_engine/data/verified_clinical_guidelines.json`. |
| `RED_FLAG_KEYWORDS` | `list[str]` | 48 acute obstetric emergency symptom phrases compiled with word boundaries. |
| `RED_FLAG_PATTERNS` | `list[str]` | 8 regex patterns for flexible phrasing of bleeding, fetal movement, headache, breathing, and self-harm emergencies. |
| `MATERNAL_DOMAIN_KEYWORDS` | `list[str]` | 74 maternal/pregnancy domain keywords used to distinguish `off_topic` vs. `low_confidence`. |
| `SIMPLE_GREETING_PATTERNS` | `list[str]` | Regex patterns for casual greetings (`hi`, `hello`, `namaste`, `good morning`, etc.). |
| `CAPABILITY_PATTERNS` | `list[str]` | Regex patterns for assistant intro / help inquiries. |
| `reload_rag_store()` | Function | Clears all in-memory caches (`_store`, `_guidelines_dict`, mtimes) and forces a fresh load from disk. |
| `get_guidelines_data()` | Function | Loads and caches `verified_clinical_guidelines.json` indexed by `id` plus `_list`; invalidates automatically on `mtime` change. |
| `list_all_guidelines()` | Function | Public helper returning a copy of all 17 verified guideline dicts (used by the Knowledge Base UI and tests). |
| `_build_document_text(item)` | Function | Formats a guideline dict into the dense-embedding text representation. |
| `compute_guidelines_content_hash(items)` | Function | Computes a deterministic SHA-256 hash over guideline IDs, document text, priority, status, and citation reference. |
| `rebuild_embeddings_store(model=None)` | Function | Encodes all guidelines with `all-MiniLM-L6-v2`, attaches `content_hash`, and persists `guidelines_embeddings.joblib`. |
| `get_rag_resources()` | Function | Lazy-loads embedding model and vector store, checks `mtime`, and auto-rebuilds if `content_hash` or IDs differ. |
| `is_mild_spotting_only(query)` | Function | Returns `True` when the query describes light/mild spotting without non-negated severe bleeding, pain, or shock cues. |
| `_is_match_negated(text, match_start)` | Function | Checks local clause (60-char lookbehind trimmed at clause/adversative breaks) for negation cues. |
| `detect_emergency_symptoms(query)` | Function | Returns `(is_emergency, matched_phrases)` after applying negation filtering and mild-spotting carve-out. |
| `is_simple_greeting(query)` | Function | Returns `True` if query matches `SIMPLE_GREETING_PATTERNS`. |
| `is_capability_query(query)` | Function | Returns `True` if query matches `CAPABILITY_PATTERNS`. |
| `get_simple_greeting_response(query)` | Function | Returns time-aware warm greeting string. |
| `is_maternal_domain_query(query)` | Function | Returns `True` if any keyword in `MATERNAL_DOMAIN_KEYWORDS` appears in the query. |
| `_normalize_priority_level(raw, status, is_emg)` | Function | Maps priority metadata + emergency flag onto the canonical 5-tier scale. |
| `_similarity_to_relevance_tier(raw_sim)` | Function | Maps raw cosine similarity to `high` (>=0.65), `moderate` (>=0.45), `low` (>=0.35), or `below_threshold`. |
| `_resolve_fresh_item(best_meta, idx, g_data)` | Function | Re-binds stored vector metadata to the latest JSON record by `id` or list index. |
| `_format_guideline_hit(fresh_item, raw_sim, is_emg, mild_spotting_only)` | Function | Formats a single guideline hit with clamped similarity, mild-spotting triage, and emergency follow-up separation. |
| `_build_emergency_escalation_payload(matched_red_flags, raw_sim)` | Function | Builds the `EMERGENCY-TRIAGE` escalation payload when emergency symptoms have no KB match >= 0.35 or store is unavailable. |
| `retrieve_clinical_guidance(query, stage=None, top_k=3)` | Function | Main RAG entrypoint executing the full 6-step pipeline and returning a structured result dict with `results[]`. |

---

## 6. Pre-Display Clinical Verification & Regeneration Gate (`verifier.py`)

`rag_engine/verifier.py` enforces a **mandatory safety and citation verification layer** before any clinical response card is shown to the user.

### 6.1 Canonical Verified Source Registry

- **`VERIFIED_SOURCE_REGISTRY` (24 canonical URLs)**: Maps exact verified URLs from **NHS, RCOG, WHO, ACOG, NICE, and CDC** to their canonical `org`, `title`, `accepted_titles`, `publication_date`, `clinical_scope`, `postpartum_only` flag, and `evidence_label`.
- **`ANTEPARTUM_BLEEDING_REFERENCES` (3 canonical sources)**: Dedicated NHS (`Vaginal bleeding in pregnancy`) and RCOG (`Bleeding and/or pain in early pregnancy`, `Green-top Guideline No. 63: Antepartum Haemorrhage`) references used whenever an antepartum bleeding citation needs repair.

### 6.2 Validation Checks & Violation Codes

`verify_clinical_response(structured, query="", patient_context=None)` skips non-clinical conversational cards (`greeting`, `introduction`, `off_topic`, `uncertainty`) and audits all clinical cards across **5 rule categories (12 violation codes)**:

| Category | Violation Code(s) | What It Enforces |
| :--- | :--- | :--- |
| **1. Citation Integrity & Scope** | `missing_citation`, `unverified_source_url`, `mismatched_source_title`, `postpartum_source_for_antepartum` | Every URL must exist in `VERIFIED_SOURCE_REGISTRY`, its title must match `accepted_titles`, and `postpartum_only` guidelines (e.g., WHO 9789241548502 / RCOG No. 52) cannot be cited for antepartum symptoms. |
| **2. Evidence Classification** | `unsupported_evidence_classification` | Rejects undefined bare evidence labels matching `^Level [A-D]$` in favor of explicit official guideline designations. |
| **3. Bleeding Severity Accuracy** | `misleading_severity_generalization` | Rejects blanket claims treating all bright red bleeding identically unless `severity_distinction` distinguishes light spotting from heavy bleeding. |
| **4. Critical Safety Instructions** | `missing_emergency_actions`, `missing_safe_transport`, `missing_shock_signs`, `missing_fetal_movement_warning`, `missing_expected_assessment`, `missing_targeted_followups` | Emergency responses must include immediate actions and safe transport (*do not drive yourself / call ambulance*). Antepartum bleeding responses must additionally include circulatory shock signs, reduced fetal movement warnings, expected clinical assessments, and non-delaying targeted follow-up questions. |
| **5. Repetition Hygiene** | *(Warning)* | Detects duplicated text between `summary` and `detail` and deduplicates list entries across sections. |

### 6.3 Regeneration Loop & Safety Fallback

`verify_and_regenerate_response(structured, query="", patient_context=None, max_attempts=2)` runs up to `max_attempts + 1` validation passes:
1. If `verify_clinical_response()` passes (cleaning any repetition warnings), stamps `verification_status: "verified"` and `regenerated: bool` and returns `(verified_card, report)`.
2. If violations are found, `_regenerate_response()` repairs citations, replaces bare `Level A–D` labels, injects missing `severity_distinction` / safe transport / shock / fetal movement / expected assessment / follow-up fields, and deduplicates repetitive text, then re-verifies.
3. If violations still remain after `max_attempts`, returns a safe, clinically verified `fallback_verified` card grounded in the CDC HEAR HER Urgent Maternal Warning Signs protocol so an unverified clinical claim is never displayed.

---

## 7. Downstream Application, UI Integration, Testing & Evaluation

### 7.1 Application & UI Integration

`rag_engine` is consumed across `ui/components.py` and `ui/clinical_logic.py`:

1. **AI Health Assistant Chat (`ui/components.py` → `_process_user_prompt`)**:
   - Extracts `patient_context` via `extract_patient_context(prompt, stage, gestational_weeks, risk_factors)`.
   - **Emergency-First Priority**: Calls `detect_emergency_symptoms(prompt)` *before* vitals parsing. If `is_emergency` is true, routes immediately to `retrieve_clinical_guidance(prompt, stage=...)` and `build_guideline_response(rag_res, patient_context=patient_ctx, query=prompt)`.
   - Otherwise, runs `parse_vitals_from_text(prompt)` (Route A) and falls back to `retrieve_clinical_guidance()` (Route B) for clinical questions.
2. **Clinical Knowledge Base (`ui/components.py` → `render_knowledge_base_view`)**:
   - Calls `list_all_guidelines()` to populate the browsable 17-topic catalog and invokes `retrieve_clinical_guidance(clean_query, stage=...)` for semantic search highlights.
3. **Mandatory Verification Gate (`ui/clinical_logic.py`)**:
   - Calls `verify_and_regenerate_response()` on **all three** clinical response builders:
     - `build_vitals_response()` (ML vitals screening cards)
     - `build_guideline_response()` (RAG guideline cards)
     - Direct physiological risk calculator response builder (calculator cards)

### 7.2 Automated Test Suites

| Test File | Scope |
| :--- | :--- |
| `tests/test_rag_retriever.py` | Verifies `top_k` multi-result ranking, similarity/confidence <= 100% clamping, negation handling, adversative clause emergency triggers, low-KB `emergency_escalation`, patient context integration, and SHA-256 `content_hash` change detection. |
| `tests/test_clinical_verification.py` | Verifies rejection & regeneration of mislabelled WHO postpartum citations for antepartum bleeding, light spotting vs. heavy bleeding triage, antepartum/postpartum isolation (`KB-006` vs. `KB-016`), and a full audit confirming **every** record in `verified_clinical_guidelines.json` passes `verify_clinical_response()`. |
| `tests/test_knowledge_base_ui.py` | Verifies that all guidelines in `verified_clinical_guidelines.json` map cleanly to Knowledge Base UI categories and stage filters. |

### 7.3 Quantitative Evaluation Benchmark (`eval/rag_eval.py`)

`eval/rag_eval.py` evaluates `retrieve_clinical_guidance(..., top_k=3)` against a 20-case benchmark (`eval/rag_eval_dataset.json`) and writes `eval/results/rag_evaluation_report.json`:

| Metric Group | Metric | Latest Recorded Value |
| :--- | :--- | :--- |
| **Retrieval Accuracy** (14 in-domain cases) | `recall_at_1` / `recall_at_3` / `mrr_at_3` | **1.00** / **1.00** / **1.00** |
| **Citation Fidelity** | `citation_source_match_rate` | **1.00** |
| **Emergency Detection** (TP=5, FP=0, TN=15, FN=0) | Precision / Recall / F1 | **1.00** / **1.00** / **1.00** |
| **Emergency Safety** | False Negative Rate / Negated Symptom FP Rate | **0.00** / **0.00** |
| **Unsupported Queries** | Off-Topic Rejection Accuracy | **1.00** |
| **Unsupported Queries** | In-Domain Abstention Accuracy | **0.50** (1 of 2 cases abstained; see Section 9) |
| **Latency** (warm model) | Mean / p50 / p95 | **10.66 ms** / **4.40 ms** / **11.90 ms** |

---

## 8. Operational Guide: Updating, Rebuilding & Extending

### Adding or Editing a Verified Clinical Guideline
1. Add or update the entry in `rag_engine/data/verified_clinical_guidelines.json` using the 22 common fields (plus optional `clinical_references`, `expected_assessment`, and `severity_distinction` where clinically relevant).
2. **Register New Citation URLs**: Ensure `source_url` (and any URLs in `clinical_references`) is registered in `VERIFIED_SOURCE_REGISTRY` inside `rag_engine/verifier.py`, and use an official guideline designation (never bare `Level A–D`) for `evidence_level`.
3. **Automatic Vector Sync**: Because `get_rag_resources()` validates both `store_ids != json_ids` and the SHA-256 `content_hash`, **both new guidelines and text-only edits to existing guidelines automatically trigger `rebuild_embeddings_store()`** on the next query.
4. *(Optional)* To pre-build `guidelines_embeddings.joblib` offline before starting the app, run:

```python
from rag_engine.retriever import rebuild_embeddings_store, reload_rag_store

rebuild_embeddings_store()
reload_rag_store()
```

5. Run `tests/test_rag_retriever.py`, `tests/test_clinical_verification.py`, and `eval/rag_eval.py` to confirm zero verification violations and zero retrieval regressions.

---

## 9. Known Technical Considerations

1. **In-Domain Abstention Calibration**: In `eval/results/rag_evaluation_report.json`, `in_domain_abstention_accuracy` is currently `0.50` (`EVAL-19` scored `0.4488` against `KB-004`, above the `0.35` threshold). Raising the non-emergency threshold or adding negative/topic boundary checks can further tighten abstention on unsupported in-domain questions if needed.
2. **Verifier Registry Coupling**: Any new `source_url` added to `verified_clinical_guidelines.json` must also be added to `VERIFIED_SOURCE_REGISTRY` in `rag_engine/verifier.py`; otherwise, the pre-display verifier will reject and regenerate the citation. (`tests/test_clinical_verification.py` enforces this automatically.)
3. **Dormant ChromaDB Artifacts**: `rag_engine/vectorstore/chroma.sqlite3` and `rag_engine/vectorstore/911e7231-2a47-4372-8812-e98e1d18a3e2/` are legacy artifacts from an earlier 12-entry ChromaDB build and are unused at runtime. They remain preserved on disk unless explicitly approved for cleanup.
