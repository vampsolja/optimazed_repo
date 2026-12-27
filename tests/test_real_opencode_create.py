"""Opt-in test of real OpenCode task creation with loopback-only networking."""

import json
import os
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def write_group_guard(root):
    guard = root / "guard.py"
    guard.write_text("import pathlib, signal, subprocess, sys\n"
                     "child = subprocess.Popen(sys.argv[2:])\n"
                     "code = child.wait()\n"
                     "status = pathlib.Path(sys.argv[1]); status.with_suffix('.tmp').write_text(str(code)); "
                     "status.with_suffix('.tmp').replace(status)\n"
                     "while True: signal.pause()\n")
    return guard


def stop_owned_process(process):
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    process.wait(timeout=5)


@unittest.skipUnless(
    os.environ.get("SDLC_TEST_REAL_OPENCODE") == "1" and sys.platform == "darwin"
    and shutil.which("opencode") and Path("/usr/bin/sandbox-exec").is_file(),
    "opt in with SDLC_TEST_REAL_OPENCODE=1 on macOS with OpenCode installed",
)
class RealOpenCodeCreateTest(unittest.TestCase):
    def test_supervisor_stops_same_group_descendant_after_command_exits(self):
        with tempfile.TemporaryDirectory(prefix="sdlc-group-guard-") as directory:
            root = Path(directory)
            marker, late = root / "status", root / "late"
            guard = write_group_guard(root)
            child_code = ("import subprocess,sys; subprocess.Popen([sys.executable, '-c', "
                          + repr("import time; from pathlib import Path; time.sleep(2); Path("
                                 + repr(str(late)) + ").write_text('alive')") + "])")
            process = subprocess.Popen([sys.executable, str(guard), str(marker), sys.executable, "-c", child_code],
                                       start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            try:
                deadline = time.monotonic() + 5
                while not marker.exists() and time.monotonic() < deadline:
                    time.sleep(0.02)
                self.assertTrue(marker.exists(), "supervised command did not finish")
                self.assertEqual(marker.read_text(), "0")
            finally:
                stop_owned_process(process)
            time.sleep(2.2)
            self.assertFalse(late.exists(), "descendant survived group cleanup")

    def test_creation_and_gates_match_cli_and_mcp(self):
        issued = []
        paths = []

        class Provider(BaseHTTPRequestHandler):
            def log_message(self, _format, *_args):
                pass

            def do_POST(self):
                payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                paths.append(self.path)
                available = {item.get("function", {}).get("name") for item in payload.get("tools", [])}
                name = next((item for item in ("sdlc_init", "sdlc_status", "sdlc_check")
                             if item in available and item not in issued), None)
                base = {"id": "local-fixture", "object": "chat.completion.chunk", "created": 0,
                        "model": "fixture"}
                if name:
                    issued.append(name)
                    args = {"id": "conformance"}
                    if name == "sdlc_init":
                        args.update(title="Conformance", owner="owner", risk="low")
                    delta = {"role": "assistant", "tool_calls": [{"index": 0, "id": "call-" + name,
                             "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}]}
                    finish = "tool_calls"
                else:
                    delta, finish = {"role": "assistant", "content": "Local fixture complete."}, "stop"
                chunks = [base | {"choices": [{"index": 0, "delta": delta, "finish_reason": None}]},
                          base | {"choices": [{"index": 0, "delta": {}, "finish_reason": finish}]}]
                body = b"".join(b"data: " + json.dumps(chunk).encode() + b"\n\n" for chunk in chunks)
                body += b"data: [DONE]\n\n"
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        with tempfile.TemporaryDirectory(prefix="sdlc-opencode-create-") as directory:
            root = Path(directory).resolve()
            project = root / "project"
            project.mkdir()
            task = project / "work/conformance"
            launcher = root / "sdlc"
            launcher.write_text(f"#!{sys.executable}\nimport sys\nsys.path.insert(0, {str(ROOT / 'src')!r})\n"
                                "from sdlc import main\nraise SystemExit(main())\n")
            launcher.chmod(0o700)
            # Keep the process-group leader alive even if OpenCode exits before its descendants.
            # The test owns this Popen handle until cleanup; a PID from a file is never signalled.
            guard = write_group_guard(root)
            with ThreadingHTTPServer(("127.0.0.1", 0), Provider) as provider:
                thread = threading.Thread(target=provider.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
                thread.start()
                try:
                    with socket.socket() as sock:
                        sock.bind(("127.0.0.1", 0))
                        port = sock.getsockname()[1]
                    permissions = [{"action": "*", "resource": "*", "effect": "deny"}]
                    permissions += [{"action": action, "resource": resource, "effect": "allow"}
                                    for action in ("read", "edit")
                                    for resource in (str(task), f"{task}/**")]
                    permissions += [{"action": action, "resource": "*", "effect": "allow"}
                                    for action in ("sdlc_init", "sdlc_status", "sdlc_check")]
                    config = {"plugins": [{"package": str(ROOT / "plugins/opencode"),
                                           "options": {"project": str(project), "executable": str(launcher)}}],
                              "permissions": permissions, "agents": {"build": {"steps": 8}},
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
                                       f'(allow network-outbound (remote tcp "localhost:{provider.server_port}") '
                                       f'(remote tcp "localhost:{port}"))\n')
                    env = {"HOME": str(root), "PATH": os.environ.get("PATH", os.defpath),
                           "OPENCODE_PASSWORD": secrets.token_urlsafe(32), "TMPDIR": str(root)}
                    for key in ("CONFIG", "DATA", "CACHE", "STATE"):
                        env[f"XDG_{key}_HOME"] = str(root / key.lower())
                    launch = ["/usr/bin/sandbox-exec", "-f", str(profile), shutil.which("opencode")]
                    server_status = root / "server.status"
                    server = subprocess.Popen([sys.executable, str(guard), str(server_status), *launch, "serve",
                                               "--hostname", "127.0.0.1", "--port", str(port)], cwd=root, env=env,
                                              start_new_session=True, stdout=subprocess.DEVNULL,
                                              stderr=subprocess.DEVNULL)
                    try:
                        deadline = time.monotonic() + 20
                        while time.monotonic() < deadline:
                            if server.poll() is not None or server_status.exists():
                                self.fail("OpenCode service exited before startup")
                            try:
                                with socket.create_connection(("127.0.0.1", port), timeout=0.1):
                                    break
                            except OSError:
                                time.sleep(0.05)
                        else:
                            self.fail("OpenCode service did not start")
                        client_status, output_path, error_path = (root / "client.status", root / "client.out",
                                                                  root / "client.err")
                        with output_path.open("w") as out, error_path.open("w") as err:
                            client = subprocess.Popen([sys.executable, str(guard), str(client_status), *launch,
                                "run", "--server", f"http://127.0.0.1:{port}", "--archived", "--format", "json",
                                "--agent", "build", "-m", "sdlc/managed", "--", "Create and check the task."],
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
            self.assertEqual(issued, ["sdlc_init", "sdlc_status", "sdlc_check"])
            self.assertTrue(paths and all(path == "/v1/chat/completions" for path in paths))
            events = [json.loads(line) for line in stdout.splitlines()]
            tools = {event["part"]["tool"]: event["part"]["state"] for event in events
                     if event.get("type") == "tool_use"}
            for name, code in (("sdlc_init", 0), ("sdlc_status", 3), ("sdlc_check", 1)):
                self.assertEqual(tools[name]["status"], "completed")
                self.assertIn(f"Exit code: {code}", tools[name]["output"])
            cli_task = project / "cli/conformance"
            subprocess.run([str(launcher), "init", "conformance", "--title", "Conformance", "--owner", "owner",
                            "--risk", "low", "--output", str(cli_task)], cwd=project, check=True,
                           capture_output=True, text=True)
            request = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
                "name": "sdlc_task_create", "arguments": {"work_dir": "mcp", "id": "conformance",
                    "title": "Conformance", "owner": "owner", "risk": "low"}}}
            mcp = subprocess.run([sys.executable, "-m", "sdlc.mcp.server"], cwd=project,
                                 env={**env, "PYTHONPATH": str(ROOT / "src")}, input=json.dumps(request) + "\n",
                                 capture_output=True, text=True, check=True)
            self.assertFalse(json.loads(mcp.stdout)["result"].get("isError", False))
            contracts = [json.loads((path / "task.json").read_text())
                         for path in (task, cli_task, project / "mcp/conformance")]
            self.assertEqual(contracts[0], contracts[1])
            self.assertEqual(contracts[0], contracts[2])
            self.assertIn("Open gates: " + ", ".join(contracts[0]["gates"]), tools["sdlc_check"]["output"])
