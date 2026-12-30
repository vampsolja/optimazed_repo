#!/usr/bin/env python3
"""Scaffold and validate AI SDLC task workspaces."""

from __future__ import annotations

import argparse
import json
import signal
import subprocess
import sys
import tempfile  # noqa: F401  (tests read and patch tempfile through the cli module)
import time
from datetime import date  # noqa: F401  (tests read date.today() through the cli module)
from pathlib import Path

# The re-exports below keep the cli module surface intact for tests that bind the
# CLI as `from sdlc import cli as sdlc` and read moved names from that module.
from sdlc.core.check import (
    check_command_hint,  # noqa: F401
    cmd_check,
    cmd_new,
    cmd_status,
    display,  # noqa: F401
    find_all_tasks,  # noqa: F401
    find_tasks,  # noqa: F401
    print_report,  # noqa: F401
    task_result,
)
from sdlc.core.evidence import (
    GATE_LOCK,  # noqa: F401
    GATE_LOCK_POLL_SECONDS,  # noqa: F401
    GATE_LOCK_TIMEOUT_SECONDS,  # noqa: F401
    acquire_task_lock,  # noqa: F401
    cmd_evidence,
    cmd_gate,
    cmd_learn,
    cmd_migrate,
    cmd_review_packet,
    cycle_item,
    cycle_queue_items,
    record_gate_decision,  # noqa: F401
)
from sdlc.core.learning import cmd_learning_search, cmd_technology, cmd_technology_fingerprint, cmd_technology_scan
from sdlc.core.task import (
    ARTIFACTS,  # noqa: F401
    AUTONOMY_LEVELS,  # noqa: F401
    GATE_EVIDENCE_HINTS,  # noqa: F401
    GATE_STATUSES,
    GATES,
    LEGACY_SCHEMA_VERSION,  # noqa: F401
    OPTIONAL_HEADINGS,  # noqa: F401
    PLACEHOLDER,  # noqa: F401
    REQUIRED_HEADINGS,  # noqa: F401
    RISK_LEVELS,
    SCHEMA_VERSION,  # noqa: F401
    STAGES,  # noqa: F401
    SYSTEM_CARD_HEADING_ALIASES,  # noqa: F401
    TASK_ID,  # noqa: F401
    clean_text,  # noqa: F401
    create_task,  # noqa: F401
    default_autonomy,  # noqa: F401
    gate_report,  # noqa: F401
    has_heading,  # noqa: F401
    is_nonempty_str,  # noqa: F401
    load_manifest,  # noqa: F401
    load_task_schema,  # noqa: F401
    next_gate,  # noqa: F401
    render_template,  # noqa: F401
    validate_gates,  # noqa: F401
    validate_manifest_schema,  # noqa: F401
    validate_task,
    validate_task_id,  # noqa: F401
    without_fenced_code,  # noqa: F401
)

__version__ = "1.4.0"

PACKAGE_DIR = Path(__file__).resolve().parent
_CHECKOUT_ROOT = PACKAGE_DIR.parent.parent
ROOT = _CHECKOUT_ROOT if (_CHECKOUT_ROOT / "pyproject.toml").is_file() else None
BUNDLED_RESOURCES = PACKAGE_DIR.parent / "optimazed_sdlc_resources"
INSTALLED = BUNDLED_RESOURCES.is_dir()
RESOURCE_DIR = BUNDLED_RESOURCES if INSTALLED else ROOT / "docs" / "sdlc"  # pyright: ignore
TEMPLATE_DIR = RESOURCE_DIR / "templates"
DEFAULT_WORK_DIR = Path("work") if INSTALLED else ROOT / "work"  # pyright: ignore
DEFAULT_CHECK_ROOTS = [DEFAULT_WORK_DIR] if INSTALLED else [ROOT / "examples", DEFAULT_WORK_DIR]  # pyright: ignore
CHECK_COMMAND = "sdlc check" if INSTALLED else "python3 -m sdlc check"
TASK_SCHEMA = TEMPLATE_DIR.parent / "task.schema.json"


def cmd_cycle_queue(args: argparse.Namespace) -> int:
    revision = args.revision.strip()
    if not revision:
        print("Cycle requires a non-empty revision.", file=sys.stderr)
        return 1
    root = Path(args.root).expanduser() if args.root else DEFAULT_WORK_DIR
    if args.root and not root.is_dir():
        print(f"Cycle queue root is not a directory: {root}", file=sys.stderr)
        return 1
    items = cycle_queue_items(root, revision)
    print(json.dumps(items, ensure_ascii=False, indent=2))
    return int(any(item["action"] == "invalid" for item in items))


def cmd_cycle_schedule(args: argparse.Namespace) -> int:
    import math

    from sdlc.core.scheduler import load_routes, schedule

    root = Path(args.root).expanduser().absolute()
    revision = args.revision.strip() if args.revision is not None else None
    if revision == "" or not math.isfinite(args.interval) or args.interval < 0:
        print("Specify a revision or follow HEAD and use a finite, non-negative interval.", file=sys.stderr)
        return 1
    previous = None
    try:
        routes = load_routes(Path(args.config).expanduser())
        while True:
            result = schedule(
                root, routes, lambda current: cycle_queue_items(root, current), revision,
            )
            if result != previous:
                print(json.dumps(result, ensure_ascii=False), flush=True)
            if any(item["action"] == "invalid" for item in result.get("items", [])):
                return 1
            if not args.interval:
                return 0
            previous = result
            time.sleep(args.interval)
    except KeyboardInterrupt:
        return 130
    except (OSError, TypeError, ValueError, subprocess.TimeoutExpired) as error:
        print(f"Cycle: {error}", file=sys.stderr)
        return 1


def cmd_cycle(args: argparse.Namespace) -> int:
    from sdlc.core.cycle import AGENT_ACTIONS, REPORT_LIMIT, write_receipt

    path = Path(args.path).expanduser().absolute()
    result, manifest = task_result(path)
    if result["errors"] or manifest is None:
        for error in result["errors"]:
            print(error, file=sys.stderr)
        return 1
    revision = args.revision.strip()
    if not revision or args.attempt < 1:
        print("Cycle requires a non-empty revision and a positive attempt.", file=sys.stderr)
        return 1
    try:
        item = cycle_item(path, revision, args.attempt, result, manifest)
        if args.cycle_action == "record":
            if item.get("assignment") != args.assignment:
                raise ValueError("assignment is stale or no agent can act on this gate")
            if item["action"] == "wait":
                raise ValueError("the managed attempt has an active marker")
            if item["action"] not in AGENT_ACTIONS:
                raise ValueError("this assignment already has a receipt")
            report = sys.stdin.read(REPORT_LIMIT + 1)
            output = write_receipt(path, item, args.harness, args.model, args.exit_code, report)
            print(f"Recorded {output.relative_to(path)}")
        elif args.cycle_action == "recover":
            from sdlc.core.worker import recover

            output = recover(path, item, args)
            print(f"Recovered worker claim; receipt: {output.relative_to(path)}")
        elif args.cycle_action in {"dispatch", "exec", "deepseek"}:
            from sdlc.adapters import base
            from sdlc.core.worker import check_worker_args, execute, external_command, launch_worker

            if args.cycle_action == "deepseek":
                base.resolve("deepseek").configure_exec(args)
                args.assignment = item.get("assignment")
                if args.assignment is None:
                    print(json.dumps(item, ensure_ascii=False, indent=2))
                    return 0
            check_worker_args(path, item, args)
            if item["action"] in AGENT_ACTIONS:
                if args.cycle_action == "dispatch":
                    command = external_command(path, item, args)
                    print(json.dumps(launch_worker(path, item, command)))
                    return 0
                return execute(path, item, args)
            print(json.dumps(item, ensure_ascii=False, indent=2))
        elif args.cycle_action == "run" and args.expect_assignment and args.expect_assignment != item.get("assignment"):
            raise ValueError("the scheduled OpenCode assignment changed before launch")
        elif args.cycle_action == "run" and item["action"] in AGENT_ACTIONS:
            from sdlc.adapters import base

            return base.resolve("opencode").run_assignment(path, manifest, item, args)
        else:
            print(json.dumps(item, ensure_ascii=False, indent=2))
    except (OSError, TypeError, ValueError) as error:
        print(f"Cycle: {error}", file=sys.stderr)
        return 1
    return 0


def cmd_run_opencode(args: argparse.Namespace) -> int:
    from sdlc.adapters import base

    path = Path(args.path).expanduser().absolute()
    errors, _, manifest = validate_task(path)
    if errors or manifest is None:
        for error in errors:
            print(error, file=sys.stderr)
        return 1
    def interrupt(_signum, _frame):
        raise KeyboardInterrupt

    previous = signal.signal(signal.SIGTERM, interrupt)
    try:
        return base.resolve("opencode").run(path, manifest, args)
    except KeyboardInterrupt:
        return 130
    except (OSError, ValueError, TimeoutError) as error:
        print(f"Managed OpenCode: {error}", file=sys.stderr)
        return 124 if isinstance(error, TimeoutError) else 1
    finally:
        signal.signal(signal.SIGTERM, previous)


def cmd_agents(args: argparse.Namespace) -> int:
    from sdlc.core.agents_scaffold import check_scaffold, scaffold

    action = "check" if args.check else "install"
    try:
        if args.check:
            issues = check_scaffold(Path(args.target))
            for issue in issues:
                print(issue, file=sys.stderr)
            if issues:
                return 1
            print("Shared agent instruction files match the bundled templates.")
            return 0
        files = scaffold(Path(args.target), args.force)
    except (OSError, ValueError) as error:
        print(f"Cannot {action} agent instructions: {error}", file=sys.stderr)
        return 1
    print(f"Installed {len(files)} agent instruction files.")
    return 0


def cmd_conformance(args: argparse.Namespace) -> int:
    from sdlc.core.conformance import compare_results, run_case, run_negative

    try:
        if args.case.startswith("negative-"):
            result = run_negative(args.case.removeprefix("negative-"))
            partial = result.get("parity") is False or result.get("mcp") == "unsupported"
            print(json.dumps({"case": args.case, "status": "partial" if partial else "passed", "result": result},
                             ensure_ascii=False))
            return 2 if partial else 0
        expected = run_case("cli")
        actual = run_case(args.case)
        differences = compare_results(expected, actual)
    except FileNotFoundError as error:
        print(f"Skipped: {error}")
        return 2
    except (OSError, ValueError, subprocess.SubprocessError, TimeoutError) as error:
        print(f"Conformance failed: {error}", file=sys.stderr)
        return 1
    print(json.dumps({"case": args.case, "passed": not differences, "differences": differences,
                      "evidence_source": actual["evidence_source"]}, ensure_ascii=False))
    return int(bool(differences))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog=(
            "Exit codes: 0 success; 1 validation or operational error; "
            "2 usage error; 3 open gates for status."
        ),
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    agents = subparsers.add_parser("agents", help="install or check shared agent instructions")
    agents.add_argument("--target", default=".", help="existing target project directory")
    agents_mode = agents.add_mutually_exclusive_group()
    agents_mode.add_argument("--force", action="store_true", help="replace different existing files")
    agents_mode.add_argument("--check", action="store_true", help="check template files without modifying the project")
    agents.set_defaults(func=cmd_agents)

    conformance = subparsers.add_parser("conformance", help="compare an integration with the CLI")
    conformance.add_argument("case")
    conformance.set_defaults(func=cmd_conformance)

    new_parser = subparsers.add_parser(
        "init",
        aliases=["new"],
        help="create a task workspace from templates",
        description=(
            "Create a task workspace from templates using exclusive file creation. "
            "Rollback preserves unknown or changed files. `new` is a compatibility alias."
        ),
    )
    new_parser.add_argument("id")
    new_parser.add_argument("--title", required=True)
    new_parser.add_argument("--owner", required=True)
    new_parser.add_argument("--risk", choices=sorted(RISK_LEVELS), default="medium")
    new_parser.add_argument("--output")
    new_parser.add_argument("--json", action="store_true", help="print machine-readable result")
    new_parser.set_defaults(func=cmd_new)

    check_parser = subparsers.add_parser("check", help="validate task workspaces and closed gates")
    check_parser.add_argument("path", nargs="?")
    check_parser.add_argument(
        "--all", action="store_true",
        help="scan work (and examples in a source checkout), or the directories given by --root",
    )
    check_parser.add_argument("--root", action="append", help="root directory to scan; repeatable")
    check_parser.add_argument("--json", action="store_true")
    check_parser.add_argument("--project-only", action="store_true", help="restrict task paths and scan roots to the current directory")
    check_parser.set_defaults(func=cmd_check)

    status_parser = subparsers.add_parser("status", help="show gate status for one task")
    status_parser.add_argument("path")
    status_parser.add_argument("--json", action="store_true", help="print machine-readable result")
    status_parser.add_argument("--project-only", action="store_true", help="reject task paths outside the current directory")
    status_parser.set_defaults(func=cmd_status)

    gate_parser = subparsers.add_parser("gate", help="record an explicit owner decision for one gate")
    gate_parser.add_argument("path")
    gate_parser.add_argument("gate", choices=GATES)
    gate_parser.add_argument("--status", required=True, choices=sorted(GATE_STATUSES))
    gate_parser.add_argument("--by-quorum", action="store_true", help="close only when reviewer quorum passes for HEAD")
    gate_parser.add_argument("--owner", default="", help="gate owner recorded with the decision")
    gate_parser.add_argument("--evidence", default="", help="artifact reference supporting the decision")
    gate_parser.add_argument("--reason", help="required when status is waived")
    gate_parser.add_argument("--json", action="store_true", help="print machine-readable result")
    gate_parser.set_defaults(func=cmd_gate)

    cycle = subparsers.add_parser("cycle", help="hand off SDLC work and record results from any harness")
    cycle_actions = cycle.add_subparsers(dest="cycle_action", required=True)
    cycle_queue = cycle_actions.add_parser("queue", help="list assignments and owner decisions for one work root")
    cycle_queue.add_argument("--root", help="work root for one project; defaults to work")
    cycle_queue.add_argument("--revision", required=True, help="exact source snapshot identifier for this project")
    cycle_queue.set_defaults(func=cmd_cycle_queue)
    scheduler = cycle_actions.add_parser("schedule", help="dispatch ready assignments using local role routes")
    scheduler.add_argument("--config", required=True, help="trusted JSON routing file")
    scheduler.add_argument("--root", default="work", help="project's work directory, relative to the caller")
    snapshot = scheduler.add_mutually_exclusive_group(required=True)
    snapshot.add_argument("--revision", help="complete commit ID of the clean project")
    snapshot.add_argument("--follow-head", action="store_true", help="follow each new clean Git HEAD")
    scheduler.add_argument("--interval", type=float, default=0, help="seconds between polls; 0 performs a single poll")
    scheduler.set_defaults(func=cmd_cycle_schedule)
    cycle_next = cycle_actions.add_parser("next", help="show the next agent assignment or owner decision as JSON")
    cycle_next.add_argument("path")
    cycle_next.add_argument("--revision", required=True, help="exact source snapshot identifier")
    cycle_next.add_argument("--attempt", type=int, default=1, help="deliberate rerun number for the same revision")
    cycle_next.set_defaults(func=cmd_cycle)
    cycle_record = cycle_actions.add_parser("record", help="record an external harness report from stdin")
    cycle_record.add_argument("path")
    cycle_record.add_argument("--revision", required=True)
    cycle_record.add_argument("--assignment", required=True)
    cycle_record.add_argument("--harness", required=True)
    cycle_record.add_argument("--model", required=True)
    cycle_record.add_argument("--exit-code", type=int, required=True)
    cycle_record.add_argument("--attempt", type=int, default=1, help="deliberate rerun number for the same revision")
    cycle_record.set_defaults(func=cmd_cycle)

    for name, help_text in (
        ("exec", "execute one assignment with a trusted external adapter"),
        ("dispatch", "start an independent worker for a queued assignment"),
    ):
        external = cycle_actions.add_parser(name, help=help_text)
        external.add_argument("path")
        external.add_argument("--revision", required=True)
        external.add_argument("--assignment", required=True)
        external.add_argument("--harness", required=True)
        external.add_argument("--model", required=True)
        external.add_argument("--runner", required=True, help="trusted executable that accepts JSON stdin")
        external.add_argument("--runner-arg", action="append", default=[], help="literal adapter argument; repeatable")
        external.add_argument("--approve-tools", action="store_true", help="approve scoped tools for this implementation")
        external.add_argument("--verify-git", action="store_true", help="require the revision to match a clean Git HEAD")
        external.add_argument("--attempt", type=int, default=1)
        external.set_defaults(func=cmd_cycle)

    deepseek = cycle_actions.add_parser("deepseek", help="run the next assignment in managed DeepSeek Harness")
    deepseek.add_argument("path")
    deepseek.add_argument("--revision", required=True)
    deepseek.add_argument("--launcher", required=True, help="dsh executable inside the installed application")
    deepseek.add_argument("--model", required=True)
    deepseek.add_argument("--endpoint", required=True)
    deepseek.add_argument("--instruction", help="additional owner instructions for this attempt")
    deepseek.add_argument("--approve-tools", action="store_true")
    deepseek.add_argument("--verify-git", action="store_true")
    deepseek.add_argument("--attempt", type=int, default=1)
    deepseek.set_defaults(func=cmd_cycle)

    recovery = cycle_actions.add_parser("recover", help="clear a stopped worker claim and preserve or record its receipt")
    recovery.add_argument("path")
    recovery.add_argument("--revision", required=True)
    recovery.add_argument("--assignment", required=True)
    recovery.add_argument("--reason", required=True, help="operator's reason for closing the interrupted attempt")
    recovery.add_argument("--attempt", type=int, default=1)
    recovery.set_defaults(func=cmd_cycle)

    cycle_run = cycle_actions.add_parser("run", help="run the next assignment through the managed OpenCode adapter")
    cycle_run.add_argument("path")
    cycle_run.add_argument("--revision", required=True)
    cycle_run.add_argument("--plugin", required=True)
    cycle_run.add_argument("--endpoint", required=True)
    cycle_run.add_argument("--model", required=True)
    cycle_run.add_argument("--approve-tools", action="store_true")
    cycle_run.add_argument("--expect-assignment", help=argparse.SUPPRESS)
    cycle_run.add_argument("--verify-git", action="store_true", help="require the revision to match a clean Git HEAD")
    cycle_run.add_argument("--attempt", type=int, default=1, help="deliberate rerun number for the same revision")
    cycle_run.set_defaults(func=cmd_cycle)

    managed = subparsers.add_parser("run-opencode", help="run OpenCode with the task's runtime policy")
    managed.add_argument("path", help="task directory under the project's work directory")
    managed.add_argument("--plugin", required=True, help="directory of the trusted SDLC OpenCode plugin")
    managed.add_argument("--endpoint", required=True, help="OpenAI-compatible provider base URL")
    managed.add_argument("--model", required=True, help="upstream model ID")
    managed.add_argument("--prompt", required=True)
    managed.add_argument("--approve-tools", action="store_true", help="approve scoped shell and edits for this run")
    managed.set_defaults(func=cmd_run_opencode)

    evidence_parser = subparsers.add_parser("evidence", help="record test or review evidence without changing gates")
    evidence_types = evidence_parser.add_subparsers(dest="kind", required=True)
    test_evidence = evidence_types.add_parser("test", help="run a test command and record its exit status")
    test_evidence.add_argument("--label", required=True)
    test_evidence.add_argument("--revision", required=True, help="identifier of the tested code")
    test_evidence.add_argument("--json", action="store_true", help="print machine-readable result")
    test_evidence.add_argument("path")
    test_evidence.add_argument("test_command", nargs=argparse.REMAINDER, metavar="command")
    test_evidence.set_defaults(func=cmd_evidence)
    review_evidence = evidence_types.add_parser("review", help="record an independent review report from stdin")
    review_evidence.add_argument("path")
    review_evidence.add_argument("--reviewer", required=True)
    review_evidence.add_argument("--revision", required=True, help="identifier of the reviewed code")
    review_evidence.add_argument("--json", action="store_true", help="print machine-readable result")
    review_evidence.set_defaults(func=cmd_evidence)

    review_packet = subparsers.add_parser("review-packet", help="print revision-scoped test metadata as JSON")
    review_packet.add_argument("path")
    review_packet.add_argument("--revision", required=True, help="exact identifier used when recording the tests")
    review_packet.set_defaults(func=cmd_review_packet)

    learn_parser = subparsers.add_parser("learn", help="create a learning record for a task")
    learn_parser.add_argument("path")
    learn_parser.add_argument("--json", action="store_true", help="print machine-readable result")
    learn_parser.add_argument(
        "--force",
        action="store_true",
        help="overwrite an existing learning record after preserving the prior version",
    )
    learn_parser.set_defaults(func=cmd_learn)

    learning_search = subparsers.add_parser("learning-search", help="find learning records for review")
    learning_search.add_argument("root", help="directory containing task workspaces")
    learning_search.add_argument("query", help="case-insensitive literal search text")
    learning_search.add_argument("--verify", action="store_true", help="check local research linkage and freshness")
    learning_search.set_defaults(func=cmd_learning_search)

    technology = subparsers.add_parser("technology", help="prepare a technology research record")
    technology_actions = technology.add_subparsers(dest="technology_action", required=True)
    technology_init = technology_actions.add_parser("init", help="create a research record")
    technology_init.add_argument("path")
    technology_init.add_argument("topic")
    technology_init.set_defaults(func=cmd_technology)
    technology_check = technology_actions.add_parser("check", help="check readiness for human review")
    technology_check.add_argument("path")
    technology_check.set_defaults(func=cmd_technology)
    technology_propose = technology_actions.add_parser("propose", help="create a learning proposal for review")
    technology_propose.add_argument("path")
    technology_propose.set_defaults(func=cmd_technology)
    technology_scan = technology_actions.add_parser("scan", help="find research records needing review")
    technology_scan.add_argument("--root", help="directory containing task workspaces; defaults to work")
    technology_scan.set_defaults(func=cmd_technology_scan)
    technology_fingerprint = technology_actions.add_parser("fingerprint", help="fingerprint a local source snapshot")
    technology_fingerprint.add_argument("path")
    technology_fingerprint.set_defaults(func=cmd_technology_fingerprint)
    from sdlc.adapters.technology_source import cmd_technology_inspect, cmd_technology_probe, cmd_technology_watch

    technology_probe = technology_actions.add_parser("probe", help="probe an explicitly allowlisted HTTPS source")
    technology_probe.add_argument("path")
    technology_probe.add_argument("url")
    technology_probe.add_argument("--baseline", help="compare with a lowercase SHA-256 digest")
    technology_probe.set_defaults(func=cmd_technology_probe)
    technology_inspect = technology_actions.add_parser("inspect", help="read an untrusted source excerpt")
    technology_inspect.add_argument("path")
    technology_inspect.add_argument("url")
    technology_inspect.add_argument("--offset", type=int, default=0, help="byte offset in the UTF-8 response")
    technology_inspect.add_argument("--expect", help="expected lowercase SHA-256; required after the first page")
    technology_inspect.set_defaults(func=cmd_technology_inspect)
    technology_watch = technology_actions.add_parser("watch", help="probe an explicitly configured source set")
    technology_watch.add_argument("config", help="JSON configuration file")
    technology_watch.add_argument("--root", default="work", help="directory containing task workspaces")
    technology_watch.set_defaults(func=cmd_technology_watch)

    migrate_parser = subparsers.add_parser("migrate", help="migrate a legacy task workspace")
    migrate_parser.add_argument("path")
    migrate_parser.add_argument("--json", action="store_true", help="print machine-readable result")
    migrate_parser.set_defaults(func=cmd_migrate)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command in {"status", "check"} and args.project_only:
        from sdlc.core.paths import scoped_path

        if args.command == "check" and args.all:
            return args.func(args)
        if args.command == "check" and (args.root or not args.path):
            print("--project-only requires a task path or --all.", file=sys.stderr)
            return 2
        try:
            args.path = str(scoped_path(args.path))
        except (OSError, ValueError) as error:
            print(f"Task path rejected: {error}", file=sys.stderr)
            return 1
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
