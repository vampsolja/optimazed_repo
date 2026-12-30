import argparse
import http.client
import json
import os
import sys
import tempfile
import threading
import time
import unittest
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sdlc.adapters.opencode import provider_endpoint, run, start_gateway
from sdlc.core.workspace import Workspace, workspace_paths


class ManagedOpenCodeTests(unittest.TestCase):
    def test_workspace_ignores_hard_links_inside_protected_git(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            project = root / "project"
            task = project / "work" / "test"
            task.mkdir(parents=True)
            (task / "task.json").write_text("policy")
            objects = project / ".git" / "objects"
            objects.mkdir(parents=True)
            outside = root / "object"
            outside.write_text("object")
            os.link(outside, objects / "object")
            launch = root / "launch"
            launch.mkdir()
            workspace = Workspace(launch, project, task, root / "plugin", (project,), time.monotonic() + 10)
            try:
                with patch.object(workspace, "run", return_value={"exit_code": 0}):
                    result = workspace.execute({"operation": "shell", "command": "true"})
                self.assertEqual(result["exit_code"], 0)
            finally:
                workspace.close()

    def test_workspace_rejects_existing_and_new_hard_links(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            project = root / "project"
            task = project / "work" / "test"
            task.mkdir(parents=True)
            (task / "task.json").write_text("policy")
            outside = project / "outside"
            outside.write_text("protected")
            launch = root / "launch"
            launch.mkdir()
            alias = task / "alias"
            os.link(outside, alias)
            with self.assertRaisesRegex(ValueError, "hard link"):
                Workspace(launch, project, task, root / "plugin", (task,), time.monotonic() + 10)
            alias.unlink()
            workspace = Workspace(launch, project, task, root / "plugin", (task,), time.monotonic() + 10)
            try:
                os.link(outside, alias)
                with self.assertRaisesRegex(ValueError, "hard link"):
                    workspace.execute({"operation": "shell", "command": "cat alias"})
                self.assertEqual(outside.read_text(), "protected")
            finally:
                workspace.close()

    def test_managed_launch_uses_scoped_permissions_and_the_current_python(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            task = root / "work" / "test"
            task.mkdir(parents=True)
            (task / "task.json").write_text("{}")
            plugin = root / "plugin"
            plugin.mkdir()
            (plugin / "package.json").touch()
            (plugin / "index.js").touch()
            args = argparse.Namespace(
                endpoint="http://127.0.0.1:8000/v1", plugin=str(plugin), model="fixture",
                approve_tools=False, prompt="Inspect the assigned task.",
            )
            manifest = {"id": "test", "autonomy": {
                "filesystem_scope": ["task workspace"], "network_access": "disabled",
                "level": "approve", "max_runtime_minutes": 1, "max_steps": 4, "max_retries": 0,
            }}
            real_is_file = Path.is_file

            def is_file(path):
                return path == Path("/usr/bin/sandbox-exec") or real_is_file(path)

            def fake_process(command, **kwargs):
                cwd = kwargs["cwd"]
                config = json.loads((cwd / "opencode.json").read_text())
                options = config["plugins"][0]["options"]
                launcher = Path(options["executable"])
                self.assertIn(sys.executable, launcher.read_text())
                if "run" in command:
                    self.assertIn(f"Task directory: {task}", command[-1])
                self.assertEqual(options["task"], "test")
                self.assertEqual(config["agents"]["build"]["steps"], 4)
                allowed = {entry["action"] for entry in config["permissions"] if entry["effect"] == "allow"}
                self.assertEqual({"sdlc_edit", "sdlc_shell"} <= allowed, args.approve_tools)
                self.assertEqual("read" in allowed, not args.approve_tools)
                self.assertNotIn("SDLC_PROVIDER_API_KEY", kwargs["env"])
                self.assertIn("(deny network-outbound)", (cwd / "network.sb").read_text())
                process = MagicMock()
                process.__enter__.return_value = process
                process.poll.return_value = 0 if "run" in command else None
                process.wait.return_value = 0
                return process

            with (
                patch("sdlc.adapters.opencode.sys.platform", "darwin"),
                patch.object(Path, "is_file", is_file),
                patch("sdlc.adapters.opencode.shutil.which", return_value="/fixture/opencode"),
                patch("sdlc.adapters.opencode.subprocess.Popen", side_effect=fake_process),
                patch("sdlc.adapters.opencode.socket.create_connection", return_value=MagicMock()),
                patch("sdlc.adapters.opencode.start_gateway", return_value=MagicMock(server_port=8888)),
                patch("sdlc.adapters.opencode.os.killpg"),
            ):
                self.assertEqual(run(task, manifest, args, read_only=True), 0)
                args.approve_tools = True
                self.assertEqual(run(task, manifest, args), 0)

    @unittest.skipUnless(sys.platform == "darwin", "requires the macOS sandbox")
    def test_workspace_edit_and_shell_cannot_escape_scope(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            project = root / "project"
            task = project / "work" / "test"
            task.mkdir(parents=True)
            launch = root / "launch"
            launch.mkdir()
            manifest = task / "task.json"
            manifest.write_text("policy", encoding="utf-8")
            outside = project / "outside.txt"
            outside.write_text("protected", encoding="utf-8")
            (task / "escape").symlink_to(outside)
            scopes = workspace_paths(project, task, {"filesystem_scope": ["task workspace"]})
            workspace = Workspace(
                launch, project, task, root / "plugin", scopes, time.monotonic() + 10,
                protected_dirs=(".opencode",), protected_files=("opencode.json", "opencode.jsonc"),
            )
            try:
                written = workspace.execute({"operation": "edit", "path": "work/test/ok.txt", "text": "fixed\n"})
                self.assertEqual(written["exit_code"], 0, written)
                result = workspace.execute({
                    "operation": "shell",
                    "command": (
                        "grep fixed ok.txt && ! cat escape && ! (echo bad > escape) "
                        "&& ! (echo bad > task.json) && ! mkdir .sdlc-cycle"
                    ),
                })
                self.assertEqual(result["exit_code"], 0, result)
                self.assertEqual(result["output"].count("Operation not permitted"), 4)
                self.assertEqual(outside.read_text(encoding="utf-8"), "protected")
                self.assertEqual(manifest.read_text(encoding="utf-8"), "policy")
                with self.assertRaisesRegex(ValueError, "outside filesystem_scope"):
                    workspace.execute({"operation": "edit", "path": "work/test/escape", "text": "bad"})
            finally:
                workspace.close()

    def test_network_policy_rejects_remote_disabled_and_wrong_origin(self):
        for mode, endpoint in (
            ("disabled", "https://provider.invalid/v1"),
            ("allowlisted", "https://provider.invalid:444/v1"),
            ("required", "http://provider.invalid/v1"),
            ("required", "https://user@provider.invalid/v1"),
        ):
            with self.subTest(mode=mode, endpoint=endpoint), self.assertRaises(ValueError):
                provider_endpoint(endpoint, {"network_access": mode, "network_allowlist": ["https://provider.invalid"]})

    def test_provider_endpoint_rejects_invalid_explicit_ports_before_launch(self):
        policy = {"network_access": "disabled"}
        for port in ("", "bad", "0", "65536"):
            with self.subTest(port=port), self.assertRaisesRegex(ValueError, "provider port"):
                provider_endpoint(f"http://127.0.0.1:{port}/v1", policy)
        self.assertEqual(provider_endpoint("http://127.0.0.1:65535/v1", policy).port, 65535)
        self.assertIsNone(provider_endpoint("http://127.0.0.1/v1", policy).port)

    def test_gateway_refuses_tool_batches_before_the_harness_receives_them(self):
        calls = []

        class Completion(BaseHTTPRequestHandler):
            def log_message(self, _format, *_args):
                pass

            def do_POST(self):
                request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                calls.append(request["messages"])
                count = int(request["messages"][0]["content"])
                parts = [
                    {"choices": [{"index": 0, "delta": {"tool_calls": [{"index": i}]}}]}
                    for i in range(count)
                ]
                body = b"".join(b"data: " + json.dumps(part).encode() + b"\n\n" for part in parts)
                body += b"data: [DONE]\n\n"
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        with ThreadingHTTPServer(("127.0.0.1", 0), Completion) as upstream:
            worker = threading.Thread(target=upstream.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
            worker.start()
            endpoint = provider_endpoint(f"http://127.0.0.1:{upstream.server_port}/v1", {"network_access": "disabled"})
            gateway = start_gateway(endpoint, "upstream-model", 0, time.monotonic() + 10, "trusted", budgets=(2, 2))
            try:
                for requested, expected in ((1, 200), (2, 400), (0, 400)):
                    with closing(http.client.HTTPConnection("127.0.0.1", gateway.server_port, timeout=2)) as conn:
                        conn.request(
                            "POST", "/v1/chat/completions",
                            json.dumps({"model": "managed", "messages": [{"content": str(requested)}]}),
                            {"Authorization": "Bearer trusted"},
                        )
                        response = conn.getresponse()
                        body = response.read()
                        self.assertEqual(response.status, expected, body)
                        if expected != 200:
                            self.assertNotIn(b"tool_calls", body)
                self.assertEqual(len(calls), 2)
            finally:
                gateway.shutdown()
                gateway.server_close()
                upstream.shutdown()
                worker.join(timeout=2)

    def test_gateway_rejects_completion_truncated_before_content_length(self):
        body = json.dumps({"choices": [{"index": 0, "message": {"content": "fixture"}}]}).encode()

        class Completion(BaseHTTPRequestHandler):
            def log_message(self, _format, *_args):
                pass

            def do_POST(self):
                request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                truncated = request["messages"] == ["truncated"]
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body) + (10 if truncated else 0)))
                self.end_headers()
                self.wfile.write(body)

        with ThreadingHTTPServer(("127.0.0.1", 0), Completion) as upstream:
            worker = threading.Thread(target=upstream.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
            worker.start()
            endpoint = provider_endpoint(f"http://127.0.0.1:{upstream.server_port}/v1", {"network_access": "disabled"})
            gateway = start_gateway(endpoint, "fixture", 0, time.monotonic() + 10, "trusted", budgets=(2, 2))
            try:
                for message, expected in (("complete", 200), ("truncated", 400)):
                    with closing(http.client.HTTPConnection("127.0.0.1", gateway.server_port, timeout=2)) as conn:
                        conn.request("POST", "/v1/chat/completions",
                                     json.dumps({"model": "managed", "messages": [message]}),
                                     {"Authorization": "Bearer trusted"})
                        response = conn.getresponse()
                        received = response.read()
                        self.assertEqual(response.status, expected, received)
                        if expected == 400:
                            self.assertIn(b"Incomplete managed completion", received)
                        else:
                            self.assertEqual(received, body)
            finally:
                gateway.shutdown()
                gateway.server_close()
                upstream.shutdown()
                worker.join(timeout=2)

    def test_gateway_enforces_retry_budget_even_for_changed_requests(self):
        calls = []

        class Unavailable(BaseHTTPRequestHandler):
            def log_message(self, _format, *_args):
                pass

            def do_POST(self):
                calls.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
                self.send_response(503)
                self.end_headers()

        with ThreadingHTTPServer(("127.0.0.1", 0), Unavailable) as upstream:
            worker = threading.Thread(target=upstream.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
            worker.start()
            endpoint = provider_endpoint(f"http://127.0.0.1:{upstream.server_port}/v1", {"network_access": "disabled"})
            try:
                for retries, expected in ((0, [400, 400, 400]), (1, [503, 400, 400])):
                    calls.clear()
                    gateway = start_gateway(endpoint, "upstream-model", retries, time.monotonic() + 10, "trusted")
                    try:
                        statuses = []
                        for index in ("untrusted", "a", "b", "c"):
                            conn = http.client.HTTPConnection("127.0.0.1", gateway.server_port, timeout=2)
                            try:
                                conn.request("POST", "/v1/chat/completions",
                                             json.dumps({"model": "managed", "messages": [index]}),
                                             {"Authorization": f"Bearer {'nobody' if index == 'untrusted' else 'trusted'}"})
                                response = conn.getresponse()
                                statuses.append(response.status)
                                response.read()
                            finally:
                                conn.close()
                        self.assertEqual(statuses, [401, *expected])
                        self.assertEqual([item["model"] for item in calls], ["upstream-model"] * (retries + 1))
                    finally:
                        gateway.shutdown()
                        gateway.server_close()
            finally:
                upstream.shutdown()
                worker.join()

    def test_gateway_recognizes_case_insensitive_event_stream_media_type(self):
        calls = []
        event = {"choices": [{"index": 0, "delta": {"content": "fixture"}}]}
        partial = b"data: " + json.dumps(event).encode() + b"\n\n"
        complete = partial + b"data: [DONE]\n\n"

        class Completion(BaseHTTPRequestHandler):
            def log_message(self, _format, *_args):
                pass

            def do_POST(self):
                request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                message = request["messages"][0]
                calls.append(message)
                body = complete if message == "complete" else partial
                self.send_response(200)
                self.send_header("Content-Type", "Text/Event-Stream; Charset=UTF-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        with ThreadingHTTPServer(("127.0.0.1", 0), Completion) as upstream:
            worker = threading.Thread(target=upstream.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
            worker.start()
            endpoint = provider_endpoint(f"http://127.0.0.1:{upstream.server_port}/v1", {"network_access": "disabled"})
            try:
                cases = (("budgeted completion", (2, 2), [("complete", 200, complete)]),
                         ("streamed retry", None, [("incomplete", 200, partial), ("next", 400, None)]))
                for label, budgets, messages in cases:
                    with self.subTest(mode=label):
                        calls.clear()
                        gateway = start_gateway(
                            endpoint, "fixture", 0, time.monotonic() + 10, "trusted", budgets=budgets,
                        )
                        try:
                            for message, expected, expected_body in messages:
                                client = http.client.HTTPConnection("127.0.0.1", gateway.server_port, timeout=2)
                                with closing(client) as conn:
                                    conn.request("POST", "/v1/chat/completions",
                                                 json.dumps({"model": "managed", "messages": [message]}),
                                                 {"Authorization": "Bearer trusted"})
                                    response = conn.getresponse()
                                    body = response.read()
                                    self.assertEqual(response.status, expected, body)
                                    if expected_body is not None:
                                        self.assertEqual(body, expected_body)
                            self.assertEqual(calls, [messages[0][0]])
                        finally:
                            gateway.shutdown()
                            gateway.server_close()
            finally:
                upstream.shutdown()
                worker.join(timeout=2)
