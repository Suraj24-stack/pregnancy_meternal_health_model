"""Unit and integration tests for pre-display clinical source verification, regeneration, and antepartum safety."""

import unittest

from rag_engine.retriever import (
    detect_emergency_symptoms,
    is_mild_spotting_only,
    list_all_guidelines,
    retrieve_clinical_guidance,
)
from rag_engine.verifier import (
    VERIFIED_SOURCE_REGISTRY,
    verify_and_regenerate_response,
    verify_clinical_response,
)
from ui.clinical_logic import build_guideline_response, extract_patient_context


class TestClinicalVerificationAndRegeneration(unittest.TestCase):
    def test_rejects_and_regenerates_mislabelled_who_postpartum_citation_for_antepartum_bleeding(self):
        """A draft citing WHO 9789241548502 (postpartum) with a fabricated title for antepartum bleeding MUST be rejected and regenerated."""
        bad_draft = {
            "kind": "guideline",
            "priority": "emergency",
            "is_emergency": True,
            "title": "Obstetric Vaginal Bleeding",
            "stage": "All Trimesters",
            "evidence_level": "Level A",
            "summary": "Any bright red vaginal bleeding during pregnancy is a critical red flag requiring emergency department attendance.",
            "detail": "Any bright red vaginal bleeding during pregnancy is a critical red flag requiring emergency department attendance.",
            "recommended_actions": [
                "Seek immediate emergency obstetric evaluation."
            ],
            "warning_signs": [
                "Soaking through a pad."
            ],
            "source_org": "ACOG / WHO",
            "guideline_reference": "WHO Maternal Health: Antepartum and Postpartum Hemorrhage Protocols",
            "source_url": "https://www.who.int/publications/i/item/9789241548502",
        }

        initial_check = verify_clinical_response(
            bad_draft,
            query="I am 12 weeks pregnant with vaginal bleeding",
            patient_context={"stage": "First Trimester (1–12 wks)", "gestational_weeks": 12},
        )
        self.assertFalse(initial_check["passed"])
        codes = {v["code"] for v in initial_check["violations"]}
        self.assertIn("mismatched_source_title", codes)
        self.assertIn("postpartum_source_for_antepartum", codes)
        self.assertIn("unsupported_evidence_classification", codes)
        self.assertIn("misleading_severity_generalization", codes)
        self.assertIn("missing_safe_transport", codes)
        self.assertIn("missing_shock_signs", codes)
        self.assertIn("missing_fetal_movement_warning", codes)
        self.assertIn("missing_expected_assessment", codes)
        self.assertIn("missing_targeted_followups", codes)

        fixed, report = verify_and_regenerate_response(
            bad_draft,
            query="I am 12 weeks pregnant with vaginal bleeding",
            patient_context={"stage": "First Trimester (1–12 wks)", "gestational_weeks": 12},
        )
        self.assertTrue(report["passed"])
        self.assertTrue(report["regenerated"])
        self.assertEqual(fixed["verification_status"], "verified")
        # Replaced WHO postpartum link with authentic NHS/RCOG antepartum bleeding sources
        urls = [r["url"] for r in fixed.get("clinical_references", [])]
        self.assertNotIn("https://www.who.int/publications/i/item/9789241548502", urls)
        self.assertIn("https://www.nhs.uk/pregnancy/related-conditions/common-symptoms/vaginal-bleeding/", urls)
        self.assertIn(
            "https://www.rcog.org.uk/for-the-public/browse-our-patient-information/bleeding-and-or-pain-in-early-pregnancy/",
            urls,
        )
        # Bare "Level A" removed/replaced
        self.assertNotEqual(fixed.get("evidence_level"), "Level A")
        # Severity distinction, safe transport, shock, fetal movement, assessment, and non-delaying follow-ups injected
        self.assertTrue(fixed.get("severity_distinction"))
        self.assertTrue(fixed.get("expected_assessment"))
        self.assertTrue(fixed.get("non_delaying_follow_up_questions"))
        # Repetitive detail cleared
        self.assertEqual(fixed.get("detail"), "")

    def test_distinguishes_light_spotting_from_heavy_bleeding(self):
        """Light spotting without severe cues should not trigger automatic emergency escalation, while heavy bleeding does."""
        spotting_query = "I am 9 weeks pregnant with very light spotting and no pain or dizziness"
        self.assertTrue(is_mild_spotting_only(spotting_query))
        is_emg, _ = detect_emergency_symptoms(spotting_query)
        self.assertFalse(is_emg)

        rag_spot = retrieve_clinical_guidance(spotting_query, stage="First Trimester")
        self.assertEqual(rag_spot["id"], "KB-006")
        self.assertFalse(rag_spot["is_emergency"])
        self.assertEqual(rag_spot["priority_level"], "high")

        heavy_query = "I am 28 weeks pregnant with heavy vaginal bleeding, soaking a pad, and dizziness"
        self.assertFalse(is_mild_spotting_only(heavy_query))
        is_emg_heavy, _ = detect_emergency_symptoms(heavy_query)
        self.assertTrue(is_emg_heavy)

        rag_heavy = retrieve_clinical_guidance(heavy_query, stage="Third Trimester")
        self.assertEqual(rag_heavy["id"], "KB-006")
        self.assertTrue(rag_heavy["is_emergency"])
        self.assertEqual(rag_heavy["priority_level"], "emergency")

    def test_antepartum_bleeding_never_retrieves_postpartum_guideline(self):
        rag_res = retrieve_clinical_guidance(
            "I am 26 weeks pregnant and having vaginal bleeding",
            stage="Second Trimester",
            top_k=3,
        )
        self.assertEqual(rag_res["id"], "KB-006")
        self.assertNotEqual(rag_res["id"], "KB-016")

        ctx = extract_patient_context("I am 26 weeks pregnant and having vaginal bleeding", stage="Second Trimester")
        structured, plain = build_guideline_response(
            rag_res,
            patient_context=ctx,
            query="I am 26 weeks pregnant and having vaginal bleeding",
        )
        self.assertEqual(structured["verification_status"], "verified")
        self.assertFalse(structured["regenerated"])
        self.assertNotIn("9789241548502", plain)
        self.assertNotIn("Level A", plain)
        self.assertIn("Vaginal bleeding in pregnancy", plain)
        self.assertIn("circulatory shock", plain.lower())
        self.assertIn("drive yourself", plain.lower())
        self.assertIn("movements", plain.lower())
        self.assertTrue(len(structured.get("expected_assessment", [])) >= 3)
        self.assertTrue(len(structured.get("non_delaying_follow_up_questions", [])) >= 3)

    def test_postpartum_bleeding_correctly_retrieves_and_verifies_postpartum_guideline(self):
        query = "I gave birth 2 days ago and I am having heavy bleeding soaking through a pad"
        rag_res = retrieve_clinical_guidance(query, stage="Postpartum & Breastfeeding")
        self.assertEqual(rag_res["id"], "KB-016")
        structured, _ = build_guideline_response(
            rag_res,
            patient_context={"stage": "Postpartum & Breastfeeding"},
            query=query,
        )
        self.assertEqual(structured["verification_status"], "verified")
        self.assertIn("postpartum-haemorrhage", structured["source_url"])

    def test_every_kb_guideline_passes_pre_display_verification(self):
        """Audit every record in verified_clinical_guidelines.json against the pre-display verifier."""
        guidelines = list_all_guidelines()
        self.assertGreaterEqual(len(guidelines), 17)
        for item in guidelines:
            # Verify source URL is registered and no bare Level A/B exists
            self.assertIn(
                item.get("source_url"),
                VERIFIED_SOURCE_REGISTRY,
                f"{item['id']} source_url '{item.get('source_url')}' not in VERIFIED_SOURCE_REGISTRY",
            )
            self.assertNotIn(
                str(item.get("evidence_level") or "").strip().lower(),
                ("level a", "level b", "level c", "level d"),
                f"{item['id']} still contains bare undefined evidence_level '{item.get('evidence_level')}'",
            )
            structured, _ = build_guideline_response({**item, "status": "success"})
            check = verify_clinical_response(structured)
            self.assertTrue(
                check["passed"],
                f"{item['id']} failed clinical verification: {check['violations']}",
            )


if __name__ == "__main__":
    unittest.main()
