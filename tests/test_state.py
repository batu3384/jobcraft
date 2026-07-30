"""Tests for scripts/state — atomic writes, seen_jobs merge, tracker CRUD."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts.state import seen_jobs, tracker
from scripts.state.atomic import atomic_write_text


class AtomicWrite(unittest.TestCase):
    def test_writes_and_creates_backup(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "data.json"
            path.write_text('{"a":1}', encoding="utf-8")
            atomic_write_text(path, '{"a":2}')
            self.assertEqual(json.loads(path.read_text()), {"a": 2})
            self.assertTrue(path.with_suffix(".json.bak").exists())


class SeenJobsState(unittest.TestCase):
    def test_merge_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "seen_jobs.json"
            path.write_text('{"seen":{}}', encoding="utf-8")
            posting = {
                "id": "1",
                "portal": "kariyer",
                "title": "Dev",
                "company": "Acme",
                "location": "İstanbul",
                "url": "https://example.com/job/1",
                "datePosted": None,
                "workType": None,
                "description": None,
            }
            state = seen_jobs.load(path)
            seen_jobs.merge_posting(state, posting, fit="high")
            seen_jobs.save(path, state)
            state = seen_jobs.load(path)
            _, created = seen_jobs.merge_posting(state, posting)
            self.assertFalse(created)
            self.assertEqual(len(state["seen"]), 1)

    def test_rank_batch(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "seen_jobs.json"
            state = {"seen": {"https://x": {
                "portal": "kariyer", "id": "1", "title": "Dev", "company": "Co",
                "location": None, "url": "https://x", "date_posted": None,
                "work_type": None, "description": None,
                "first_seen": "2026-01-01", "fit": "high", "status": "new",
            }}}
            seen_jobs.save(path, state)
            state = seen_jobs.load(path)
            seen_jobs.apply_rank_update(
                state,
                "https://x",
                status="ranked",
                rank_score=82,
                rank_verdict="Strong Fit",
            )
            seen_jobs.save(path, state)
            entry = seen_jobs.load(path)["seen"]["https://x"]
            self.assertEqual(entry["status"], "ranked")
            self.assertEqual(entry["rank_score"], 82)


class TrackerState(unittest.TestCase):
    def test_add_and_is_applied(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "tracker.csv"
            rows: list[dict[str, str]] = []
            tracker.add_row(rows, company="Acme", role="Dev", status="in_progress")
            tracker.save_rows(path, rows)
            loaded = tracker.load_rows(path)
            self.assertTrue(tracker.is_applied(loaded, "Acme", "Dev"))
            self.assertFalse(tracker.is_applied(loaded, "Acme", "QA"))


if __name__ == "__main__":
    unittest.main()
