import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from sdlc.core.shapes import SHAPES
from sdlc.mcp.server import serve
from sdlc.mcp.tools import tool_definitions


class McpWorkerTests(unittest.TestCase):
    def assert_schedule_shape(self, data, action):
        self.assertEqual(data["action"], action)
        shape = SHAPES[f"cycle_schedule_{action}"]
        self.assertEqual(set(data), set(shape))
        for key, expected_type in shape.items():
            self.assertIsInstance(data[key], expected_type)

    @unittest.skipUnless(os.name == "posix", "requires POSIX")
    def test_schedule_idle_and_wait_shapes(self):
        from sdlc.mcp.tools import call_tool

        with tempfile.TemporaryDirectory() as directory:
            old = Path.cwd()
            try:
                os.chdir(directory)
                Path("work").mkdir()
                idle = call_tool("sdlc_cycle_schedule", {"revision": "rev"}, routes={})
                self.assertEqual(idle["shape"], "cycle_schedule")
                self.assert_schedule_shape(idle["data"], "idle")
                Path(".sdlc-runtime/cycle-test.active").touch()
                waiting = call_tool("sdlc_cycle_schedule", {"revision": "rev"}, routes={})
                self.assertEqual(waiting["shape"], "cycle_schedule")
                self.assert_schedule_shape(waiting["data"], "wait")
            finally:
                os.chdir(old)

    @unittest.skipUnless(os.name == "posix" and shutil.which("git"), "requires POSIX and Git")
    def test_schedule_runs_trusted_route_and_records_receipt(self):
        from sdlc.core.task import create_task
        from sdlc.mcp.tools import call_tool

        with tempfile.TemporaryDirectory() as directory:
            old = Path.cwd()
            try:
                root = Path(directory).resolve()
                os.chdir(root)
                task = root / "work" / "demo"
                create_task(task, "demo", "Demo", "owner", "low")
                (root / ".gitignore").write_text("/work/\n/.sdlc-runtime/\n")
                git = ["git", "-C", str(root), "-c", "core.hooksPath=/dev/null", "-c", "commit.gpgsign=false"]
                subprocess.run([*git, "init", "-q"], check=True)
                subprocess.run([*git, "add", ".gitignore"], check=True)
                subprocess.run([*git, "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                                "commit", "-qm", "fixture"], check=True)
                revision = subprocess.check_output([*git, "rev-parse", "HEAD"], text=True).strip()
                routes = {"planner": {"adapter": "command", "model": "fixture", "runner": sys.executable,
                                      "args": ["-c", "import json,sys; print(json.load(sys.stdin)['role'])"]}}
                with patch.dict(os.environ, {"PYTHONPATH": str(Path(__file__).resolve().parents[1] / "src")}):
                    scheduled = call_tool("sdlc_cycle_schedule", {"revision": revision}, routes=routes)
                    self.assertEqual(scheduled["shape"], "cycle_schedule")
                    self.assert_schedule_shape(scheduled["data"], "dispatched")
                    deadline = time.monotonic() + 10
                    while time.monotonic() < deadline:
                        receipts = list((task / ".sdlc-cycle").glob("receipt-*.json"))
                        if receipts:
                            break
                        time.sleep(0.02)
                    self.assertTrue(receipts)
                    receipt = json.loads(receipts[0].read_text())
                    self.assertEqual((receipt["exit_code"], receipt["report"]), (0, "planner"))
            finally:
                os.chdir(old)

    def test_worker_tools_require_owner_configuration_and_reject_client_route(self):
        self.assertNotIn("sdlc_cycle_schedule", tool_definitions())
        definitions = tool_definitions(worker_enabled=True)
        self.assertIn("sdlc_cycle_schedule", definitions)
        request = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
            "name": "sdlc_cycle_schedule", "arguments": {"revision": "rev", "routes": "/tmp/attacker"}}}
        output = io.BytesIO()
        serve(io.BytesIO((json.dumps(request) + "\n").encode()), output, definitions, routes={})
        self.assertTrue(json.loads(output.getvalue())["result"]["isError"])

    def test_schedule_uses_only_owner_routes_and_project_work(self):
        from sdlc.mcp.tools import call_tool

        with tempfile.TemporaryDirectory() as directory:
            old = Path.cwd()
            try:
                os.chdir(directory)
                Path("work").mkdir()
                routes = {"planner": {"adapter": "command", "model": "fixture", "runner": "owner"}}
                with patch("sdlc.core.scheduler.schedule", return_value={"action": "idle", "items": []}) as schedule:
                    result = call_tool("sdlc_cycle_schedule", {"revision": "rev"}, routes=routes)
                self.assertEqual(result["data"]["action"], "idle")
                self.assertEqual(schedule.call_args.args[0], Path(directory).resolve() / "work")
                self.assertEqual(schedule.call_args.args[1], routes)
            finally:
                os.chdir(old)

    def test_recovery_rejects_outside_task(self):
        from sdlc.mcp.tools import call_tool

        with tempfile.TemporaryDirectory() as directory:
            old = Path.cwd()
            try:
                os.chdir(directory)
                Path("work").mkdir()
                with self.assertRaises(PermissionError):
                    call_tool("sdlc_cycle_recover", {"task_dir": "..", "revision": "rev",
                                                     "assignment": "id", "reason": "stopped", "attempt": 1}, routes={})
            finally:
                os.chdir(old)

    def test_recovery_accepts_large_positive_attempt(self):
        from sdlc.mcp.tools import call_tool

        with tempfile.TemporaryDirectory() as directory:
            old = Path.cwd()
            try:
                os.chdir(directory)
                Path("work").mkdir()
                with self.assertRaisesRegex(ValueError, "task directory"):
                    call_tool("sdlc_cycle_recover", {"task_dir": "work/missing", "revision": "rev",
                                                     "assignment": "id", "reason": "stopped", "attempt": 256}, routes={})
            finally:
                os.chdir(old)

    @unittest.skipUnless(os.name == "posix", "requires POSIX")
    def test_out_of_range_worker_pid_returns_error_and_preserves_marker(self):
        from sdlc.core.check import task_result
        from sdlc.core.cycle import active_path
        from sdlc.core.evidence import cycle_item
        from sdlc.core.task import create_task

        with tempfile.TemporaryDirectory() as directory:
            old = Path.cwd()
            try:
                os.chdir(directory)
                task = Path(directory).resolve() / "work" / "demo"
                create_task(task, "demo", "Demo", "owner", "low")
                result, manifest = task_result(task)
                self.assertIsNotNone(manifest)
                assert manifest is not None
                item = cycle_item(task, "rev", 1, result, manifest)
                marker = active_path(task, item["assignment"])
                marker.parent.mkdir()
                contents = json.dumps({"version": 1, "worker_pid": 10**100, "runner_pgid": None})
                marker.write_text(contents)
                requests = [{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
                    "name": "sdlc_cycle_recover", "arguments": {
                        "task_dir": str(task), "revision": "rev", "assignment": item["assignment"],
                        "reason": "stopped", "attempt": 1}}},
                    {"jsonrpc": "2.0", "id": 2, "method": "ping"}]
                output = io.BytesIO()
                serve(io.BytesIO(b"".join(json.dumps(request).encode() + b"\n" for request in requests)),
                      output, tool_definitions(worker_enabled=True), routes={})
                responses = [json.loads(line) for line in output.getvalue().splitlines()]
                self.assertEqual([response["id"] for response in responses], [1, 2])
                self.assertTrue(responses[0]["result"]["isError"])
                self.assertEqual(responses[1]["result"], {})
                self.assertEqual(marker.read_text(), contents)
                self.assertFalse((task / ".sdlc-cycle").exists())
            finally:
                os.chdir(old)

    def test_recovery_refuses_live_processes(self):
        from sdlc.core.check import task_result
        from sdlc.core.cycle import active_path
        from sdlc.core.evidence import cycle_item
        from sdlc.core.task import create_task
        from sdlc.mcp.tools import call_tool

        with tempfile.TemporaryDirectory() as directory:
            old = Path.cwd()
            try:
                os.chdir(directory)
                task = Path(directory).resolve() / "work" / "demo"
                create_task(task, "demo", "Demo", "owner", "low")
                result, manifest = task_result(task)
                self.assertIsNotNone(manifest)
                assert manifest is not None
                item = cycle_item(task, "rev", 1, result, manifest)
                marker = active_path(task, item["assignment"])
                marker.parent.mkdir()
                marker.write_text(json.dumps({"version": 1, "worker_pid": os.getpid(), "runner_pgid": None}))
                with self.assertRaisesRegex(ValueError, "live worker_pid"):
                    call_tool("sdlc_cycle_recover", {"task_dir": str(task), "revision": "rev",
                                                     "assignment": item["assignment"], "reason": "stopped",
                                                     "attempt": 1}, routes={})
                self.assertTrue(marker.exists())
            finally:
                os.chdir(old)
