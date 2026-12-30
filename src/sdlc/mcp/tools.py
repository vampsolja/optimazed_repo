"""Narrow local tools backed by the same core as the CLI."""

from datetime import UTC, datetime

from sdlc.core.check import check_command_hint, read_task, task_result
from sdlc.core.evidence import acquire_task_lock, write_evidence
from sdlc.core.paths import scoped_path
from sdlc.core.task import SCHEMA_VERSION, create_task


def tool_definitions(worker_enabled: bool = False) -> dict:
    text = {"type": "string", "minLength": 1}
    specs = {
        "sdlc_status": ("Read-only status for an existing task directory; does not change gates", {"task_dir": text}),
        "sdlc_check": ("Read-only gate check for an existing task directory; does not change gates", {"task_dir": text}),
        "sdlc_task_create": ("Write a new task workspace with pending gates",
                             {"work_dir": text, "id": text, "title": text, "owner": text,
                              "risk": {"enum": ["low", "medium", "high"]}}),
        "sdlc_evidence_record": ("Write a caller-reported test result; does not execute the test or approve gates",
                                 {"task_dir": text, "label": text, "revision": text,
                                  "command": text, "exit_code": {"type": "integer", "minimum": 0, "maximum": 255}}),
    }
    if worker_enabled:
        specs.update({
            "sdlc_cycle_schedule": (("Schedule the next task using owner-configured routes; "
                                     "may launch a worker and incur provider charges"), {"revision": text}),
            "sdlc_cycle_recover": (("Clear the active claim after the worker and runner stop; preserve an existing receipt "
                                    "or write a recovery receipt; does not restart or retry the interrupted attempt"),
                                   {"task_dir": text, "revision": text, "assignment": text, "reason": text,
                                    "attempt": {"type": "integer", "minimum": 1}}),
        })
    return {name: {"name": name, "description": description,
                   "annotations": {"readOnlyHint": name in {"sdlc_status", "sdlc_check"}},
                   "inputSchema": {"type": "object", "properties": properties,
                                   "required": list(properties), "additionalProperties": False}}
            for name, (description, properties) in specs.items()}




def call_tool(name: str, arguments: dict, routes: dict | None = None) -> dict:
    definitions = tool_definitions(worker_enabled=routes is not None)
    if name not in definitions or not isinstance(arguments, dict):
        raise ValueError("unknown tool or invalid arguments")
    schema = definitions[name]["inputSchema"]
    if set(arguments) != set(schema["required"]):
        raise ValueError("missing or unexpected tool arguments")
    for key, rule in schema["properties"].items():
        value = arguments[key]
        if ((rule.get("type") == "string" and (not isinstance(value, str) or not value.strip()))
                or (rule.get("type") == "integer" and
                    (type(value) is not int or value < rule.get("minimum", 0)
                     or ("maximum" in rule and value > rule["maximum"])))
                or ("enum" in rule and value not in rule["enum"])):
            raise ValueError(f"invalid argument: {key}")
    if name == "sdlc_cycle_schedule":
        from sdlc.core.evidence import cycle_queue_items
        from sdlc.core.scheduler import schedule

        if routes is None:
            raise PermissionError("worker routes are not configured")
        root = scoped_path("work")
        result = schedule(root, routes, lambda revision: cycle_queue_items(root, revision), arguments["revision"].strip())
        return {"shape": "cycle_schedule", "data": result}
    if name == "sdlc_cycle_recover":
        from types import SimpleNamespace

        from sdlc.core.evidence import cycle_item
        from sdlc.core.worker import recover

        task = scoped_path(arguments["task_dir"])
        if task.parent != scoped_path("work"):
            raise PermissionError("recovery requires a task directly under project work")
        result, manifest = read_task(task)
        if result["errors"] or manifest is None:
            raise ValueError("invalid task")
        item = cycle_item(task, arguments["revision"].strip(), arguments["attempt"], result, manifest)
        args = SimpleNamespace(assignment=arguments["assignment"], reason=arguments["reason"])
        receipt = recover(task, item, args)
        return {"shape": "cycle_recover", "data": {"path": str(receipt)}}
    if name == "sdlc_task_create":
        root = scoped_path(arguments["work_dir"])
        task = scoped_path(str(root / arguments["id"]))
        files = create_task(task, arguments["id"], arguments["title"], arguments["owner"], arguments["risk"])
        return {"shape": "init", "data": {"path": str(task), "schema_version": SCHEMA_VERSION,
                                         "files": list(map(str, files)),
                                         "next": [f"fill task-contract.md, then update gates in {task / 'task.json'}",
                                                  check_command_hint(str(task), standalone=True)]}}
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
