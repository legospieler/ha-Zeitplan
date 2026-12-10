"""Scheduler tests with small Home Assistant API stubs (no HA install needed)."""
from __future__ import annotations

import importlib.util
import sys
import asyncio
import types
import unittest
from datetime import datetime, date
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).parents[1] / "custom_components" / "zeitplan"

ha = types.ModuleType("homeassistant")
core = types.ModuleType("homeassistant.core")
core.HomeAssistant = object
helpers = types.ModuleType("homeassistant.helpers")
event = types.ModuleType("homeassistant.helpers.event")
REGISTERED_CALLBACKS = []
def track_point_in_time(hass, callback, when):
    REGISTERED_CALLBACKS.append((callback, when))
    return lambda: None
event.async_track_point_in_time = track_point_in_time
sun = types.ModuleType("homeassistant.helpers.sun")
sun.get_astral_observer = lambda hass: object()
util = types.ModuleType("homeassistant.util")
dt = types.ModuleType("homeassistant.util.dt")
dt.get_time_zone = lambda name: ZoneInfo(name)
dt.now = lambda: datetime.now(ZoneInfo("Europe/Berlin"))
util.dt = dt
components = types.ModuleType("homeassistant.components")
astral = types.ModuleType("astral")
astral_sun = types.ModuleType("astral.sun")
astral_sun.sunrise = lambda observer, date, tzinfo: datetime.combine(date, datetime.min.time(), tzinfo=tzinfo).replace(hour=5)
astral_sun.sunset = lambda observer, date, tzinfo: datetime.combine(date, datetime.min.time(), tzinfo=tzinfo).replace(hour=18)
astral.sun = astral_sun
sys.modules.update({
    "homeassistant": ha,
    "homeassistant.core": core,
    "homeassistant.helpers": helpers,
    "homeassistant.helpers.event": event,
    "homeassistant.helpers.sun": sun,
    "homeassistant.util": util,
    "homeassistant.util.dt": dt,
    "homeassistant.components": components,
    "astral": astral,
    "astral.sun": astral_sun,
})
# Load the integration modules as a package so scheduler's relative import works.
package = types.ModuleType("zeitplan_test_package")
package.__path__ = [str(ROOT)]
sys.modules["zeitplan_test_package"] = package
model_spec = importlib.util.spec_from_file_location("zeitplan_test_package.model", ROOT / "model.py")
model = importlib.util.module_from_spec(model_spec)
sys.modules[model_spec.name] = model
model_spec.loader.exec_module(model)
spec = importlib.util.spec_from_file_location("zeitplan_test_package.scheduler", ROOT / "scheduler.py")
scheduler = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = scheduler
spec.loader.exec_module(scheduler)


class FakeHass:
    class Config:
        time_zone = "Europe/Berlin"
    config = Config()
    def async_create_task(self, coro):
        return asyncio.create_task(coro)
    def add_job(self, target, *args):
        return asyncio.create_task(target(*args))


class SchedulerTests(unittest.TestCase):
    def setUp(self):
        self.engine = scheduler.ScheduleEngine(
            FakeHass(), schedules=lambda: [], execute=lambda *_: None,
            log=lambda *_: None, persist=lambda: None,
        )

    def schedule(self, **kwargs):
        result = {
            "id": "test", "name": "Test", "enabled": True,
            "start_date": "2026-12-01", "end_date": None,
            "weekdays": [0, 1, 2, 3, 4], "interval_weeks": 1,
            "time_type": "fixed", "time": "07:00", "offset": 0,
        }
        result.update(kwargs)
        return result

    def test_occurrences_reject_unbounded_or_invalid_day_ranges(self):
        start = dt.now()
        for days in (0, -1, 401, 10**9, True):
            with self.subTest(days=days), self.assertRaises(ValueError):
                self.engine.occurrences(start, days)

    def test_occurrences_accept_maximum_bounded_day_range(self):
        self.assertEqual(self.engine.occurrences(dt.now(), 400), [])

    def test_weekly_occurrence(self):
        s = self.schedule()
        self.assertEqual(self.engine.due_for_day(s, date(2026, 12, 7)).hour, 7)
        self.assertIsNone(self.engine.due_for_day(s, date(2026, 12, 6)))

    def test_annual_seasonal_day_occurs_each_year(self):
        season_day = {
            "id": "easter_monday", "name": "Ostermontag",
            "kind": "easter_offset", "offset": 1, "calendar": "christian",
        }
        self.engine._season_days = lambda: [season_day]
        schedule = self.schedule(
            repeat_type="annual", season_day_id="easter_monday",
            start_date="2026-04-06", weekdays=[], interval_weeks=1,
        )
        self.assertIsNotNone(self.engine.due_for_day(schedule, date(2026, 4, 6)))
        self.assertIsNotNone(self.engine.due_for_day(schedule, date(2027, 3, 29)))
        self.assertIsNone(self.engine.due_for_day(schedule, date(2027, 4, 5)))

    def test_annual_schedule_does_not_run_when_season_day_is_unavailable(self):
        schedule = self.schedule(
            repeat_type="annual", season_day_id="disabled_day",
            start_date="2026-01-01", weekdays=[], interval_weeks=1,
        )
        self.assertIsNone(self.engine.due_for_day(schedule, date(2026, 12, 25)))

    def test_annual_fixed_date_occurs_every_year(self):
        schedule = self.schedule(
            repeat_type="annual", annual_mode="fixed", annual_date="12-24",
            start_date="2026-12-24", weekdays=[], interval_weeks=1,
        )
        self.assertIsNotNone(self.engine.due_for_day(schedule, date(2026, 12, 24)))
        self.assertIsNotNone(self.engine.due_for_day(schedule, date(2027, 12, 24)))
        self.assertIsNone(self.engine.due_for_day(schedule, date(2027, 12, 25)))
        self.assertIsNone(self.engine.due_for_day(schedule, date(2026, 12, 23)))

    def test_annual_fixed_february_29_is_skipped_in_non_leap_years(self):
        schedule = self.schedule(
            repeat_type="annual", annual_mode="fixed", annual_date="02-29",
            start_date="2024-02-29", weekdays=[], interval_weeks=1,
        )
        self.assertIsNotNone(self.engine.due_for_day(schedule, date(2024, 2, 29)))
        self.assertIsNone(self.engine.due_for_day(schedule, date(2025, 2, 28)))
        self.assertIsNotNone(self.engine.due_for_day(schedule, date(2028, 2, 29)))

    def test_two_week_anchor(self):
        s = self.schedule(start_date="2026-12-07", interval_weeks=2)
        self.assertIsNotNone(self.engine.due_for_day(s, date(2026, 12, 7)))
        self.assertIsNone(self.engine.due_for_day(s, date(2026, 12, 14)))
        self.assertIsNotNone(self.engine.due_for_day(s, date(2026, 12, 21)))

    def test_three_week_anchor(self):
        s = self.schedule(start_date="2026-12-07", interval_weeks=3)
        self.assertIsNotNone(self.engine.due_for_day(s, date(2026, 12, 7)))
        self.assertIsNone(self.engine.due_for_day(s, date(2026, 12, 21)))
        self.assertIsNotNone(self.engine.due_for_day(s, date(2026, 12, 28)))

    def test_nonexistent_dst_wall_time_is_skipped(self):
        s = self.schedule(start_date="2027-03-01", weekdays=[6], time="02:30")
        self.assertIsNone(self.engine.due_for_day(s, date(2027, 3, 28)))

    def test_ambiguous_dst_wall_time_uses_first_occurrence(self):
        s = self.schedule(start_date="2027-10-01", weekdays=[6], time="02:30")
        due = self.engine.due_for_day(s, date(2027, 10, 31))
        self.assertEqual(due.fold, 0)
        self.assertEqual(due.utcoffset().total_seconds(), 7200)

    def test_timer_callback_dispatches_coroutine_as_task(self):
        from datetime import timedelta
        now = dt.now()
        tomorrow = now.date() + timedelta(days=1)
        schedule = self.schedule(start_date=tomorrow.isoformat(), weekdays=[tomorrow.weekday()], time="00:01")
        self.engine._schedules = lambda: [schedule]
        called = []
        async def execute(item, due):
            called.append((item["id"], due))
        self.engine._execute = execute
        self.engine.reschedule()
        callback, due = REGISTERED_CALLBACKS[-1]
        async def run_callback():
            callback(due)
            await asyncio.sleep(0)
            await asyncio.sleep(0)
        asyncio.run(run_callback())
        self.assertEqual(called[0][0], "test")

    def test_engine_enters_safety_stop_after_three_consecutive_critical_errors(self):
        async def broken_execute(*_args):
            raise RuntimeError("simulierter kritischer Fehler")
        self.engine._execute = broken_execute
        self.engine._log = lambda *_args: None
        self.engine._persist = lambda: asyncio.sleep(0)
        now = dt.now()
        schedules = [self.schedule(id=f"test-{index}") for index in range(3)]
        asyncio.run(self.engine._on_timer(0, now, schedules, now))
        self.assertTrue(self.engine.safety_status["paused"])
        self.assertEqual(self.engine.safety_status["consecutive_failures"], 3)
        self.assertIsNone(self.engine.next_run)

    def test_safety_stop_can_only_be_cleared_by_manual_resume(self):
        self.engine._paused = True
        self.engine._pause_reason = "Testfehler"
        self.assertIsNone(self.engine.next_run)
        resumed = asyncio.run(self.engine.async_resume())
        self.assertTrue(resumed)
        self.assertFalse(self.engine.safety_status["paused"])

    def test_persisted_safety_stop_is_restored(self):
        restored = scheduler.ScheduleEngine(
            FakeHass(), schedules=lambda: [], execute=lambda *_: None,
            log=lambda *_: None, persist=lambda: None,
            initial_safety_state={"paused": True, "reason": "Persistierter Fehler"},
        )
        restored.reschedule()
        self.assertTrue(restored.safety_status["paused"])
        self.assertIsNone(restored.next_run)

    def test_sunrise_uses_local_timezone_and_offset(self):
        s = self.schedule(time_type="sunrise", offset=-15)
        due = self.engine.due_for_day(s, date(2026, 12, 7))
        self.assertEqual(due.hour, 5)
        self.assertEqual(due.minute, 45)
        self.assertEqual(str(due.tzinfo), "Europe/Berlin")



    def test_weekly_occurrences_keep_window_configuration_on_each_recurrence(self):
        schedule = self.schedule(
            start_date="2027-03-01", weekdays=[0, 2, 4], interval_weeks=1,
            window={"mode": "until", "end_time_type": "fixed", "end_time": "06:00", "targets": [{"entity_id": "cover.kueche", "service": "cover.close_cover"}]},
        )
        monday = self.engine.due_for_day(schedule, date(2027, 3, 1))
        wednesday = self.engine.due_for_day(schedule, date(2027, 3, 3))
        tuesday = self.engine.due_for_day(schedule, date(2027, 3, 2))
        self.assertIsNotNone(monday)
        self.assertIsNotNone(wednesday)
        self.assertIsNone(tuesday)
        self.assertEqual(schedule["window"]["end_time"], "06:00")

    def test_dst_start_occurrence_with_window_still_skips_nonexistent_start_time(self):
        schedule = self.schedule(
            start_date="2027-03-01", weekdays=[6], time="02:30",
            window={"mode": "until", "end_time_type": "fixed", "end_time": "04:00", "targets": [{"entity_id": "cover.kueche", "service": "cover.close_cover"}]},
        )
        self.assertIsNone(self.engine.due_for_day(schedule, date(2027, 3, 28)))

    def test_dst_end_occurrence_with_window_uses_first_ambiguous_start_time(self):
        schedule = self.schedule(
            start_date="2027-10-01", weekdays=[6], time="02:30",
            window={"mode": "until", "end_time_type": "fixed", "end_time": "03:30", "targets": [{"entity_id": "cover.kueche", "service": "cover.close_cover"}]},
        )
        due = self.engine.due_for_day(schedule, date(2027, 10, 31))
        self.assertEqual(due.fold, 0)
        self.assertEqual(due.utcoffset().total_seconds(), 7200)

if __name__ == "__main__":
    unittest.main()
