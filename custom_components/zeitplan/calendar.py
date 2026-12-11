"""Read-only native Home Assistant calendar for Zeitplan schedules."""
from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
from typing import Any

from astral import sun as astral_sun
from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.sun import get_astral_observer
from homeassistant.util import dt as dt_util

from .const import DOMAIN

EVENT_CALENDAR_UPDATED = "zeitplan_calendar_updated"
_EXECUTION_STATUSES = {"executed", "error", "skipped"}
_MAX_WINDOW_DAYS = 7


def _local_datetime(value: Any) -> datetime | None:
    """Parse a stored timestamp and normalize it to Home Assistant local time."""
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, str):
        parsed = dt_util.parse_datetime(value)
    else:
        return None
    return dt_util.as_local(parsed) if parsed is not None else None


def _utc(value: datetime) -> datetime:
    """Compare aware datetimes on the timeline, not by local wall-clock arithmetic."""
    return value.astimezone(timezone.utc)


def _occurrence_history(
    history: list[dict[str, Any]], schedule_id: str, due: datetime
) -> list[dict[str, Any]]:
    """Return execution records for exactly one occurrence, excluding audit entries."""
    matches = []
    for item in history:
        if item.get("schedule_id") != schedule_id:
            continue
        if item.get("status") not in _EXECUTION_STATUSES:
            continue
        if item.get("event_type", "execution") == "audit":
            continue
        recorded_at = _local_datetime(item.get("at"))
        if recorded_at is not None and _utc(recorded_at) == _utc(due):
            matches.append(item)
    return matches


def _execution_label(records: list[dict[str, Any]], *, past: bool) -> str:
    """Summarize execution records without treating missing evidence as failure."""
    if not past:
        return "Geplant – Bedingungen werden zum Ausführungszeitpunkt geprüft."
    if not records:
        return (
            "Kein Ausführungsnachweis vorhanden. Das bedeutet nicht zwingend, "
            "dass der Termin nicht ausgeführt wurde; beispielsweise kann Home "
            "Assistant nicht verfügbar gewesen sein oder der Protokolleintrag "
            "bereits gemäß Aufbewahrung gelöscht worden sein."
        )

    statuses = [item.get("status") for item in records]
    executed = statuses.count("executed")
    skipped = statuses.count("skipped")
    errors = statuses.count("error")
    if executed and (skipped or errors):
        result = "Teilweise ausgeführt"
    elif executed:
        result = "Ausgeführt"
    elif errors:
        result = "Fehler – nicht vollständig ausgeführt"
    else:
        result = "Nicht ausgeführt"

    messages = [str(item.get("message", "")).strip() for item in records]
    details = "; ".join(message for message in messages if message)
    return f"{result}. " + (details if details else "Details im Ausführungsprotokoll.")


class ZeitplanCalendar(CalendarEntity):
    """Expose Zeitplan occurrences without calendar write capabilities."""

    _attr_name = "HA-Zeitplan"
    _attr_unique_id = "ha_zeitplan_calendar"
    _attr_icon = "mdi:calendar-clock"
    _attr_supported_features = 0

    def __init__(self, entry: ConfigEntry) -> None:
        super().__init__()
        self._entry_id = entry.entry_id

    @property
    def _data(self) -> dict[str, Any]:
        return self.hass.data.get(DOMAIN, {}).get(self._entry_id, {})

    def _wall_time(self, day: date, clock: time, tzinfo) -> datetime | None:
        """Resolve local wall time consistently with the scheduler (fold=0)."""
        if clock.tzinfo is not None:
            return None
        naive = datetime.combine(day, clock)
        candidate = naive.replace(tzinfo=tzinfo, fold=0)
        if candidate.astimezone(timezone.utc).astimezone(tzinfo).replace(tzinfo=None) != naive:
            return None
        return candidate

    def _solar_end(self, start: datetime, end_type: str, offset: int) -> datetime | None:
        """Resolve a solar end on the start date or the next actual solar date."""
        observer = get_astral_observer(self.hass)
        calculator = astral_sun.sunrise if end_type == "sunrise" else astral_sun.sunset
        for day_offset in (0, 1):
            solar_day = start.date() + timedelta(days=day_offset)
            solar = calculator(observer, date=solar_day, tzinfo=timezone.utc)
            candidate = solar.astimezone(start.tzinfo) + timedelta(minutes=offset)
            if _utc(candidate) > _utc(start):
                return candidate
        return None

    def _event_end(self, schedule: dict[str, Any], start: datetime) -> datetime:
        """Return a window end, using elapsed-time arithmetic for durations."""
        window = schedule.get("window")
        if not isinstance(window, dict):
            return start.astimezone(timezone.utc).replace(tzinfo=timezone.utc) + timedelta(minutes=1)

        mode = window.get("mode")
        if mode == "duration":
            try:
                minutes = int(window.get("duration_minutes", 1))
                if 1 <= minutes <= 10080:
                    return _utc(start) + timedelta(minutes=minutes)
            except (TypeError, ValueError):
                pass
            return _utc(start) + timedelta(minutes=1)

        if mode == "until":
            end_type = window.get("end_time_type", "fixed")
            if end_type == "fixed":
                try:
                    end_clock = time.fromisoformat(str(window.get("end_time", "")))
                    end = self._wall_time(start.date(), end_clock, start.tzinfo)
                    if end is None or _utc(end) <= _utc(start):
                        end = self._wall_time(start.date() + timedelta(days=1), end_clock, start.tzinfo)
                    if end is not None and _utc(end) > _utc(start):
                        return end
                except (TypeError, ValueError, OverflowError):
                    pass
                return _utc(start) + timedelta(minutes=1)

            if end_type in ("sunrise", "sunset"):
                try:
                    end = self._solar_end(start, end_type, int(window.get("end_offset", 0)))
                    if end is not None:
                        return end
                except (TypeError, ValueError, OverflowError):
                    pass

        return _utc(start) + timedelta(minutes=1)

    def _calendar_events(
        self, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        """Build calendar events, including occurrences that overlap the query range."""
        data = self._data
        engine = data.get("engine")
        if engine is None:
            return []

        start = dt_util.as_local(start_date)
        end = dt_util.as_local(end_date)
        if _utc(end) < _utc(start):
            return []

        schedules = data.get("schedules", [])
        history = data.get("history", [])
        now = dt_util.now()
        range_start_utc, range_end_utc = _utc(start), _utc(end)
        events: dict[tuple[str, datetime], CalendarEvent] = {}
        active_ids = {str(item.get("id")) for item in schedules}

        for schedule in schedules:
            schedule_id = str(schedule.get("id", ""))
            if not schedule_id:
                continue
            # A validated duration is at most seven days. The extra day covers
            # overnight fixed/solar end times and date-boundary/DST transitions.
            current_day = start.date() - timedelta(days=_MAX_WINDOW_DAYS + 1)
            while current_day <= end.date():
                due = engine.due_for_day(schedule, current_day, include_excluded=True)
                if due is not None:
                    event_end = self._event_end(schedule, due)
                    due_utc, event_end_utc = _utc(due), _utc(event_end)
                    if due_utc <= range_end_utc and event_end_utc >= range_start_utc:
                        records = _occurrence_history(history, schedule_id, due)
                        past = due_utc < _utc(now)
                        excluded = current_day.isoformat() in schedule.get("excluded_dates", [])
                        if records:
                            description = _execution_label(records, past=past)
                        elif past:
                            # Current exclusions cannot prove that a past occurrence
                            # was excluded at that historical point in time.
                            description = _execution_label(records, past=True)
                        elif excluded:
                            description = "Einzeltermin wurde in HA-Zeitplan ausgesetzt."
                        elif not schedule.get("enabled", True):
                            description = "Zeitplan ist deaktiviert."
                        else:
                            description = _execution_label(records, past=False)
                        if schedule.get("condition"):
                            description += (
                                "\nBedingungen werden für die tatsächliche Ausführung "
                                "zum Terminzeitpunkt ausgewertet."
                            )
                        if records:
                            description += (
                                "\nAusführungsdetails und Benutzerinformationen stehen "
                                "im HA-Zeitplan-Ausführungsprotokoll."
                            )
                        events[(schedule_id, due)] = CalendarEvent(
                            start=due,
                            end=event_end,
                            summary=str(schedule.get("name") or "Zeitplan"),
                            description=description,
                            uid=f"zeitplan:{schedule_id}:{due.isoformat()}",
                        )
                current_day += timedelta(days=1)

        # Retained history also carries the validated window definition. Older
        # records without it remain visible as one-minute historical markers.
        deleted: dict[tuple[str, datetime], list[dict[str, Any]]] = {}
        for item in history:
            schedule_id = str(item.get("schedule_id") or "")
            if not schedule_id or schedule_id in active_ids:
                continue
            if item.get("status") not in _EXECUTION_STATUSES:
                continue
            if item.get("event_type", "execution") == "audit":
                continue
            due = _local_datetime(item.get("at"))
            if due is None or _utc(due) > range_end_utc or _utc(due) > _utc(now):
                continue
            deleted.setdefault((schedule_id, due), []).append(item)

        for (schedule_id, due), records in deleted.items():
            first = records[0]
            historical_schedule = {"window": first.get("window")}
            event_end = self._event_end(historical_schedule, due)
            if _utc(event_end) < range_start_utc:
                continue
            description = "Zeitplan wurde gelöscht. " + _execution_label(records, past=True)
            events[(schedule_id, due)] = CalendarEvent(
                start=due,
                end=event_end,
                summary=f"{first.get('name') or 'Zeitplan'} (gelöscht)",
                description=description,
                uid=f"zeitplan:{schedule_id}:{due.isoformat()}",
            )

        return sorted(events.values(), key=lambda event: _utc(event.start_datetime_local))

    @property
    def event(self) -> CalendarEvent | None:
        """Return the next upcoming or currently active occurrence."""
        now = dt_util.now()
        events = self._calendar_events(
            now - timedelta(days=_MAX_WINDOW_DAYS + 1), now + timedelta(days=400)
        )
        return next(
            (event for event in events if _utc(event.end_datetime_local) > _utc(now)),
            None,
        )

    async def async_get_events(
        self,
        hass: HomeAssistant,
        start_date: datetime,
        end_date: datetime,
    ) -> list[CalendarEvent]:
        """Return schedule occurrences for the requested calendar range."""
        return self._calendar_events(start_date, end_date)

    async def async_added_to_hass(self) -> None:
        """Refresh calendar subscribers whenever Zeitplan data is persisted."""
        await super().async_added_to_hass()

        @callback
        def handle_update(_event: Any) -> None:
            self.async_write_ha_state()

        self.async_on_remove(self.hass.bus.async_listen(EVENT_CALENDAR_UPDATED, handle_update))


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the read-only Zeitplan calendar entity."""
    entity = ZeitplanCalendar(entry)
    hass.data.setdefault(DOMAIN, {}).setdefault(entry.entry_id, {})["calendar_entity"] = entity
    async_add_entities([entity])
