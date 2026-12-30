import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from sdlc import cli
from sdlc.core.cycle import REPORT_LIMIT, active_path, receipt_path
from sdlc.core.worker import check_worker_args, collect, recover


@unittest.skipUnless(os.name == "posix", "requires POSIX worker policy")
class WorkerBoundaryTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.task = Path(directory.name) / "work" / "demo"
        cli.create_task(self.task, "demo", "Demo", "owner", "low")
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(cli.main(["cycle", "next", str(self.task), "--revision", "fixture"]), 0)
        self.item = json.loads(output.getvalue())
        self.marker = active_path(self.task, self.item["assignment"])
        self.receipt = receipt_path(self.task, self.item["assignment"])
        self.args = SimpleNamespace(assignment=self.item["assignment"], reason="Interrupted fixture.",
                                    runner="local-fixture", harness="fixture", model="local", approve_tools=False)

    def make_marker(self, content):
        self.marker.parent.mkdir(exist_ok=True)
        self.marker.write_text(content, encoding="utf-8")

    def test_ambiguous_worker_marker_is_rejected_before_probing(self):
        waiting = self.item | {"action": "wait"}
        cases = (
            ('{"version":1,"worker_pid":12345,"worker_pid":23456,"runner_pgid":null}', "duplicate"),
            ('{"version":1,"worker_pid":23456,"runner_pgid":12345,"runner_pgid":null}', "duplicate"),
            ('{"version":0,"version":1,"worker_pid":23456,"runner_pgid":null}', "duplicate"),
            ('{"version":true,"worker_pid":23456,"runner_pgid":null}', "version"),
            ('{"version":1.0,"worker_pid":23456,"runner_pgid":null}', "version"),
        )

        def probe(pid, _signal):
            # 12345 represents a live process; 23456 has already exited.
            if pid != 12345:
                raise ProcessLookupError

        for content, error in cases:
            with self.subTest(content=content):
                self.make_marker(content)
                try:
                    with patch("sdlc.core.worker.os.kill", side_effect=probe) as kill:
                        with patch("sdlc.core.worker.os.killpg", side_effect=probe) as killpg:
                            with self.assertRaisesRegex(ValueError, error):
                                recover(self.task, waiting, self.args)
                        killpg.assert_not_called()
                    kill.assert_not_called()
                    self.assertEqual(self.marker.read_text(encoding="utf-8"), content)
                    self.assertFalse(self.receipt.exists())
                finally:
                    # Isolate cases even when a regression wrongly publishes a receipt.
                    self.marker.unlink(missing_ok=True)
                    self.receipt.unlink(missing_ok=True)

    def test_invalid_worker_identity_never_removes_claim(self):
        waiting = self.item | {"action": "wait"}
        for pid in (None, False, -1, 0, 1, 2.5, "23456"):
            with self.subTest(pid=pid):
                content = json.dumps({"version": 1, "worker_pid": pid, "runner_pgid": None})
                self.make_marker(content)
                with patch("sdlc.core.worker.os.kill") as kill:
                    with self.assertRaisesRegex(ValueError, "invalid worker process identity"):
                        recover(self.task, waiting, self.args)
                    kill.assert_not_called()
                self.assertEqual(self.marker.read_text(encoding="utf-8"), content)
                self.assertFalse(self.receipt.exists())

    def test_recover_requires_current_assignment_and_regular_marker(self):
        waiting = self.item | {"action": "wait"}
        for item, assignment in ((self.item, self.args.assignment), (waiting, "stale")):
            with self.subTest(action=item["action"], assignment=assignment):
                args = SimpleNamespace(assignment=assignment, reason=self.args.reason)
                with self.assertRaisesRegex(ValueError, "current waiting assignment"):
                    recover(self.task, item, args)
        self.marker.parent.mkdir()
        target = self.task / "marker-target"
        target.write_text('{"version":1,"worker_pid":23456,"runner_pgid":null}')
        self.marker.symlink_to(target)
        with patch("sdlc.core.worker.os.kill") as kill:
            with self.assertRaisesRegex(ValueError, "regular file"):
                recover(self.task, waiting, self.args)
            kill.assert_not_called()
        self.assertTrue(self.marker.is_symlink())
        self.assertFalse(self.receipt.exists())

    def test_recovery_with_no_runner_yet_records_owner_handoff(self):
        waiting = self.item | {"action": "wait"}
        content = '{"version":1,"worker_pid":23456,"runner_pgid":null}'
        self.make_marker(content)
        with patch("sdlc.core.worker.os.kill", side_effect=PermissionError("probe denied")):
            with self.assertRaises(PermissionError):
                recover(self.task, waiting, self.args)
        self.assertEqual(self.marker.read_text(encoding="utf-8"), content)
        self.assertFalse(self.receipt.exists())
        with patch("sdlc.core.worker.os.kill", side_effect=ProcessLookupError):
            recovered = recover(self.task, waiting, self.args)
        self.assertEqual(recovered, self.receipt)
        self.assertFalse(self.marker.exists())
        record = json.loads(recovered.read_text(encoding="utf-8"))
        self.assertEqual((record["assignment"], record["exit_code"], record["report"]),
                         (self.item["assignment"], 125, self.args.reason))

    def test_worker_route_and_approval_checks_reject_unsafe_launch(self):
        cases = (
            (self.task, self.item, {"assignment": "stale"}, "current assignment ID"),
            (self.task.with_name("other"), self.item, {}, "work/<task-id>"),
            (self.task, self.item, {"runner": " "}, "trusted runner"),
            (self.task, self.item, {"approve_tools": True}, "read-only assignment"),
            (self.task, self.item | {"action": "remediate", "role": "remediator", "read_only": False},
             {"runner": " "}, "trusted runner"),
            (self.task, self.item | {"role": "implementer", "read_only": False,
                                    "policy": self.item["policy"] | {"level": "approve"}},
             {}, "requires --approve-tools"),
        )
        for task, item, overrides, error in cases:
            with self.subTest(error=error):
                args = SimpleNamespace(**(vars(self.args) | overrides))
                with self.assertRaisesRegex(ValueError, error):
                    check_worker_args(task, item, args)
        check_worker_args(self.task, self.item, self.args)


class WorkerReportTests(unittest.TestCase):
    def test_report_byte_limit_and_empty_success_are_fail_closed(self):
        item = {"policy": {"max_runtime_minutes": 2}}
        cases = (
            (0, b"x" * REPORT_LIMIT, 0, "x" * REPORT_LIMIT),
            (0, b"x" * (REPORT_LIMIT + 1), 125, "External adapter report exceeded 64 KiB."),
            (0, b" \n", 1, "External adapter returned 0 without a report."),
            (7, b"", 7, "External adapter returned 7 without a report."),
            (-15, b"interrupted", 143, "interrupted"),
        )
        for status, raw, expected_status, expected_report in cases:
            with self.subTest(status=status, length=len(raw)):
                process = Mock(returncode=status)
                with patch("sdlc.core.worker.stop_process_group"):
                    self.assertEqual(collect(process, io.BytesIO(raw), item), (expected_status, expected_report))
                _, kwargs = process.communicate.call_args
                self.assertEqual(kwargs["timeout"], 120)


if __name__ == "__main__":
    unittest.main()
