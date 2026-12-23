"""Run a DeepSeek Harness assignment behind the macOS sandbox and SDLC provider gateway."""

import argparse
import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace

from sdlc.adapters.opencode import provider_endpoint, start_gateway
from sdlc.core.cycle import REPORT_LIMIT
from sdlc.core.worker import check_worker_args, external_command
from sdlc.core.workspace import UTILITIES, filters, workspace_paths

SANDBOX = Path("/usr/bin/sandbox-exec")
SYSTEM_READS = tuple(map(Path, ("/System", "/usr/lib", "/usr/share", "/usr/bin", "/bin", "/private/etc")))
RUNTIME_TOOLS = (*UTILITIES, "/usr/bin/dirname", "/usr/bin/env", "/usr/bin/readlink", "/usr/bin/uname", "/bin/sleep")


# Skip quoted text, escapes, and Bash operators that use an ampersand without
# backgrounding a command. The captured alternative is an asynchronous list.
SHELL_BACKGROUND = re.compile(
    r"""\\[\s\S]|'[^']*'|"(?:\\[\s\S]|[^"\\])*"|&&|[<>|]&|&>>?|(&)"""
)


def profile(root: Path, app: Path, project: Path, task: Path, scopes: tuple[Path, ...],
            write_scopes: tuple[Path, ...], port: int) -> str:
    reads = (
        filters("subpath", (*SYSTEM_READS, root, app, *scopes)) + " " + filters("literal", (project,))
    )
    writes = filters("subpath", (root / "home", root / "tmp", *write_scopes))
    protected = (
        project / ".git", project / ".sdlc-runtime", project / ".opencode", task / ".sdlc-cycle",
        task / "task.json", task / ".gate.lock",
    )
    denied = filters("subpath", protected)
    other_tasks = f'(require-all {filters("subpath", (project / "work",))} (require-not (subpath {json.dumps(str(task))})))'
    return (
        '(version 1)\n(allow default)\n(deny network*)\n(deny signal)\n'
        f'(allow network-outbound (remote tcp "localhost:{port}"))\n'
        '(deny file-read-data)\n'
        f'(allow file-read-data (literal "/" "/dev/null" "/dev/urandom" "/dev/random") {reads})\n'
        '(deny file-write*)\n'
        f'(allow file-write* (literal "/dev/null") {writes})\n'
        f'(deny file-read-data file-write* {denied} {other_tasks})\n'
        f'(deny file-write-unlink {filters("literal", (project, task, *scopes))})\n'
        '(deny file-link)\n'
        f'(allow file-link {filters("subpath", (root / "home",))})\n'
        '(deny process-exec)\n'
        f'(allow process-exec {filters("literal", RUNTIME_TOOLS)} {filters("subpath", (app,))})\n'
    )


def check_hard_links(scopes: tuple[Path, ...]) -> None:
    def raise_error(error: OSError) -> None:
        raise error

    for scope in scopes:
        for directory, _, files in os.walk(scope, onerror=raise_error):
            for name in files:
                path = Path(directory) / name
                if path.lstat().st_nlink > 1:
                    raise ValueError(f"writable scope contains a hard link: {path.relative_to(scope)}")


def configuration(model: str, port: int, token: str) -> list:
    return [
        {"id": "agent-default-model", "config": {"provider": "sdlc-managed", "model": "managed"}},
        {"id": "tool-bash", "config": {"enableRunInBackground": False}},
        *({"id": name, "disabled": True} for name in ("session-title-llm", "session-telemetry-otel")),
        {"insert": [{
            "id": "sdlc-provider", "name": "@deepseek-ai/dsh-llm-pi-ai/provider",
            "config": {
                "provider": "sdlc-managed", "displayName": "SDLC gateway", "api": "openai-completions",
                "baseURL": f"http://127.0.0.1:{port}/v1", "headers": {"Authorization": f"Bearer {token}"},
                "compat": {"supportsDeveloperRole": False, "supportsReasoningEffort": False},
                "models": [{"id": "managed", "name": model, "contextWindow": 16384, "maxTokens": 4096,
                            "input": ["text"]}],
            },
        }]},
    ]


def guard_tool(name: str, arguments: str) -> None:
    if name not in {"bash", "read", "write", "edit", "glob", "grep"}:
        raise ValueError("Unsupported managed DeepSeek tool")
    if name == "bash":
        params = json.loads(arguments)
        if not isinstance(params, dict) or params.get("run_in_background", False) is not False:
            raise ValueError("Managed DeepSeek shell commands must run in the foreground")
        command = params.get("command")
        if not isinstance(command, str):
            raise ValueError("Managed DeepSeek shell requires a command string")
        if has_background_operator(command):
            raise ValueError("Managed DeepSeek shell cannot start a background command")


def has_background_operator(command: str) -> bool:
    # A nested Bash, sh, or eval can interpret quoted arguments as shell syntax.
    if re.search(r"\b(?:bash|sh)\s+-[a-z]*c\b|\beval\s", command):
        command = command.replace("'", "").replace('"', "")
    for match in SHELL_BACKGROUND.finditer(command):
        if match.group(1):
            return True
        token = match.group()
        if token.startswith('"') and "$(" in token and has_background_operator(token[1:-1]):
            return True
    return False


def validate_route(route: dict) -> None:
    required = {"adapter", "model", "launcher", "endpoint"}
    if required - route.keys() or route.keys() - required:
        raise ValueError("invalid route fields for deepseek")
    if any(not isinstance(route[key], str) or not route[key].strip() for key in required):
        raise ValueError("route fields must be non-empty strings")


def configure_exec(args) -> None:
    """Configure an external-exec invocation (cycle dispatch/exec/deepseek) for this adapter."""
    launcher = Path(args.launcher).expanduser().absolute()
    args.runner = sys.executable
    args.harness = "deepseek"
    args.runner_arg = [
        "-m", "sdlc.adapters.deepseek", "--launcher", str(launcher),
        "--endpoint", args.endpoint, "--model", args.model,
    ]
    if instruction := getattr(args, "instruction", ""):
        args.runner_arg.append(f"--instruction={instruction}")


def worker_command(task: Path, item: dict, route: dict) -> list[str]:
    args = SimpleNamespace(
        assignment=item["assignment"], launcher=route["launcher"], endpoint=route["endpoint"],
        model=route["model"], instruction="", approve_tools=False, verify_git=True,
    )
    configure_exec(args)
    check_worker_args(task, item, args)
    return external_command(task, item, args)


def run(args: argparse.Namespace, item: dict) -> int:
    if sys.platform != "darwin" or not SANDBOX.is_file():
        raise ValueError("managed DeepSeek Harness requires the macOS sandbox")
    launcher = Path(args.launcher).expanduser().resolve(strict=True)
    app = next((parent for parent in launcher.parents if parent.suffix == ".app"), None)
    if app is None or not os.access(launcher, os.X_OK):
        raise ValueError("provide the dsh executable inside the DeepSeek Harness application")
    project = Path.cwd().resolve()
    task = project / "work" / item["task_id"]
    if task.resolve() != task or not task.is_dir():
        raise ValueError("managed DeepSeek Harness requires a physical work/<task-id> directory")
    policy = item["policy"]
    scopes = workspace_paths(project, task, policy)
    writable = not item["read_only"] and (
        item["tools_approved"] or policy["level"] in {"act-with-audit", "autonomous"}
    )
    if writable:
        check_hard_links(scopes)
    reads = tuple(dict.fromkeys((*scopes, task)))
    target = provider_endpoint(args.endpoint, policy)
    deadline = time.monotonic() + 60 * policy["max_runtime_minutes"]
    token = secrets.token_urlsafe(32)
    gateway = start_gateway(target, args.model, policy["max_retries"], deadline, token,
                            budgets=(policy["max_steps"], policy["max_tool_calls"]), tool_guard=guard_tool)
    try:
        with tempfile.TemporaryDirectory(prefix="sdlc-deepseek-") as directory:
            root = Path(directory).resolve()
            home, tmp = root / "home", root / "tmp"
            home.mkdir()
            tmp.mkdir()
            patch = root / "profile.json"
            patch.write_text(json.dumps(configuration(args.model, gateway.server_port, token)), encoding="utf-8")
            rules = root / "sandbox.sb"
            rules.write_text(
                profile(root, app, project, task, reads, scopes if writable else (), gateway.server_port),
                encoding="utf-8",
            )
            env = {"HOME": str(home), "DSH_HOME": str(home / ".dsh"), "TMPDIR": str(tmp), "PATH": "/usr/bin:/bin"}
            prompt = (
                f"Project root: {project}\nTask directory: {task}\n"
                "Read assignment artifacts relative to the task directory. Keep gate decisions with the owner.\n"
                f"{json.dumps(item, ensure_ascii=False)}"
            )
            if args.instruction:
                prompt += f"\nOwner's execution instructions:\n{args.instruction}"
            return invoke(launcher, rules, patch, env, project, prompt, deadline, writable)
    finally:
        gateway.shutdown()
        gateway.server_close()


def invoke(launcher, rules, patch, env, project, prompt, deadline, writable) -> int:
    # macOS cannot nest the Harness sandbox inside Seatbelt. Seatbelt is already active
    # before DeepSeek Harness starts; the preset prevents attempting a nested sandbox.
    preset = "danger-full-access" if writable else "read-only"
    with tempfile.TemporaryFile() as events, tempfile.TemporaryFile() as errors:
        result = subprocess.run(
            [str(SANDBOX), "-f", str(rules), str(launcher), "--profile", "headless", "--patch", str(patch),
             "--json", "--permission-mode", preset, "--approval-policy", "never", "-"],
            input=prompt.encode(), stdout=events, stderr=errors, cwd=project, env=env,
            timeout=max(0.1, deadline - time.monotonic()), check=False,
        )
        events.seek(0, os.SEEK_END)
        events.seek(max(0, events.tell() - REPORT_LIMIT + 1024))
        output = events.read().decode(errors="replace").strip()
        if output:
            print(output)
        else:
            errors.seek(0)
            print(errors.read(4096).decode(errors="replace").strip() or "DeepSeek Harness returned no report.")
        return result.returncode if result.returncode >= 0 else 128 - result.returncode


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--launcher", required=True)
    parser.add_argument("--endpoint", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--instruction", default="")
    args = parser.parse_args()
    try:
        return run(args, json.load(sys.stdin))
    except subprocess.TimeoutExpired:
        print("DeepSeek Harness exceeded the assignment timeout.")
        return 124
    except (OSError, TypeError, ValueError) as error:
        print(f"DeepSeek Harness: {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
