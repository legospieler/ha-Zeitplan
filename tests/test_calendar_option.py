"""Tests for the optional native calendar integration setting."""
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
INTEGRATION = ROOT / "custom_components" / "zeitplan"


class CalendarOptionTests(unittest.TestCase):
    def test_calendar_option_defaults_to_enabled(self):
        flow = (INTEGRATION / "config_flow.py").read_text(encoding="utf-8")
        self.assertIn('vol.Optional(\n                    "calendar_enabled",', flow)
        self.assertIn('default=self.config_entry.options.get("calendar_enabled", True)', flow)

    def test_options_flow_uses_home_assistant_read_only_config_entry_property(self):
        flow = (INTEGRATION / "config_flow.py").read_text(encoding="utf-8")
        self.assertIn("return ZeitplanOptionsFlow()", flow)
        self.assertNotIn("def __init__(self, config_entry)", flow)
        self.assertNotIn("self.config_entry =", flow)

    def test_calendar_platform_is_only_forwarded_when_enabled(self):
        source = (INTEGRATION / "__init__.py").read_text(encoding="utf-8")
        platform_helper = source.split("def _platforms_for_entry", 1)[1].split(
            "async def async_setup", 1
        )[0]
        self.assertIn('platforms = [SWITCH_PLATFORM]', platform_helper)
        self.assertIn('if entry.options.get("calendar_enabled", True):', platform_helper)
        self.assertIn("platforms.append(CALENDAR_PLATFORM)", platform_helper)
        self.assertIn("async_forward_entry_setups(entry, _platforms_for_entry(entry))", source)

    def test_disabling_calendar_still_unloads_previously_loaded_calendar_platform(self):
        source = (INTEGRATION / "__init__.py").read_text(encoding="utf-8")
        self.assertIn('PLATFORMS: list[str] = [SWITCH_PLATFORM, CALENDAR_PLATFORM]', source)
        self.assertIn("async_unload_platforms(entry, PLATFORMS)", source)

    def test_options_changes_reload_integration(self):
        source = (INTEGRATION / "__init__.py").read_text(encoding="utf-8")
        self.assertIn("entry.add_update_listener(async_reload_entry)", source)
        self.assertIn("async def async_reload_entry", source)
        self.assertIn("hass.config_entries.async_reload(entry.entry_id)", source)

    def test_calendar_setting_is_translated_in_all_languages(self):
        translations = {
            "strings": json.loads((INTEGRATION / "strings.json").read_text(encoding="utf-8")),
            "de": json.loads((INTEGRATION / "translations" / "de.json").read_text(encoding="utf-8")),
            "en": json.loads((INTEGRATION / "translations" / "en.json").read_text(encoding="utf-8")),
        }
        for language, messages in translations.items():
            with self.subTest(language=language):
                option = messages["options"]["step"]["init"]["data"]["calendar_enabled"]
                self.assertTrue(option.strip())
                self.assertTrue(messages["options"]["step"]["init"]["title"].strip())

    def test_calendar_visibility_options_have_the_agreed_defaults(self):
        flow = (INTEGRATION / "config_flow.py").read_text(encoding="utf-8")
        defaults = {
            "calendar_show_vacation_when_false": False,
            "calendar_show_home_when_false": True,
            "calendar_show_away_when_false": True,
            "calendar_show_zone_when_false": True,
            "calendar_show_binary_when_false": True,
            "calendar_show_state_when_false": True,
            "calendar_show_calendar_when_false": False,
        }
        for key, default in defaults.items():
            with self.subTest(key=key):
                self.assertIn(f'"{key}",', flow)
                self.assertIn(f'default=self.config_entry.options.get("{key}", {default})', flow)

    def test_all_calendar_visibility_options_are_translated(self):
        keys = {
            "calendar_show_vacation_when_false",
            "calendar_show_home_when_false",
            "calendar_show_away_when_false",
            "calendar_show_zone_when_false",
            "calendar_show_binary_when_false",
            "calendar_show_state_when_false",
            "calendar_show_calendar_when_false",
        }
        for path in (
            INTEGRATION / "strings.json",
            INTEGRATION / "translations" / "de.json",
            INTEGRATION / "translations" / "en.json",
        ):
            data = json.loads(path.read_text(encoding="utf-8"))
            translated = data["options"]["step"]["init"]["data"]
            with self.subTest(path=path.name):
                self.assertTrue(keys.issubset(translated))


if __name__ == "__main__":
    unittest.main()
