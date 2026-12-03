"""Unit tests for the redesigned Emergency Maternal Guidance overview & standalone details page."""

import html
import sys
import types
import unittest


def _ensure_stub_modules() -> None:
    """Allow testing pure UI helpers even when optional runtime packages aren't on PATH."""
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
        EMERGENCY_BANNER_MESSAGE,
        EMERGENCY_DISCLAIMER_TEXT,
        EMERGENCY_WARNING_SIGNS,
        build_emergency_action_button_label,
        build_emergency_card_html,
        build_emergency_detail_html,
        build_emergency_guidance_html,
        build_emergency_overview_header_html,
        get_emergency_warning_by_id,
        get_emergency_warning_icon,
    )
except ModuleNotFoundError:
    _ensure_stub_modules()
    from ui.components import (
        EMERGENCY_BANNER_MESSAGE,
        EMERGENCY_DISCLAIMER_TEXT,
        EMERGENCY_WARNING_SIGNS,
        build_emergency_action_button_label,
        build_emergency_card_html,
        build_emergency_detail_html,
        build_emergency_guidance_html,
        build_emergency_overview_header_html,
        get_emergency_warning_by_id,
        get_emergency_warning_icon,
    )


class TestEmergencyGuidanceUI(unittest.TestCase):
    def setUp(self) -> None:
        self.overview_html = build_emergency_guidance_html()

    def test_preserves_all_six_clinical_warning_signs_verbatim(self):
        self.assertEqual(len(EMERGENCY_WARNING_SIGNS), 6)
        expected_titles = [
            "Severe High Blood Pressure (>= 160/110 mmHg)",
            "Severe Unrelenting Headache or Vision Changes",
            "Heavy or Bright Red Vaginal Bleeding / Fluid Leakage",
            "Noticeable Decrease or Absence of Fetal Movement (>= 28 Weeks)",
            "Severe Upper Right Abdominal Pain, Chest Pain, or Trouble Breathing",
            "Seizure, Fainting, High Fever (>= 100.4°F / 38°C), or Thoughts of Self-Harm",
        ]
        self.assertEqual([item["title"] for item in EMERGENCY_WARNING_SIGNS], expected_titles)

        for item in EMERGENCY_WARNING_SIGNS:
            card_html = build_emergency_card_html(item)
            self.assertIn(html.escape(item["title"]), card_html)
            self.assertIn(html.escape(item["why"]), card_html)
            self.assertIn(html.escape(item["action"]), card_html)

    def test_includes_accessible_top_emergency_alert_banner_and_disclaimer(self):
        header_html = build_emergency_overview_header_html()
        self.assertIn('role="alert"', header_html)
        self.assertIn("Immediate Care Required", header_html)
        self.assertIn(html.escape(EMERGENCY_BANNER_MESSAGE), header_html)
        self.assertIn(html.escape(EMERGENCY_DISCLAIMER_TEXT), self.overview_html)

    def test_every_card_has_valid_inline_svg_icon_and_action_box(self):
        for item in EMERGENCY_WARNING_SIGNS:
            svg = get_emergency_warning_icon(item["icon_key"])
            self.assertTrue(svg.startswith("<svg "), f"Invalid SVG for {item['icon_key']}")
            self.assertIn('aria-hidden="true"', svg)
        self.assertEqual(self.overview_html.count('class="emg-card"'), 6)
        self.assertEqual(self.overview_html.count('class="emg-action-box"'), 6)

    def test_warning_lookup_by_id(self):
        for item in EMERGENCY_WARNING_SIGNS:
            found = get_emergency_warning_by_id(item["id"])
            self.assertIsNotNone(found)
            self.assertEqual(found["title"], item["title"])
        self.assertIsNone(get_emergency_warning_by_id("nonexistent-id"))
        self.assertIsNone(get_emergency_warning_by_id(None))

    def test_detail_page_renders_only_selected_warning_sign_with_full_guidance(self):
        for selected in EMERGENCY_WARNING_SIGNS:
            detail_html = build_emergency_detail_html(selected)
            self.assertIn('role="alert"', detail_html)
            self.assertIn(html.escape(selected["title"]), detail_html)
            self.assertIn(html.escape(selected["why"]), detail_html)
            self.assertIn(html.escape(selected["action"]), detail_html)
            self.assertIn(html.escape(selected["pregnancy_stage"]), detail_html)
            self.assertIn(html.escape(selected["source_reference"]), detail_html)
            self.assertIn(html.escape(EMERGENCY_DISCLAIMER_TEXT), detail_html)

            # Verify structured detail sections are populated
            for field in ("symptoms_to_watch", "step_by_step_actions", "precautions", "what_to_tell_team"):
                self.assertGreater(len(selected[field]), 0)
                self.assertIn(html.escape(selected[field][0]), detail_html)

            # Ensure ONLY the selected warning sign is shown (none of the other 5 titles)
            for other in EMERGENCY_WARNING_SIGNS:
                if other["id"] != selected["id"]:
                    self.assertNotIn(html.escape(other["title"]), detail_html)

            # No hidden expanders in detail page
            self.assertNotIn("<details", detail_html.lower())
            self.assertNotIn("<summary", detail_html.lower())

    def test_no_hidden_expanders_used_for_emergency_guidance(self):
        self.assertNotIn("<details", self.overview_html.lower())
        self.assertNotIn("<summary", self.overview_html.lower())

    def test_recommended_action_button_replaces_view_details_button(self):
        for item in EMERGENCY_WARNING_SIGNS:
            card_without_box = build_emergency_card_html(item, include_action_box=False)
            self.assertNotIn("emg-action-box", card_without_box)
            self.assertNotIn("View Details", card_without_box)
            btn_label = build_emergency_action_button_label(item)
            self.assertIn("RECOMMENDED ACTION", btn_label)
            self.assertIn(item["action"], btn_label)


if __name__ == "__main__":
    unittest.main()
