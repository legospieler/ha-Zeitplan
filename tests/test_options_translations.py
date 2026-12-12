"""Regression tests for Home Assistant integration settings translations."""
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).parents[1] / "custom_components" / "zeitplan"
SETTING_KEYS = {
    "calendar_enabled",
    "calendar_show_vacation_when_false",
    "calendar_show_home_when_false",
    "calendar_show_away_when_false",
    "calendar_show_zone_when_false",
    "calendar_show_binary_when_false",
    "calendar_show_state_when_false",
    "calendar_show_calendar_when_false",
}


class IntegrationSettingsTranslationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.translations = {
            locale: json.loads(
                (ROOT / "translations" / f"{locale}.json").read_text(encoding="utf-8")
            )
            for locale in ("de", "en")
        }
        cls.default = json.loads((ROOT / "strings.json").read_text(encoding="utf-8"))

    def test_all_integration_settings_have_labels_and_descriptions(self):
        for locale, translation in self.translations.items():
            step = translation["options"]["step"]["init"]
            self.assertEqual(set(step["data"]), SETTING_KEYS)
            self.assertEqual(set(step["data_description"]), SETTING_KEYS)
            self.assertTrue(step["title"])
            self.assertTrue(step["description"])
            for key in SETTING_KEYS:
                with self.subTest(locale=locale, key=key):
                    self.assertTrue(step["data"][key])
                    self.assertTrue(step["data_description"][key])

    def test_default_settings_strings_are_english_and_match_translation_keys(self):
        step = self.default["options"]["step"]["init"]
        self.assertEqual(set(step["data"]), SETTING_KEYS)
        self.assertEqual(set(step["data_description"]), SETTING_KEYS)
        self.assertIn("settings", step["title"].lower())
        self.assertIn("calendar", step["description"].lower())
        for key in SETTING_KEYS:
            self.assertTrue(step["data"][key])
            self.assertTrue(step["data_description"][key])
        self.assertEqual(
            set(self.default["options"]["step"]["init"]["data"]),
            set(self.translations["en"]["options"]["step"]["init"]["data"]),
        )

    def test_options_flow_schema_uses_every_translated_setting(self):
        flow = (ROOT / "config_flow.py").read_text(encoding="utf-8")
        for key in SETTING_KEYS:
            with self.subTest(key=key):
                self.assertIn(f'"{key}"', flow)


if __name__ == "__main__":
    unittest.main()
