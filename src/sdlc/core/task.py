"""Task scaffolding, manifest loading and validation."""

from __future__ import annotations

import json
import os
import re
from datetime import date
from pathlib import Path
from typing import TypeGuard

TASK_ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
PLACEHOLDER = re.compile(r"\{\{(\w+)\}\}")
RISK_LEVELS = {"low", "medium", "high"}
AUTONOMY_LEVELS = {"suggest", "approve", "act-with-audit", "autonomous"}
SCHEMA_VERSION = 2
LEGACY_SCHEMA_VERSION = 1
STAGES = (
    "intake",
    "discovery",
    "design",
    "plan",
    "implementation",
    "verification",
    "review",
    "release",
    "operate",
    "learn",
)
GATES = ("intake", "design", "plan", "implementation", "verification", "review", "release")
GATE_STATUSES = {"pending", "pass", "fail", "waived"}
GATE_EVIDENCE_HINTS = {
    "intake": ("task-contract.md",),
    "design": ("design.md", "system-card.md"),
    "plan": ("task-contract.md",),
    "implementation": ("decision-log.md",),
    "verification": ("eval-plan.md",),
    "review": ("risk-register.md",),
    "release": ("release-checklist.md",),
}
ARTIFACTS = (
    "task-contract.md",
    "context-pack.md",
    "design.md",
    "system-card.md",
    "autonomy-plan.md",
    "risk-register.md",
    "eval-plan.md",
    "release-checklist.md",
    "decision-log.md",
)
REQUIRED_HEADINGS = {
    "task-contract.md": (
        "## Goal",
        "## Users",
        "## Acceptance criteria",
        "## Non-goals",
        "## Risks",
        "## Plan",
        "## Stop conditions",
    ),
    "context-pack.md": (
        "## Task",
        "## Relevant context",
        "## Constraints",
        "## Commands",
        "## Out of scope",
        "## Refresh triggers",
    ),
    "design.md": ("## Context", "## Decision", "## Alternatives", "## Risks", "## Rollback"),
    "system-card.md": (
        "## Identification",
        "## Purpose and boundaries",
        "## Data",
        "## Model and tools",
        "## Evaluation",
        "## Human oversight",
        "## Security and privacy",
        "## Operations",
    ),
    "autonomy-plan.md": (
        "## Autonomy level",
        "## Task scope",
        "## Allowed tools and actions",
        "## Explicitly denied",
        "## Budgets",
        "## Human approval",
        "## Stop conditions",
        "## Kill switch and recovery",
        "## Audit and results",
    ),
    "risk-register.md": ("## Risks",),
    "eval-plan.md": ("## Criteria", "## Evidence", "## Results"),
    "release-checklist.md": ("## Checks", "## Rollback", "## Owner"),
    "decision-log.md": ("## Decisions",),
}
# The v1.0.0 system-card template used these headings in schema v2 workspaces.
SYSTEM_CARD_HEADING_ALIASES = {
    "## Identification": "## Идентификация",
    "## Purpose and boundaries": "## Назначение и границы",
    "## Data": "## Данные",
    "## Model and tools": "## Модель и tools",
    "## Evaluation": "## Оценка",
    "## Security and privacy": "## Security и privacy",
    "## Operations": "## Эксплуатация",
}
OPTIONAL_HEADINGS = {
    "learning-record.md": (
        "## Trigger",
        "## Observation",
        "## Evidence",
        "## Lesson",
        "## Proposed change",
        "## Scope and expiry",
        "## Verification",
        "## Decision",
    ),
    "task-brief.md": (
        "## Task",
        "## Context",
        "## Constraints",
        "## Acceptance criteria",
        "## Verification",
        "## Stop conditions",
        "## Report",
    ),
    "review-package.md": (
        "## What changed",
        "## Requirements",
        "## Base and head",
        "## Tests",
        "## Reviewer focus",
        "## Known limitations",
        "## Review rules",
    ),
}


def clean_text(value: str, limit: int) -> str:
    value = value.replace("\x00", "").replace("{{", "").replace("}}", "")
    value = " ".join(value.split())
    return value[:limit].strip()


def default_autonomy(risk: str, owner: str) -> dict:
    return {
        "level": "suggest" if risk == "high" else "approve",
        "owner": owner,
        "max_steps": 20,
        "max_tool_calls": 40,
        "max_retries": 2,
        "max_runtime_minutes": 30,
        "network_access": "disabled",
        "network_allowlist": [],
        "filesystem_scope": ["task workspace"],
        "approval_points": [
            "external publication",
            "production",
            "irreversible data changes",
            "credentials or permissions",
        ],
        "human_approver": "",
        "approval_evidence": "",
        "kill_switch": "Stop the run, revoke active credentials, and preserve the audit record.",
    }


def is_nonempty_str(value: object) -> TypeGuard[str]:
    return isinstance(value, str) and bool(value.strip())


def validate_task_id(task_id: str) -> None:
    if not TASK_ID.fullmatch(task_id):
        raise ValueError("task id must match ^[a-z0-9][a-z0-9-]{0,63}$")


def render_template(name: str, values: dict[str, str]) -> str:
    from sdlc import cli  # tests patch TEMPLATE_DIR on the cli module

    path = cli.TEMPLATE_DIR / name
    if path.is_symlink():
        raise ValueError(f"template must not be a symlink: {path.name}")
    text = path.read_text(encoding="utf-8")
    return PLACEHOLDER.sub(lambda match: values.get(match.group(1), match.group(0)), text)


def without_fenced_code(text: str) -> str:
    text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
    lines: list[str] = []
    fence: str | None = None
    for line in text.splitlines():
        stripped = line.strip()
        if fence is None:
            match = re.match(r"^(`{3,}|~{3,})", stripped)
            if match:
                fence = match.group(1)
                lines.append("")
                continue
        else:
            if re.fullmatch(re.escape(fence[0]) + r"{" + str(len(fence)) + r",}[ \t]*", stripped):
                fence = None
            lines.append("")
            continue
        lines.append(line)
    return "\n".join(lines)


def has_heading(text: str, heading: str) -> bool:
    pattern = r"^" + re.escape(heading) + r"\s*$"
    return re.search(pattern, without_fenced_code(text), re.MULTILINE) is not None


def create_task(
    output: Path,
    task_id: str,
    title: str,
    owner: str,
    risk: str = "medium",
    today: str | None = None,
) -> list[Path]:
    # Local import: check imports task, so a module-level import would be circular.
    from sdlc.core.check import display

    validate_task_id(task_id)
    if risk not in RISK_LEVELS:
        raise ValueError(f"risk must be one of {sorted(RISK_LEVELS)}")
    title = clean_text(title, 200)
    owner = clean_text(owner, 100)
    if not title:
        raise ValueError("title must not be empty")
    if not owner:
        raise ValueError("owner must not be empty")

    if output.is_symlink():
        raise ValueError(f"{display(output)} must not be a symlink")
    if output.exists():
        existing = [path for path in output.iterdir() if path.name != ".DS_Store"]
        if existing:
            raise FileExistsError(f"{display(output)} is not empty")
    today = today or date.today().isoformat()

    manifest = {
        "schema_version": SCHEMA_VERSION,
        "id": task_id,
        "title": title,
        "owner": owner,
        "risk_level": risk,
        "autonomy": default_autonomy(risk, owner),
        "stage": "intake",
        "created_at": today,
        "updated_at": today,
        "gates": {
            gate: {"status": "pending", "owner": "", "evidence": ""}
            for gate in GATES
        },
    }
    values = {
        "id": task_id,
        "title": title,
        "owner": owner,
        "risk": risk,
        "date": today,
        "goal": "Опишите цель и ожидаемый результат.",
        "users": "Опишите пользователей и затронутых лиц.",
    }

    rendered = {artifact: render_template(artifact, values) for artifact in ARTIFACTS}
    written: list[Path] = []
    owned: dict[Path, tuple[int, int, bytes]] = {}
    directory_identity: tuple[int, int] | None = None
    created_here = False
    try:
        try:
            output.mkdir(parents=True, exist_ok=False)
            created_here = True
        except FileExistsError:
            if output.is_symlink():
                raise ValueError(f"{display(output)} must not be a symlink") from None
            existing = [path for path in output.iterdir() if path.name != ".DS_Store"]
            if existing:
                raise FileExistsError(f"{display(output)} is not empty") from None
        directory_stat = output.stat()
        directory_identity = (directory_stat.st_dev, directory_stat.st_ino)
        contents = {
            "task.json": json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
            **rendered,
        }
        for name, text in contents.items():
            current = output.stat()
            if output.is_symlink() or (current.st_dev, current.st_ino) != directory_identity:
                raise ValueError("task output directory changed during creation")
            path = output / name
            payload = text.encode("utf-8")
            with path.open("xb") as handle:
                identity = os.fstat(handle.fileno())
                if handle.write(payload) != len(payload):
                    raise OSError("incomplete artifact write")
            owned[path] = (identity.st_dev, identity.st_ino, payload)
            written.append(path)
    except BaseException:
        # Never recursively remove a workspace: another tool may have added user data.
        try:
            current = output.stat()
            same_directory = (
                not output.is_symlink()
                and directory_identity == (current.st_dev, current.st_ino)
            )
        except OSError:
            same_directory = False
        if same_directory:
            for path, (device, inode, payload) in owned.items():
                try:
                    current = path.lstat()
                    if (
                        not path.is_symlink()
                        and path.is_file()
                        and (current.st_dev, current.st_ino) == (device, inode)
                        and current.st_size == len(payload)
                        and path.read_bytes() == payload
                    ):
                        path.unlink()
                except OSError:
                    pass  # Preserve uncertain files and the original creation error.
            if created_here:
                try:
                    current = output.stat()
                    if not output.is_symlink() and (
                        current.st_dev, current.st_ino
                    ) == directory_identity:
                        output.rmdir()  # Only an empty directory still owned by this call.
                except OSError:
                    pass
        raise
    return written


def _unique_manifest_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def load_manifest(task_dir: Path) -> dict:
    path = task_dir / "task.json"
    data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique_manifest_pairs)
    if not isinstance(data, dict):
        raise TypeError("task.json must contain an object")
    return data


def load_task_schema(path: Path | None = None) -> dict:
    from sdlc import cli  # tests patch TASK_SCHEMA on the cli module

    path = path or cli.TASK_SCHEMA
    if path.is_symlink():
        raise ValueError("task schema must not be a symlink")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise TypeError("task schema must contain an object")
    return data


def _matches_type(value: object, expected: str) -> bool:
    if expected == "object":
        return isinstance(value, dict)
    if expected == "array":
        return isinstance(value, list)
    if expected == "string":
        return isinstance(value, str)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "null":
        return value is None
    return True


def _json_equal(left: object, right: object) -> bool:
    if isinstance(left, bool) or isinstance(right, bool):
        return isinstance(left, bool) and isinstance(right, bool) and left is right
    if isinstance(left, dict) and isinstance(right, dict):
        return left.keys() == right.keys() and all(_json_equal(left[key], right[key]) for key in left)
    if isinstance(left, list) and isinstance(right, list):
        return len(left) == len(right) and all(
            _json_equal(first, second) for first, second in zip(left, right)
        )
    return left == right


def _resolve_schema_ref(root: dict, reference: str) -> dict:
    if not reference.startswith("#/"):
        raise ValueError(f"unsupported schema reference: {reference}")
    node: object = root
    for raw_part in reference[2:].split("/"):
        part = raw_part.replace("~1", "/").replace("~0", "~")
        if not isinstance(node, dict) or part not in node:
            raise ValueError(f"unresolved schema reference: {reference}")
        node = node[part]
    if not isinstance(node, dict):
        raise TypeError(f"schema reference is not an object: {reference}")
    return node


def _validate_schema_value(
    value: object,
    schema: dict,
    json_path: str,
    root: dict,
    manifest_path: Path,
    errors: list[str],
) -> list[str]:
    from sdlc.core.check import display

    if "$ref" in schema:
        target = _resolve_schema_ref(root, str(schema["$ref"]))
        return _validate_schema_value(value, target, json_path, root, manifest_path, errors)

    expected = schema.get("type")
    if expected is not None:
        options = expected if isinstance(expected, list) else [expected]
        if not any(isinstance(option, str) and _matches_type(value, option) for option in options):
            errors.append(f"{display(manifest_path)}: schema: {json_path} must be {expected}")
            return errors

    if "enum" in schema and isinstance(schema["enum"], list) and not any(
        _json_equal(value, allowed) for allowed in schema["enum"]
    ):
        errors.append(
            f"{display(manifest_path)}: schema: {json_path} must be one of {schema['enum']}"
        )

    if isinstance(value, dict):
        required = schema.get("required", [])
        if isinstance(required, list):
            for key in required:
                if isinstance(key, str) and key not in value:
                    errors.append(f"{display(manifest_path)}: schema: {json_path}.{key} is required")
        properties = schema.get("properties", {})
        if not isinstance(properties, dict):
            properties = {}
        additional = schema.get("additionalProperties", True)
        for key, item in value.items():
            child_path = f"{json_path}.{key}"
            if key in properties and isinstance(properties[key], dict):
                _validate_schema_value(item, properties[key], child_path, root, manifest_path, errors)
            elif additional is False:
                errors.append(
                    f"{display(manifest_path)}: schema: {child_path} is not an allowed property"
                )
            elif isinstance(additional, dict):
                _validate_schema_value(item, additional, child_path, root, manifest_path, errors)
    elif isinstance(value, list):
        minimum_items = schema.get("minItems")
        if isinstance(minimum_items, int) and len(value) < minimum_items:
            errors.append(
                f"{display(manifest_path)}: schema: {json_path} must have at least {minimum_items} item(s)"
            )
        items = schema.get("items")
        if isinstance(items, dict):
            for index, item in enumerate(value):
                _validate_schema_value(item, items, f"{json_path}[{index}]", root, manifest_path, errors)
        if schema.get("uniqueItems") is True:
            for index, item in enumerate(value):
                if any(_json_equal(item, other) for other in value[:index]):
                    errors.append(
                        f"{display(manifest_path)}: schema: {json_path}[{index}] must be unique"
                    )
    elif isinstance(value, str):
        minimum_length = schema.get("minLength")
        if isinstance(minimum_length, int) and len(value) < minimum_length:
            errors.append(
                f"{display(manifest_path)}: schema: {json_path} must have at least {minimum_length} character(s)"
            )
        maximum_length = schema.get("maxLength")
        if isinstance(maximum_length, int) and len(value) > maximum_length:
            errors.append(
                f"{display(manifest_path)}: schema: {json_path} must have at most {maximum_length} character(s)"
            )
        pattern = schema.get("pattern")
        if isinstance(pattern, str) and re.search(pattern, value) is None:
            errors.append(f"{display(manifest_path)}: schema: {json_path} does not match {pattern}")
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        minimum = schema.get("minimum")
        if isinstance(minimum, (int, float)) and value < minimum:
            errors.append(f"{display(manifest_path)}: schema: {json_path} must be >= {minimum}")
        maximum = schema.get("maximum")
        if isinstance(maximum, (int, float)) and value > maximum:
            errors.append(f"{display(manifest_path)}: schema: {json_path} must be <= {maximum}")

    return errors


def validate_manifest_schema(manifest: dict, manifest_path: Path, schema: dict | None = None) -> list[str]:
    from sdlc.core.check import display

    root = schema if schema is not None else load_task_schema()
    try:
        return _validate_schema_value(manifest, root, "$", root, manifest_path, [])
    except (TypeError, ValueError) as error:
        return [f"{display(manifest_path)}: schema: {error}"]


def validate_gates(
    manifest: dict,
    manifest_path: Path,
    autonomy: object,
    errors: list[str],
    warnings: list[str],
) -> None:
    from sdlc.core.check import display

    risk_level = manifest.get("risk_level")
    if not isinstance(autonomy, dict):
        autonomy = {}
    gates = manifest.get("gates")
    if not isinstance(gates, dict):
        errors.append(f"{display(manifest_path)}: gates must be an object")
    else:
        for gate in GATES:
            entry = gates.get(gate)
            if not isinstance(entry, dict):
                errors.append(f"{display(manifest_path)}: missing gate {gate}")
                continue
            status = entry.get("status")
            if not is_nonempty_str(status) or status not in GATE_STATUSES:
                errors.append(f"{display(manifest_path)}: gate {gate} has invalid status {status!r}")
                continue
            if status in {"pass", "waived"}:
                owner = entry.get("owner")
                evidence = entry.get("evidence")
                if not is_nonempty_str(owner):
                    errors.append(f"{display(manifest_path)}: gate {gate} is {status} but owner is empty")
                if not is_nonempty_str(evidence):
                    errors.append(f"{display(manifest_path)}: gate {gate} is {status} but evidence is empty")
                elif not any(hint in evidence.lower() for hint in GATE_EVIDENCE_HINTS[gate]):
                    hints = ", ".join(GATE_EVIDENCE_HINTS[gate])
                    errors.append(
                        f"{display(manifest_path)}: gate {gate} is {status} but evidence should reference one of: {hints}"
                    )
            if status == "waived" and not is_nonempty_str(entry.get("reason")):
                errors.append(f"{display(manifest_path)}: gate {gate} is waived but reason is empty")
            if status in {"pending", "fail"}:
                warnings.append(f"gate {gate} is {status}")
        release = gates.get("release")
        # Malformed JSON statuses may be lists or objects; do not hash them.
        if isinstance(release, dict) and release.get("status") in ("pass", "waived"):
            if release.get("status") == "pass":
                for gate in GATES[:-1]:
                    prior = gates.get(gate)
                    if not isinstance(prior, dict) or prior.get("status") not in ("pass", "waived"):
                        errors.append(
                            f"{display(manifest_path)}: release gate is pass but {gate} gate is not pass/waived"
                        )
            if risk_level == "high" and (
                not is_nonempty_str(autonomy.get("human_approver"))
                or not is_nonempty_str(autonomy.get("approval_evidence"))
            ):
                errors.append(
                    f"{display(manifest_path)}: high-risk release decision requires human autonomy approval evidence"
                )


def validate_task(task_dir: Path) -> tuple[list[str], list[str], dict | None]:
    from sdlc import cli  # tests patch TASK_SCHEMA on the cli module
    from sdlc.core.check import display

    errors: list[str] = []
    warnings: list[str] = []
    if task_dir.is_symlink():
        return [f"{display(task_dir)}: symlink not allowed"], warnings, None
    manifest_path = task_dir / "task.json"
    if manifest_path.is_symlink():
        return [f"{display(manifest_path)}: symlink not allowed"], warnings, None
    if not manifest_path.is_file():
        return [f"{display(task_dir)}: missing task.json"], warnings, None
    try:
        manifest = load_manifest(task_dir)
    except (OSError, json.JSONDecodeError, ValueError, TypeError) as error:
        return [f"{display(manifest_path)}: invalid task.json: {error}"], warnings, None

    try:
        task_schema = load_task_schema()
    except (OSError, json.JSONDecodeError, ValueError, TypeError) as error:
        errors.append(f"{display(cli.TASK_SCHEMA)}: cannot load task schema: {error}")
    else:
        errors.extend(validate_manifest_schema(manifest, manifest_path, task_schema))

    schema = manifest.get("schema_version")
    if not (
        isinstance(schema, int)
        and not isinstance(schema, bool)
        and schema in {LEGACY_SCHEMA_VERSION, SCHEMA_VERSION}
    ):
        errors.append(f"{display(manifest_path)}: unsupported schema_version")
    for key in ("id", "title", "owner", "created_at", "updated_at"):
        if not is_nonempty_str(manifest.get(key)):
            errors.append(f"{display(manifest_path)}: {key} must be a non-empty string")
    if is_nonempty_str(manifest.get("id")) and manifest["id"] != task_dir.name:
        errors.append(
            f"{display(manifest_path)}: id {manifest['id']!r} does not match directory {task_dir.name!r}"
        )
    risk_level = manifest.get("risk_level")
    if not is_nonempty_str(risk_level) or risk_level not in RISK_LEVELS:
        errors.append(f"{display(manifest_path)}: risk_level must be low, medium, or high")
    if schema == LEGACY_SCHEMA_VERSION:
        warnings.append(
            "task.json uses schema v1; autonomy is treated as approve/suggest compatibility default. "
            "Run `python3 -m sdlc migrate <task-dir>` to write schema v2."
        )
    autonomy = manifest.get("autonomy")
    if not isinstance(autonomy, dict):
        if schema == LEGACY_SCHEMA_VERSION and is_nonempty_str(risk_level):
            autonomy = default_autonomy(risk_level, str(manifest.get("owner") or ""))
            manifest = {**manifest, "autonomy": autonomy}
        else:
            errors.append(f"{display(manifest_path)}: autonomy must be an object")
            autonomy = {}
    autonomy_level = autonomy.get("level")
    if not is_nonempty_str(autonomy_level) or autonomy_level not in AUTONOMY_LEVELS:
        errors.append(
            f"{display(manifest_path)}: autonomy.level must be one of {sorted(AUTONOMY_LEVELS)}"
        )
    if not is_nonempty_str(autonomy.get("owner")):
        errors.append(f"{display(manifest_path)}: autonomy.owner must be a non-empty string")
    for limit in ("max_steps", "max_tool_calls", "max_runtime_minutes"):
        value = autonomy.get(limit)
        if not (isinstance(value, int) and not isinstance(value, bool) and value > 0):
            errors.append(f"{display(manifest_path)}: autonomy.{limit} must be a positive integer")
    if "quorum" in autonomy and not (
        isinstance(autonomy["quorum"], int) and not isinstance(autonomy["quorum"], bool) and autonomy["quorum"] > 0
    ):
        errors.append(f"{display(manifest_path)}: autonomy.quorum must be a positive integer")
    max_retries = autonomy.get("max_retries")
    if not (isinstance(max_retries, int) and not isinstance(max_retries, bool) and max_retries >= 0):
        errors.append(f"{display(manifest_path)}: autonomy.max_retries must be a non-negative integer")
    network_access = autonomy.get("network_access")
    if not is_nonempty_str(network_access) or network_access not in {
        "disabled",
        "allowlisted",
        "required",
    }:
        errors.append(
            f"{display(manifest_path)}: autonomy.network_access must be disabled, allowlisted, or required"
        )
        network_access = None
    filesystem_scope = autonomy.get("filesystem_scope")
    if not isinstance(filesystem_scope, list) or not filesystem_scope or not all(
        is_nonempty_str(item) for item in filesystem_scope
    ):
        errors.append(f"{display(manifest_path)}: autonomy.filesystem_scope must be a non-empty string list")
    approval_points = autonomy.get("approval_points")
    if not isinstance(approval_points, list) or not approval_points or not all(
        is_nonempty_str(item) for item in approval_points
    ):
        errors.append(f"{display(manifest_path)}: autonomy.approval_points must be a non-empty string list")
    if not is_nonempty_str(autonomy.get("kill_switch")):
        errors.append(f"{display(manifest_path)}: autonomy.kill_switch must be documented")
    network_allowlist = autonomy.get("network_allowlist")
    if not isinstance(network_allowlist, list) or not all(
        is_nonempty_str(item) for item in network_allowlist
    ):
        errors.append(f"{display(manifest_path)}: autonomy.network_allowlist must be a string list")
    elif network_access in {"allowlisted", "required"} and not network_allowlist:
        errors.append(
            f"{display(manifest_path)}: network allowlist is required when network access is enabled"
        )
    requires_explicit_approval = autonomy_level == "autonomous" or (
        risk_level == "high" and autonomy_level == "act-with-audit"
    )
    if requires_explicit_approval and (
        not is_nonempty_str(autonomy.get("human_approver"))
        or not is_nonempty_str(autonomy.get("approval_evidence"))
    ):
        errors.append(f"{display(manifest_path)}: this autonomy/risk combination requires human approval evidence")
    stage = manifest.get("stage")
    if not is_nonempty_str(stage) or stage not in STAGES:
        errors.append(f"{display(manifest_path)}: unknown stage {stage!r}")

    validate_gates(manifest, manifest_path, autonomy, errors, warnings)

    for artifact in ARTIFACTS:
        path = task_dir / artifact
        if (
            artifact == "autonomy-plan.md"
            and schema == LEGACY_SCHEMA_VERSION
            and not path.exists()
        ):
            warnings.append(
                "autonomy-plan.md is absent in schema v1; migrate the workspace before enabling autonomous actions"
            )
            continue
        if path.is_symlink():
            errors.append(f"{display(path)}: symlink not allowed")
            continue
        if not path.is_file():
            errors.append(f"{display(task_dir)}: missing {artifact}")
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as error:
            errors.append(f"{display(path)}: unreadable: {error}")
            continue
        for heading in REQUIRED_HEADINGS[artifact]:
            alias = SYSTEM_CARD_HEADING_ALIASES.get(heading) if artifact == "system-card.md" else None
            if not has_heading(text, heading) and (alias is None or not has_heading(text, alias)):
                errors.append(f"{display(path)}: missing heading {heading}")
        if "{{" in text or "}}" in text:
            errors.append(f"{display(path)}: unreplaced placeholder")

    for artifact, headings in OPTIONAL_HEADINGS.items():
        path = task_dir / artifact
        if path.is_symlink():
            errors.append(f"{display(path)}: symlink not allowed")
            continue
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as error:
            errors.append(f"{display(path)}: unreadable: {error}")
            continue
        for heading in headings:
            if not has_heading(text, heading):
                errors.append(f"{display(path)}: missing heading {heading}")
        if "{{" in text or "}}" in text:
            errors.append(f"{display(path)}: unreplaced placeholder")

    return errors, warnings, manifest


def gate_report(manifest: dict | None) -> dict[str, str]:
    if not isinstance(manifest, dict) or not isinstance(manifest.get("gates"), dict):
        return {}
    report: dict[str, str] = {}
    for gate in GATES:
        entry = manifest["gates"].get(gate)
        if isinstance(entry, dict) and isinstance(entry.get("status"), str):
            report[gate] = entry["status"]
        else:
            report[gate] = "invalid"
    return report


def next_gate(report: dict[str, str]) -> str | None:
    for gate in GATES:
        if report.get(gate) not in {"pass", "waived"}:
            return gate
    return None
