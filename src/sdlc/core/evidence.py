"""Gate decisions, evidence and learning records, review packets and migration."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from datetime import UTC, date, datetime
from pathlib import Path
from uuid import uuid4

from sdlc.core.check import display, find_tasks, task_result
from sdlc.core.cycle import agent_may_close_gate
from sdlc.core.task import (
    GATE_EVIDENCE_HINTS,
    LEGACY_SCHEMA_VERSION,
    RISK_LEVELS,
    SCHEMA_VERSION,
    clean_text,
    default_autonomy,
    is_nonempty_str,
    load_manifest,
    load_task_schema,
    next_gate,
    render_template,
    validate_gates,
    validate_manifest_schema,
    validate_task,
)

GATE_LOCK = ".gate.lock"
GATE_LOCK_TIMEOUT_SECONDS = 5.0
GATE_LOCK_POLL_SECONDS = 0.05


def write_evidence(task_dir: Path, payload: dict) -> Path:
    """Atomically store an already validated evidence record."""
    record = task_dir / f"{payload['kind']}-evidence-{uuid4().hex}.json"
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=task_dir, prefix=".evidence-", suffix=".tmp", delete=False
        ) as handle:
            temp_path = Path(handle.name)
            json.dump(payload, handle, ensure_ascii=True, indent=2)
            handle.write("\n")
        temp_path.replace(record)
        return record
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


def normalize_exit_code(return_code: int) -> int:
    """Represent POSIX signal termination using the usual shell exit convention."""
    return return_code if return_code >= 0 else 128 - return_code


def cmd_evidence(args: argparse.Namespace) -> int:
    task_dir = Path(args.path).expanduser()
    errors, _, _ = validate_task(task_dir)
    if errors:
        for error in errors:
            print(f"Cannot record evidence: {error}", file=sys.stderr)
        return 1

    kind = args.kind
    revision = args.revision.strip()
    if not revision:
        print("Cannot record evidence: revision must not be empty.", file=sys.stderr)
        return 1

    exit_code = 0
    try:
        if kind == "test":
            label = args.label.strip()
            command = args.test_command
            if not label or not command:
                raise ValueError("provide a test label and a command after --")
            result = (subprocess.run(command, check=False, stdout=sys.stderr) if args.json
                      else subprocess.run(command, check=False))
            return_code = result.returncode
            exit_code = normalize_exit_code(return_code)
            details = {"label": label, "exit_code": exit_code, "command_argv": command}
        else:
            reviewer = args.reviewer.strip()
            limit = 65_536
            report = sys.stdin.read(limit + 1)
            if not reviewer or not report.strip() or len(report) > limit:
                raise ValueError(f"provide a reviewer and a non-empty report of at most {limit} characters on stdin")
            details = {"reviewer": reviewer, "report": report}

        payload = {
            "kind": kind,
            "revision": revision,
            "recorded_at": datetime.now(UTC).isoformat(timespec="seconds"),
            **details,
        }
        record = write_evidence(task_dir, payload)
    except (OSError, ValueError) as error:
        print(f"Cannot record evidence: {error}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps({"path": str(record), "kind": kind, "revision": revision, "exit_code": exit_code},
                         ensure_ascii=False, indent=2))
    else:
        print(f"Recorded {record}")
    return exit_code


def acquire_task_lock(task_dir: Path) -> Path | None:
    if task_dir.is_symlink() or not task_dir.is_dir():
        return None
    lock = task_dir / GATE_LOCK
    deadline = time.monotonic() + GATE_LOCK_TIMEOUT_SECONDS
    while True:
        try:
            lock.mkdir()
            return lock
        except FileExistsError:
            if lock.is_symlink():
                raise ValueError("task lock must not be a symlink") from None
            if time.monotonic() >= deadline:
                raise TimeoutError("task manifest is locked by another process") from None
            time.sleep(GATE_LOCK_POLL_SECONDS)


def _head_revision(task_dir: Path) -> str:
    result = subprocess.run(["git", "rev-parse", "HEAD"], cwd=task_dir, capture_output=True, text=True, check=False)
    return result.stdout.strip()


def cmd_gate(args: argparse.Namespace) -> int:
    task_dir = Path(args.path).expanduser()
    try:
        lock = acquire_task_lock(task_dir)
    except (OSError, ValueError, TimeoutError) as error:
        print(f"Cannot record gate decision: {error}", file=sys.stderr)
        return 1
    if args.by_quorum and not agent_may_close_gate(task_dir, args.gate, _head_revision(task_dir)):
        print("Cannot close gate: reviewer quorum has not passed for HEAD", file=sys.stderr)
        return 1
    try:
        return record_gate_decision(task_dir, args)
    finally:
        if lock is not None:
            try:
                lock.rmdir()
            except FileNotFoundError:
                pass


def record_gate_decision(task_dir: Path, args: argparse.Namespace) -> int:
    errors, _, _ = validate_task(task_dir)
    if errors:
        print("Cannot record gate decision: fix validation errors first.", file=sys.stderr)
        for error in errors:
            print(f"Error: {error}", file=sys.stderr)
        return 1
    try:
        manifest = load_manifest(task_dir)
        task_schema = load_task_schema()
    except (OSError, json.JSONDecodeError, ValueError, TypeError) as error:
        print(f"Cannot record gate decision: {error}", file=sys.stderr)
        return 1

    manifest_path = task_dir / "task.json"
    decision = {
        "status": args.status,
        "owner": args.owner.strip(),
        "evidence": args.evidence.strip(),
    }
    reason = args.reason.strip() if args.reason is not None else ""
    if reason:
        decision["reason"] = reason
    updated = {
        **manifest,
        "updated_at": date.today().isoformat(),
        "gates": {**manifest["gates"], args.gate: decision},
    }
    candidate_errors: list[str] = []
    candidate_errors.extend(validate_manifest_schema(updated, manifest_path, task_schema))
    validate_gates(updated, manifest_path, updated.get("autonomy"), candidate_errors, [])
    if candidate_errors:
        print("Cannot record gate decision: decision would make the task invalid.", file=sys.stderr)
        for error in candidate_errors:
            print(f"Error: {error}", file=sys.stderr)
        return 1

    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", dir=task_dir, prefix=".task-", suffix=".tmp", delete=False
        ) as handle:
            temp_path = Path(handle.name)
            handle.write(json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        temp_path.replace(manifest_path)
    except (OSError, ValueError) as error:
        print(f"Cannot record gate decision: {error}", file=sys.stderr)
        return 1
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)

    if args.json:
        print(
            json.dumps(
                {
                    "path": str(task_dir),
                    "gate": args.gate,
                    "status": args.status,
                    "updated_at": updated["updated_at"],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        print(f"Updated {display(task_dir)}: {args.gate}={args.status}")
    return 0


def _unique_evidence_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def cmd_review_packet(args: argparse.Namespace) -> int:
    task_dir = Path(args.path).expanduser()
    result, manifest = task_result(task_dir)
    if result["errors"] or manifest is None:
        for error in result["errors"]:
            print(f"Cannot prepare review packet: {error}", file=sys.stderr)
        return 1

    revision = args.revision.strip()
    if not revision:
        print("Cannot prepare review packet: revision must not be empty.", file=sys.stderr)
        return 1

    tests = []
    for path in sorted(task_dir.glob("test-evidence-*.json")):
        try:
            if path.is_symlink() or not path.is_file():
                raise ValueError("expected a regular evidence file")
            record = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique_evidence_pairs)
            if not isinstance(record, dict) or not is_nonempty_str(record.get("revision")):
                raise ValueError("missing test evidence revision")
            if record["revision"] != revision:
                continue
            if (
                record.get("kind") != "test"
                or not is_nonempty_str(record.get("label"))
                or not is_nonempty_str(record.get("recorded_at"))
                or type(record.get("exit_code")) is not int
                or record["exit_code"] < 0
            ):
                raise ValueError("invalid test evidence fields")
        except (OSError, ValueError):
            print(f"Cannot prepare review packet: invalid test evidence in {path.name}.", file=sys.stderr)
            return 1
        summary = {key: record[key] for key in ("label", "exit_code", "recorded_at")}
        if record.get("source") == "caller-reported":
            summary["source"] = "caller-reported"
        tests.append(summary)

    print(json.dumps({
        "packet_version": 1,
        "task_id": manifest["id"],
        "revision": revision,
        "current_gates": result["gates"],
        "tests": tests,
    }, ensure_ascii=False, indent=2))
    return 0


def cmd_learn(args: argparse.Namespace) -> int:
    from sdlc import cli  # CHECK_COMMAND lives on the cli module

    task_dir = Path(args.path).expanduser()
    errors, _, manifest = validate_task(task_dir)
    if errors or not isinstance(manifest, dict):
        print("Cannot create learning record: task has validation errors", file=sys.stderr)
        for error in errors:
            print(f"Error: {error}", file=sys.stderr)
        return 1
    record = task_dir / "learning-record.md"
    if record.is_symlink():
        print(f"{display(record)} is a symlink; refusing to write", file=sys.stderr)
        return 1
    if record.exists() and not args.force:
        print(f"{display(record)} already exists; use --force to overwrite", file=sys.stderr)
        return 1
    values = {
        "id": clean_text(str(manifest.get("id", task_dir.name)), 64),
        "title": clean_text(str(manifest["title"]), 200),
        "owner": clean_text(str(manifest["owner"]), 100),
        "risk": clean_text(str(manifest.get("risk_level", "medium")), 20),
        "date": date.today().isoformat(),
    }
    temp_path: Path | None = None
    try:
        text = render_template("learning-record.md", values)
        with tempfile.NamedTemporaryFile(
            "w",
            encoding="utf-8",
            dir=task_dir,
            prefix=".learning-",
            suffix=".tmp",
            delete=False,
        ) as handle:
            temp_path = Path(handle.name)
            handle.write(text)
        if args.force:
            temp_path.replace(record)
            temp_path = None
        else:
            # Publish complete content without replacing a concurrent creator.
            os.link(temp_path, record)
    except (OSError, ValueError) as error:
        print(f"Cannot write learning record: {error}", file=sys.stderr)
        return 1
    finally:
        if temp_path is not None:
            try:
                temp_path.unlink(missing_ok=True)
            except OSError as error:
                print(f"Warning: cannot remove temporary learning file {temp_path}: {error}", file=sys.stderr)
    if args.json:
        print(
            json.dumps(
                {"path": str(record), "task": str(task_dir), "created": True},
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0
    print(f"Created {display(record)}")
    print("Fill trigger, evidence, lesson, target, scope/expiry, verification, and decision.")
    print(f"Then run: {cli.CHECK_COMMAND} {display(task_dir)}")
    return 0


def cmd_migrate(args: argparse.Namespace) -> int:
    task_dir = Path(args.path).expanduser()
    # Serialize all manifest writers, including migration, with gate decisions.
    try:
        lock = acquire_task_lock(task_dir)
    except (OSError, ValueError, TimeoutError) as error:
        print(f"Cannot migrate task: {error}", file=sys.stderr)
        return 1
    try:
        return migrate_task(task_dir, args)
    finally:
        if lock is not None:
            try:
                lock.rmdir()
            except FileNotFoundError:
                pass


def migrate_task(task_dir: Path, args: argparse.Namespace) -> int:
    errors, _, manifest = validate_task(task_dir)
    migration_compatible_errors = [
        error
        for error in errors
        if "high-risk release decision requires human autonomy approval evidence" not in error
    ]
    if not isinstance(manifest, dict) or migration_compatible_errors:
        print("Cannot migrate task: fix validation errors first.", file=sys.stderr)
        for error in migration_compatible_errors:
            print(f"Error: {error}", file=sys.stderr)
        return 1
    version = manifest.get("schema_version")
    if version == SCHEMA_VERSION:
        if args.json:
            print(
                json.dumps(
                    {
                        "path": str(task_dir),
                        "schema_version": SCHEMA_VERSION,
                        "migrated": False,
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
        else:
            print(f"{display(task_dir)} already uses schema v{SCHEMA_VERSION}.")
        return 0
    if version != LEGACY_SCHEMA_VERSION:
        print(f"Unsupported schema version: {version!r}", file=sys.stderr)
        return 1

    owner = manifest.get("owner")
    risk = manifest.get("risk_level")
    if not is_nonempty_str(owner) or not is_nonempty_str(risk) or risk not in RISK_LEVELS:
        print("Cannot migrate task: owner or risk_level is invalid.", file=sys.stderr)
        return 1
    autonomy = default_autonomy(risk, owner)
    updated = {
        **manifest,
        "schema_version": SCHEMA_VERSION,
        "updated_at": date.today().isoformat(),
        "autonomy": manifest.get("autonomy") if isinstance(manifest.get("autonomy"), dict) else autonomy,
    }

    manifest_path = task_dir / "task.json"
    autonomy_path = task_dir / "autonomy-plan.md"
    if manifest_path.is_symlink() or autonomy_path.is_symlink():
        print("Cannot migrate symlinked task artifacts.", file=sys.stderr)
        return 1

    values = {
        "id": str(manifest.get("id", task_dir.name)),
        "title": clean_text(str(manifest.get("title", "")), 200),
        "owner": clean_text(owner, 100),
        "risk": risk,
        "date": date.today().isoformat(),
    }
    new_plan = None
    if not autonomy_path.exists():
        new_plan = render_template("autonomy-plan.md", values)

    temp_paths: list[Path] = []
    published_plan: Path | None = None
    plan_temp: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", dir=task_dir, prefix=".task-", suffix=".tmp", delete=False
        ) as handle:
            handle.write(json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
            manifest_temp = Path(handle.name)
        temp_paths.append(manifest_temp)
        if new_plan is not None:
            with tempfile.NamedTemporaryFile(
                "w", encoding="utf-8", dir=task_dir, prefix=".autonomy-", suffix=".tmp", delete=False
            ) as handle:
                handle.write(new_plan)
                plan_temp = Path(handle.name)
            temp_paths.append(plan_temp)
        if plan_temp is not None:
            # An editor may have created the plan during migration. Publish without
            # replacing it, so a collision leaves the legacy manifest unchanged.
            os.link(plan_temp, autonomy_path)
            published_plan = autonomy_path
        manifest_temp.replace(manifest_path)
    except (OSError, ValueError) as error:
        if published_plan is not None and plan_temp is not None and os.path.samefile(published_plan, plan_temp):
            published_plan.unlink(missing_ok=True)
        print(f"Cannot migrate task: {error}", file=sys.stderr)
        return 1
    finally:
        for temp_path in temp_paths:
            temp_path.unlink(missing_ok=True)

    release_blocked = any(
        "high-risk release decision requires human autonomy approval evidence" in error
        for error in errors
    )
    if args.json:
        print(
            json.dumps(
                {
                    "path": str(task_dir),
                    "schema_version": SCHEMA_VERSION,
                    "migrated": True,
                    "autonomy_created": new_plan is not None,
                    "release_blocked": release_blocked,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0
    print(f"Migrated {display(task_dir)} to schema v{SCHEMA_VERSION}.")
    print("Default autonomy is approve (suggest for high risk); review autonomy-plan.md before execution.")
    if release_blocked:
        print("Release remains blocked until human approval and evidence are recorded.")
    return 0


def cycle_item(path: Path, revision: str, attempt: int, result: dict, manifest: dict) -> dict:
    from sdlc.core.cycle import active_path, assignment, receipt_path

    gate = next_gate(result["gates"])
    item = assignment(manifest, revision, result["gates"], gate, GATE_EVIDENCE_HINTS.get(gate or "", ()), attempt)
    assignment_id = item.get("assignment")
    if assignment_id is None:
        return item
    receipt = receipt_path(path, assignment_id)
    if receipt.is_file():
        return item | {"action": "owner", "receipt": receipt.relative_to(path).as_posix()}
    if path.parent.name == "work" and os.path.lexists(active_path(path, assignment_id)):
        return item | {"action": "wait"}
    return item


def cycle_queue_items(root: Path, revision: str) -> list[dict]:
    items = []
    for path in find_tasks(root):
        result, manifest = task_result(path)
        if result["errors"] or manifest is None:
            item = {"action": "invalid", "errors": result["errors"]}
        else:
            try:
                item = cycle_item(path, revision, 1, result, manifest)
            except (OSError, TypeError, ValueError) as error:
                item = {"action": "invalid", "errors": [str(error)]}
        items.append({"path": str(path), **item})
    return items
