import contextlib
import http.client
import io
import json
import socketserver
import tempfile
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from sdlc import cli
from sdlc.adapters.technology_source import probe_source


class TechnologyProbeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        guard = patch("sdlc.adapters.technology_source.start_deadline_guard",
                      return_value=(MagicMock(), MagicMock(), threading.Event()))
        guard.start()
        self.addCleanup(guard.stop)
        self.task = Path(self.temp.name) / "demo"
        cli.create_task(self.task, "demo", "Demo", "owner", "low", today="2026-01-01")

    def call(self, url, *options):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            result = cli.main(["technology", "probe", str(self.task), url, *options])
        return result, out.getvalue(), err.getvalue()

    def allow(self):
        path = self.task / "task.json"
        manifest = json.loads(path.read_text())
        manifest["autonomy"]["network_access"] = "allowlisted"
        manifest["autonomy"]["network_allowlist"] = ["https://docs.example.invalid"]
        path.write_text(json.dumps(manifest))

    def watch(self, config):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            result = cli.main(["technology", "watch", str(config), "--root", self.temp.name])
        return result, out.getvalue(), err.getvalue()

    def inspect(self, url, *options):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            result = cli.main(["technology", "inspect", str(self.task), url, *options])
        return result, out.getvalue(), err.getvalue()

    @patch("sdlc.adapters.technology_source.http.client.HTTPSConnection")
    def test_policy_refuses_network_and_unlisted_or_sensitive_urls(self, connection):
        self.assertEqual(self.call("https://docs.example.invalid/a")[0], 1)
        self.allow()
        for url in ("http://docs.example.invalid/a", "https://other.invalid/a",
                    "https://user:pass@docs.example.invalid/a", "https://docs.example.invalid/a?token=secret",
                    "https://docs.example.invalid/a?", "https://docs.example.invalid/a#"):
            code, out, err = self.call(url)
            self.assertEqual(code, 1)
            self.assertNotIn("secret", out + err)
        connection.assert_not_called()

    @patch("sdlc.adapters.technology_source.http.client.HTTPSConnection")
    def test_success_reports_digest_without_persisting_content(self, connection):
        self.allow()
        response = MagicMock(status=200)
        response.length = 0
        response.read1.side_effect = [b"source content", b""]
        connection.return_value.getresponse.return_value = response
        code, out, _ = self.call("https://docs.example.invalid/a")
        data = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["bytes"], 14)
        self.assertNotIn("source content", out)
        self.assertFalse((self.task / "technology-research.json").exists())
        connection.return_value.request.assert_called_once_with("GET", "/a", headers={"Accept-Encoding": "identity"})
        connection.return_value.close.assert_called_once()
        response.read1.side_effect = [b"source content", b""]
        code, out, _ = self.call("https://docs.example.invalid/a", "--baseline", "0" * 64)
        self.assertEqual(code, 0)
        self.assertTrue(json.loads(out)["changed"])

    @patch("sdlc.adapters.technology_source.http.client.HTTPSConnection")
    def test_redirect_rate_limit_and_oversize_are_not_success(self, connection):
        self.allow()
        response = connection.return_value.getresponse.return_value
        for code, expected in ((206, "partial"), (302, "error"), (404, "error"), (429, "rate-limited"),
                               (401, "auth-failed")):
            response.status = code
            result, out, _ = self.call("https://docs.example.invalid/a")
            self.assertEqual(result, 1)
            self.assertEqual(json.loads(out)["status"], expected)
        response.status = 200
        response.read1.side_effect = [b"x" * (4 * 1024 * 1024 + 1)]
        result, out, _ = self.call("https://docs.example.invalid/a")
        self.assertEqual(result, 1)
        self.assertEqual(json.loads(out)["status"], "partial")

    @patch("sdlc.adapters.technology_source.http.client.HTTPSConnection")
    def test_truncated_and_timed_out_responses_do_not_report_success(self, connection):
        self.allow()
        response = connection.return_value.getresponse.return_value
        response.status = 200
        response.length = 10
        response.read1.side_effect = [b"short", b""]
        result, out, _ = self.call("https://docs.example.invalid/a")
        self.assertEqual(result, 1)
        self.assertEqual(json.loads(out)["status"], "partial")
        response.read1.side_effect = [b"12345", TimeoutError()]
        result, out, _ = self.call("https://docs.example.invalid/a")
        self.assertEqual(result, 1)
        self.assertEqual(json.loads(out)["status"], "timeout")
        self.assertEqual(json.loads(out)["bytes"], 5)
        response.read1.side_effect = OSError("untrusted failure details")
        result, out, _ = self.call("https://docs.example.invalid/a")
        self.assertEqual(result, 1)
        self.assertEqual(json.loads(out)["status"], "unreachable")
        self.assertNotIn("untrusted failure details", out)

    @patch("sdlc.adapters.technology_source.http.client.HTTPSConnection")
    def test_close_failure_still_closes_guard_and_never_reports_success(self, connection):
        self.allow()
        response = connection.return_value.getresponse.return_value
        response.status = 200
        response.length = 0
        response.read1.side_effect = [b"text", b""]
        connection.return_value.close.side_effect = OSError("fixture close error")
        guard = MagicMock()
        with patch("sdlc.adapters.technology_source.start_deadline_guard",
                   return_value=(guard, MagicMock(), threading.Event())):
            code, out, _ = self.call("https://docs.example.invalid/a")
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(out)["status"], "error")
        self.assertIsNone(json.loads(out)["sha256"])
        guard.close.assert_called_once()

    @patch("sdlc.adapters.technology_source.http.client.HTTPSConnection")
    def test_watch_preflights_every_source_before_any_network(self, connection):
        self.allow()
        config = Path(self.temp.name) / "watch.json"
        sources = [{"id": "one", "task": "demo", "url": "https://docs.example.invalid/a"},
                   {"id": "two", "task": "demo", "url": "https://other.invalid/private"}]
        config.write_text(json.dumps({"version": 1, "sources": sources}))
        result, out, err = self.watch(config)
        self.assertEqual(result, 1)
        self.assertNotIn("other.invalid", out + err)
        connection.assert_not_called()
        sources[1]["url"] = "https://docs.example.invalid/b"
        sources[1]["baseline"] = "0" * 64
        config.write_text(json.dumps({"version": 1, "sources": sources}))
        response = connection.return_value.getresponse.return_value
        response.status = 200
        response.length = 0
        response.read1.side_effect = [b"one", b"", b"two", b""]
        result, out, _ = self.watch(config)
        self.assertEqual(result, 0)
        data = json.loads(out)["sources"]
        self.assertEqual([item["id"] for item in data], ["one", "two"])
        self.assertIsNone(data[0]["changed"])
        self.assertTrue(data[1]["changed"])
        self.assertNotIn("docs.example.invalid", out)
        self.assertEqual(connection.call_count, 2)

    @patch("sdlc.adapters.technology_source.http.client.HTTPSConnection")
    def test_watch_rejects_duplicate_ids_and_symlink_config(self, connection):
        self.allow()
        config = Path(self.temp.name) / "watch.json"
        source = {"id": "one", "task": "demo", "url": "https://docs.example.invalid/a"}
        config.write_text(json.dumps({"version": 1, "sources": [source, source]}))
        self.assertEqual(self.watch(config)[0], 1)
        link = Path(self.temp.name) / "link.json"
        link.symlink_to(config)
        self.assertEqual(self.watch(link)[0], 1)
        connection.assert_not_called()

    @patch("sdlc.adapters.technology_source.http.client.HTTPSConnection")
    def test_watch_returns_failure_and_preserves_source_status(self, connection):
        self.allow()
        config = Path(self.temp.name) / "watch.json"
        source = {"id": "docs", "task": "demo", "url": "https://docs.example.invalid/a"}
        config.write_text(json.dumps({"version": 1, "sources": [source]}))
        connection.return_value.getresponse.return_value.status = 429
        result, out, _ = self.watch(config)
        self.assertEqual(result, 1)
        self.assertEqual(json.loads(out)["sources"][0]["status"], "rate-limited")

    @patch("sdlc.adapters.technology_source.http.client.HTTPSConnection")
    def test_inspect_exposes_only_bounded_explicitly_untrusted_text(self, connection):
        self.allow()
        response = connection.return_value.getresponse.return_value
        response.status = 200
        response.length = 0
        response.getheader.side_effect = lambda name, default="": "text/plain; charset=utf-8" if name == "Content-Type" else default
        response.read1.side_effect = [b"x" * 40000, b""]
        result, out, _ = self.inspect("https://docs.example.invalid/a")
        self.assertEqual(result, 0)
        data = json.loads(out)
        self.assertTrue(data["untrusted"])
        self.assertEqual(data["content_status"], "truncated")
        self.assertEqual(len(data["excerpt"]), 32768)
        self.assertEqual(data["bytes"], 40000)
        self.assertFalse((self.task / "technology-research.json").exists())

    @patch("sdlc.adapters.technology_source.http.client.HTTPSConnection")
    def test_inspect_rejects_unsupported_and_failed_content(self, connection):
        self.assertEqual(self.inspect("https://docs.example.invalid/a")[0], 1)
        connection.assert_not_called()
        self.allow()
        response = connection.return_value.getresponse.return_value
        response.status = 200
        response.length = 0
        response.getheader.side_effect = lambda name, default="": "application/pdf" if name == "Content-Type" else default
        response.read1.side_effect = [b"binary", b""]
        result, out, _ = self.inspect("https://docs.example.invalid/a")
        self.assertEqual(result, 1)
        self.assertEqual(json.loads(out)["content_status"], "unsupported")
        self.assertIsNone(json.loads(out)["excerpt"])
        response.status = 429
        result, out, _ = self.inspect("https://docs.example.invalid/a")
        self.assertEqual(result, 1)
        self.assertEqual(json.loads(out)["content_status"], "unavailable")

    @patch("sdlc.adapters.technology_source.http.client.HTTPSConnection")
    def test_inspect_handles_truncated_utf8_and_rejects_invalid_encoding(self, connection):
        self.allow()
        response = connection.return_value.getresponse.return_value
        response.status = 200
        response.length = 0
        response.getheader.side_effect = lambda name, default="": "text/plain" if name == "Content-Type" else default
        response.read1.side_effect = [b"x" * 32767 + "ё".encode() + b"y", b""]
        result, out, _ = self.inspect("https://docs.example.invalid/a")
        self.assertEqual(result, 0)
        self.assertEqual(json.loads(out)["content_status"], "truncated")
        self.assertEqual(len(json.loads(out)["excerpt"]), 32767)
        response.read1.side_effect = [b"bad\xff", b""]
        result, out, _ = self.inspect("https://docs.example.invalid/a")
        self.assertEqual(result, 1)
        self.assertEqual(json.loads(out)["content_status"], "invalid-utf8")
        self.assertIsNone(json.loads(out)["excerpt"])

    @patch("sdlc.adapters.technology_source.http.client.HTTPSConnection")
    def test_inspect_pages_utf8_and_rejects_source_changes(self, connection):
        self.allow()
        response = connection.return_value.getresponse.return_value
        response.status = 200
        response.length = 0
        response.getheader.side_effect = lambda name, default="": "text/plain" if name == "Content-Type" else default
        body = b"x" * 32767 + "ёж".encode() + b"tail"
        response.read1.side_effect = [body, b""]
        result, out, _ = self.inspect("https://docs.example.invalid/a")
        first = json.loads(out)
        self.assertEqual(result, 0)
        self.assertEqual(first["next_offset"], 32767)
        response.read1.side_effect = [body, b""]
        result, out, _ = self.inspect("https://docs.example.invalid/a", "--offset", str(first["next_offset"]),
                                      "--expect", first["sha256"])
        second = json.loads(out)
        self.assertEqual(result, 0)
        self.assertEqual(second["excerpt"], "ёжtail")
        self.assertIsNone(second["next_offset"])
        response.read1.side_effect = [body + b"changed", b""]
        result, out, _ = self.inspect("https://docs.example.invalid/a", "--offset", str(first["next_offset"]),
                                      "--expect", first["sha256"])
        self.assertEqual(result, 1)
        self.assertEqual(json.loads(out)["content_status"], "changed")
        self.assertIsNone(json.loads(out)["excerpt"])

    @patch("sdlc.adapters.technology_source.http.client.HTTPSConnection")
    def test_inspect_offset_requires_valid_expected_digest(self, connection):
        self.allow()
        self.assertEqual(self.inspect("https://docs.example.invalid/a", "--offset", "1")[0], 1)
        self.assertEqual(self.inspect("https://docs.example.invalid/a", "--offset", "-1")[0], 1)
        connection.assert_not_called()

    @patch("sdlc.adapters.technology_source.http.client.HTTPSConnection")
    def test_inspect_does_not_skip_invalid_utf8_at_page_boundary(self, connection):
        self.allow()
        response = connection.return_value.getresponse.return_value
        response.status = 200
        response.length = 0
        response.getheader.side_effect = lambda name, default="": "text/plain" if name == "Content-Type" else default
        body = b"x" * 32768 + b"\x80next"
        response.read1.side_effect = [body, b""]
        _, out, _ = self.inspect("https://docs.example.invalid/a")
        first = json.loads(out)
        response.read1.side_effect = [body, b""]
        code, out, _ = self.inspect("https://docs.example.invalid/a", "--offset", str(first["next_offset"]),
                                    "--expect", first["sha256"])
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(out)["content_status"], "invalid-utf8")


class DeadlineTests(unittest.TestCase):
    def test_slow_headers_are_interrupted_by_total_read_deadline(self):
        class SlowHandler(socketserver.BaseRequestHandler):
            def handle(self):
                self.request.recv(4096)
                try:
                    for byte in b"HTTP/1.1 200 OK\r\nContent-Length: 1\r\n\r\nx":
                        self.request.sendall(bytes([byte]))
                        time.sleep(0.03)
                except OSError:
                    pass

        class Server(socketserver.ThreadingTCPServer):
            allow_reuse_address = True
            daemon_threads = True

        with Server(("127.0.0.1", 0), SlowHandler) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            port = server.server_address[1]

            def connection(_host, _port, timeout):
                return http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)

            try:
                with patch("sdlc.adapters.technology_source.http.client.HTTPSConnection", side_effect=connection), \
                        patch("sdlc.adapters.technology_source.DEADLINE_SECONDS", 0.25), \
                        patch("sdlc.adapters.technology_source.TIMEOUT_SECONDS", 0.5):
                    start = time.monotonic()
                    result = probe_source(SimpleNamespace(hostname="fixture", path="/"), None, None)
                    elapsed = time.monotonic() - start
                self.assertEqual(result["status"], "timeout")
                self.assertLess(elapsed, 1.5)
            finally:
                server.shutdown()
                thread.join()


if __name__ == "__main__":
    unittest.main()
