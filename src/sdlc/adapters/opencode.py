"""Managed OpenCode launch and provider egress control."""

import argparse
import json
import os
import secrets
import shlex
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import IO

# The completion helpers live with the gateway; re-exported for the worker tool-call checks.
from sdlc.adapters import base
from sdlc.adapters._gateway import (
    bounded_completion,  # noqa: F401
    completion_tool_calls,  # noqa: F401
    localhost_port,
    provider_endpoint,
    start_gateway,
    stop_process,
)
from sdlc.core.cycle import REPORT_LIMIT, claim_attempt, receipt_path, require_clean_git, write_receipt
from sdlc.core.workspace import Workspace, check_hard_links, workspace_paths


def validate_route(route: dict) -> None:
    required = {"adapter", "model", "plugin", "endpoint"}
    if required - route.keys() or route.keys() - required:
        raise ValueError("invalid route fields for opencode")
    base.require_strings(route, required)


def worker_command(task: Path, item: dict, route: dict) -> list[str]:
    return [
        sys.executable, "-m", "sdlc", "cycle", "run", str(task), "--revision", item["revision"],
        "--expect-assignment", item["assignment"], "--verify-git", "--model", route["model"],
        "--plugin", str(Path(route["plugin"]).expanduser().absolute()), "--endpoint", route["endpoint"],
    ]


def _write_cli_launcher(cli_launcher: Path) -> None:
    # The managed child strips caller PYTHONPATH. Invoke the trusted package
    # regardless of whether the parent used an installed script or -m sdlc.
    # Isolated mode also keeps the project working directory out of sys.path.
    package_parent = Path(__file__).resolve().parents[2]
    entry = (f"import sys; sys.argv[0] = 'sdlc'; sys.path.insert(0, {str(package_parent)!r}); "
             "from sdlc import main; raise SystemExit(main())")
    cli_command = shlex.join([sys.executable, "-I", "-c", entry])
    cli_launcher.write_text(f'#!/bin/sh\nexec {cli_command} "$@"\n', encoding="utf-8")
    cli_launcher.chmod(0o700)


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
    if not executable or not (plugin / "package.json").is_file() or not (plugin / "index.js").is_file():
        raise ValueError("install OpenCode and provide the bundled plugin directory")
    scopes = workspace_paths(project, task.resolve(), policy)
    if args.approve_tools and policy["level"] == "suggest":
        raise ValueError("the task's suggest policy does not permit edits or shell")
    enable_workspace = not read_only and (
        args.approve_tools or policy["level"] in {"act-with-audit", "autonomous"}
    )
    denied_dirs = (project / ".git", project / ".opencode", project / ".sdlc-runtime",
                   task.resolve() / ".sdlc-cycle", plugin) if enable_workspace else ()
    check_hard_links(tuple(dict.fromkeys((*scopes, task.resolve()))), denied_dirs)
    deadline = time.monotonic() + 60 * policy["max_runtime_minutes"]

    with tempfile.TemporaryDirectory(prefix="sdlc-opencode-") as directory:
        root = Path(directory).resolve()
        cli_launcher = root / "sdlc"
        _write_cli_launcher(cli_launcher)
        access_token = secrets.token_urlsafe(32)
        workspace = Workspace(
            root, project, task.resolve(), plugin, scopes, deadline,
            protected_dirs=(".opencode",), protected_files=("opencode.json", "opencode.jsonc"),
        ) if enable_workspace else None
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


def run_assignment(task: Path, manifest: dict, item: dict, args) -> int:
    import signal

    if task.parent.name != "work" or task.parent.is_symlink() or task.name != manifest["id"]:
        raise ValueError("the managed adapter requires work/<task-id> in the project")
    if item["read_only"] and args.approve_tools:
        raise ValueError(f"{item['role']} is a read-only assignment")
    project = task.parent.parent
    if args.verify_git:
        try:
            require_clean_git(project, item["revision"])
        except subprocess.TimeoutExpired as error:
            raise ValueError("Git snapshot inspection timed out") from error
    active = claim_attempt(task, item["assignment"])

    def interrupt(_signum, _frame):
        raise KeyboardInterrupt

    previous = signal.signal(signal.SIGTERM, interrupt)
    try:
        receipt = receipt_path(task, item["assignment"])
        if receipt.is_file():
            print(json.dumps(item | {"action": "owner", "receipt": receipt.relative_to(task).as_posix()}, indent=2))
            return 0
        args.prompt = json.dumps(item, ensure_ascii=False)
        runtime_error = ""
        with tempfile.TemporaryFile(mode="w+b") as output:
            try:
                code = run(task, manifest, args, read_only=item["read_only"], stdout=output)
            except KeyboardInterrupt:
                code = 130
            except TimeoutError:
                code = 124
            except (OSError, ValueError) as error:
                code = 1
                runtime_error = f"OpenCode run failed: {error}\n"
            output.seek(0, os.SEEK_END)
            size = output.tell()
            # Preserve the final messages in the receipt while limiting context and stored output.
            output.seek(max(0, size - (REPORT_LIMIT - 128)))
            report = output.read().decode(errors="replace").strip()
        if size > REPORT_LIMIT - 128:
            report = "Earlier OpenCode events omitted.\n" + report
        if runtime_error:
            report = (runtime_error + report)[:REPORT_LIMIT]
        if not report:
            report = f"OpenCode returned {code} without output."
        status = code if code >= 0 else 128 - code
        proof = "git-clean-at-start" if args.verify_git else "caller-supplied"
        if args.verify_git and item["read_only"]:
            try:
                require_clean_git(project, item["revision"])
            except (OSError, ValueError, subprocess.TimeoutExpired) as error:
                status = 1
                notice = f"Read-only snapshot check failed: {error}\n"
                report = notice + report[:REPORT_LIMIT - len(notice)]
            else:
                proof = "git-clean-before-and-after"
        receipt = write_receipt(task, item, "opencode", args.model, status, report, revision_proof=proof)
        print(f"Recorded {receipt.relative_to(task)}")
        return status
    finally:
        signal.signal(signal.SIGTERM, previous)
        active.unlink(missing_ok=True)
