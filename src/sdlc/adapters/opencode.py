"""Managed OpenCode launch and provider egress control."""

import argparse
import hashlib
import http.client
import json
import os
import secrets
import shlex
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import IO
from urllib.parse import SplitResult, urlsplit

from sdlc.core.workspace import Workspace, workspace_paths


def validate_route(route: dict) -> None:
    required = {"adapter", "model", "plugin", "endpoint"}
    if required - route.keys() or route.keys() - required:
        raise ValueError("invalid route fields for opencode")
    if any(not isinstance(route[key], str) or not route[key].strip() for key in required):
        raise ValueError("route fields must be non-empty strings")


def worker_command(task: Path, item: dict, route: dict) -> list[str]:
    return [
        sys.executable, "-m", "sdlc", "cycle", "run", str(task), "--revision", item["revision"],
        "--expect-assignment", item["assignment"], "--verify-git", "--model", route["model"],
        "--plugin", str(Path(route["plugin"]).expanduser().absolute()), "--endpoint", route["endpoint"],
    ]


def provider_endpoint(endpoint: str, policy: dict) -> SplitResult:
    target = urlsplit(endpoint)
    if (
        target.scheme not in {"http", "https"} or not target.hostname or target.username is not None
        or target.query or target.fragment or any(char.isspace() for char in endpoint)
    ):
        raise ValueError("provider must be an HTTP(S) base URL without credentials, query, or fragment")
    local = target.hostname == "127.0.0.1"
    if not local and target.scheme != "https":
        raise ValueError("remote providers require HTTPS")
    if policy["network_access"] == "disabled" and not local:
        raise ValueError("network is disabled; use a provider on 127.0.0.1")
    origin = f"{target.scheme}://{target.netloc}"
    if policy["network_access"] == "allowlisted" and origin not in policy["network_allowlist"]:
        raise ValueError("the provider origin is absent from network_allowlist")
    return target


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
                    if "text/event-stream" in content_type and not done:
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
            return bytes(data)
        data.extend(chunk)
        if len(data) > limit:
            raise ValueError("Managed completion exceeded 2 MiB")
    raise ValueError("SDLC session deadline expired")


def completion_tool_calls(
    data: bytes, content_type: str, tool_guard: Callable[[str, str], None] | None = None,
) -> int:
    if "text/event-stream" in content_type:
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


def run(
    task: Path, manifest: dict, args: argparse.Namespace, *, read_only: bool = False, stdout: IO | None = None,
) -> int:
    if sys.platform != "darwin" or not Path("/usr/bin/sandbox-exec").is_file():
        raise ValueError("a managed sandbox is currently available only on macOS")
    policy = manifest.get("autonomy")
    if (
        not isinstance(policy, dict) or task.parent.name != "work" or task.name != manifest["id"]
        or task.parent.is_symlink()
    ):
        raise ValueError("use a schema v2 task in its project's work/<task-id> directory")
    project = task.parent.parent.resolve()
    target = provider_endpoint(args.endpoint, policy)
    executable = shutil.which("opencode")
    plugin = Path(args.plugin).expanduser().resolve()
    cli = Path(sys.argv[0]).resolve()
    if not executable or not (plugin / "package.json").is_file() or not (plugin / "index.js").is_file():
        raise ValueError("install OpenCode and provide the bundled plugin directory")
    scopes = workspace_paths(project, task.resolve(), policy)
    if args.approve_tools and policy["level"] == "suggest":
        raise ValueError("the task's suggest policy does not permit edits or shell")
    enable_workspace = not read_only and (
        args.approve_tools or policy["level"] in {"act-with-audit", "autonomous"}
    )
    deadline = time.monotonic() + 60 * policy["max_runtime_minutes"]

    with tempfile.TemporaryDirectory(prefix="sdlc-opencode-") as directory:
        root = Path(directory).resolve()
        cli_launcher = root / "sdlc"
        cli_command = shlex.join([sys.executable, str(cli)])
        cli_launcher.write_text(f'#!/bin/sh\nexec {cli_command} "$@"\n', encoding="utf-8")
        cli_launcher.chmod(0o700)
        access_token = secrets.token_urlsafe(32)
        workspace = Workspace(root, project, task.resolve(), plugin, scopes, deadline) if enable_workspace else None
        gateway = start_gateway(target, args.model, policy["max_retries"], deadline, access_token, workspace)
        try:
            server_port = localhost_port()
            port = gateway.server_port
            permissions = [{"action": "*", "resource": "*", "effect": "deny"}]
            if workspace is None:
                for scope in {*scopes, task.resolve()}:
                    permissions.extend({"action": action, "resource": path, "effect": "allow"}
                                       for action in ("read", "glob", "grep", "external_directory")
                                       for path in (str(scope), f"{scope}/**"))
            tools = ["sdlc_status", "sdlc_check"]
            options = {"project": str(project), "executable": str(cli_launcher), "task": task.name}
            if workspace is not None:
                tools.extend(("sdlc_edit", "sdlc_shell"))
                options.update(workspace_url=f"http://127.0.0.1:{port}/workspace", workspace_token=access_token)
            permissions.extend({"action": tool, "resource": "*", "effect": "allow"}
                               for tool in tools)
            config = {
                "plugins": [{"package": str(plugin), "options": options}],
                "permissions": permissions,
                "agents": {"build": {"steps": policy["max_steps"]}},
                "providers": {"sdlc": {
                    "name": "SDLC managed provider",
                    "package": "@opencode/ai/providers/openai-compatible",
                    "settings": {"baseURL": f"http://127.0.0.1:{port}/v1", "apiKey": access_token},
                    "models": {"managed": {"name": "Managed", "capabilities": {"tools": True}}},
                }},
            }
            (root / "opencode.json").write_text(json.dumps(config), encoding="utf-8")
            profile = root / "network.sb"
            profile.write_text(
                '(version 1)\n(allow default)\n(deny network-outbound)\n'
                f'(allow network-outbound (remote tcp "localhost:{port}") (remote tcp "localhost:{server_port}"))\n',
                encoding="utf-8",
            )
            env = {"HOME": str(root), "PATH": os.environ.get("PATH", os.defpath),
                   "OPENCODE_PASSWORD": secrets.token_urlsafe(32)}
            for key in ("CONFIG", "DATA", "CACHE", "STATE"):
                env[f"XDG_{key}_HOME"] = str(root / key.lower())
            env["TMPDIR"] = str(root)
            launch = ["/usr/bin/sandbox-exec", "-f", str(profile), executable]
            with subprocess.Popen(
                [*launch, "serve", "--hostname", "127.0.0.1", "--port", str(server_port)],
                cwd=root, env=env, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            ) as server:
                try:
                    while True:
                        if server.poll() is not None:
                            raise ValueError("OpenCode service exited during startup")
                        if time.monotonic() >= deadline:
                            raise TimeoutError("session deadline expired")
                        try:
                            with socket.create_connection(("127.0.0.1", server_port), timeout=0.1):
                                break
                        except OSError:
                            time.sleep(0.05)
                    file_access = (
                        "Use absolute paths for file reads." if workspace is None else
                        f"Use sdlc_shell with cwd=work/{task.name} to read task artifacts. "
                        "Use sdlc_edit with project-relative paths for edits."
                    )
                    prompt = (
                        f"Project root: {project}\nTask directory: {task.resolve()}\nTask ID: {task.name}\n"
                        f"Assignment artifact paths are relative to the task directory. {file_access}\n\n"
                        f"{args.prompt}"
                    )
                    with subprocess.Popen(
                        [*launch, "run", "--server", f"http://127.0.0.1:{server_port}", "--archived",
                         "--format", "json", "--agent", "build", "-m", "sdlc/managed", "--", prompt],
                        cwd=root, env=env, start_new_session=True, stdout=stdout,
                    ) as client:
                        try:
                            return client.wait(timeout=max(0, deadline - time.monotonic()))
                        except subprocess.TimeoutExpired as error:
                            raise TimeoutError("session deadline expired") from error
                        finally:
                            if client.poll() is None:
                                stop_process(client, force=time.monotonic() >= deadline)
                except KeyboardInterrupt:
                    return 130
                finally:
                    stop_process(server, force=time.monotonic() >= deadline)
        finally:
            if workspace is not None:
                workspace.close()
            gateway.shutdown()
            gateway.server_close()
