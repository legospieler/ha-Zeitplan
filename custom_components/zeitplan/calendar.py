"""Read-only native Home Assistant calendar for Zeitplan schedules."""
from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
from typing import Any

from astral import sun as astral_sun
from homeassistant.components.calendar import CalendarEntity, CalendarEvent, CalendarEventStatus
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.sun import get_astral_observer
from homeassistant.util import dt as dt_util

from .const import DOMAIN

EVENT_CALENDAR_UPDATED = "zeitplan_calendar_updated"
_EXECUTION_STATUSES = {"executed", "error", "skipped"}


def _local_datetime(value: Any) -> datetime | None:
    """Parse a stored timestamp and normalize it to Home Assistant local time."""
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, str):
        parsed = dt_util.parse_datetime(value)
    else:
        return None
    return dt_util.as_local(parsed) if parsed is not None else None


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
        if recorded_at == due:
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

    def _event_end(self, schedule: dict[str, Any], start: datetime) -> datetime:
        """Return the configured window end or a one-minute point-event duration."""
        window = schedule.get("window")
        if not isinstance(window, dict):
            return start + timedelta(minutes=1)

        mode = window.get("mode")
        if mode == "duration":
            try:
                minutes = int(window.get("duration_minutes", 1))
                if 1 <= minutes <= 10080:
                    return start + timedelta(minutes=minutes)
            except (TypeError, ValueError):
                pass
            return start + timedelta(minutes=1)

        if mode == "until":
            end_type = window.get("end_time_type", "fixed")
            if end_type == "fixed":
                try:
                    end_clock = time.fromisoformat(str(window.get("end_time", "")))
                    end = datetime.combine(start.date(), end_clock, tzinfo=start.tzinfo)
                    if end <= start:
                        end += timedelta(days=1)
                    return end
                except (TypeError, ValueError):
                    return start + timedelta(minutes=1)
            if end_type in ("sunrise", "sunset"):
                try:
                    observer = get_astral_observer(self.hass)
                    calculator = astral_sun.sunrise if end_type == "sunrise" else astral_sun.sunset
                    end = calculator(observer, date=start.date(), tzinfo=timezone.utc).astimezone(start.tzinfo)
                    end += timedelta(minutes=int(window.get("end_offset", 0)))
                    if end <= start:
                        end += timedelta(days=1)
                    return end
                except (TypeError, ValueError, OverflowError):
                    return start + timedelta(minutes=1)

        return start + timedelta(minutes=1)

    def _calendar_events(
        self, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        """Build calendar events from live schedules and retained execution history."""
        data = self._data
        engine = data.get("engine")
        if engine is None:
            return []

        start = dt_util.as_local(start_date)
        end = dt_util.as_local(end_date)
        if end < start:
            return []

        schedules = data.get("schedules", [])
        history = data.get("history", [])
        now = dt_util.now()
        events: dict[tuple[str, datetime], CalendarEvent] = {}
        active_ids = {str(item.get("id")) for item in schedules}

        for schedule in schedules:
            schedule_id = str(schedule.get("id", ""))
            if not schedule_id:
                continue
            current_day = start.date()
            while current_day <= end.date():
                due = engine.due_for_day(schedule, current_day, include_excluded=True)
                if due is not None and start <= due <= end:
                    records = _occurrence_history(history, schedule_id, due)
                    past = due < now
                    excluded = current_day.isoformat() in schedule.get("excluded_dates", [])
                    if past:
                        # Historical outcomes come only from execution records.
                        # Current enabled/excluded settings cannot rewrite the past.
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
                    event = CalendarEvent(
                        start=due,
                        end=self._event_end(schedule, due),
                        summary=str(schedule.get("name") or "Zeitplan"),
                        description=description,
                        uid=f"zeitplan:{schedule_id}:{due.isoformat()}",
                        status=(
                            CalendarEventStatus.CONFIRMED
                            if any(item.get("status") == "executed" for item in records)
                            else CalendarEventStatus.TENTATIVE
                        ),
                    )
                    if due <= end and event.end_datetime_local >= start:
                        events[(schedule_id, due)] = event
                current_day += timedelta(days=1)

        # Keep retained past occurrences visible even after their schedule was deleted.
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
            if due is None or not start <= due <= min(end, now):
                continue
            deleted.setdefault((schedule_id, due), []).append(item)

        for (schedule_id, due), records in deleted.items():
            first = records[0]
            description = "Zeitplan wurde gelöscht. " + _execution_label(records, past=True)
            events[(schedule_id, due)] = CalendarEvent(
                start=due,
                end=due + timedelta(minutes=1),
                summary=f"{first.get('name') or 'Zeitplan'} (gelöscht)",
                description=description,
                uid=f"zeitplan:{schedule_id}:{due.isoformat()}",
                status=(
                    CalendarEventStatus.CONFIRMED
                    if any(item.get("status") == "executed" for item in records)
                    else CalendarEventStatus.TENTATIVE
                ),
            )

        return sorted(events.values(), key=lambda event: event.start_datetime_local)

    @property
    def event(self) -> CalendarEvent | None:
        """Return the next upcoming or currently active occurrence."""
        now = dt_util.now()
        events = self._calendar_events(
            now - timedelta(days=1), now + timedelta(days=400)
        )
        return next(
            (event for event in events if event.end_datetime_local > now),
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
