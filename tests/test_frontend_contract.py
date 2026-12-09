import re
import unittest
from pathlib import Path


JS = Path(__file__).parents[1] / "custom_components" / "zeitplan" / "www" / "zeitplan-card.js"


class FrontendContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = JS.read_text(encoding="utf-8")

    def test_all_seven_lovelace_cards_are_registered(self):
        expected = {
            "zeitplan-roles-card", "zeitplan-groups-card", "zeitplan-season-card",
            "zeitplan-entities-card", "zeitplan-calendar-card", "zeitplan-schedules-card",
            "zeitplan-history-card",
        }
        registered = set(re.findall(
            r"customElements\.define\(['\"]([^'\"]+)['\"]", self.source
        ))
        self.assertTrue(expected.issubset(registered), expected - registered)

    def test_custom_card_metadata_has_no_instance_translation_calls_at_module_scope(self):
        metadata = self.source.split("window.customCards=window.customCards||[];", 1)[1]
        self.assertNotIn("this.t(", metadata)
        self.assertIn("type:'zeitplan-groups-card',name:'Zeitplan – Verwaltung – Gruppen'", metadata)

    def test_frontend_resource_url_matches_manifest_version(self):
        integration = (JS.parents[1] / "__init__.py").read_text(encoding="utf-8")
        manifest = (JS.parents[1] / "manifest.json").read_text(encoding="utf-8")
        version = re.search(r'"version":\s*"([^"]+)"', manifest).group(1)
        self.assertIn(f'CARD_RESOURCE_URL = "/zeitplan/zeitplan-card-{version}.js"', integration)
        self.assertIn("remove_extra_js_url(hass, CARD_RESOURCE_URL)", integration)

    def test_legacy_frontend_resource_is_removed_before_current_resource_is_added(self):
        integration = (JS.parents[1] / "__init__.py").read_text(encoding="utf-8")
        cleanup = integration.index("for legacy_url in LEGACY_CARD_RESOURCE_URLS:")
        registration = integration.index("add_extra_js_url(hass, card_url)")
        self.assertLess(cleanup, registration)
        self.assertIn('LEGACY_CARD_RESOURCE_URLS = ("/zeitplan/zeitplan-card-0.5.6.js",)', integration)
        self.assertIn("remove_extra_js_url(hass, legacy_url)", integration)

    def test_advanced_attendance_has_optional_device_tracker_allowlist(self):
        self.assertIn("openAttendanceDevices()", self.source)
        self.assertIn("attendance_device_trackers:next.attendance_device_trackers??null", self.source)
        self.assertIn("this.t('access.trackers_all_available')", self.source)
        self.assertIn("this.t('access.use_all_trackers')", self.source)

    def test_target_picker_all_groups_excludes_ungrouped_entities_unless_no_groups_exist(self):
        self.assertIn("!groupId?(!(this.data?.groups||[]).length||(entityGroups[id]||[]).length>0)", self.source)
        self.assertIn("groupId==='__none__'", self.source)

    def test_history_is_independent_and_has_retention_and_actor_fields(self):
        integration = (JS.parents[1] / "__init__.py").read_text(encoding="utf-8")
        self.assertIn('"history_retention_days": data["history_retention_days"]', integration)
        self.assertIn('"user_name": actor.get("name")', integration)
        self.assertIn('"entity_ids": sorted(entity_ids)', integration)
        self.assertIn('log(existing, "deleted", "Zeitplan gelöscht"', integration)
        self.assertIn('vol.Required("type"): "zeitplan/history_settings"', integration)
        self.assertIn("ws_season_day_delete, ws_history_settings):", integration)
        self.assertIn("history-retention", self.source)
        self.assertIn("Aufbewahrungsdauer", self.source)

    def test_schedule_accordion_open_state_is_preserved_across_refreshes(self):
        self.assertIn("captureDisclosureState()", self.source)
        self.assertIn("restoreDisclosureState()", self.source)
        self.assertIn('data-disclosure-key="schedule:', self.source)
        self.assertIn('data-disclosure-key="used-entity:', self.source)
        self.assertIn('data-disclosure-key="used-series:', self.source)

    def test_expanded_schedule_accordion_shows_individual_live_condition_results(self):
        self.assertIn("filtered.map(s=>this.scheduleHtml(s,selected,false,true,true))", self.source)
        self.assertIn("this.liveConditionHtml(s)", self.source)

    def test_expanded_schedule_accordion_keeps_condition_details_visible(self):
        self.assertNotIn(".zp-schedule-accordion-content .zp-condition-block{display:none}", self.source)
        self.assertIn("class=\"zp-condition-block\"", self.source)

    def test_calendar_sun_events_show_lucide_icon_offset_then_actual_time(self):
        self.assertIn("calendarSunIcon(event.time_type)", self.source)
        self.assertIn('class="cal-sun-time"', self.source)
        self.assertIn("'+offset.trim()+'</span> <strong>'+time+'</strong>", self.source)
        self.assertIn("type==='sunrise'||type==='sunset'?'☀️':''", self.source)

    def test_shared_styles_are_scoped_to_all_light_dom_cards(self):
        match = re.search(r"const CARD_HOST_SELECTOR = '([^']+)'", self.source)
        self.assertIsNotNone(match)
        selector = match.group(1)
        for tag in (
            "zeitplan-roles-card", "zeitplan-groups-card", "zeitplan-season-card",
            "zeitplan-entities-card", "zeitplan-calendar-card", "zeitplan-schedules-card",
            "zeitplan-history-card",
        ):
            self.assertIn(tag, selector)
        self.assertIn(".replaceAll(':host([', CARD_HOST_SELECTOR+'[')", self.source)
        self.assertIn(".replaceAll(':host', CARD_HOST_SELECTOR)", self.source)

    def test_shared_design_system_is_always_inside_style_elements(self):
        self.assertNotIn("</style>'+CARD_DESIGN_SYSTEM+'</ha-card>", self.source)
        self.assertGreaterEqual(
            self.source.count("<style>'+CARD_DESIGN_SYSTEM+'</style>"), 3
        )
        self.assertIn("<style>'+CARD_STYLES+CARD_DESIGN_SYSTEM+'</style>", self.source)

    def test_registered_cards_share_the_design_system(self):
        for card in (
            "ZeitplanAccessCard", "ZeitplanSeasonCard",
            "ZeitplanEntitiesCard", "ZeitplanCard",
        ):
            self.assertIn("class " + card, self.source)
        self.assertGreaterEqual(self.source.count("CARD_DESIGN_SYSTEM"), 7)


if __name__ == "__main__":
    unittest.main()
