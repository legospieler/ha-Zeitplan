import importlib.util
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

HISTORY_PATH = Path(__file__).parents[1] / "custom_components" / "zeitplan" / "history.py"
SPEC = importlib.util.spec_from_file_location("zeitplan_history", HISTORY_PATH)
history_module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(history_module)

DEFAULT_HISTORY_RETENTION_DAYS = history_module.DEFAULT_HISTORY_RETENTION_DAYS
normalize_history_retention_days = history_module.normalize_history_retention_days
prune_history_entries = history_module.prune_history_entries


class HistoryRetentionTests(unittest.TestCase):
    def test_default_and_supported_values(self):
        self.assertEqual(normalize_history_retention_days(None), DEFAULT_HISTORY_RETENTION_DAYS)
        for days in (7, 30, 90, 180, 365, 0):
            self.assertEqual(normalize_history_retention_days(days), days)

    def test_invalid_values_fall_back_to_default(self):
        for value in ("forever", -1, 8, None):
            self.assertEqual(normalize_history_retention_days(value), 90)

    def test_pruning_uses_event_timestamp_not_schedule_existence(self):
        now = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)
        history = [
            {"at": (now - timedelta(days=91)).isoformat(), "schedule_id": "deleted"},
            {"at": (now - timedelta(days=30)).isoformat(), "schedule_id": "deleted"},
            {"at": "invalid", "schedule_id": "legacy"},
        ]
        result = prune_history_entries(history, 90, now)
        self.assertEqual(len(result), 2)
        self.assertEqual(result[0]["schedule_id"], "deleted")
        self.assertEqual(result[1]["schedule_id"], "legacy")

    def test_zero_keeps_all_entries(self):
        history = [{"at": "2020-01-01T00:00:00+00:00"}, {"at": "bad"}]
        self.assertEqual(prune_history_entries(history, 0), history)


if __name__ == "__main__":
    unittest.main()
