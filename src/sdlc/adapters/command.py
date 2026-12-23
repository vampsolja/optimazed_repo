"""Data-driven command adapter: a route profile launches any headless harness."""

from pathlib import Path
from types import SimpleNamespace

from sdlc.adapters import base
from sdlc.core.worker import check_worker_args, external_command

TRANSPORTS = ("stdin", "arg")
PROMPT_PLACEHOLDER = "{prompt}"


def validate_route(route: dict) -> None:
    required = {"adapter", "model", "runner"}
    optional = {"args", "prompt"}
    if required - route.keys() or route.keys() - required - optional:
        raise ValueError("invalid route fields for command")
    base.require_strings(route, required)
    args = route.get("args", [])
    if not isinstance(args, list) or any(not isinstance(argument, str) for argument in args):
        raise ValueError("args must be an array of literal strings")
    prompt = route.get("prompt", "stdin")
    if prompt not in TRANSPORTS:
        raise ValueError("prompt must be stdin or arg")
    if prompt == "arg" and not any(PROMPT_PLACEHOLDER in argument for argument in args):
        raise ValueError("the arg prompt transport requires a {prompt} placeholder in args")


def worker_command(task: Path, item: dict, route: dict) -> list[str]:
    runner_arg = list(route.get("args", []))
    if route.get("prompt", "stdin") == "arg":
        instruction = item.get("instruction")
        if not isinstance(instruction, str) or not instruction.strip():
            raise ValueError(f"{item['role']}: command prompt requires an assignment instruction")
        runner_arg = [argument.replace(PROMPT_PLACEHOLDER, instruction) for argument in runner_arg]
    args = SimpleNamespace(
        assignment=item["assignment"], runner=route["runner"], runner_arg=runner_arg,
        harness=route.get("harness", "command"), model=route["model"],
        approve_tools=False, verify_git=True,
    )
    # Dispatched assignments are always agent items; the scheduler filters the queue first.
    check_worker_args(task, item | {"action": item.get("action", "agent")}, args)
    return external_command(task, item, args)
