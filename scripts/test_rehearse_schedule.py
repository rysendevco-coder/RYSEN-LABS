import json
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

import rehearse_schedule
from rehearse_schedule import run


class RehearsalTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name) / "state"

    def events(self, task):
        path = self.root / "runs" / task / "events.jsonl"
        return [json.loads(line)["event"] for line in path.read_text(encoding="utf-8").splitlines()]

    def test_missing_approval_and_invalid_limits_leave_no_state(self):
        for options in ({}, {"approved": True, "checkpoints": 3},
                        {"approved": True, "seconds": 3601}):
            with self.assertRaises(ValueError):
                run(self.root, "task", **options)
        self.assertFalse(self.root.exists())

    def test_two_checkpoints_logged_and_duplicate_does_not_run(self):
        self.assertEqual(run(self.root, "task", approved=True), "completed")
        self.assertEqual(run(self.root, "task", approved=True), "duplicate")
        self.assertEqual(self.events("task"), [
            "started", "worker_started", "checkpoint", "worker_started", "checkpoint", "completed"
        ])
        self.assertTrue((self.root / "runs/task/workspace").is_dir())
        self.assertEqual(len(list((self.root / "runs/task").glob("checkpoint-*.txt"))), 2)

    def test_timeout_leaves_no_completed_checkpoint(self):
        self.assertEqual(run(self.root, "task", approved=True, seconds=0.2, fixture_delay=20),
                         "timed_out")
        self.assertEqual(self.events("task"), ["started", "worker_started", "timed_out"])
        self.assertFalse((self.root / "active").exists())

    def test_concurrent_run_and_emergency_stop(self):
        outcomes = []
        worker = threading.Thread(target=lambda: outcomes.append(
            run(self.root, "first", approved=True, seconds=10, fixture_delay=20)
        ))
        worker.start()
        try:
            deadline = time.monotonic() + 5
            log = self.root / "runs/first/events.jsonl"
            while time.monotonic() < deadline:
                if log.exists() and '"worker_started"' in log.read_text(encoding="utf-8"):
                    break
                time.sleep(0.02)
            else:
                self.fail("Fixture worker did not start.")
            self.assertEqual(run(self.root, "second", approved=True), "locked")
        finally:
            (self.root / "STOP").touch()
            worker.join(12)
        self.assertEqual(outcomes, ["stopped"])
        self.assertEqual(self.events("first")[-1], "stopped")
        self.assertEqual(run(self.root, "second", approved=True), "stopped")
        self.assertFalse((self.root / "runs/second").exists())

    def test_interruption_blocks_until_lock_review_and_preserves_claim(self):
        save = rehearse_schedule.record

        def interrupt(log, event, **fields):
            save(log, event, **fields)
            if event == "worker_started":
                raise KeyboardInterrupt

        with patch.object(rehearse_schedule, "record", side_effect=interrupt):
            with self.assertRaises(KeyboardInterrupt):
                run(self.root, "first", approved=True, fixture_delay=20)
        self.assertEqual(self.events("first"), ["started", "worker_started"])
        self.assertEqual(run(self.root, "second", approved=True), "locked")
        # The test owns the worker and knows it was reaped before archiving the lock.
        (self.root / "active").rename(self.root / "reviewed-lock")
        self.assertEqual(run(self.root, "first", approved=True), "duplicate")
        self.assertEqual(run(self.root, "reviewed-retry", approved=True, checkpoints=1), "completed")
