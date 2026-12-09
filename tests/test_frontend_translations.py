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
