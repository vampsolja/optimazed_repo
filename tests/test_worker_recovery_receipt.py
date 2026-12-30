"""Recover the crash window after receipt publication but before claim cleanup."""

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sdlc import cli
from sdlc.core.cycle import active_path, claim_attempt, write_receipt
from sdlc.core.evidence import cycle_queue_items
from sdlc.core.scheduler import schedule


@unittest.skipUnless(os.name == "posix", "requires POSIX scheduler and worker recovery")
class PublishedReceiptRecoveryTests(unittest.TestCase):
    def test_explicit_recovery_preserves_published_receipt_and_unblocks_scheduler(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory) / "work"
            task = work / "demo"
            cli.create_task(task, "demo", "Demo", "owner", "low")

            def queue(revision):
                return cycle_queue_items(work, revision)

            item = queue("fixture")[0]
            assignment = item["assignment"]
            marker = claim_attempt(task, assignment, external=True)
            marker.write_text(json.dumps({"version": 1, "worker_pid": 12345, "runner_pgid": 23456}))
            receipt = write_receipt(task, item, "fixture", "local", 0, "Original report")
            before = receipt.read_bytes(), receipt.stat().st_mtime_ns
            # The report is visible, but a crash before marker unlink stalls the scheduler.
            self.assertEqual(marker, active_path(task, assignment))
            self.assertEqual(queue("fixture")[0]["action"], "owner")
            self.assertEqual(schedule(work, {}, queue, "fixture")["action"], "wait")

            args = ["cycle", "recover", str(task), "--revision", "fixture", "--assignment", assignment,
                    "--reason", "Worker stopped after publishing report"]
            with (patch("sdlc.core.worker.os.kill", side_effect=ProcessLookupError),
                  patch("sdlc.core.worker.os.killpg") as runner_probe,
                  contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO())):
                # A live runner still prevents recovery, even with a published receipt.
                self.assertEqual(cli.main(args), 1)
                # Verify the recovery refusal leaves the published artifact intact.
                self.assertTrue(marker.is_file())
                self.assertEqual((receipt.read_bytes(), receipt.stat().st_mtime_ns), before)
            with (patch("sdlc.core.worker.os.kill", side_effect=ProcessLookupError) as worker_probe,
                  patch("sdlc.core.worker.os.killpg", side_effect=ProcessLookupError) as dead_runner_probe,
                  contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO())):
                self.assertEqual(cli.main(args), 0)
                worker_probe.assert_called_once_with(12345, 0)
                dead_runner_probe.assert_called_once_with(23456, 0)
            runner_probe.assert_called_once_with(23456, 0)
            self.assertFalse(marker.exists())
            self.assertEqual((receipt.read_bytes(), receipt.stat().st_mtime_ns), before)
            self.assertEqual(queue("fixture")[0]["action"], "owner")
            self.assertEqual(schedule(work, {}, queue, "fixture")["action"], "idle")
