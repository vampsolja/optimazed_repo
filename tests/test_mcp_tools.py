import io
import json
import os
import shutil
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
                self.assertEqual(set(created["result"]["structuredContent"]["data"]),
                                 {"path", "schema_version", "files", "next"})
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
