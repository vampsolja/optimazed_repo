"""Opt-in real OpenCode execution and evidence parity with CLI and MCP."""

import json
import os
import secrets
import shlex
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from test_real_opencode_create import ROOT, stop_owned_process, write_group_guard

from sdlc.core.task import create_task


@unittest.skipUnless(
    os.environ.get("SDLC_TEST_REAL_OPENCODE") == "1" and sys.platform == "darwin"
    and shutil.which("opencode") and Path("/usr/bin/sandbox-exec").is_file(),
    "opt in with SDLC_TEST_REAL_OPENCODE=1 on macOS with OpenCode installed",
)
class RealOpenCodeEvidenceTest(unittest.TestCase):
    def test_executes_shared_command_and_matches_cli_and_mcp_records(self):
        issued = []
        paths = []

        class Provider(BaseHTTPRequestHandler):
            def log_message(self, _format, *_args):
                pass

            def do_POST(self):
                payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                paths.append(self.path)
                available = {item.get("function", {}).get("name") for item in payload.get("tools", [])}
                name = next((item for item in ("bash", "shell") if item in available and not issued), None)
                base = {"id": "local-fixture", "object": "chat.completion.chunk", "created": 0,
                        "model": "fixture"}
                if name:
                    issued.append(name)
                    delta = {"role": "assistant", "tool_calls": [{"index": 0, "id": "call-evidence",
                             "type": "function", "function": {"name": name,
                             "arguments": json.dumps(arguments)}}]}
                    finish = "tool_calls"
                else:
                    delta = {"role": "assistant", "content": "Evidence recorded."}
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

        with tempfile.TemporaryDirectory(prefix="sdlc-real-opencode-evidence-") as directory:
            root = Path(directory).resolve()
            task = root / "work/conformance"
            create_task(task, "conformance", "Shared task", "test", "low")
            launcher = root / "sdlc"
            launcher.write_text(f"#!{sys.executable}\nimport sys\nsys.path.insert(0, {str(ROOT / 'src')!r})\n"
                                "from sdlc import main\nraise SystemExit(main())\n")
            launcher.chmod(0o700)
            command = [sys.executable, "-c", "from pathlib import Path; Path('smoke-ran').write_text('yes')"]
            arguments = {"command": shlex.join([str(launcher), "evidence", "test", "--json", "--label", "smoke",
                                                "--revision", "rev", "work/conformance", "--", *command]),
                         "description": "Run and record the shared smoke test"}
            guard = write_group_guard(root)
            with HTTPServer(("127.0.0.1", 0), Provider) as provider:
                thread = threading.Thread(target=provider.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
                thread.start()
                try:
                    permissions = [{"action": "*", "resource": "*", "effect": "deny"},
                                   {"action": "bash", "resource": "*", "effect": "allow"},
                                   {"action": "shell", "resource": "*", "effect": "allow"}]
                    config = {"plugins": [{"package": str(ROOT / "plugins/opencode"),
                                           "options": {"project": str(root), "executable": str(launcher)}}],
                              "permissions": permissions, "agents": {"build": {"steps": 4}},
                              "providers": {"sdlc": {"name": "Local fixture",
                                "package": "@opencode/ai/providers/openai-compatible",
                                "settings": {"baseURL": f"http://127.0.0.1:{provider.server_port}/v1",
                                             "apiKey": "local-fixture"},
                                "models": {"managed": {"name": "Fixture", "capabilities": {"tools": True}}}}}}
                    (root / "opencode.json").write_text(json.dumps(config))
                    profile = root / "policy.sb"
                    profile.write_text('(version 1)\n(allow default)\n(deny file-write*)\n'
                                       f'(allow file-write* (subpath {json.dumps(str(root))}))\n'
                                       '(deny network-outbound)\n'
                                       f'(allow network-outbound (remote tcp "localhost:{provider.server_port}"))\n')
                    env = {"HOME": str(root), "PATH": os.environ.get("PATH", os.defpath),
                           "OPENCODE_PASSWORD": secrets.token_urlsafe(32), "TMPDIR": str(root)}
                    for key in ("CONFIG", "DATA", "CACHE", "STATE"):
                        env[f"XDG_{key}_HOME"] = str(root / key.lower())
                    launch = ["/usr/bin/sandbox-exec", "-f", str(profile), shutil.which("opencode")]
                    server_status = root / "server.status"
                    output_path, error_path = root / "server.out", root / "server.err"
                    with output_path.open("w") as out, error_path.open("w") as err:
                        server = subprocess.Popen([sys.executable, str(guard), str(server_status), *launch, "serve",
                                                   "--hostname", "127.0.0.1", "--port", "0"], cwd=root, env=env,
                                                  start_new_session=True, stdout=out, stderr=err)
                    try:
                        port = None
                        deadline = time.monotonic() + 20
                        while time.monotonic() < deadline:
                            if server.poll() is not None or server_status.exists():
                                self.fail("OpenCode service exited before startup")
                            for line in output_path.read_text().splitlines():
                                if line.startswith("server listening on http://127.0.0.1:"):
                                    port = int(line.rsplit(":", 1)[1])
                            if port is not None:
                                break
                            time.sleep(0.05)
                        if port is None:
                            self.fail("OpenCode service did not start")
                        client_status = root / "client.status"
                        launch[-2] = str(root / "client-policy.sb")
                        (root / "client-policy.sb").write_text(
                            profile.read_text().rstrip() +
                            f'(allow network-outbound (remote tcp "localhost:{port}"))\n')
                        output_path, error_path = root / "client.out", root / "client.err"
                        with output_path.open("w") as out, error_path.open("w") as err:
                            client = subprocess.Popen([sys.executable, str(guard), str(client_status), *launch,
                                "run", "--server", f"http://127.0.0.1:{port}", "--archived", "--format", "json",
                                "--agent", "build", "-m", "sdlc/managed", "--", arguments["command"]],
                                cwd=root, env=env, start_new_session=True, stdout=out, stderr=err)
                            try:
                                deadline = time.monotonic() + 45
                                while not client_status.exists() and time.monotonic() < deadline:
                                    if client.poll() is not None:
                                        self.fail("OpenCode client supervisor exited unexpectedly")
                                    time.sleep(0.05)
                                if not client_status.exists():
                                    self.fail("OpenCode client did not finish")
                                code = int(client_status.read_text())
                            finally:
                                stop_owned_process(client)
                        stdout, stderr = output_path.read_text(), error_path.read_text()
                        self.assertEqual(code, 0, stderr)
                    finally:
                        stop_owned_process(server)
                finally:
                    provider.shutdown()
                    thread.join(timeout=5)
            self.assertEqual(len(issued), 1, stdout[-8000:] + stderr[-8000:])
            self.assertTrue(paths and all(path == "/v1/chat/completions" for path in paths))
            events = [json.loads(line) for line in stdout.splitlines()]
            tools = {event["part"]["tool"]: event["part"]["state"] for event in events
                     if event.get("type") == "tool_use"}
            self.assertEqual(tools[issued[0]]["status"], "completed", tools[issued[0]])
            records = list(task.glob("test-evidence-*.json"))
            self.assertEqual(len(records), 1, stdout[-8000:] + stderr[-8000:])
            self.assertEqual((root / "smoke-ran").read_text(), "yes")
            actual = json.loads(records[0].read_text())

            expected_root = root / "expected"
            expected_task = expected_root / "work/conformance"
            create_task(expected_task, "conformance", "Shared task", "test", "low")
            cli = subprocess.run([str(launcher), "evidence", "test", "--json", "--label", "smoke", "--revision", "rev",
                                  str(expected_task), "--", *command], cwd=expected_root,
                                 capture_output=True, text=True, check=True)
            cli_record = json.loads(Path(json.loads(cli.stdout)["path"]).read_text())
            request = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
                "name": "sdlc_evidence_record", "arguments": {"task_dir": "work/conformance", "label": "smoke",
                    "revision": "rev", "command": shlex.join(command), "exit_code": 0}}}
            mcp = subprocess.run([sys.executable, "-m", "sdlc.mcp.server"], cwd=root,
                                 env={**env, "PYTHONPATH": str(ROOT / "src")}, input=json.dumps(request) + "\n",
                                 capture_output=True, text=True, check=True)
            mcp_record = json.loads(Path(json.loads(mcp.stdout)["result"]["structuredContent"]["data"]["path"]).read_text())
            common = ("kind", "label", "revision", "exit_code", "command_argv")
            mcp_common = {key: mcp_record[key] for key in common[:-1]} | {"command_argv": shlex.split(mcp_record["command"])}
            self.assertEqual({key: actual[key] for key in common}, {key: cli_record[key] for key in common})
            self.assertEqual({key: actual[key] for key in common}, mcp_common)
            self.assertEqual(set(actual), set(cli_record))
            self.assertIsInstance(actual["recorded_at"], str)
            self.assertNotIn("command", actual)
            self.assertNotIn("command_argv", mcp_record)
            actual_manifest = json.loads((task / "task.json").read_text())
            expected_manifest = json.loads((expected_task / "task.json").read_text())
            self.assertEqual(actual_manifest, expected_manifest)


if __name__ == "__main__":
    unittest.main()
