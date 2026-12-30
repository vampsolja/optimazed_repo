import http.client
import json
import os
import socket
import sys
import threading
import time
import unittest
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sdlc.adapters._gateway import start_gateway


class GatewayIngressTests(unittest.TestCase):
    def test_truncated_request_never_reaches_provider_or_consumes_budget(self):
        calls = []
        completion = b'{"choices":[{"index":0,"message":{"content":"fixture"}}]}'

        class Provider(BaseHTTPRequestHandler):
            def log_message(self, _format, *_args):
                pass

            def do_POST(self):
                calls.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(completion)))
                self.end_headers()
                self.wfile.write(completion)

        with ThreadingHTTPServer(("127.0.0.1", 0), Provider) as upstream:
            worker = threading.Thread(target=upstream.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
            worker.start()
            endpoint = urlsplit(f"http://127.0.0.1:{upstream.server_port}/v1")
            try:
                with patch.dict(os.environ, {"SDLC_PROVIDER_API_KEY": ""}):
                    gateway = start_gateway(endpoint, "fixture", 0, time.monotonic() + 10, "trusted", budgets=(1, 1))
                try:
                    results = []
                    for message, extra_length in (("truncated", 10), ("complete", 0)):
                        body = json.dumps({"model": "managed", "messages": [message]}).encode()
                        with closing(http.client.HTTPConnection("127.0.0.1", gateway.server_port, timeout=2)) as conn:
                            conn.request("POST", "/v1/chat/completions", body, {
                                "Content-Length": str(len(body) + extra_length),
                                "Authorization": "Bearer trusted",
                            })
                            if extra_length:
                                assert conn.sock is not None
                                conn.sock.shutdown(socket.SHUT_WR)
                            response = conn.getresponse()
                            results.append((response.status, response.read()))
                    self.assertEqual([status for status, _ in results], [400, 200])
                    self.assertEqual(results[1][1], completion)
                    self.assertEqual(calls, [{"model": "fixture", "messages": ["complete"]}])
                finally:
                    gateway.shutdown()
                    gateway.server_close()
            finally:
                upstream.shutdown()
                worker.join(timeout=2)
