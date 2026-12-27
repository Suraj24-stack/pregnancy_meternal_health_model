"""Unit tests for RAG retriever: top_k, similarity clamping, negation handling, emergency priority, and content hash."""

import unittest

from rag_engine.retriever import (
    compute_guidelines_content_hash,
    detect_emergency_symptoms,
    list_all_guidelines,
    retrieve_clinical_guidance,
)


class TestRAGRetriever(unittest.TestCase):
    def test_top_k_returns_multiple_ranked_results(self):
        res = retrieve_clinical_guidance("What are preeclampsia warning signs and blood pressure?", stage="Third Trimester", top_k=3)
        self.assertEqual(res["status"], "success")
        self.assertIn("results", res)
        self.assertGreaterEqual(len(res["results"]), 1)
        self.assertLessEqual(len(res["results"]), 3)

    def test_stage_boost_never_pushes_similarity_or_confidence_over_100(self):
        res = retrieve_clinical_guidance(
            "Preeclampsia Warning Signs severe headache blurry vision high blood pressure",
            stage="Second / Third Trimester",
            top_k=3,
        )
        self.assertLessEqual(res["similarity_score"], 1.0)
        self.assertLessEqual(res["confidence_score"], 100.0)
        for item in res.get("results", []):
            self.assertLessEqual(item["similarity_score"], 1.0)
            self.assertLessEqual(item["confidence_score"], 100.0)

    def test_negated_symptoms_do_not_trigger_emergency(self):
        is_emg, flags = detect_emergency_symptoms("I have no vaginal bleeding and no severe headache, just mild nausea")
        self.assertFalse(is_emg)
        self.assertEqual(flags, [])

        is_emg2, flags2 = detect_emergency_symptoms("Denies chest pain, without blurry vision")
        self.assertFalse(is_emg2)
        self.assertEqual(flags2, [])

    def test_adversative_clause_after_negation_still_triggers_emergency(self):
        is_emg, flags = detect_emergency_symptoms("I have no headache, but I am having heavy bleeding")
        self.assertTrue(is_emg)
        self.assertIn("heavy bleeding", flags)

    def test_emergency_escalates_even_when_kb_similarity_is_low(self):
        res = retrieve_clinical_guidance("My water broke with a gush of fluid and cord prolapse", top_k=3)
        self.assertTrue(res["is_emergency"])
        self.assertEqual(res["priority_level"], "emergency")
        self.assertIn(res["status"], ("emergency_escalation", "success"))
        self.assertEqual(res.get("follow_up_questions"), [])
        self.assertTrue(str(res.get("source_url", "")).startswith("https://"))
        self.assertNotIn("how-your-fetus-grows", str(res.get("source_url", "")))

    def test_patient_context_and_non_delaying_followups(self):
        from ui.clinical_logic import build_guideline_response, extract_patient_context

        ctx = extract_patient_context(
            "I am 28 weeks pregnant with severe swelling and prior preeclampsia",
            stage="Third Trimester (28–40+ wks)",
        )
        self.assertEqual(ctx["gestational_weeks"], 28)
        self.assertEqual(ctx["severity"], "severe")
        self.assertIn("Prior pre-eclampsia", ctx["risk_factors"])

        rag_res = retrieve_clinical_guidance("folic acid supplementation in pregnancy", top_k=2)
        structured, _ = build_guideline_response(rag_res, patient_context=ctx)
        self.assertIn("28 weeks", structured["stage"])
        self.assertTrue(len(structured.get("follow_up_questions", [])) >= 1)
        self.assertIn("not a personal medical diagnosis", structured["uncertainty_note"])
        self.assertIn("not been independently validated", structured["uncertainty_note"])

    def test_content_hash_changes_when_guideline_text_changes(self):
        items = list_all_guidelines()
        h1 = compute_guidelines_content_hash(items)
        modified = [dict(items[0], recommendation=items[0]["recommendation"] + " Updated."), *items[1:]]
        h2 = compute_guidelines_content_hash(modified)
        self.assertNotEqual(h1, h2)


if __name__ == "__main__":
    unittest.main()
