"""Managed provider gateway shared by the harness adapters."""

import hashlib
import http.client
import json
import os
import secrets
import signal
import socket
import subprocess
import threading
import time
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import SplitResult, urlsplit

from sdlc.core.workspace import Workspace


def provider_endpoint(endpoint: str, policy: dict) -> SplitResult:
    target = urlsplit(endpoint)
    if (
        target.scheme not in {"http", "https"} or not target.hostname or target.username is not None
        or target.query or target.fragment or any(char.isspace() for char in endpoint)
    ):
        raise ValueError("provider must be an HTTP(S) base URL without credentials, query, or fragment")
    try:
        port = target.port
        if target.netloc.endswith(":") or port == 0:
            raise ValueError
    except ValueError as error:
        raise ValueError("provider port must be between 1 and 65535") from error
    local = target.hostname == "127.0.0.1"
    if not local and target.scheme != "https":
        raise ValueError("remote providers require HTTPS")
    if policy["network_access"] == "disabled" and not local:
        raise ValueError("network is disabled; use a provider on 127.0.0.1")
    origin = f"{target.scheme}://{target.netloc}"
    if policy["network_access"] == "allowlisted" and origin not in policy["network_allowlist"]:
        raise ValueError("the provider origin is absent from network_allowlist")
    return target


def _is_event_stream(content_type: str) -> bool:
    return content_type.partition(";")[0].strip().lower() == "text/event-stream"


def start_gateway(
    target: SplitResult, model: str, retries: int, deadline: float, access_token: str,
    workspace: Workspace | None = None, *, budgets: tuple[int, int] | None = None,
    tool_guard: Callable[[str, str], None] | None = None,
) -> ThreadingHTTPServer:
    lock = threading.Lock()
    failures = 0
    steps = 0
    tools_used = 0
    attempts: dict[bytes, int] = {}
    hostname = target.hostname
    if hostname is None:
        raise ValueError("provider host is required")
    token = os.environ.get("SDLC_PROVIDER_API_KEY", "")
    route = target.path.rstrip("/") + "/chat/completions"

    class Gateway(BaseHTTPRequestHandler):
        def log_message(self, _format, *_args):
            pass

        def respond(self, code, payload):
            body = json.dumps(payload).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def reject(self, code, message):
            self.respond(code, {"error": {"message": message}})

        def do_POST(self):
            nonlocal failures, steps, tools_used
            if self.path not in {"/v1/chat/completions", "/workspace"}:
                self.reject(404, "Unsupported managed provider route")
                return
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 16 * 1024 * 1024:
                    raise ValueError
                self.connection.settimeout(max(0.1, deadline - time.monotonic()))
                payload = self.rfile.read(size)
                if len(payload) != size:
                    raise ValueError("Incomplete managed provider request")
                authorization = self.headers.get("Authorization", "").encode()
                if not secrets.compare_digest(authorization, f"Bearer {access_token}".encode()):
                    self.reject(401, "Managed gateway authentication required")
                    return
                request = json.loads(payload)
                if not isinstance(request, dict):
                    raise TypeError
            except (OSError, TypeError, ValueError):
                self.reject(400, "Invalid managed provider request")
                return
            if self.path == "/workspace":
                if workspace is None:
                    self.reject(403, "Managed writes require an approved task policy")
                    return
                try:
                    result = workspace.execute(request)
                except (OSError, ValueError) as error:
                    self.reject(400, str(error))
                else:
                    self.respond(200, result)
                return
            if request.get("model") != "managed":
                self.reject(400, "Invalid managed model")
                return
            request["model"] = model
            body = json.dumps(request, sort_keys=True).encode()
            fingerprint = hashlib.sha256(body).digest()
            with lock:
                remaining = deadline - time.monotonic()
                used = attempts.get(fingerprint, 0)
                if failures > retries or used > retries or remaining <= 0:
                    self.reject(400, "SDLC provider retry budget or session deadline exhausted")
                    return
                if budgets is not None and not used:
                    if steps >= budgets[0]:
                        self.reject(400, "SDLC model step budget exhausted")
                        return
                    steps += 1
                attempts[fingerprint] = used + 1
                kind = http.client.HTTPSConnection if target.scheme == "https" else http.client.HTTPConnection
                connection = kind(hostname, target.port, timeout=remaining)
                headers = {"Content-Type": "application/json"}
                if token:
                    headers["Authorization"] = f"Bearer {token}"
                started_response = False
                try:
                    connection.request("POST", route, body, headers)
                    response = connection.getresponse()
                    if not 200 <= response.status < 300:
                        failures += 1
                        status = response.status if response.status >= 400 and failures <= retries else 400
                        self.reject(status, "Managed provider request failed or SDLC retry budget exhausted")
                        return
                    content_type = response.getheader("Content-Type", "application/json")
                    if budgets is not None:
                        try:
                            data = bounded_completion(response, deadline)
                            count = completion_tool_calls(data, content_type, tool_guard)
                        except (TypeError, ValueError) as error:
                            failures += 1
                            self.reject(400, str(error))
                            return
                        if tools_used + count > budgets[1]:
                            self.reject(400, "SDLC tool-call budget exhausted")
                            return
                        tools_used += count
                        self.send_response(200)
                        self.send_header("Content-Type", content_type)
                        self.send_header("Content-Length", str(len(data)))
                        self.end_headers()
                        started_response = True
                        self.wfile.write(data)
                        return
                    self.send_response(200)
                    self.send_header("Content-Type", content_type)
                    self.end_headers()
                    started_response = True
                    tail = b""
                    done = False
                    while time.monotonic() < deadline:
                        chunk = response.read1(65536)
                        if not chunk:
                            break
                        self.wfile.write(chunk)
                        done |= b"data: [DONE]" in tail + chunk
                        tail = chunk[-32:]
                    if _is_event_stream(content_type) and not done:
                        failures += 1
                except (OSError, http.client.HTTPException):
                    failures += 1
                    if not started_response:
                        self.reject(502 if failures <= retries else 400, "Managed provider connection failed")
                finally:
                    connection.close()

    gateway = ThreadingHTTPServer(("127.0.0.1", 0), Gateway)
    threading.Thread(target=gateway.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
    return gateway


def bounded_completion(response: http.client.HTTPResponse, deadline: float) -> bytes:
    limit = 2 * 1024 * 1024
    data = bytearray()
    while time.monotonic() < deadline:
        chunk = response.read1(min(65536, limit + 1 - len(data)))
        if not chunk:
            if response.length is not None and response.length > 0:
                raise ValueError("Incomplete managed completion body")
            return bytes(data)
        data.extend(chunk)
        if len(data) > limit:
            raise ValueError("Managed completion exceeded 2 MiB")
    raise ValueError("SDLC session deadline expired")


def completion_tool_calls(
    data: bytes, content_type: str, tool_guard: Callable[[str, str], None] | None = None,
) -> int:
    if _is_event_stream(content_type):
        messages = [line[5:].strip() for line in data.splitlines() if line.startswith(b"data:")]
        if not messages or messages[-1] != b"[DONE]":
            raise ValueError("Incomplete managed completion stream")
        events = [json.loads(message) for message in messages[:-1]]
    else:
        events = [json.loads(data)]
    calls: dict[tuple[int, int], tuple[str, str]] = {}
    try:
        for event in events:
            for choice in event["choices"]:
                choice_id = choice["index"]
                message = choice.get("delta", choice.get("message", {}))
                tool_calls = message.get("tool_calls") or []
                if legacy := message.get("function_call"):
                    tool_calls = [{"index": 0, "function": legacy}, *tool_calls]
                for index, call in enumerate(tool_calls):
                    key = choice_id, call.get("index", index)
                    function = call.get("function") or {}
                    name, arguments = calls.get(key, ("", ""))
                    calls[key] = name + function.get("name", ""), arguments + function.get("arguments", "")
    except (AttributeError, KeyError, TypeError) as error:
        raise ValueError("Invalid managed completion tool calls") from error
    if tool_guard is not None:
        for name, arguments in calls.values():
            tool_guard(name, arguments)
    return len(calls)


def localhost_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def stop_process(process: subprocess.Popen, *, force: bool = False) -> None:
    try:
        os.killpg(process.pid, signal.SIGKILL if force else signal.SIGINT)
    except ProcessLookupError:
        pass
    try:
        process.wait(timeout=2)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait()
