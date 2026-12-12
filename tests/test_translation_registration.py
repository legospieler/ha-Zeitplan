"""Regression tests for independent Lovelace translation resource registration."""
from pathlib import Path
import unittest


INIT = Path(__file__).parents[1] / "custom_components" / "zeitplan" / "__init__.py"
CARD = (
    Path(__file__).parents[1]
    / "custom_components"
    / "zeitplan"
    / "www"
    / "zeitplan-card.js"
)


class TranslationRegistrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.integration = INIT.read_text(encoding="utf-8")
        cls.card = CARD.read_text(encoding="utf-8")

    def test_translation_resources_have_a_separate_registration_guard(self):
        self.assertIn('if not domain_data.get("frontend_registered"):', self.integration)
        self.assertIn('if not domain_data.get("translations_registered"):', self.integration)
        self.assertIn('domain_data["translations_registered"] = True', self.integration)
        self.assertIn('"/zeitplan/translations/de.json"', self.integration)
        self.assertIn('"/zeitplan/translations/en.json"', self.integration)

        frontend_guard = self.integration.index(
            'if not domain_data.get("frontend_registered"):'
        )
        translations_guard = self.integration.index(
            'if not domain_data.get("translations_registered"):'
        )
        frontend_block = self.integration[frontend_guard:translations_guard]
        self.assertIn('domain_data["frontend_registered"] = True', frontend_block)
        self.assertNotIn('translations/de.json', frontend_block)
        self.assertNotIn('translations/en.json', frontend_block)

    def test_card_and_editor_fetch_the_registered_translation_urls(self):
        self.assertIn("fetch(`/zeitplan/translations/${locale}.json`)", self.card)
        self.assertIn("loadCardTranslations(locale)", self.card)
        self.assertIn("loadCardTranslations(\"en\")", self.card)
        self.assertIn("const t=key=>localized[key]??fallback[key]??key", self.card)


if __name__ == "__main__":
    unittest.main()
