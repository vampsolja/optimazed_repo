"""Task discovery, human-readable reporting and the init/check/status commands."""

from __future__ import annotations

import argparse
import json
import os
import shlex
import sys
from pathlib import Path

from sdlc.core.task import (
    GATE_EVIDENCE_HINTS,
    GATES,
    SCHEMA_VERSION,
    create_task,
    gate_report,
    next_gate,
    validate_task,
)


def display(path: Path) -> str:
    from sdlc import cli  # tests patch ROOT on the cli module

    try:
        return str(path.resolve().relative_to(Path.cwd() if cli.INSTALLED else cli.ROOT))  # pyright: ignore
    except ValueError:
        return f"<external>/{path.name}"


def check_command_hint(path: str, *, standalone: bool = False) -> str:
    from sdlc import cli  # CHECK_COMMAND lives on the cli module

    argument = path if os.name == "nt" else shlex.quote(path)
    separator = "-- " if path.startswith("-") else ""
    command = cli.CHECK_COMMAND
    if (os.name != "nt" and not cli.INSTALLED and cli.ROOT is not None
            and (standalone or Path.cwd().resolve() != cli.ROOT.resolve())):
        command = f"PYTHONPATH={shlex.quote(str(cli.ROOT / 'src'))} {command}"
    return f"{command} {separator}{argument}"


def find_tasks(root: Path) -> list[Path]:
    return sorted(path.parent for path in root.glob("*/task.json"))


def find_all_tasks(roots: list[Path]) -> list[Path]:
    tasks = {task for root in roots for task in find_tasks(root)}
    return sorted(tasks)


def task_result(task_dir: Path) -> tuple[dict, dict | None]:
    errors, warnings, manifest = validate_task(task_dir)
    report = gate_report(manifest)
    decisions = manifest.get("gates") if isinstance(manifest, dict) else None
    if isinstance(decisions, dict):
        try:
            json.dumps(decisions, allow_nan=False)
        except (TypeError, ValueError):
            decisions = None
    open_gates = [gate for gate, status in report.items() if status not in {"pass", "waived"}]
    return {
        "path": str(task_dir),
        "errors": errors,
        "warnings": warnings,
        "gates": report,
        "gate_decisions": decisions if isinstance(decisions, dict) else {},
        "open_gates": open_gates,
        "ready": not errors and not open_gates,
    }, manifest



def read_task(task: Path) -> tuple[dict, dict | None]:
    if not task.is_dir():
        raise ValueError("task directory does not exist")
    lock = task / ".gate.lock"
    manifest = task / "task.json"
    if os.path.lexists(lock):
        raise TimeoutError("task manifest is locked by another process")
    def identity():
        try:
            stat = manifest.lstat()
            return (stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns)
        except FileNotFoundError:
            return None

    before = identity()
    result = task_result(task)
    after = identity()
    if os.path.lexists(lock) or before != after:
        raise TimeoutError("task changed while reading")
    return result


def print_report(task_dir: Path, errors: list[str], warnings: list[str], manifest: dict | None) -> None:
    title = manifest.get("title", "unknown") if isinstance(manifest, dict) else "unknown"
    print(f"Task: {task_dir.name} — {title}")
    if isinstance(manifest, dict):
        print(
            f"Owner: {manifest.get('owner', 'unknown')}; "
            f"risk: {manifest.get('risk_level', 'unknown')}; "
            f"stage: {manifest.get('stage', 'unknown')}"
        )
    report = gate_report(manifest)
    for gate in GATES:
        print(f"  {gate:14} {report.get(gate, 'missing')}")
    upcoming = next_gate(report)
    if upcoming:
        print(f"Next gate: {upcoming}")
        artifacts = ", ".join(display(task_dir / name) for name in GATE_EVIDENCE_HINTS[upcoming])
        print(f"See: {artifacts}")
    else:
        print("All gates are pass or waived.")
    for warning in warnings:
        print(f"Warning: {warning}")
    for error in errors:
        print(f"Error: {error}", file=sys.stderr)


def cmd_new(args: argparse.Namespace) -> int:
    from sdlc import cli  # DEFAULT_WORK_DIR lives on the cli module

    output = Path(args.output).expanduser() if args.output else cli.DEFAULT_WORK_DIR / args.id
    try:
        written = create_task(output, args.id, args.title, args.owner, args.risk)
    except (ValueError, FileExistsError, OSError) as error:
        print(f"Cannot create task: {error}", file=sys.stderr)
        return 1
    if args.json:
        print(
            json.dumps(
                {
                    "path": str(output),
                    "schema_version": SCHEMA_VERSION,
                    "files": [str(path) for path in written],
                    "next": [
                        f"fill task-contract.md, then update gates in {output / 'task.json'}",
                        check_command_hint(str(output), standalone=True),
                    ],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0
    print(f"Created {display(output)} ({len(written)} files)")
    print(f"Next: fill task-contract.md, then update gates in {display(output / 'task.json')}.")
    shown = display(output)
    if shown.startswith("<external>/") or (not cli.INSTALLED and cli.ROOT is not None
                                            and Path.cwd().resolve() != cli.ROOT.resolve()):
        print("Check: supply the workspace path and, for a source checkout, the source CLI location manually.")
    else:
        print(f"Check: {check_command_hint(shown)}")
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    from sdlc import cli  # DEFAULT_CHECK_ROOTS lives on the cli module

    if args.all:
        if getattr(args, "project_only", False):
            from sdlc.core.paths import scoped_path

            try:
                roots = ([scoped_path(path) for path in args.root] if args.root
                         else [scoped_path(path) for path in ("work", "examples") if os.path.lexists(path)])
                tasks_set = set()
                for root in roots:
                    if not root.is_dir():
                        raise ValueError(f"root does not exist: {root}")
                    for child in root.iterdir():
                        if child.is_symlink():
                            raise ValueError(f"scan entry is a symlink: {child}")
                        if child.is_dir():
                            manifest = child / "task.json"
                            if manifest.is_symlink():
                                raise ValueError(f"task manifest is a symlink: {manifest}")
                            if os.path.lexists(manifest):
                                tasks_set.add(scoped_path(str(child)))
                tasks = sorted(tasks_set)
            except (OSError, ValueError) as error:
                print(f"Scan path rejected: {error}", file=sys.stderr)
                return 1
            if not tasks:
                print("[]" if args.json else "No task workspaces found.")
                return 1
        else:
            roots = [Path(path).expanduser() for path in args.root] if args.root else cli.DEFAULT_CHECK_ROOTS
            if args.root:
                missing = [root for root in roots if not root.is_dir()]
                if missing:
                    if args.json:
                        print("[]")
                    print(
                        f"Root does not exist: {', '.join(display(root) for root in missing)}",
                        file=sys.stderr,
                    )
                    return 1
            tasks = find_all_tasks(roots)
            if not tasks:
                if args.json:
                    print("[]")
                else:
                    print("No task workspaces found.")
                return 1
    else:
        if not args.path:
            print("Provide a task directory or use --all.", file=sys.stderr)
            return 2
        tasks = [Path(args.path).expanduser()]

    results: list[dict] = []
    failed = False
    if getattr(args, "project_only", False):
        try:
            snapshots = [read_task(task_dir) for task_dir in tasks]
        except (OSError, ValueError) as error:
            print(f"Cannot read task: {error}", file=sys.stderr)
            return 1
    else:
        snapshots = (task_result(task_dir) for task_dir in tasks)
    for task_dir, (payload, manifest) in zip(tasks, snapshots, strict=True):
        task_failed = bool(payload["errors"]) or bool(payload["open_gates"])
        failed = failed or task_failed
        results.append(payload)
        if not args.json:
            print_report(task_dir, payload["errors"], payload["warnings"], manifest)
            if payload["open_gates"]:
                print(f"Open gates: {', '.join(payload['open_gates'])}", file=sys.stderr)
            if len(tasks) > 1:
                print()

    if args.json:
        print(json.dumps(results, ensure_ascii=True, indent=2))
        return 1 if failed else 0
    if failed:
        print("SDLC check failed: close errors and open gates.", file=sys.stderr)
        return 1
    print(f"SDLC check passed ({len(tasks)} task(s)).")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    task_dir = Path(args.path).expanduser()
    try:
        payload, manifest = read_task(task_dir) if getattr(args, "project_only", False) else task_result(task_dir)
    except (OSError, ValueError) as error:
        print(f"Cannot read task: {error}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(payload, ensure_ascii=True, indent=2))
    else:
        print_report(task_dir, payload["errors"], payload["warnings"], manifest)
    if payload["errors"]:
        return 1
    if payload["open_gates"]:
        return 3
    return 0
