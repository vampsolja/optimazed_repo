import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from sdlc.core.check import task_result
from sdlc.mcp.server import serve
from sdlc.mcp.tools import tool_definitions


class McpToolsTests(unittest.TestCase):
    def test_deeply_nested_task_manifest_returns_error_and_server_continues(self):
        source = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            task = Path(directory) / "work" / "bad"
            task.mkdir(parents=True)
            (task / "task.json").write_text('{"bad":' + '[' * 10000 + '0' + ']' * 10000 + '}')
            requests = [{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
                "name": "sdlc_status", "arguments": {"task_dir": "work/bad"}}},
                {"jsonrpc": "2.0", "id": 2, "method": "ping"}]
            result = subprocess.run(
                [sys.executable, "-m", "sdlc.mcp.server"], cwd=directory,
                env={**os.environ, "PYTHONPATH": str(source / "src")},
                input="".join(json.dumps(request) + "\n" for request in requests),
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            responses = [json.loads(line) for line in result.stdout.splitlines()]
            self.assertEqual([response["id"] for response in responses], [1, 2])
            self.assertTrue(responses[0]["result"]["isError"])
            self.assertEqual(responses[1]["result"], {})

    def test_unknown_home_returns_error_and_server_continues(self):
        requests = [{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
            "name": "sdlc_status", "arguments": {"task_dir": "~sdlc-no-such-user-928451/task"}}},
            {"jsonrpc": "2.0", "id": 2, "method": "ping"}]
        output = io.BytesIO()
        serve(io.BytesIO(b"".join(json.dumps(request).encode() + b"\n" for request in requests)),
              output, tool_definitions())
        responses = [json.loads(line) for line in output.getvalue().splitlines()]
        self.assertTrue(responses[0]["result"]["isError"])
        self.assertEqual(responses[1]["result"], {})

    def test_invalid_gates_keep_result_shape_for_cli_and_mcp(self):
        from sdlc.mcp.tools import call_tool

        source = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory).resolve()
            task = project / "work/sdlc-demo"
            shutil.copytree(source / "examples/sdlc-demo", task)
            manifest = json.loads((task / "task.json").read_text())
            manifest["gates"] = []
            (task / "task.json").write_text(json.dumps(manifest))
            old = Path.cwd()
            try:
                os.chdir(project)
                for command in ("status", "check"):
                    result = subprocess.run([sys.executable, "-m", "sdlc", command, str(task), "--json"],
                                            cwd=project, env={**os.environ, "PYTHONPATH": str(source / "src")},
                                            capture_output=True, text=True, check=False)
                    self.assertEqual(result.returncode, 1)
                    cli_result = json.loads(result.stdout)
                    mcp_result = call_tool(f"sdlc_{command}", {"task_dir": str(task)})["data"]
                    if command == "check":
                        cli_result, = cli_result
                        mcp_result, = mcp_result
                    self.assertTrue(cli_result["errors"])
                    self.assertEqual(cli_result["gate_decisions"], {})
                    self.assertEqual(cli_result, mcp_result)
            finally:
                os.chdir(old)

    def test_surrogate_gate_text_keeps_cli_and_mcp_json_readable(self):
        from sdlc.mcp.tools import call_tool

        source = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory).resolve()
            task = project / "work/sdlc-demo"
            shutil.copytree(source / "examples/sdlc-demo", task)
            manifest_path = task / "task.json"
            manifest = json.loads(manifest_path.read_text())
            manifest["gates"]["intake"]["reason"] = "\ud800"
            manifest_path.write_text(json.dumps(manifest))
            old = Path.cwd()
            try:
                os.chdir(project)
                for command in ("status", "check"):
                    with self.subTest(command=command):
                        result = subprocess.run([sys.executable, "-m", "sdlc", command, str(task), "--json"],
                                                cwd=project, env={**os.environ, "PYTHONPATH": str(source / "src")},
                                                capture_output=True, text=True, check=False)
                        self.assertNotIn("Traceback", result.stderr)
                        cli_result = json.loads(result.stdout)
                        mcp_result = call_tool(f"sdlc_{command}", {"task_dir": str(task)})["data"]
                        self.assertEqual(cli_result, mcp_result)
            finally:
                os.chdir(old)

    def test_nonfinite_gate_value_keeps_response_strict_json(self):
        source = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory).resolve()
            task = project / "work/sdlc-demo"
            shutil.copytree(source / "examples/sdlc-demo", task)
            manifest = json.loads((task / "task.json").read_text())
            manifest["gates"]["intake"]["status"] = float("inf")
            (task / "task.json").write_text(json.dumps(manifest).replace("Infinity", "1e999"))
            old = Path.cwd()
            try:
                os.chdir(project)
                request = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
                    "name": "sdlc_status", "arguments": {"task_dir": str(task)}}}
                output = io.BytesIO()
                serve(io.BytesIO(json.dumps(request).encode() + b"\n"), output, tool_definitions())
                def reject_constant(value):
                    raise ValueError(value)
                response = json.loads(output.getvalue(), parse_constant=reject_constant)
                self.assertTrue(response["result"]["structuredContent"]["data"]["errors"])
                self.assertEqual(response["result"]["structuredContent"]["data"]["gate_decisions"], {})
            finally:
                os.chdir(old)

    def test_symlink_cycle_returns_error_and_server_continues(self):
        with tempfile.TemporaryDirectory() as directory:
            old = Path.cwd()
            try:
                os.chdir(directory)
                Path("a").symlink_to("b")
                Path("b").symlink_to("a")
                requests = [{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
                    "name": "sdlc_status", "arguments": {"task_dir": "a/x"}}},
                    {"jsonrpc": "2.0", "id": 2, "method": "ping"}]
                output = io.BytesIO()
                serve(io.BytesIO(b"".join(json.dumps(request).encode() + b"\n" for request in requests)),
                      output, tool_definitions())
                responses = [json.loads(line) for line in output.getvalue().splitlines()]
                self.assertTrue(responses[0]["result"]["isError"])
                self.assertEqual(responses[1]["result"], {})
            finally:
                os.chdir(old)

    def test_scoped_cli_and_mcp_reject_locked_task(self):
        from sdlc.mcp.tools import call_tool

        source = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory).resolve()
            task = project / "work/sdlc-demo"
            shutil.copytree(source / "examples/sdlc-demo", task)
            (task / ".gate.lock").mkdir()
            old = Path.cwd()
            try:
                os.chdir(project)
                for command in ("status", "check"):
                    with self.subTest(command=command):
                        with self.assertRaisesRegex(TimeoutError, "locked"):
                            call_tool(f"sdlc_{command}", {"task_dir": str(task)})
                        result = subprocess.run([sys.executable, "-m", "sdlc", command, str(task),
                                                 "--project-only", "--json"], cwd=project,
                                                env={**os.environ, "PYTHONPATH": str(source / "src")},
                                                capture_output=True, text=True, check=False)
                        self.assertEqual(result.returncode, 1)
                        self.assertIn("locked", result.stderr)
                        self.assertEqual(result.stdout, "")
                from sdlc.core.task import create_task

                create_task(project / "work/aaa", "aaa", "First", "owner", "low")
                result = subprocess.run([sys.executable, "-m", "sdlc", "check", "--all", "--project-only"],
                                        cwd=project, env={**os.environ, "PYTHONPATH": str(source / "src")},
                                        capture_output=True, text=True, check=False)
                self.assertEqual(result.returncode, 1)
                self.assertIn("locked", result.stderr)
                self.assertEqual(result.stdout, "")
            finally:
                os.chdir(old)

    def test_tools_use_core_and_refuse_escape_and_locked_tasks(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory).resolve()
            task = project / "work" / "sdlc-demo"
            shutil.copytree(Path(__file__).resolve().parents[1] / "examples" / "sdlc-demo", task)
            previous = Path.cwd()
            try:
                os.chdir(project)

                def call(name, arguments):
                    message = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                               "params": {"name": name, "arguments": arguments}}
                    output = io.BytesIO()
                    serve(io.BytesIO((json.dumps(message) + "\n").encode()), output, tool_definitions())
                    return json.loads(output.getvalue())

                status = call("sdlc_status", {"task_dir": "work/sdlc-demo"})["result"]["structuredContent"]
                self.assertEqual(status["data"], task_result(task)[0])
                with patch("sdlc.mcp.tools.acquire_task_lock", side_effect=PermissionError("read-only")):
                    readonly = call("sdlc_status", {"task_dir": "work/sdlc-demo"})
                    self.assertFalse(readonly["result"].get("isError", False))
                checked = call("sdlc_check", {"task_dir": "work/sdlc-demo"})["result"]["structuredContent"]
                self.assertEqual(checked["data"], [task_result(task)[0]])
                created = call("sdlc_task_create", {"work_dir": "work", "id": "new-task", "title": "New",
                                                    "owner": "owner", "risk": "low"})
                from sdlc.core.shapes import SHAPES

                created_data = created["result"]["structuredContent"]["data"]
                self.assertEqual(set(created_data), set(SHAPES["init"]))
                for key, expected_type in SHAPES["init"].items():
                    self.assertIsInstance(created_data[key], expected_type)
                escape = call("sdlc_status", {"task_dir": ".."})
                self.assertTrue(escape["result"]["isError"])
                (project / "outside-link").symlink_to(project.parent)
                escape = call("sdlc_status", {"task_dir": "outside-link/anything"})
                self.assertTrue(escape["result"]["isError"])
                pending = call("sdlc_check", {"task_dir": "work/new-task"})
                self.assertFalse(pending["result"]["structuredContent"]["data"][0]["ready"])
                (task / ".gate.lock").mkdir()
                with patch("sdlc.core.evidence.GATE_LOCK_TIMEOUT_SECONDS", 0):
                    locked = call("sdlc_check", {"task_dir": "work/sdlc-demo"})
                self.assertTrue(locked["result"]["isError"])
                (task / ".gate.lock").rmdir()
                evidence = call("sdlc_evidence_record", {"task_dir": "work/sdlc-demo", "label": "test",
                                                          "revision": "rev", "command": "tests", "exit_code": 0})
                self.assertTrue(Path(evidence["result"]["structuredContent"]["data"]["path"]).is_file())
                record = Path(evidence["result"]["structuredContent"]["data"]["path"])
                self.assertEqual(json.loads(record.read_text())["source"], "caller-reported")
                from contextlib import redirect_stdout

                from sdlc.cli import main

                output = io.StringIO()
                with redirect_stdout(output):
                    self.assertEqual(main(["review-packet", str(task), "--revision", "rev"]), 0)
                self.assertEqual(json.loads(output.getvalue())["tests"][0]["source"], "caller-reported")
                invalid = call("sdlc_evidence_record", {"task_dir": "work/sdlc-demo", "label": "test",
                                                         "revision": "rev", "command": "tests", "exit_code": -1})
                self.assertTrue(invalid["result"]["isError"])
            finally:
                os.chdir(previous)
