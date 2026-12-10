"""Consistency checks for the Lovelace card translation resources."""
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
TRANSLATIONS = ROOT / "custom_components" / "zeitplan" / "www" / "translations"


class FrontendTranslationResourceTests(unittest.TestCase):
    def test_supported_languages_have_identical_keys(self):
        german = json.loads((TRANSLATIONS / "de.json").read_text(encoding="utf-8"))
        english = json.loads((TRANSLATIONS / "en.json").read_text(encoding="utf-8"))
        self.assertEqual(set(german), set(english))


    def test_execution_log_retention_setting_uses_display_translation(self):
        card = (ROOT / "custom_components" / "zeitplan" / "www" / "zeitplan-card.js").read_text(encoding="utf-8")
        self.assertIn("this.t('ui.retention')", card)
        self.assertNotIn("<label>Aufbewahrungsdauer", card)
        expected = {"de": "Anzeige", "en": "Display"}
        for language, label in expected.items():
            messages = json.loads((TRANSLATIONS / f"{language}.json").read_text(encoding="utf-8"))
            self.assertEqual(messages["ui.retention"], label)

    def test_weekday_after_season_day_is_translated(self):
        card = (ROOT / "custom_components" / "zeitplan" / "www" / "zeitplan-card.js").read_text(encoding="utf-8")
        self.assertIn("season.kind.weekday_after", card)
        self.assertIn("season.weekday_after", card)
        for language in ("de", "en"):
            messages = json.loads((TRANSLATIONS / f"{language}.json").read_text(encoding="utf-8"))
            self.assertTrue(messages["season.kind.weekday_after"])
            self.assertTrue(messages["season.weekday_after"])

    def test_hijri_month_names_remain_unchanged(self):
        card = (ROOT / "custom_components" / "zeitplan" / "www" / "zeitplan-card.js").read_text(encoding="utf-8")
        hijri_months = (
            "Muharram", "Safar", "Rabi al-awwal", "Rabi al-thani",
            "Dschumada al-ula", "Dschumada al-akhira", "Radschab",
            "Schaʿban", "Ramadan", "Schawwal", "Dhu l-qaʿda", "Dhu l-hiddscha",
        )
        for month in hijri_months:
            with self.subTest(month=month):
                self.assertIn(f'"{month}"', card)

    def test_all_card_translation_references_exist(self):
        import re
        card = (ROOT / "custom_components" / "zeitplan" / "www" / "zeitplan-card.js").read_text(encoding="utf-8")
        referenced = set()
        for marker, quote in (("this.t('", "'"), ('this.t("', '"')):
            for fragment in card.split(marker)[1:]:
                referenced.add(fragment.split(quote, 1)[0])
        referenced = {key for key in referenced if not key.endswith(".")}
        for language in ("de", "en"):
            messages = json.loads((TRANSLATIONS / f"{language}.json").read_text(encoding="utf-8"))
            self.assertFalse(referenced - set(messages), f"Missing {language} keys: {sorted(referenced - set(messages))}")

    def test_translation_values_are_non_empty_strings(self):
        for language in ("de", "en"):
            with self.subTest(language=language):
                messages = json.loads((TRANSLATIONS / f"{language}.json").read_text(encoding="utf-8"))
                self.assertTrue(messages)
                for key, value in messages.items():
                    self.assertIsInstance(key, str)
                    self.assertTrue(key.strip())
                    self.assertIsInstance(value, str)
                    self.assertTrue(value.strip())


if __name__ == "__main__":
    unittest.main()
