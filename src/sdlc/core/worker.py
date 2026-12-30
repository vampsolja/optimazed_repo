"""Supervisor for explicitly configured external SDLC harness adapters."""

import json
import os
import signal
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

from sdlc.core.cycle import (
    AGENT_ACTIONS,
    REPORT_LIMIT,
    active_path,
    claim_attempt,
    receipt_path,
    require_clean_git,
    write_receipt,
)


def check_worker_args(task: Path, item: dict, args) -> None:
    if item.get("assignment") != args.assignment:
        raise ValueError("external execution requires the current assignment ID")
    if task.parent.name != "work" or task.parent.is_symlink() or task.name != item["task_id"]:
        raise ValueError("external workers require work/<task-id> in the project")
    if item["action"] not in AGENT_ACTIONS:
        return
    if not args.runner.strip() or not args.harness.strip() or not args.model.strip():
        raise ValueError("provide a trusted runner, harness and model")
    if args.approve_tools and item.get("read_only"):
        raise ValueError(f"{item['role']} is a read-only assignment")
    if item.get("role") == "implementer" and item["policy"]["level"] == "approve" and not args.approve_tools:
        raise ValueError("the implementation assignment requires --approve-tools")
    if os.name != "posix":
        raise ValueError("supervised external execution requires a POSIX host")


def external_command(task: Path, item: dict, args) -> list[str]:
    # The long-lived worker claims the attempt itself. Concurrent dispatchers can start
    # workers, but the exclusive claim lets only one of them start the adapter.
    return [
        sys.executable, "-m", "sdlc", "cycle", "exec", str(task),
        "--revision", item["revision"], "--attempt", str(item["attempt"]), "--assignment", item["assignment"],
        "--harness", args.harness, "--model", args.model, f"--runner={args.runner}",
        *(f"--runner-arg={part}" for part in args.runner_arg),
        *(["--approve-tools"] if args.approve_tools else []),
        *(["--verify-git"] if args.verify_git else []),
    ]


def launch_worker(task: Path, item: dict, command: list[str], *, pass_fds: tuple[int, ...] = ()) -> dict:
    with tempfile.TemporaryFile() as diagnostics:
        process = subprocess.Popen(
            command, cwd=Path.cwd(), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=diagnostics,
            start_new_session=True, pass_fds=pass_fds,
        )
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            code = process.poll()
            if active_path(task, item["assignment"]).is_file() or receipt_path(task, item["assignment"]).is_file():
                # Keep the child handle alive and reap it when the detached worker exits.
                threading.Thread(target=process.wait, daemon=True).start()
                return {"action": "dispatched", "assignment": item["assignment"]}
            if code is not None:
                diagnostics.seek(0)
                message = diagnostics.read(4096).decode(errors="replace").strip()
                raise ValueError(message or f"external worker exited before acquiring the assignment ({code})")
            time.sleep(0.025)
    raise ValueError(f"worker {process.pid} has not reported a claim; inspect that process before dispatching again")


def execute(task: Path, item: dict, args) -> int:
    project = task.parent.parent
    verify_git = getattr(args, "verify_git", False)
    if verify_git:
        try:
            require_clean_git(project, item["revision"])
        except subprocess.TimeoutExpired as error:
            raise ValueError("Git snapshot inspection timed out") from error
    active = claim_attempt(task, item["assignment"], external=True)

    def interrupt(_signum, _frame):
        raise KeyboardInterrupt

    previous = signal.signal(signal.SIGTERM, interrupt)
    try:
        # A manual receipt may have arrived just before the worker acquired the claim.
        if receipt_path(task, item["assignment"]).is_file():
            return 0
        with tempfile.TemporaryFile() as output:
            try:
                process = start_adapter(task, active, args, output)
            except OSError as error:
                status, report = 127, f"Could not start external adapter: {error.strerror or 'unknown error'}"
            else:
                status, report = collect(process, output, item | {"tools_approved": args.approve_tools})
        proof = "git-clean-at-start" if verify_git else "caller-supplied"
        if verify_git and item["read_only"]:
            try:
                require_clean_git(project, item["revision"])
            except (OSError, ValueError, subprocess.TimeoutExpired) as error:
                status = status or 1
                notice = f"Read-only snapshot check failed: {error}\n"
                report = notice + report[:REPORT_LIMIT - len(notice)]
            else:
                proof = "git-clean-before-and-after"
        receipt = write_receipt(task, item, args.harness, args.model, status, report, revision_proof=proof)
        print(f"Recorded {receipt.relative_to(task)}")
        return status
    finally:
        signal.signal(signal.SIGTERM, previous)
        # Without a published receipt, retain the claim for explicit recovery.
        # Automatically retrying could spend an already executed attempt again.
        try:
            receipt_published = receipt_path(task, item["assignment"]).is_file()
        except (OSError, ValueError):
            receipt_published = False
        if receipt_published:
            active.unlink(missing_ok=True)


def start_adapter(task: Path, active: Path, args, output) -> subprocess.Popen:
    read_fd, write_fd = os.pipe()
    process = None
    try:
        # The child can execute the adapter only after its group is registered.
        # If the worker dies before then, the gate pipe closes and the adapter never runs.
        process = subprocess.Popen(
            [sys.executable, "-m", "sdlc.core.worker", str(read_fd), args.runner, *args.runner_arg],
            cwd=task.parent.parent, stdin=subprocess.PIPE, stdout=output, stderr=subprocess.DEVNULL,
            pass_fds=(read_fd,), start_new_session=True,
        )
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=active.parent, delete=False) as marker:
            path = Path(marker.name)
            try:
                json.dump({"version": 1, "worker_pid": os.getpid(), "runner_pgid": process.pid}, marker)
                marker.close()
                path.replace(active)
            finally:
                path.unlink(missing_ok=True)
        os.write(write_fd, b"1")
        return process
    except BaseException:
        if process is not None:
            stop_process_group(process)
        raise
    finally:
        os.close(read_fd)
        os.close(write_fd)


def suspend_descendants(root: int, descendants: set[int]) -> None:
    # Some harnesses launch tools in new sessions. Freeze parents first so that a
    # tool cannot continue spawning children while the supervisor stops the tree.
    os.kill(root, signal.SIGSTOP)
    while True:
        listing = subprocess.check_output(["ps", "-ax", "-o", "pid=", "-o", "ppid="], text=True, timeout=2)
        children = set()
        for line in listing.splitlines():
            pid, parent = map(int, line.split())
            if (parent == root or parent in descendants) and pid not in descendants:
                children.add(pid)
        if not children:
            return
        for pid in children:
            try:
                os.kill(pid, signal.SIGSTOP)
            except ProcessLookupError:
                pass
        descendants.update(children)


def stop_process_group(process: subprocess.Popen) -> None:
    descendants: set[int] = set()
    if process.poll() is None:
        try:
            suspend_descendants(process.pid, descendants)
        except (OSError, subprocess.SubprocessError):
            # Stop any already identified descendants even if further inspection fails.
            pass
    for pid in descendants:
        try:
            os.kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    process.wait()


def collect(process: subprocess.Popen, output, item: dict) -> tuple[int, str]:
    try:
        process.communicate(
            json.dumps(item, ensure_ascii=False).encode(), timeout=60 * item["policy"]["max_runtime_minutes"],
        )
        status = process.returncode if process.returncode >= 0 else 128 - process.returncode
    except subprocess.TimeoutExpired:
        status = 124
    except KeyboardInterrupt:
        status = 130
    finally:
        stop_process_group(process)
    output.seek(0)
    report = output.read(REPORT_LIMIT + 1)
    if len(report) > REPORT_LIMIT:
        return 125, "External adapter report exceeded 64 KiB."
    text = report.decode(errors="replace").strip()
    if not text:
        return status or 1, f"External adapter returned {status} without a report."
    return status, text


def _unique_marker_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate worker marker key: {key!r}")
        result[key] = value
    return result


def recover(task: Path, item: dict, args) -> Path:
    if (os.name != "posix" or item.get("assignment") != args.assignment
            or item["action"] not in {"wait", "owner"}):
        raise ValueError("recovery requires the current waiting assignment or its published receipt on a POSIX host")
    receipt = receipt_path(task, args.assignment)
    if item["action"] == "owner" and not receipt.is_file():
        raise ValueError("the current assignment has no published receipt")
    if not args.reason.strip():
        raise ValueError("provide a non-empty recovery reason")
    active = active_path(task, args.assignment)
    if active.parent.is_symlink() or active.is_symlink() or not active.is_file():
        raise ValueError("the external worker marker must be a regular file")
    state = json.loads(active.read_text(encoding="utf-8"), object_pairs_hook=_unique_marker_pairs)
    if (not isinstance(state, dict) or set(state) != {"version", "worker_pid", "runner_pgid"}
            or type(state["version"]) is not int or state["version"] != 1):
        raise ValueError("recovery supports versioned external worker markers")
    for name in ("worker_pid", "runner_pgid"):
        pid = state[name]
        if name == "runner_pgid" and pid is None:
            continue
        if type(pid) is not int or pid <= 1:
            raise ValueError("invalid worker process identity")
        probe = os.kill if name == "worker_pid" else os.killpg
        try:
            probe(pid, 0)
        except ProcessLookupError:
            continue
        raise ValueError(f"the external attempt still has a live {name}")
    # A worker may have published its receipt before crashing during claim cleanup.
    # Preserve that original result; only create an interruption receipt if none exists.
    if not receipt.is_file():
        receipt = write_receipt(task, item, "external-worker", "unknown", 125, args.reason)
    active.unlink()
    return receipt


if __name__ == "__main__":
    gate = int(sys.argv[1])
    try:
        start = os.read(gate, 1)
    finally:
        os.close(gate)
    if start == b"1":
        os.execvp(sys.argv[2], sys.argv[2:])
    raise SystemExit(125)
