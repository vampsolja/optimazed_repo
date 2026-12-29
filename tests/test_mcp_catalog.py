import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sdlc.core.check import task_result
from sdlc.core.cycle import active_path
from sdlc.core.evidence import cycle_item
from sdlc.core.task import create_task

SOURCE = Path(__file__).resolve().parents[1]


def request(method, request_id, params=None):
    message = {"jsonrpc": "2.0", "id": request_id, "method": method}
    if params is not None:
        message["params"] = params
    return message


def tool_call(request_id, name, arguments):
    return request("tools/call", request_id, {"name": name, "arguments": arguments})


class McpCatalogTests(unittest.TestCase):
    def run_server(self, root, messages, routes=None):
        command = [sys.executable, "-m", "sdlc.mcp.server"]
        if routes is not None:
            command += ["--routes", str(routes)]
        initialization = request("initialize", 0, {
            "protocolVersion": "2025-03-26", "capabilities": {},
            "clientInfo": {"name": "fixture", "version": "1"},
        })
        notification = {"jsonrpc": "2.0", "method": "notifications/initialized"}
        wire = "".join(json.dumps(message) + "\n" for message in [initialization, notification, *messages])
        result = subprocess.run(
            command, cwd=root, input=wire, capture_output=True, text=True, timeout=10, check=False,
            env={**{key: os.environ[key] for key in ("PATH", "SystemRoot", "WINDIR", "TEMP", "TMP", "TMPDIR")
                    if key in os.environ}, "HOME": str(root), "PYTHONPATH": str(SOURCE / "src"),
                 "PYTHONDONTWRITEBYTECODE": "1"},
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        responses = [json.loads(line) for line in result.stdout.splitlines()]
        self.assertEqual([response["id"] for response in responses], [0, *[message["id"] for message in messages]])
        return responses[1:]

    def routes(self, root):
        path = root / "trusted-routes.json"
        path.write_text(json.dumps({
            "version": 1, "roles": {"planner": {
                "adapter": "external", "harness": "fixture", "model": "fixture", "runner": sys.executable,
                "args": ["-c", "from pathlib import Path; Path('unexpected-runner').touch()"],
            }},
        }))
        return path

    def catalog(self, root, routes=None):
        response, = self.run_server(root, [request("tools/list", 1)], routes)
        return {tool["name"]: tool for tool in response["result"]["tools"]}

    def test_catalog_describes_read_only_and_mutating_effects(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            default = self.catalog(root)
            self.assertEqual(set(default), {"sdlc_status", "sdlc_check", "sdlc_task_create", "sdlc_evidence_record"})
            routes = self.routes(root)
            worker = self.catalog(root, routes)
            self.assertEqual(set(worker) - set(default), {"sdlc_cycle_schedule", "sdlc_cycle_recover"})
            for name, tool in worker.items():
                self.assertEqual(tool.get("annotations"), {"readOnlyHint": name in {"sdlc_status", "sdlc_check"}})
            for name in ("sdlc_status", "sdlc_check"):
                self.assertIn("read-only", default[name]["description"].lower())
            for name in ("sdlc_task_create", "sdlc_evidence_record"):
                self.assertIn("write", default[name]["description"].lower())
            self.assertIn("does not execute", default["sdlc_evidence_record"]["description"].lower())
            self.assertIn("provider charges", worker["sdlc_cycle_schedule"]["description"].lower())
            recovery = worker["sdlc_cycle_recover"]["description"].lower()
            for phrase in ("receipt", "clear", "does not restart"):
                self.assertIn(phrase, recovery)
            rejected, = self.run_server(root, [tool_call(1, "sdlc_cycle_schedule", {
                "revision": "fixture", "routes": "untrusted.json",
            })], routes)
            self.assertTrue(rejected["result"]["isError"])
            self.assertFalse((root / ".sdlc-runtime").exists())
            self.assertFalse((root / "unexpected-runner").exists())

    def test_read_only_tools_preserve_files_and_worker_tools_require_routes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            task = root / "work" / "demo"
            create_task(task, "demo", "Demo", "owner", "low")
            before = {path.relative_to(root): path.read_bytes() for path in root.rglob("*") if path.is_file()}
            responses = self.run_server(root, [
                tool_call(1, "sdlc_status", {"task_dir": "work/demo"}),
                tool_call(2, "sdlc_check", {"task_dir": "work/demo"}),
                tool_call(3, "sdlc_status", {"task_dir": ".."}),
                tool_call(4, "sdlc_cycle_schedule", {"revision": "fixture"}),
                tool_call(5, "sdlc_cycle_recover", {"task_dir": "work/demo", "revision": "fixture",
                                                    "assignment": "wrong", "reason": "stopped", "attempt": 1}),
            ])
            self.assertEqual(responses[0]["result"]["structuredContent"]["shape"], "status")
            self.assertEqual(responses[1]["result"]["structuredContent"]["shape"], "check")
            self.assertTrue(all(response["result"]["isError"] for response in responses[2:]))
            after = {path.relative_to(root): path.read_bytes() for path in root.rglob("*") if path.is_file()}
            self.assertEqual(before, after)
            self.assertFalse((root / ".sdlc-runtime").exists())

    def test_evidence_writes_an_assertion_without_running_the_command(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            task = root / "work" / "demo"
            create_task(task, "demo", "Demo", "owner", "low")
            original = (task / "task.json").read_bytes()
            recorded, = self.run_server(root, [tool_call(1, "sdlc_evidence_record", {
                "task_dir": "work/demo", "revision": "fixture", "label": "fixture",
                "command": "python3 -c \"from pathlib import Path; Path('unexpected-command').touch()\"",
                "exit_code": 0,
            })])
            evidence_path = Path(recorded["result"]["structuredContent"]["data"]["path"])
            self.assertEqual(json.loads(evidence_path.read_text())["source"], "caller-reported")
            self.assertFalse((root / "unexpected-command").exists())
            self.assertEqual((task / "task.json").read_bytes(), original)

    @unittest.skipUnless(os.name == "posix", "requires POSIX recovery")
    def test_recover_closes_attempt_without_restarting_runner(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            task = root / "work" / "demo"
            create_task(task, "demo", "Demo", "owner", "low")
            routes = self.routes(root)
            result, manifest = task_result(task)
            assert manifest is not None
            item = cycle_item(task, "fixture", 1, result, manifest)
            marker = active_path(task, item["assignment"])
            marker.parent.mkdir()
            original_manifest = (task / "task.json").read_bytes()
            initial_marker = {"version": 1, "worker_pid": os.getpid(), "runner_pgid": None}
            marker.write_text(json.dumps(initial_marker))
            arguments = {"task_dir": "work/demo", "revision": "fixture", "assignment": item["assignment"],
                         "reason": "interrupted fixture", "attempt": 1}
            blocked, = self.run_server(root, [tool_call(1, "sdlc_cycle_recover", arguments)], routes)
            self.assertTrue(blocked["result"]["isError"])
            self.assertEqual(json.loads(marker.read_text()), initial_marker)
            self.assertFalse((task / ".sdlc-cycle").exists())
            # The subprocess only exits; never run the configured route.
            stopped = subprocess.Popen([sys.executable, "-c", "pass"])
            stopped.wait(timeout=5)
            marker.write_text(json.dumps(initial_marker | {"worker_pid": stopped.pid}))
            recovered, = self.run_server(root, [tool_call(1, "sdlc_cycle_recover", arguments)], routes)
            receipt_path = Path(recovered["result"]["structuredContent"]["data"]["path"])
            receipt = json.loads(receipt_path.read_text())
            self.assertEqual((receipt["exit_code"], receipt["report"]), (125, "interrupted fixture"))
            self.assertFalse(marker.exists())
            self.assertFalse((root / "unexpected-runner").exists())
            self.assertEqual((task / "task.json").read_bytes(), original_manifest)
            self.assertEqual(cycle_item(task, "fixture", 1, result, manifest)["action"], "owner")
