"""Read-only discovery of learning records; decisions remain human-owned."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
import sys
import tempfile
from datetime import date
from pathlib import Path, PureWindowsPath

from sdlc.core.task import clean_text, render_template, validate_task, without_fenced_code

MAX_RECORD_BYTES = 256 * 1024
MAX_SNAPSHOT_BYTES = 4 * 1024 * 1024
# A Markdown level-two section ends at the next level-one or level-two ATX heading.
SECTION_BOUNDARY = r"(?m)^ {0,3}#{1,2}(?:[ \t]+|$)"
RESEARCH_FIELDS = ("question", "scope", "alternative", "baseline", "experiment", "result",
                   "evidence", "risks", "limitations", "rollback", "owner")


def _unique_pairs(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def publish_new_text(path: Path, text: str) -> None:
    """Publish complete content without replacing a concurrent or existing file."""
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent,
                                         prefix=".learning-", suffix=".tmp", delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(text)
        os.link(temporary, path)
    finally:
        if temporary is not None:
            try:
                temporary.unlink(missing_ok=True)
            except OSError as error:
                print(f"Warning: cannot remove temporary learning file {temporary}: {error}", file=sys.stderr)


def research_issues(record: object, today: date) -> list[str]:
    if not isinstance(record, dict):
        return ["record must be an object"]
    issues = []
    if type(record.get("version")) is not int or record["version"] != 1:
        issues.append("unsupported record version")
    for key in ("topic", *RESEARCH_FIELDS):
        if not isinstance(record.get(key), str) or not record[key].strip():
            issues.append(f"{key} is missing")
    topic = record.get("topic")
    if isinstance(topic, str):
        if len(topic) > 200:
            issues.append("topic exceeds 200 characters")
        try:
            topic.encode("utf-8")
        except UnicodeEncodeError:
            issues.append("topic is not valid UTF-8")
    source = record.get("source")
    if not isinstance(source, dict):
        return [*issues, "source is missing"]
    for key in ("label", "version", "platform"):
        if not isinstance(source.get(key), str) or not source[key].strip():
            issues.append(f"source.{key} is missing")
    if source.get("status") != "ok":
        issues.append("source.status is not ok")
    try:
        raw = source.get("checked_on")
        if not isinstance(raw, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw):
            raise ValueError("invalid date")
        age = (today - date.fromisoformat(raw)).days
        if age < 0:
            issues.append("source.checked_on is in the future")
        elif age > 14:
            issues.append("source.checked_on is stale")
    except ValueError:
        issues.append("source.checked_on is invalid")
    return issues


def read_research(record_path: Path) -> object:
    if not stat.S_ISREG(record_path.lstat().st_mode):
        raise ValueError("record must be a regular file, not a symlink")
    with record_path.open("rb") as stream:
        raw = stream.read(MAX_RECORD_BYTES + 1)
    if len(raw) > MAX_RECORD_BYTES:
        raise ValueError("record exceeds size limit")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_pairs)


def snapshot_digest(path: Path) -> str:
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError("snapshot must be a regular file, not a symlink")
    with path.open("rb") as stream:
        raw = stream.read(MAX_SNAPSHOT_BYTES + 1)
    if len(raw) > MAX_SNAPSHOT_BYTES:
        raise ValueError("snapshot exceeds size limit")
    return hashlib.sha256(raw).hexdigest()


def snapshot_issues(record: object, task: Path) -> list[str]:
    if not isinstance(record, dict) or not isinstance(record.get("source"), dict):
        return []
    source = record["source"]
    if "snapshot" not in source and "snapshot_sha256" not in source:
        return []
    name = source.get("snapshot")
    expected = source.get("snapshot_sha256")
    if (not isinstance(name, str) or not name or name in {".", ".."} or PureWindowsPath(name).drive or
            PureWindowsPath(name).is_reserved() or name.rstrip(" .") != name or ":" in name or
            "/" in name or "\\" in name or not isinstance(expected, str) or
            not re.fullmatch(r"[0-9a-f]{64}", expected)):
        return ["source snapshot configuration is invalid"]
    try:
        actual = snapshot_digest(task / name)
    except (OSError, ValueError):
        return ["source snapshot cannot be read"]
    return ["source snapshot changed; recheck research"] if actual != expected else []


def cmd_technology_fingerprint(args: argparse.Namespace) -> int:
    try:
        digest = snapshot_digest(Path(args.path).expanduser())
    except (OSError, ValueError) as error:
        print(f"Cannot fingerprint snapshot: {error}", file=sys.stderr)
        return 1
    print(json.dumps({"sha256": digest}))
    return 0


def cmd_technology_scan(args: argparse.Namespace) -> int:
    root = Path(args.root or "work").expanduser()
    if args.root is None and not root.exists() and not root.is_symlink():
        print(json.dumps({"records": [], "errors": []}))
        return 0
    if root.is_symlink() or not root.is_dir():
        print("Technology scan requires a non-symlink directory.", file=sys.stderr)
        return 1
    records = []
    errors = []
    try:
        for task in sorted(root.iterdir()):
            if task.is_symlink():
                errors.append({"path": str(task), "error": "task symlink refused"})
                continue
            if not task.is_dir():
                continue
            path = task / "technology-research.json"
            if not path.exists() and not path.is_symlink():
                continue
            try:
                record = read_research(path)
                issues = research_issues(record, date.today()) + snapshot_issues(record, task)
                records.append({"path": str(path), "ready_for_review": not issues, "issues": issues})
            except (OSError, UnicodeError, ValueError, RecursionError) as error:
                errors.append({"path": str(path), "error": str(error)})
    except OSError as error:
        print(f"Cannot scan research records: {error}", file=sys.stderr)
        return 1
    print(json.dumps({"records": records, "errors": errors}, ensure_ascii=False, indent=2))
    return int(bool(errors))


def cmd_technology(args: argparse.Namespace) -> int:
    task = Path(args.path).expanduser()
    record_path = task / "technology-research.json"
    if task.is_symlink() or not task.is_dir():
        print("Technology research requires a non-symlink task directory.", file=sys.stderr)
        return 1
    if args.technology_action == "init":
        topic = args.topic.strip()
        if not topic or len(topic) > 200 or any(ord(char) < 32 for char in topic):
            print("Provide a topic of at most 200 characters on one line.", file=sys.stderr)
            return 1
        errors, _, _ = validate_task(task)
        if errors:
            print("Cannot create research record: task has validation errors.", file=sys.stderr)
            return 1
        record = {"version": 1, "topic": topic, **dict.fromkeys(RESEARCH_FIELDS, ""),
                  "source": {"label": "", "status": "skipped-unconfigured", "checked_on": "",
                             "version": "", "platform": ""}}
        try:
            publish_new_text(record_path, json.dumps(record, ensure_ascii=False, indent=2) + "\n")
        except (OSError, UnicodeError) as error:
            print(f"Cannot create research record: {error}", file=sys.stderr)
            return 1
        print(json.dumps({"path": str(record_path), "created": True}, ensure_ascii=False))
        return 0
    try:
        before = snapshot_digest(record_path) if args.technology_action == "propose" else None
        record = read_research(record_path)
        issues = research_issues(record, date.today()) + snapshot_issues(record, task)
        if args.technology_action == "propose":
            if issues:
                print(json.dumps({"created": False, "issues": issues}, ensure_ascii=False), file=sys.stderr)
                return 1
            if not isinstance(record, dict):
                raise ValueError("research record must be an object")
            errors, _, manifest = validate_task(task)
            if errors or not isinstance(manifest, dict):
                raise ValueError("task has validation errors")
            topic = record["topic"]
            # JSON quoting keeps the caller-supplied topic on one Markdown line.
            quoted_topic = (json.dumps(topic, ensure_ascii=False).replace("`", "\\u0060")
                            .replace("\u0085", "\\u0085").replace("\u2028", "\\u2028")
                            .replace("\u2029", "\\u2029"))
            digest = snapshot_digest(record_path)
            if digest != before:
                raise ValueError("research record changed during proposal")
            values = {"id": clean_text(str(manifest.get("id", task.name)), 64),
                      "title": clean_text(str(manifest["title"]), 200),
                      "owner": clean_text(str(manifest["owner"]), 100),
                      "risk": clean_text(str(manifest.get("risk_level", "medium")), 20),
                      "date": date.today().isoformat()}
            content = render_template("learning-record.md", values)
            content = content.replace("- Link to the artifact:",
                                      "- Link to the artifact: technology-research.json\n"
                                      f"- Research SHA-256: {digest}\n- Topic: `{quoted_topic}`")
            content = content.replace("- Status: proposed | accepted | rejected | retired.", "- Status: proposed")
            if digest != snapshot_digest(record_path):
                raise ValueError("research record changed during proposal")
            output = task / "learning-record.md"
            publish_new_text(output, content)
            print(json.dumps({"path": str(output), "created": True, "status": "proposed"}, ensure_ascii=False))
            return 0
    except (OSError, UnicodeError, ValueError, RecursionError) as error:
        print(f"Cannot read research record: {error}", file=sys.stderr)
        return 1
    print(json.dumps({"path": str(record_path), "ready_for_review": not issues, "issues": issues},
                     ensure_ascii=False, indent=2))
    return int(bool(issues))


def record_metadata(text: str, today: date) -> tuple[str, str]:
    """Interpret only an unambiguous decision section, never infer approval."""
    sections = re.split(r"(?m)^## Decision[ \t]*$", without_fenced_code(text))
    if len(sections) != 2:
        return "unknown", "unknown"
    decision = re.split(SECTION_BOUNDARY, sections[1], maxsplit=1)[0]
    statuses = re.findall(r"(?m)^- Status:[ \t]*(.*)$", decision)
    dates = re.findall(r"(?m)^- Review date:[ \t]*(.*)$", decision)
    status = statuses[0].strip() if len(statuses) == 1 else "unknown"
    if status not in {"proposed", "accepted", "rejected", "retired"}:
        status = "unknown"
    try:
        value = dates[0].strip() if len(dates) == 1 else ""
        review_date = date.fromisoformat(value) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value) else None
    except ValueError:
        review_date = None
    freshness = "unknown" if review_date is None else "due" if review_date <= today else "scheduled"
    return status, freshness


def research_provenance(text: str, task: Path, today: date) -> str:
    """Check local linkage and freshness, not authenticity or approval."""
    clean = without_fenced_code(text)
    markers = re.findall(r"(?m)^- Research SHA-256:[ \t]*(.*)$", clean)
    if not markers:
        return "unlinked"
    sections = re.split(r"(?m)^## Evidence[ \t]*$", clean)
    if len(markers) != 1 or len(sections) != 2 or not re.fullmatch(r"[0-9a-f]{64}", markers[0].strip()):
        return "invalid"
    evidence = re.split(SECTION_BOUNDARY, sections[1], maxsplit=1)[0]
    links = re.findall(r"(?m)^- Link to the artifact:[ \t]*(.*)$", evidence)
    hashes = re.findall(r"(?m)^- Research SHA-256:[ \t]*(.*)$", evidence)
    if len(links) != 1 or links[0].strip() != "technology-research.json" or len(hashes) != 1:
        return "invalid"
    path = task / "technology-research.json"
    try:
        digest = snapshot_digest(path)
        record = read_research(path)
        if digest != snapshot_digest(path):
            return "unavailable"
    except (OSError, UnicodeError, ValueError, RecursionError):
        return "unavailable"
    if digest != markers[0].strip():
        return "changed"
    if research_issues(record, today) or snapshot_issues(record, task):
        return "review-needed"
    return "consistent"


def cmd_learning_search(args: argparse.Namespace) -> int:
    root = Path(args.root).expanduser()
    if root.is_symlink() or not root.is_dir() or not args.query.strip():
        print("Provide a non-symlink task root and a non-empty query.", file=sys.stderr)
        return 1
    matches = []
    errors = []
    try:
        entries = sorted(root.iterdir())
        for task in entries:
            if task.is_symlink():
                errors.append(f"{task}: task symlink refused")
                continue
            if not task.is_dir():
                continue
            record = task / "learning-record.md"
            try:
                mode = record.lstat().st_mode
            except FileNotFoundError:
                continue
            except OSError as error:
                errors.append(f"{record}: {error}")
                continue
            try:
                if not stat.S_ISREG(mode):
                    raise ValueError("record must be a regular file, not a symlink")
                with record.open("rb") as stream:
                    raw = stream.read(MAX_RECORD_BYTES + 1)
                if len(raw) > MAX_RECORD_BYTES:
                    raise ValueError("record exceeds size limit")
                content = raw.decode("utf-8")
            except (OSError, UnicodeError, ValueError) as error:
                errors.append(f"{record}: {error}")
                continue
            searchable = [content]
            for line in without_fenced_code(content).splitlines():
                if line.startswith('- Topic: `') and line.endswith('`'):
                    try:
                        topic = json.loads(line[len('- Topic: `'):-1])
                    except (ValueError, RecursionError):
                        continue
                    if isinstance(topic, str):
                        searchable.append(topic)
            if any(args.query.casefold() in text.casefold() for text in searchable):
                status, freshness = record_metadata(content, date.today())
                item = {"path": str(record), "status": status, "review": freshness}
                if args.verify:
                    item["provenance"] = research_provenance(content, task, date.today())
                    if item["provenance"] == "unavailable":
                        errors.append(f"{record}: linked research unavailable")
                matches.append(item)
    except OSError as error:
        print(f"Cannot search learning records: {error}", file=sys.stderr)
        return 1
    print(json.dumps({"matches": matches, "errors": errors}, ensure_ascii=False, indent=2))
    return int(bool(errors))
