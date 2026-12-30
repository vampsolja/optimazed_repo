"""Route ready SDLC assignments through explicitly configured harnesses."""

import json
import os
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace

from sdlc.adapters import base
from sdlc.core.cycle import AGENT_ACTIONS, ROLES, DirtyCheckout, require_clean_git
from sdlc.core.worker import check_worker_args, external_command, launch_worker


def _unique_route_keys(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate routing key: {key!r}")
        result[key] = value
    return result


def load_routes(path: Path) -> dict:
    config = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique_route_keys)
    if (not isinstance(config, dict) or set(config) != {"version", "roles"}
            or type(config["version"]) is not int or config["version"] != 1):
        raise ValueError("the routing file requires version 1 and a roles object")
    routes = config["roles"]
    roles = {entry[0] for entry in ROLES.values()}
    if not isinstance(routes, dict) or not routes or routes.keys() - roles:
        raise ValueError("route at least one valid agent role")
    for role, route in routes.items():
        if not isinstance(route, dict):
            raise TypeError(f"{role}: route must be an object")
        validate_route(role, route)
    return routes


def validate_route(role: str, route: dict) -> None:
    kind = route.get("adapter")
    required = {"adapter", "model"}
    optional: set[str] = set()
    if kind == "external":
        required |= {"runner", "harness"}
        optional.add("args")
    else:
        try:
            # An absent or unknown adapter name is an unknown adapter.
            module = base.resolve(route["adapter"])
        except KeyError:
            raise ValueError(
                f"{role}: adapter must be external, {', '.join(sorted(base.MANAGED_ADAPTERS))}"
            ) from None
        try:
            module.validate_route(route)
        except ValueError as error:
            # Adapters validate their own fields; the scheduler keeps the role prefix.
            raise ValueError(f"{role}: {error}") from None
        return
    if required - route.keys() or route.keys() - required - optional:
        raise ValueError(f"{role}: invalid route fields for {kind}")
    try:
        base.require_strings(route, required)
    except ValueError as error:
        # Adapters share the non-empty-string rule; the scheduler keeps the role prefix.
        raise ValueError(f"{role}: {error}") from None
    try:
        base.require_string_list(route, "args")
    except ValueError as error:
        # Adapters share the string-list rule; the scheduler keeps the role prefix.
        raise ValueError(f"{role}: {error}") from None


def schedule(
    root: Path, routes: dict, queue: Callable[[str], list[dict]], revision: str | None,
) -> dict:
    if os.name != "posix":
        raise ValueError("the scheduler requires a POSIX host")
    import fcntl

    if root.name != "work" or root.is_symlink() or not root.is_dir():
        raise ValueError("the scheduler requires the project's work directory")
    runtime = root.parent / ".sdlc-runtime"
    runtime.mkdir(exist_ok=True)
    if runtime.is_symlink() or not runtime.is_dir():
        raise ValueError("cycle state must be a directory without symlinks")
    lock = os.open(runtime / "scheduler.lock", os.O_CREAT | os.O_RDONLY | os.O_NOFOLLOW, 0o600)
    try:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return {"action": "wait", "reason": "scheduled worker is active"}
        if next(runtime.glob("cycle-*.active"), None) is not None:
            return {"action": "wait", "reason": "project has an active or interrupted assignment"}
        follow_head = revision is None
        if follow_head:
            try:
                revision = require_clean_git(root.parent, None)
            except DirtyCheckout:
                return {"action": "wait", "reason": "checkout has changes awaiting a commit"}
        assert revision is not None
        items = queue(revision)
        for item in items:
            if item["action"] not in AGENT_ACTIONS or item["role"] not in routes:
                continue
            task = Path(item["path"])
            if follow_head and (pending := previous_report(task, item)):
                item.update(action="owner", receipt=pending.relative_to(task).as_posix(),
                            reason="a report on an earlier commit is awaiting a gate decision")
                continue
            if not item["read_only"] and item["policy"]["level"] == "approve":
                item.update(action="approval", reason="implementation requires explicit tool approval")
                continue
            route = routes[item["role"]]
            command = worker_command(task, item, route)
            launched = launch_worker(task, item, command, pass_fds=(lock,))
            return launched | {"task_id": item["task_id"], "role": item["role"], "adapter": route["adapter"]}
        return {"action": "idle", "items": items}
    finally:
        # Closing this copy keeps the lock held until the worker closes its inherited copy.
        os.close(lock)


def previous_report(task: Path, item: dict) -> Path | None:
    root = task / ".sdlc-cycle"
    # cycle_queue_items already validates the current receipt directory. Read only
    # regular receipt files when checking for an owner handoff from older commits.
    latest: tuple[int, Path] | None = None
    for path in root.glob("receipt-*.json"):
        if path.is_symlink() or not path.is_file():
            continue
        try:
            receipt = json.loads(path.read_text(encoding="utf-8"))
            if (receipt["gate"] == item["gate"] and receipt["task_id"] == item["task_id"]
                    and receipt["revision"] != item["revision"]):
                candidate = path.stat().st_mtime_ns, path
                if latest is None or candidate > latest:
                    latest = candidate
        except (FileNotFoundError, KeyError, TypeError, ValueError):
            continue
    return latest[1] if latest is not None else None


def worker_command(task: Path, item: dict, route: dict) -> list[str]:
    if route["adapter"] != "external":
        return base.resolve(route["adapter"]).worker_command(task, item, route)
    args = SimpleNamespace(
        assignment=item["assignment"], runner=route.get("runner"), runner_arg=route.get("args", []),
        harness=route.get("harness"), model=route["model"], approve_tools=False, verify_git=True,
    )
    check_worker_args(task, item, args)
    return external_command(task, item, args)
