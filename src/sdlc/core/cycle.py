"""Portable assignments and receipts for the SDLC agent cycle."""

import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path

ROLES = {
    "intake": ("planner", "Clarify the goal, acceptance criteria, risk and open questions.", ()),
    "design": ("architect", "Propose design trade-offs, constraints and rollback.", ("system-card.md",)),
    "plan": ("planner", "Break the approved design into verifiable steps and identify approval points.", ("design.md",)),
    "implementation": (
        "implementer", "Implement the approved plan in scope and report changed files and checks.", ("design.md",),
    ),
    "verification": (
        "verifier", "Compare acceptance criteria with recorded checks. Report exact evidence and gaps.",
        ("decision-log.md",),
    ),
    "review": (
        "reviewer", "Independently review the change and verification evidence. Report confirmed findings.",
        ("eval-plan.md", "decision-log.md"),
    ),
}
REPORT_LIMIT = 65536
AGENT_ACTIONS = ("agent", "remediate")


def assignment(
    manifest: dict, revision: str, gates: dict, gate: str | None, artifacts: tuple[str, ...], attempt: int,
) -> dict:
    item = {
        "version": 1,
        "task_id": manifest["id"],
        "revision": revision,
        "attempt": attempt,
        "gate": gate,
        "status": gates.get(gate),
    }
    policy = manifest.get("autonomy")
    remediate = (gate in ROLES and gates[gate] == "fail" and isinstance(policy, dict)
                 and attempt <= policy["max_retries"])
    if gate not in ROLES or (gates[gate] != "pending" and not remediate):
        return item | {"action": "owner" if gate else "complete"}
    if not isinstance(policy, dict):
        raise TypeError("agent assignments require a schema v2 autonomy policy")
    if remediate:
        role, instruction, supporting_artifacts = (
            "remediator", "Diagnose the root cause of the failed gate, fix it, then retry the gate.", (),
        )
    else:
        role, instruction, supporting_artifacts = ROLES[gate]
    policy_fields = (
        "level", "max_steps", "max_tool_calls", "max_retries", "max_runtime_minutes",
        "network_access", "network_allowlist", "filesystem_scope", "approval_points", "kill_switch",
    )
    item.update(
        action="remediate" if remediate else "agent", role=role,
        instruction=f"{instruction} Leave gate decisions to the task owner.",
        artifacts=list(dict.fromkeys(("task-contract.md", "autonomy-plan.md", *artifacts, *supporting_artifacts))),
        policy={field: policy[field] for field in policy_fields},
        read_only=role not in ("implementer", "remediator") or policy["level"] == "suggest",
    )
    # Include the complete gate map and manifest so a changed decision invalidates a prior handoff.
    snapshot = json.dumps([item, gates, manifest], sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return item | {"assignment": hashlib.sha256(snapshot.encode()).hexdigest()}


def receipt_path(task: Path, assignment_id: str) -> Path:
    root = task / ".sdlc-cycle"
    if root.is_symlink() or (root.exists() and not root.is_dir()):
        raise ValueError("cycle receipts must be in a directory without symlinks")
    path = root / f"receipt-{assignment_id}.json"
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise ValueError("cycle receipt must be a regular file")
    return path


def active_path(task: Path, assignment_id: str) -> Path:
    return task.parent.parent / ".sdlc-runtime" / f"cycle-{assignment_id}.active"


def write_receipt(
    task: Path, item: dict, harness: str, model: str, exit_code: int, report: str,
    revision_proof: str = "caller-supplied",
) -> Path:
    if not report.strip() or len(report) > REPORT_LIMIT:
        raise ValueError(f"provide a non-empty report of at most {REPORT_LIMIT} characters")
    if not harness.strip() or not model.strip() or not 0 <= exit_code <= 255:
        raise ValueError("provide a harness, model and an exit code from 0 to 255")
    output = receipt_path(task, item["assignment"])
    output.parent.mkdir(exist_ok=True)
    data = {key: item[key] for key in ("version", "task_id", "gate", "role", "revision", "attempt", "assignment")}
    data.update(harness=harness, model=model, exit_code=exit_code, report=report, revision_proof=revision_proof,
                cost_estimate_source="not-reported")
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=output.parent, prefix=".cycle-", delete=False) as file:
        temporary = Path(file.name)
        try:
            json.dump(data, file, ensure_ascii=False, indent=2)
            file.write("\n")
            file.close()
            # Publish atomically and fail if another harness already submitted this assignment.
            os.link(temporary, output)
        finally:
            temporary.unlink(missing_ok=True)
    return output


class DirtyCheckout(ValueError):
    """The checkout is between clean Git revisions."""


def require_clean_git(project: Path, revision: str | None) -> str:
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    base = ["git", "--no-optional-locks", "-C", str(project)]

    def read_git(*args: str) -> str:
        result = subprocess.run([*base, *args], text=True, capture_output=True, check=False, env=env, timeout=15)
        if result.returncode:
            raise ValueError("Git could not inspect the project snapshot")
        return result.stdout.strip()

    if Path(read_git("rev-parse", "--show-toplevel")).resolve() != project.resolve():
        raise ValueError("the managed project's root must be the Git root for --verify-git")
    head = read_git("rev-parse", "--verify", "HEAD")
    if revision is not None and head != revision:
        raise ValueError("--verify-git requires the complete commit ID of HEAD")
    index_entries = read_git("ls-files", "-v", "-z")
    if any(entry and (entry[0] == "S" or entry[0].islower()) for entry in index_entries.split("\0")):
        raise ValueError("--verify-git cannot attest paths hidden by Git index flags")
    if read_git("status", "--porcelain=v1", "--untracked-files=all", "--ignore-submodules=none"):
        raise DirtyCheckout("--verify-git requires a clean Git checkout")
    return head


def claim_attempt(task: Path, assignment_id: str, *, external: bool = False) -> Path:
    active = active_path(task, assignment_id)
    active.parent.mkdir(exist_ok=True)
    if active.parent.is_symlink() or not active.parent.is_dir():
        raise ValueError("cycle state must be a directory without symlinks")
    # Keep a marker after an uncatchable crash so the scheduler cannot spend this attempt again.
    state = {"version": 1, "worker_pid": os.getpid(), "runner_pgid": None} if external else os.getpid()
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=active.parent, delete=False) as marker:
        temporary = Path(marker.name)
        try:
            json.dump(state, marker)
            marker.close()
            os.link(temporary, active)
        finally:
            temporary.unlink(missing_ok=True)
    return active


def review_quorum(receipts: list[dict], gate: str, revision: str, reviewers: int = 3) -> str:
    """Return pass/fail once a majority of independent reviewers agree, else undecided."""
    independent = {}
    for receipt in receipts:
        if receipt.get("role") != "reviewer" or receipt.get("gate") != gate or receipt.get("revision") != revision:
            continue
        independent.setdefault((receipt.get("harness"), receipt.get("model")), receipt.get("exit_code"))
    votes = list(independent.values())[:reviewers]
    needed = reviewers // 2 + 1
    if sum(1 for vote in votes if vote == 0) >= needed:
        return "pass"
    if sum(1 for vote in votes if vote != 0) >= needed:
        return "fail"
    return "undecided"


def agent_may_close_gate(task: Path, gate: str, revision: str) -> bool:
    """An agent may close a gate only when reviewer receipts reach a pass quorum."""
    receipts = [json.loads(path.read_text(encoding="utf-8")) for path in sorted((task / ".sdlc-cycle").glob("receipt-*.json"))]
    manifest = task / "task.json"
    quorum = json.loads(manifest.read_text(encoding="utf-8")).get("autonomy", {}).get("quorum", 3) if manifest.is_file() else 3
    return review_quorum(receipts, gate, revision, reviewers=quorum) == "pass"
