"""Comprehensive RAG evaluation script: retrieval accuracy, citation relevance, emergency detection, unsupported queries, and latency."""

from __future__ import annotations

import json
import os
import time
import numpy as np

from rag_engine.retriever import get_rag_resources, retrieve_clinical_guidance


def run_rag_evaluation(
    dataset_path: str = "eval/rag_eval_dataset.json",
    output_dir: str = "eval/results",
    top_k: int = 3,
) -> dict:
    with open(dataset_path, "r", encoding="utf-8") as f:
        cases = json.load(f)

    # Warm up model & vectorstore before timing
    get_rag_resources()

    in_domain_cases = [c for c in cases if c.get("expected_kb_id")]
    recall_at_1 = 0
    recall_at_k = 0
    mrr_sum = 0.0
    citation_matches = 0

    tp_emg = fp_emg = tn_emg = fn_emg = 0
    negated_fp = 0
    negated_total = 0
    off_topic_correct = 0
    off_topic_total = 0
    unsupported_correct = 0
    unsupported_total = 0

    latencies_ms = []
    per_case_results = []

    for case in cases:
        t0 = time.perf_counter()
        res = retrieve_clinical_guidance(case["query"], stage=case.get("stage"), top_k=top_k)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        latencies_ms.append(elapsed_ms)

        returned_ids = [r.get("id") for r in res.get("results", [])] if res.get("results") else ([res.get("id")] if res.get("id") else [])
        top1_id = returned_ids[0] if returned_ids else None
        is_emg = bool(res.get("is_emergency", False))
        exp_emg = bool(case.get("expected_emergency", False))

        # Emergency confusion matrix
        if exp_emg and is_emg:
            tp_emg += 1
        elif not exp_emg and is_emg:
            fp_emg += 1
        elif not exp_emg and not is_emg:
            tn_emg += 1
        else:
            fn_emg += 1

        if case["category"] == "negated_symptom":
            negated_total += 1
            if is_emg:
                negated_fp += 1

        if case.get("expected_kb_id"):
            exp_id = case["expected_kb_id"]
            if top1_id == exp_id:
                recall_at_1 += 1
            if exp_id in returned_ids:
                recall_at_k += 1
                rank = returned_ids.index(exp_id) + 1
                mrr_sum += 1.0 / rank
            if case.get("expected_source_org") and res.get("source_org") == case["expected_source_org"]:
                citation_matches += 1

        if case["category"] == "off_topic":
            off_topic_total += 1
            if res.get("status") == "off_topic" and not is_emg:
                off_topic_correct += 1

        if case["category"] == "unsupported_in_domain":
            unsupported_total += 1
            if res.get("status") == "low_confidence" and not is_emg:
                unsupported_correct += 1

        per_case_results.append(
            {
                "id": case["id"],
                "category": case["category"],
                "status": res.get("status"),
                "top1_id": top1_id,
                "returned_ids": returned_ids,
                "is_emergency": is_emg,
                "similarity_score": res.get("similarity_score"),
                "confidence_score": res.get("confidence_score"),
                "latency_ms": round(elapsed_ms, 2),
            }
        )

    n_in = max(1, len(in_domain_cases))
    emg_prec = tp_emg / max(1, tp_emg + fp_emg)
    emg_rec = tp_emg / max(1, tp_emg + fn_emg)
    emg_f1 = (2 * emg_prec * emg_rec) / max(1e-9, emg_prec + emg_rec)

    summary = {
        "total_cases": len(cases),
        "retrieval_accuracy": {
            "in_domain_count": len(in_domain_cases),
            "recall_at_1": round(recall_at_1 / n_in, 4),
            f"recall_at_{top_k}": round(recall_at_k / n_in, 4),
            f"mrr_at_{top_k}": round(mrr_sum / n_in, 4),
            "citation_source_match_rate": round(citation_matches / n_in, 4),
        },
        "emergency_detection": {
            "tp": tp_emg,
            "fp": fp_emg,
            "tn": tn_emg,
            "fn": fn_emg,
            "precision": round(emg_prec, 4),
            "recall": round(emg_rec, 4),
            "f1": round(emg_f1, 4),
            "false_negative_rate": round(fn_emg / max(1, tp_emg + fn_emg), 4),
            "negated_symptom_false_positive_rate": round(negated_fp / max(1, negated_total), 4),
        },
        "unsupported_queries": {
            "off_topic_rejection_accuracy": round(off_topic_correct / max(1, off_topic_total), 4),
            "in_domain_abstention_accuracy": round(unsupported_correct / max(1, unsupported_total), 4),
        },
        "latency_ms": {
            "mean": round(float(np.mean(latencies_ms)), 2),
            "p50": round(float(np.percentile(latencies_ms, 50)), 2),
            "p95": round(float(np.percentile(latencies_ms, 95)), 2),
        },
        "cases": per_case_results,
    }

    os.makedirs(output_dir, exist_ok=True)
    with open(os.path.join(output_dir, "rag_evaluation_report.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    return summary


if __name__ == "__main__":
    report = run_rag_evaluation()
    print("=== RAG Evaluation Complete ===")
    print("Retrieval:", report["retrieval_accuracy"])
    print("Emergency:", report["emergency_detection"])
    print("Unsupported:", report["unsupported_queries"])
    print("Latency (ms):", report["latency_ms"])
