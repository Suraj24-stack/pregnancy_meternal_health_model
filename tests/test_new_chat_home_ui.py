"""Unit tests for the simplified New Chat homepage UI helpers."""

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
        CHAT_DISCLAIMER_TEXT,
        CHAT_WELCOME_HEADING,
        CHAT_WELCOME_SUBTITLE,
        SUGGESTED_QUESTIONS,
        build_chat_disclaimer_html,
        build_chat_welcome_html,
    )
except ModuleNotFoundError:
    _ensure_stub_modules()
    from ui.components import (
        CHAT_DISCLAIMER_TEXT,
        CHAT_WELCOME_HEADING,
        CHAT_WELCOME_SUBTITLE,
        SUGGESTED_QUESTIONS,
        build_chat_disclaimer_html,
        build_chat_welcome_html,
    )


class TestNewChatHomeUI(unittest.TestCase):
    def test_suggested_questions_has_four_items_with_material_icons(self):
        self.assertEqual(len(SUGGESTED_QUESTIONS), 4)
        expected_icons = {
            ":material/monitor_heart:",
            ":material/health_and_safety:",
            ":material/nutrition:",
            ":material/favorite:",
        }
        seen_icons = set()
        for item in SUGGESTED_QUESTIONS:
            self.assertIsInstance(item, tuple)
            self.assertEqual(len(item), 3)
            label, prompt_text, icon_name = item
            self.assertIsInstance(label, str)
            self.assertIsInstance(prompt_text, str)
            self.assertIsInstance(icon_name, str)
            self.assertTrue(label.strip())
            self.assertTrue(prompt_text.strip())
            self.assertRegex(icon_name, r"^:material/[a-z0-9_]+:$")
            seen_icons.add(icon_name)
        self.assertEqual(seen_icons, expected_icons)

    def test_build_chat_welcome_html_is_minimal_and_excludes_legacy_hero(self):
        welcome_html = build_chat_welcome_html()
        self.assertIn('class="chat-welcome"', welcome_html)
        self.assertIn("<svg ", welcome_html)
        self.assertIn('aria-hidden="true"', welcome_html)
        self.assertIn(f"<h1>{html.escape(CHAT_WELCOME_HEADING)}</h1>", welcome_html)
        self.assertIn(f"<p>{html.escape(CHAT_WELCOME_SUBTITLE)}</p>", welcome_html)

        for legacy_fragment in ("welcome-hero", "welcome-badges", "soft-pill", "5-Tier Triage"):
            self.assertNotIn(legacy_fragment, welcome_html)

    def test_build_chat_disclaimer_html_renders_bottom_disclaimer(self):
        disclaimer_html = build_chat_disclaimer_html()
        self.assertIn('class="chat-bottom-disclaimer"', disclaimer_html)
        self.assertIn(html.escape(CHAT_DISCLAIMER_TEXT), disclaimer_html)
        self.assertNotIn("subtle-disclaimer", disclaimer_html)


if __name__ == "__main__":
    unittest.main()
