"""Tests for the native read-only Zeitplan calendar."""
from __future__ import annotations

import importlib.util
import sys
import types
import unittest
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from enum import StrEnum
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).parents[1] / "custom_components" / "zeitplan"
BERLIN = ZoneInfo("Europe/Berlin")
NOW = datetime(2026, 12, 11, 12, 0, tzinfo=BERLIN)


class FakeCalendarEntity:
    pass


class FakeCalendarEventStatus(StrEnum):
    CONFIRMED = "confirmed"
    TENTATIVE = "tentative"


@dataclass
class FakeCalendarEvent:
    start: datetime
    end: datetime
    summary: str
    description: str | None = None
    location: str | None = None
    uid: str | None = None
    recurrence_id: str | None = None
    rrule: str | None = None
    status: FakeCalendarEventStatus | None = None

    @property
    def start_datetime_local(self):
        return self.start.astimezone(BERLIN)

    @property
    def end_datetime_local(self):
        return self.end.astimezone(BERLIN)


def install_home_assistant_stubs():
    ha = types.ModuleType("homeassistant")
    components = types.ModuleType("homeassistant.components")
    calendar_component = types.ModuleType("homeassistant.components.calendar")
    calendar_component.CalendarEntity = FakeCalendarEntity
    calendar_component.CalendarEvent = FakeCalendarEvent
    calendar_component.CalendarEventStatus = FakeCalendarEventStatus

    config_entries = types.ModuleType("homeassistant.config_entries")
    config_entries.ConfigEntry = object

    core = types.ModuleType("homeassistant.core")
    core.HomeAssistant = object
    core.callback = lambda function: function

    helpers = types.ModuleType("homeassistant.helpers")
    entity_platform = types.ModuleType("homeassistant.helpers.entity_platform")
    entity_platform.AddEntitiesCallback = object
    sun = types.ModuleType("homeassistant.helpers.sun")
    sun.get_astral_observer = lambda hass: object()

    util = types.ModuleType("homeassistant.util")
    dt_util = types.ModuleType("homeassistant.util.dt")
    dt_util.now = lambda: NOW
    dt_util.as_local = lambda value: value.astimezone(BERLIN)
    dt_util.parse_datetime = lambda value: datetime.fromisoformat(value) if value else None
    util.dt = dt_util

    astral = types.ModuleType("astral")
    astral_sun = types.ModuleType("astral.sun")
    astral_sun.sunrise = lambda observer, date, tzinfo: datetime(
        date.year, date.month, date.day, 6, 0, tzinfo=tzinfo
    )
    astral_sun.sunset = lambda observer, date, tzinfo: datetime(
        date.year, date.month, date.day, 18, 0, tzinfo=tzinfo
    )
    astral.sun = astral_sun

    const = types.ModuleType("zeitplan_calendar_test_package.const")
    const.DOMAIN = "zeitplan"
    package = types.ModuleType("zeitplan_calendar_test_package")
    package.__path__ = [str(ROOT)]

    sys.modules.update({
        "homeassistant": ha,
        "homeassistant.components": components,
        "homeassistant.components.calendar": calendar_component,
        "homeassistant.config_entries": config_entries,
        "homeassistant.core": core,
        "homeassistant.helpers": helpers,
        "homeassistant.helpers.entity_platform": entity_platform,
        "homeassistant.helpers.sun": sun,
        "homeassistant.util": util,
        "homeassistant.util.dt": dt_util,
        "astral": astral,
        "astral.sun": astral_sun,
        "zeitplan_calendar_test_package": package,
        "zeitplan_calendar_test_package.const": const,
    })


install_home_assistant_stubs()
spec = importlib.util.spec_from_file_location(
    "zeitplan_calendar_test_package.calendar", ROOT / "calendar.py"
)
calendar_module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = calendar_module
spec.loader.exec_module(calendar_module)


class FakeEngine:
    def __init__(self, occurrences):
        self.occurrences = occurrences

    def due_for_day(self, schedule, day, *, include_excluded=False):
        due = self.occurrences.get((schedule["id"], day))
        return due


class FakeHass:
    def __init__(self, data):
        self.data = {"zeitplan": {"entry-1": data}}


class CalendarTests(unittest.TestCase):
    def setUp(self):
        self.past = NOW - timedelta(days=1)
        self.future = NOW + timedelta(days=1)
        self.schedule = {
            "id": "pool",
            "name": "Poolpumpe",
            "enabled": True,
            "start_date": self.past.date().isoformat(),
            "condition": {"type": "presence"},
            "excluded_dates": [],
        }

    def entity(self, schedules=None, history=None, occurrences=None):
        data = {
            "schedules": schedules if schedules is not None else [self.schedule],
            "history": history or [],
            "engine": FakeEngine(occurrences or {
                ("pool", self.past.date()): self.past,
                ("pool", self.future.date()): self.future,
            }),
        }
        entity = calendar_module.ZeitplanCalendar(types.SimpleNamespace(entry_id="entry-1"))
        entity.hass = FakeHass(data)
        return entity

    def test_past_occurrence_without_log_is_not_claimed_as_not_executed(self):
        entity = self.entity()
        events = entity._calendar_events(self.past - timedelta(minutes=1), self.past + timedelta(minutes=1))
        self.assertEqual(len(events), 1)
        self.assertIn("Kein Ausführungsnachweis", events[0].description)

    def test_skipped_occurrence_is_marked_not_executed(self):
        entity = self.entity(history=[{
            "schedule_id": "pool", "at": self.past.isoformat(),
            "status": "skipped", "event_type": "execution",
            "message": "Bedingung nicht erfüllt",
        }])
        events = entity._calendar_events(self.past - timedelta(minutes=1), self.past + timedelta(minutes=1))
        self.assertIn("Nicht ausgeführt", events[0].description)
        self.assertIn("Bedingung nicht erfüllt", events[0].description)

    def test_successful_occurrence_is_confirmed(self):
        entity = self.entity(history=[{
            "schedule_id": "pool", "at": self.past.isoformat(),
            "status": "executed", "event_type": "execution",
            "message": "Aktion ausgeführt",
        }])
        events = entity._calendar_events(self.past - timedelta(minutes=1), self.past + timedelta(minutes=1))
        self.assertEqual(events[0].status, FakeCalendarEventStatus.CONFIRMED)
        self.assertIn("Ausgeführt", events[0].description)

    def test_current_disable_does_not_change_past_execution_result(self):
        schedule = dict(self.schedule, enabled=False, excluded_dates=[self.past.date().isoformat()])
        entity = self.entity(schedules=[schedule], history=[{
            "schedule_id": "pool", "at": self.past.isoformat(),
            "status": "executed", "event_type": "execution",
            "message": "Aktion ausgeführt",
        }])
        events = entity._calendar_events(self.past - timedelta(minutes=1), self.past + timedelta(minutes=1))
        self.assertIn("Ausgeführt", events[0].description)
        self.assertNotIn("Zeitplan ist deaktiviert", events[0].description)

    def test_mixed_target_results_are_partially_executed(self):
        records = [
            {"schedule_id": "pool", "at": self.past.isoformat(), "status": "executed", "event_type": "execution"},
            {"schedule_id": "pool", "at": self.past.isoformat(), "status": "skipped", "event_type": "execution"},
        ]
        entity = self.entity(history=records)
        events = entity._calendar_events(self.past - timedelta(minutes=1), self.past + timedelta(minutes=1))
        self.assertIn("Teilweise ausgeführt", events[0].description)

    def test_future_event_is_kept_even_with_conditions(self):
        entity = self.entity()
        events = entity._calendar_events(self.future - timedelta(minutes=1), self.future + timedelta(minutes=1))
        self.assertEqual(len(events), 1)
        self.assertIn("Bedingungen werden", events[0].description)

    def test_deleted_schedule_occurrence_remains_visible_from_history(self):
        history = [{
            "schedule_id": "deleted",
            "name": "Alte Beleuchtung",
            "at": self.past.isoformat(),
            "status": "executed",
            "event_type": "execution",
            "message": "Aktion ausgeführt",
        }]
        entity = self.entity(schedules=[], history=history, occurrences={})
        events = entity._calendar_events(self.past - timedelta(minutes=1), self.past + timedelta(minutes=1))
        self.assertEqual(len(events), 1)
        self.assertIn("(gelöscht)", events[0].summary)
        self.assertIn("Ausgeführt", events[0].description)

    def test_calendar_has_no_write_features(self):
        entity = self.entity()
        self.assertEqual(entity._attr_supported_features, 0)


if __name__ == "__main__":
    unittest.main()
