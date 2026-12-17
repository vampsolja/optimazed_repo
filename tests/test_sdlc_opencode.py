import http.client
import json
import sys
import tempfile
import threading
import time
import unittest
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from sdlc_opencode import provider_endpoint, start_gateway
from sdlc_workspace import Workspace, workspace_paths


class ManagedOpenCodeTests(unittest.TestCase):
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
            workspace = Workspace(launch, project, task, root / "plugin", scopes, time.monotonic() + 10)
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
