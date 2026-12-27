"""Unit tests for Clinical Knowledge Base UI grouping, stage filtering, and search helpers."""

import json
from pathlib import Path
import sys
import types
import unittest


def _ensure_stub_modules() -> None:
    """Allow testing pure UI helper functions even when optional runtime packages aren't on system PATH."""
    for mod_name in ("streamlit", "requests"):
        if mod_name not in sys.modules:
            sys.modules[mod_name] = types.ModuleType(mod_name)
    if "rag_engine.retriever" not in sys.modules:
        rag_pkg = sys.modules.setdefault("rag_engine", types.ModuleType("rag_engine"))
        retriever_mod = types.ModuleType("rag_engine.retriever")
        retriever_mod.list_all_guidelines = lambda: []
        retriever_mod.retrieve_clinical_guidance = lambda *args, **kwargs: {}
        rag_pkg.retriever = retriever_mod
        sys.modules["rag_engine.retriever"] = retriever_mod


try:
    from ui.components import (
        KB_CATEGORIES,
        KB_STAGE_OPTIONS,
        filter_guidelines,
        map_guideline_category,
        matches_pregnancy_stage,
    )
except ModuleNotFoundError:
    _ensure_stub_modules()
    from ui.components import (
        KB_CATEGORIES,
        KB_STAGE_OPTIONS,
        filter_guidelines,
        map_guideline_category,
        matches_pregnancy_stage,
    )


GUIDELINES_PATH = Path(__file__).resolve().parent.parent / "rag_engine" / "data" / "verified_clinical_guidelines.json"


class TestKnowledgeBaseUIHelpers(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        with open(GUIDELINES_PATH, "r", encoding="utf-8") as f:
            cls.guidelines = json.load(f)

    def test_all_guidelines_map_to_valid_categories(self):
        self.assertGreaterEqual(len(self.guidelines), 12)
        mapped_categories = set()
        for item in self.guidelines:
            cat = map_guideline_category(item)
            self.assertIn(cat, KB_CATEGORIES, f"{item.get('id')} mapped to invalid category {cat}")
            mapped_categories.add(cat)
        # Every one of the 7 requested categories has at least one guideline
        self.assertEqual(mapped_categories, set(KB_CATEGORIES))

    def test_unknown_guideline_uses_safe_fallback(self):
        self.assertEqual(
            map_guideline_category({"id": "KB-999", "topic": "Nutrition & Supplementation"}),
            "Maternal Nutrition",
        )
        self.assertEqual(
            map_guideline_category({"id": "KB-999", "topic": "Unknown Clinical Area"}),
            "Pregnancy Care",
        )

    def test_stage_filtering_matches_expected_guidelines(self):
        for stage_opt in KB_STAGE_OPTIONS:
            matched = filter_guidelines(self.guidelines, stage=stage_opt)
            self.assertGreater(len(matched), 0, f"Stage filter '{stage_opt}' returned no items")

        first_tri_ids = {
            g["id"] for g in filter_guidelines(self.guidelines, stage="First Trimester")
        }
        self.assertIn("KB-002", first_tri_ids)  # Folic Acid
        self.assertIn("KB-011", first_tri_ids)  # Early Pregnancy Weeks 1-4
        self.assertIn("KB-012", first_tri_ids)  # Morning Sickness

        postpartum_ids = {
            g["id"] for g in filter_guidelines(self.guidelines, stage="Postpartum & Newborn")
        }
        self.assertEqual(postpartum_ids, {"KB-008", "KB-009", "KB-016"})

    def test_all_guidelines_have_verified_citations_and_dates(self):
        orgs_found = set()
        for item in self.guidelines:
            self.assertTrue(item.get("guideline_reference"), f"{item['id']} missing guideline_reference")
            self.assertTrue(item.get("publication_date"), f"{item['id']} missing publication_date")
            self.assertTrue(str(item.get("source_url", "")).startswith("https://"), f"{item['id']} invalid source_url")
            self.assertIsInstance(item.get("follow_up_questions"), list, f"{item['id']} follow_up_questions must be list")
            orgs_found.add(item.get("source_org", ""))
        joined = " ".join(orgs_found)
        for org in ("WHO", "ACOG", "NICE", "RCOG", "NHS"):
            self.assertIn(org, joined, f"Expected verified {org} guideline in knowledge base")

    def test_combined_search_category_and_stage_filtering(self):
        res = filter_guidelines(
            self.guidelines,
            query="preeclampsia",
            category="Maternal Complications",
            stage="Second Trimester",
        )
        self.assertEqual([g["id"] for g in res], ["KB-001"])

        res_iron = filter_guidelines(
            self.guidelines,
            query="iron",
            category="Maternal Nutrition",
            stage="All Stages",
        )
        self.assertIn("KB-004", [g["id"] for g in res_iron])

        res_empty = filter_guidelines(
            self.guidelines,
            query="preeclampsia",
            category="Breastfeeding",
            stage="All Stages",
        )
        self.assertEqual(res_empty, [])

    def test_matches_pregnancy_stage_all_stages(self):
        self.assertTrue(matches_pregnancy_stage({"pregnancy_stage": "Postpartum (0–6 weeks)"}, "All Stages"))


if __name__ == "__main__":
    unittest.main()
