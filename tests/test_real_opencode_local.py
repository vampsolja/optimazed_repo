"""Opt-in macOS smoke test of OpenCode with an isolated loopback provider."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from sdlc.core.task import create_task

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(
    os.environ.get("SDLC_TEST_REAL_OPENCODE") == "1" and sys.platform == "darwin"
    and shutil.which("opencode") and Path("/usr/bin/sandbox-exec").is_file(),
    "opt in with SDLC_TEST_REAL_OPENCODE=1 on macOS with OpenCode installed",
)
class RealOpenCodeLocalTest(unittest.TestCase):
    def test_status_and_check_with_loopback_fixture(self):
        self.check_loopback_fixture(source=False)

    def test_source_module_status_and_check_with_loopback_fixture(self):
        self.check_loopback_fixture(source=True)

    def check_loopback_fixture(self, *, source: bool):
        issued = []
        paths = []

        class Provider(BaseHTTPRequestHandler):
            def log_message(self, _format, *_args):
                pass

            def do_POST(self):
                payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                paths.append(self.path)
                available = {tool.get("function", {}).get("name") for tool in payload.get("tools", [])}
                name = next((item for item in ("sdlc_status", "sdlc_check")
                             if item in available and item not in issued), None)
                base = {"id": "chatcmpl-fixture", "object": "chat.completion.chunk", "created": 0,
                        "model": "fixture"}
                if name:
                    issued.append(name)
                    delta = {"role": "assistant", "tool_calls": [{"index": 0, "id": f"call-{name}",
                             "type": "function", "function": {"name": name, "arguments": '{"id":"demo"}'}}]}
                    finish = "tool_calls"
                else:
                    delta = {"role": "assistant", "content": "Local fixture complete."}
                    finish = "stop"
                chunks = [base | {"choices": [{"index": 0, "delta": delta, "finish_reason": None}]},
                          base | {"choices": [{"index": 0, "delta": {}, "finish_reason": finish}]}]
                body = b"".join(b"data: " + json.dumps(chunk).encode() + b"\n\n" for chunk in chunks)
                body += b"data: [DONE]\n\n"
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        with tempfile.TemporaryDirectory(prefix="sdlc-real-opencode-") as directory:
            root = Path(directory).resolve()
            project = root / "project"
            task = project / "work/demo"
            create_task(task, "demo", "Local fixture", "test", "low")
            manifest = json.loads((task / "task.json").read_text())
            self.assertEqual(manifest["autonomy"]["network_access"], "disabled")
            manifest["autonomy"]["max_runtime_minutes"] = 1
            (task / "task.json").write_text(json.dumps(manifest))
            launcher = root / "sdlc"
            launcher.write_text(f"#!{sys.executable}\nimport sys\nsys.path.insert(0, {str(ROOT / 'src')!r})\n"
                                "from sdlc import main\nraise SystemExit(main())\n")
            launcher.chmod(0o700)
            with ThreadingHTTPServer(("127.0.0.1", 0), Provider) as provider:
                thread = threading.Thread(target=provider.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
                thread.start()
                try:
                    env = {"PATH": os.environ.get("PATH", os.defpath), "HOME": str(root), "LANG": "C.UTF-8"}
                    entry = [sys.executable, "-m", "sdlc"] if source else [str(launcher)]
                    if source:
                        env["PYTHONPATH"] = str(ROOT / "src")
                    result = subprocess.run([*entry, "run-opencode", str(task), "--plugin",
                                             str(ROOT / "plugins/opencode"), "--endpoint",
                                             f"http://127.0.0.1:{provider.server_port}/v1", "--model", "fixture",
                                             "--prompt", "Check the task status and gates."],
                                            cwd=project, env=env, capture_output=True, text=True, check=False)
                finally:
                    provider.shutdown()
                    thread.join(timeout=5)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(issued, ["sdlc_status", "sdlc_check"])
            self.assertTrue(paths and all(path == "/v1/chat/completions" for path in paths))
            events = [json.loads(line) for line in result.stdout.splitlines()]
            tools = {event["part"]["tool"]: event["part"]["state"] for event in events
                     if event.get("type") == "tool_use"}
            self.assertEqual(tools["sdlc_status"]["status"], "completed")
            self.assertIn("Exit code: 3", tools["sdlc_status"]["output"])
            self.assertIn("intake         pending", tools["sdlc_status"]["output"])
            self.assertEqual(tools["sdlc_check"]["status"], "completed")
            self.assertIn("Exit code: 1", tools["sdlc_check"]["output"])
            cli = subprocess.run([str(launcher), "status", str(task), "--json"], cwd=project,
                                 capture_output=True, text=True, check=False)
            self.assertEqual(cli.returncode, 3)
            cli_status = json.loads(cli.stdout)
            request = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
                "name": "sdlc_status", "arguments": {"task_dir": str(task)}}}
            mcp_env = {**env, "PYTHONPATH": str(ROOT / "src")}
            mcp = subprocess.run([sys.executable, "-m", "sdlc.mcp.server"], cwd=project, env=mcp_env,
                                 input=json.dumps(request) + "\n", capture_output=True, text=True, check=True)
            mcp_status = json.loads(mcp.stdout)["result"]["structuredContent"]["data"]
            self.assertEqual(cli_status, mcp_status)
            for gate, state in cli_status["gates"].items():
                self.assertIn(f"{gate:<14} {state}", tools["sdlc_status"]["output"])
            self.assertIn("Open gates: " + ", ".join(cli_status["open_gates"]),
                          tools["sdlc_check"]["output"])
