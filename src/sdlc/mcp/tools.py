"""Narrow local tools backed by the same core as the CLI."""

import os
from datetime import UTC, datetime
from pathlib import Path

from sdlc.core.check import check_command_hint, task_result
from sdlc.core.evidence import acquire_task_lock, write_evidence
from sdlc.core.task import SCHEMA_VERSION, create_task


def tool_definitions() -> dict:
    text = {"type": "string", "minLength": 1}
    specs = {
        "sdlc_status": ("Get task status", {"task_dir": text}),
        "sdlc_check": ("Check task gates", {"task_dir": text}),
        "sdlc_task_create": ("Create a task", {"work_dir": text, "id": text, "title": text,
                                                 "owner": text, "risk": {"enum": ["low", "medium", "high"]}}),
        "sdlc_evidence_record": ("Record a caller-reported test result; does not execute the test",
                                 {"task_dir": text, "label": text, "revision": text,
                                  "command": text, "exit_code": {"type": "integer", "minimum": 0, "maximum": 255}}),
    }
    return {name: {"name": name, "description": description,
                   "inputSchema": {"type": "object", "properties": properties,
                                   "required": list(properties), "additionalProperties": False}}
            for name, (description, properties) in specs.items()}


def scoped_path(value: str) -> Path:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("path must be a non-empty string")
    root = Path.cwd().resolve()
    path = Path(value).expanduser()
    path = path if path.is_absolute() else root / path
    if path.is_symlink():
        raise ValueError("path must not be a symlink")
    path = path.resolve()
    if not path.is_relative_to(root):
        raise PermissionError("path is outside the working directory")
    return path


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


def call_tool(name: str, arguments: dict) -> dict:
    definitions = tool_definitions()
    if name not in definitions or not isinstance(arguments, dict):
        raise ValueError("unknown tool or invalid arguments")
    schema = definitions[name]["inputSchema"]
    if set(arguments) != set(schema["required"]):
        raise ValueError("missing or unexpected tool arguments")
    for key, rule in schema["properties"].items():
        value = arguments[key]
        if ((rule.get("type") == "string" and (not isinstance(value, str) or not value.strip()))
                or (rule.get("type") == "integer" and (type(value) is not int or not 0 <= value <= 255))
                or ("enum" in rule and value not in rule["enum"])):
            raise ValueError(f"invalid argument: {key}")
    if name == "sdlc_task_create":
        root = scoped_path(arguments["work_dir"])
        task = scoped_path(str(root / arguments["id"]))
        files = create_task(task, arguments["id"], arguments["title"], arguments["owner"], arguments["risk"])
        return {"shape": "init", "data": {"path": str(task), "schema_version": SCHEMA_VERSION,
                                         "files": list(map(str, files)),
                                         "next": [f"fill task-contract.md, then update gates in {task / 'task.json'}",
                                                  check_command_hint(str(task))]}}
    task = scoped_path(arguments["task_dir"])
    if name in {"sdlc_status", "sdlc_check"}:
        result, _ = read_task(task)
        return {"shape": "status", "data": result} if name == "sdlc_status" else {"shape": "check", "data": [result]}
    lock = acquire_task_lock(task)
    if lock is None:
        raise ValueError("task directory does not exist or is a symlink")
    try:
        result, manifest = task_result(task)
        if result["errors"] or manifest is None:
            raise ValueError("Cannot record evidence: " + "; ".join(result["errors"]))
        payload = {"kind": "test", "revision": arguments["revision"].strip(),
                   "label": arguments["label"].strip(), "exit_code": arguments["exit_code"],
                   "command": arguments["command"].strip(), "source": "caller-reported",
                   "recorded_at": datetime.now(UTC).isoformat(timespec="seconds")}
        record = write_evidence(task, payload)
        return {"shape": "evidence", "data": {"path": str(record), "kind": "test",
                                               "revision": payload["revision"], "exit_code": payload["exit_code"]}}
    finally:
        lock.rmdir()
