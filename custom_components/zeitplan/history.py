from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

HISTORY_RETENTION_OPTIONS = (7, 30, 90, 180, 365, 0)
DEFAULT_HISTORY_RETENTION_DAYS = 90


def normalize_history_retention_days(value: Any) -> int:
    """Return a supported retention period; zero means keep entries indefinitely."""
    try:
        days = int(value)
    except (TypeError, ValueError):
        return DEFAULT_HISTORY_RETENTION_DAYS
    return days if days in HISTORY_RETENTION_OPTIONS else DEFAULT_HISTORY_RETENTION_DAYS


def prune_history_entries(history: list[dict[str, Any]], retention_days: int, now: datetime | None = None) -> list[dict[str, Any]]:
    """Keep audit and execution events independently of whether schedules still exist."""
    if retention_days == 0:
        return list(history)
    current = now or datetime.now().astimezone()
    cutoff = current - timedelta(days=retention_days)
    retained = []
    for item in history:
        try:
            timestamp = datetime.fromisoformat(str(item.get("at", "")))
            if timestamp.tzinfo is None:
                timestamp = timestamp.replace(tzinfo=current.tzinfo)
            if timestamp >= cutoff:
                retained.append(item)
        except (TypeError, ValueError):
            retained.append(item)
    return retained
