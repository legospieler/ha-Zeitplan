"""Contract tests for the shared ZeitPlan automation management card."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CARD = ROOT / "custom_components" / "zeitplan" / "www" / "zeitplan-card.js"
TRANSLATIONS = ROOT / "custom_components" / "zeitplan" / "www" / "translations"


class AutomationManagementCardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = CARD.read_text(encoding="utf-8")

    def test_shared_automation_card_is_registered_and_uses_existing_schedule_editor(self):
        self.assertIn("class ZeitplanAutomationsCard extends ZeitplanCard", self.source)
        self.assertIn("customElements.define('zeitplan-automations-card',ZeitplanAutomationsCard)", self.source)
        self.assertIn("type:'zeitplan-automations-card'", self.source)
        self.assertIn("onclick=()=>this.openEditor()", self.source)
        self.assertIn("onclick=()=>this.openEditor(schedules.find", self.source)

    def test_event_editor_exposes_state_sensor_and_presence_triggers(self):
        editor = self.source.split("openEventEditor(item=null)", 1)[1].split("async refreshAll()", 1)[0]
        for trigger_type in ("state", "numeric_state", "presence"):
            with self.subTest(trigger_type=trigger_type):
                self.assertIn('value="'+trigger_type+'"', editor)
        self.assertIn("cfg.from=from", editor)
        self.assertIn("cfg.to=to", editor)
        self.assertIn("cfg.hysteresis=", editor)
        self.assertIn("cfg.event=", editor)
        self.assertIn("cfg.zone_entity_id=", editor)

    def test_event_editor_uses_admin_websocket_api_and_shared_refresh(self):
        self.assertIn("zeitplan/automation/list", self.source)
        self.assertIn("zeitplan/automation/save", self.source)
        self.assertIn("zeitplan/automation/delete", self.source)
        self.assertIn("await this.refreshAll()", self.source)
        self.assertIn("await refreshAllZeitplanCards()", self.source)

    def test_event_actions_reuse_schedule_target_editor_and_all_picker_filters(self):
        section = self.source.split("class ZeitPlanAutomationsCard", 1)[1] if "class ZeitPlanAutomationsCard" in self.source else self.source.split("class ZeitplanAutomationsCard", 1)[1]
        for token in ("this.targetEditor(", "this.bindTargets()", "data-action-up", "data-action-down"):
            self.assertIn(token, section)
        for token in ('id="picker-floor"', 'id="picker-area"', 'id="picker-category"', 'id="picker-group"', 'id="picker-label"'):
            self.assertIn(token, self.source)
        self.assertIn("label_actions", section)
        self.assertIn("config:{target:", section)
        self.assertNotIn('id="event-domain"', section)
        self.assertNotIn('id="event-service"', section)

    def test_supported_locales_have_matching_automation_translations(self):
        de = json.loads((TRANSLATIONS / "de.json").read_text(encoding="utf-8"))
        en = json.loads((TRANSLATIONS / "en.json").read_text(encoding="utf-8"))
        self.assertEqual(set(de), set(en))
        section = self.source.split("class ZeitplanAutomationsCard", 1)[1]
        referenced = set()
        for marker, quote in (("this.t('", "'"), ('this.t("', '"')):
            for fragment in section.split(marker)[1:]:
                referenced.add(fragment.split(quote, 1)[0])
        self.assertFalse(referenced - set(de), sorted(referenced - set(de)))
        for key in referenced:
            self.assertTrue(de[key].strip())
            self.assertTrue(en[key].strip())


if __name__ == "__main__":
    unittest.main()
