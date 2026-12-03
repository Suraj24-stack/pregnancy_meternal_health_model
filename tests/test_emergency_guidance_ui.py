"""Unit tests for the redesigned Emergency Maternal Guidance UI view."""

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
        build_emergency_guidance_html,
        get_emergency_warning_icon,
    )
except ModuleNotFoundError:
    _ensure_stub_modules()
    from ui.components import (
        EMERGENCY_BANNER_MESSAGE,
        EMERGENCY_DISCLAIMER_TEXT,
        EMERGENCY_WARNING_SIGNS,
        build_emergency_guidance_html,
        get_emergency_warning_icon,
    )


class TestEmergencyGuidanceUI(unittest.TestCase):
    def setUp(self) -> None:
        self.rendered_html = build_emergency_guidance_html()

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
            self.assertIn(html.escape(item["title"]), self.rendered_html)
            self.assertIn(html.escape(item["why"]), self.rendered_html)
            self.assertIn(html.escape(item["action"]), self.rendered_html)

    def test_includes_accessible_top_emergency_alert_banner_and_disclaimer(self):
        self.assertIn('role="alert"', self.rendered_html)
        self.assertIn("Immediate Care Required", self.rendered_html)
        self.assertIn(html.escape(EMERGENCY_BANNER_MESSAGE), self.rendered_html)
        self.assertIn(html.escape(EMERGENCY_DISCLAIMER_TEXT), self.rendered_html)

    def test_every_card_has_valid_inline_svg_icon_and_action_box(self):
        for item in EMERGENCY_WARNING_SIGNS:
            svg = get_emergency_warning_icon(item["icon_key"])
            self.assertTrue(svg.startswith("<svg "), f"Invalid SVG for {item['icon_key']}")
            self.assertIn('aria-hidden="true"', svg)
        self.assertEqual(self.rendered_html.count('class="emg-card"'), 6)
        self.assertEqual(self.rendered_html.count('class="emg-action-box"'), 6)

    def test_no_hidden_expanders_used_for_emergency_guidance(self):
        self.assertNotIn("<details", self.rendered_html.lower())
        self.assertNotIn("<summary", self.rendered_html.lower())


if __name__ == "__main__":
    unittest.main()
