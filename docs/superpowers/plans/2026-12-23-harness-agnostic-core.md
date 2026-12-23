# Harness-Agnostic Core Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Move the `sdlc` product from flat `scripts/` modules into a layered `src/sdlc/` package with a harness-agnostic core, a managed-adapter protocol, a data-driven command adapter, and updated packaging/CI/docs.

**Architecture:** Seven flat modules move into `src/sdlc/` (`cli.py`, `core/`, `adapters/`) via mechanical file moves first, then targeted surgery: route knowledge moves from the scheduler into adapters, the DeepSeek-named function leaves the generic worker, and a generic command adapter joins the two managed ones. Repository tooling stays in `scripts/`.

**Tech Stack:** Python 3.12 stdlib only (setuptools packaging, unittest, no new runtime dependencies).

**Spec:** [docs/superpowers/specs/2026-12-23-harness-agnostic-core-design.md](../specs/2026-12-23-harness-agnostic-core-design.md)

## Global Constraints

- Python 3.12+, offline, zero runtime dependencies (`dependencies = []`).
- CLI commands, flags, output shapes, and `task.json` schema v2 are unchanged. Version becomes `1.3.0`.
- Entry point stays `sdlc = "sdlc:main"`. In-checkout invocation is `PYTHONPATH=src python3 -m sdlc ...`.
- No compatibility shims for old flat module names (`sdlc_cycle`, `sdlc_opencode`, …).
- Source mode iff `optimazed_sdlc_resources` is not a sibling of the `sdlc` package AND a `pyproject.toml` exists at the package's grandparent directory (checkout marker). Installed mode iff the resources sibling exists.
- Source `CHECK_COMMAND` string: `python3 -m sdlc check` (was `python3 scripts/sdlc.py check`).
- Final state: `grep -ri 'deepseek\|opencode' src/sdlc/core/ src/sdlc/cli.py` finds only adapter-name strings used for dispatch, no imports and no harness logic.
- Behavior-preserving: existing test assertions change only where the plan names them.
- English docs are canonical; every new/edited user-facing page gets its `docs/ru/` mirror updated in the same task.

## Review Focus

Most likely to bite a person using this software after the refactor, with the test that pins each:

1. **Source/installed detection flip.** An installed wheel must report `INSTALLED=True` (`check --all` scans only `work/`), a checkout must not (scans `examples/` + `work/`). — Pinned in Task 1 Step 2 (`test_installed_detection`); verified end-to-end by the CI packaging job's `grep -Fx "Check: sdlc check work/ci-smoke"`.
2. **Detached worker launch in package layout.** The gate child must still hold the pipe open until the worker group registers, then exec the adapter; a launch-mode change that kills the claim window would lose assignments silently. — Pinned in Task 1 by the existing detached-worker tests (`test_sdlc_cycle.py` dispatch/interruption cases, run unmodified).
3. **Route validation error messages.** With the command tier added the scheduler error becomes `f"{role}: adapter must be external, command, {', '.join(sorted(MANAGED_ADAPTERS))}"` — pinned byte-for-byte in Task 2 Step 2.
4. **Command-adapter prompt substitution.** A profile with `prompt: "arg"` but an assignment without instruction text must fail loudly, not launch with an empty prompt. — Pinned in Task 5 Step 2.
5. **Wheel-installed CLI outside a checkout.** `sdlc --version`, `sdlc init`, `cycle next/queue/schedule` with an external route, receipt recording, `evidence test`, `review-packet`. — Pinned by running the CI packaging smoke locally in Task 8 Step 3.

---

### Task 1: Package scaffold and wholesale module move

Mechanical: every file moves with its content unchanged; only imports, the path-constants block, the gate-child launch, and packaging change.

**Files:**

- Create: `src/sdlc/__init__.py`, `src/sdlc/__main__.py`, `src/sdlc/cli.py` (from `scripts/sdlc.py`)
- Create: `src/sdlc/core/cycle.py` (from `scripts/sdlc_cycle.py`), `src/sdlc/core/workspace.py` (from `scripts/sdlc_workspace.py`), `src/sdlc/core/worker.py` (from `scripts/sdlc_worker.py`), `src/sdlc/core/scheduler.py` (from `scripts/sdlc_scheduler.py`)
- Create: `src/sdlc/adapters/__init__.py`, `src/sdlc/adapters/opencode.py` (from `scripts/sdlc_opencode.py`), `src/sdlc/adapters/deepseek.py` (from `scripts/sdlc_deepseek.py`)
- Create: `src/sdlc/adapters/base.py` (registry stub, see Interfaces)
- Delete: `scripts/sdlc.py`, `scripts/sdlc_cycle.py`, `scripts/sdlc_workspace.py`, `scripts/sdlc_worker.py`, `scripts/sdlc_scheduler.py`, `scripts/sdlc_opencode.py`, `scripts/sdlc_deepseek.py`
- Modify: `pyproject.toml`, `pyrightconfig.json`, `.github/workflows/quality.yml`, `scripts/coverage_report.py`, `scripts/automate.py`, tests that bootstrap `sys.path` to `scripts` for product modules (`tests/test_sdlc.py`, `tests/test_sdlc_cycle.py`, `tests/test_sdlc_deepseek.py`, `tests/test_sdlc_opencode.py`)
- Test: the existing suite, unchanged assertions except the bootstraps above

**Interfaces:**

- Consumes: nothing new.
- Produces: `sdlc.cli.main(argv: list[str] | None) -> int`; `sdlc.cli.__version__ = "1.2.1"`; `sdlc.core.cycle.{ROLES, REPORT_LIMIT, assignment, receipt_path, active_path, write_receipt, require_clean_git, claim_attempt}`; `sdlc.core.worker.{check_worker_args, external_command, launch_worker, execute, recover}`; `sdlc.core.scheduler.{load_routes, schedule}`; `sdlc.adapters.base.MANAGED_ADAPTERS: dict[str, ModuleType]` — Task 2 fills the registry; Task 5 consumes `resolve`.

- [ ] **Step 1: Move the files and fix imports**

`git mv` each source file to its target; convert inter-module imports: `from sdlc_cycle import X` → `from sdlc.core.cycle import X`, `from sdlc_workspace import X` → `from sdlc.core.workspace import X`, `from sdlc_opencode import provider_endpoint, start_gateway` → `from sdlc.adapters.opencode import provider_endpoint, start_gateway`, `from sdlc_cycle import REPORT_LIMIT` → `from sdlc.core.cycle import REPORT_LIMIT`. In `cli.py` the lazy imports inside command handlers (`scripts/sdlc.py:1286-1424`) follow the same mapping; `cmd_cycle`'s opencode branch and `cmd_run_opencode` use `sdlc.adapters.opencode`.

- [ ] **Step 2: Rewrite the path-constants block in `cli.py`**

Replace the block at `scripts/sdlc.py:26-31` with:

```python
PACKAGE_DIR = Path(__file__).resolve().parent
_CHECKOUT_ROOT = PACKAGE_DIR.parent.parent
ROOT = _CHECKOUT_ROOT if (_CHECKOUT_ROOT / "pyproject.toml").is_file() else None
BUNDLED_RESOURCES = PACKAGE_DIR.parent / "optimazed_sdlc_resources"
INSTALLED = BUNDLED_RESOURCES.is_dir()
RESOURCE_DIR = BUNDLED_RESOURCES if INSTALLED else ROOT / "docs" / "sdlc"
TEMPLATE_DIR = RESOURCE_DIR / "templates"
DEFAULT_WORK_DIR = Path("work") if INSTALLED else ROOT / "work"
DEFAULT_CHECK_ROOTS = [DEFAULT_WORK_DIR] if INSTALLED else [ROOT / "examples", DEFAULT_WORK_DIR]
CHECK_COMMAND = "sdlc check" if INSTALLED else "python3 -m sdlc check"
```

Everything else in `cli.py` keeps the names `ROOT`, `INSTALLED`, `CHECK_COMMAND` so no other line changes. Add to `tests/test_sdlc.py`:

```python
def test_installed_detection(self):
    self.assertIsInstance(sdlc.INSTALLED, bool)
    self.assertEqual(sdlc.CHECK_COMMAND, "sdlc check" if sdlc.INSTALLED else "python3 -m sdlc check")
    if not sdlc.INSTALLED:
        self.assertIsNotNone(sdlc.ROOT)  # a checkout has the pyproject marker
        self.assertTrue((sdlc.ROOT / "pyproject.toml").is_file())
```

Note: in a checkout this pins the marker logic (ROOT resolves and the marker exists); in an installed wheel the `INSTALLED` branch pins `CHECK_COMMAND`.

- [ ] **Step 3: Add the entry modules**

`src/sdlc/__init__.py`: `from sdlc.cli import main  # noqa: F401` and `from sdlc.cli import __version__  # noqa: F401`. `src/sdlc/__main__.py`:

```python
from sdlc.cli import main

raise SystemExit(main())
```

- [ ] **Step 4: Switch the worker gate child and the opencode worker branch to module mode**

In `src/sdlc/core/worker.py`, `start_adapter` launches the gate child as modules, not by file path:

```python
process = subprocess.Popen(
    [sys.executable, "-m", "sdlc.core.worker", str(read_fd), args.runner, *args.runner_arg],
    ...
)
```

The `if __name__ == "__main__":` block of `worker.py` keeps its body (gate read, `os.execvp`). In `src/sdlc/core/scheduler.py`, `worker_command`'s opencode branch becomes `[sys.executable, "-m", "sdlc", "cycle", "run", ...]` with the same flags; the `source: Path` parameter is dropped from `worker_command` and from its caller in `schedule`. In `configure_deepseek` (still in `worker.py` for now), the module path line becomes `module = "sdlc.adapters.deepseek"` and `args.runner_arg = ["-m", module, "--launcher", ...]` — the gate child `execvp`'s `sys.executable` with these args, so no other change is needed.

- [ ] **Step 5: Update packaging, type-checking, coverage, and CI**

- `pyproject.toml`: delete the `py-modules` line; `packages = ["sdlc", "sdlc.core", "sdlc.adapters", "optimazed_sdlc_resources"]`; `package-dir = { "" = "src", optimazed_sdlc_resources = "docs/sdlc" }`.
- `pyrightconfig.json`: `extraPaths` gains `"src"` (keep `"scripts"` — repo tooling stays).
- `scripts/coverage_report.py`: `TARGET_DIRS = ("src", "scripts", "examples")`.
- `scripts/automate.py` (line ~272): the sdlc check runs `["python3", "-m", "sdlc", "check", "--all", "--json"]` with `PYTHONPATH` set so `src` is importable; set `os.environ["PYTHONPATH"] = str(ROOT / "src") + os.pathsep + existing` near the top of `main` when `ROOT / "src" / "sdlc"` exists.
- `.github/workflows/quality.yml`: `python3 scripts/sdlc.py check --all` → `PYTHONPATH=src python3 -m sdlc check --all`; ruff and pyright steps gain `src` (`ruff check src scripts examples tests`, `npx --yes pyright@1.1.410 src scripts examples tests`); the import sanity check becomes `python3 -c 'from sdlc.adapters import opencode'` (the wheel no longer ships flat modules).

- [ ] **Step 6: Update test bootstraps**

In the four product test files, replace `sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))` with `... / "src"`. Tests that spawn the CLI by file path (`tests/test_sdlc_cycle.py:166`: `Path(sdlc.__file__).resolve()`) switch to `sys.executable, "-m", "sdlc"` with the parent environment inherited (`PYTHONPATH` already on path from the bootstrap; pass `env={**os.environ, "PYTHONPATH": str(Path(sdlc.__file__).resolve().parents[2])}` explicitly so spawned children of children resolve `sdlc`).

- [ ] **Step 7: Run the full test suite**

Run: `python3 -m unittest discover -s tests -p 'test_*.py'`
Expected: PASS with the same set of tests as before (assertions unchanged except `test_installed_detection` added and bootstraps edited). If a detached-worker test fails, fix the module-mode launch, not the test.

- [ ] **Step 8: Run the source-mode CLI check**

Run: `PYTHONPATH=src python3 -m sdlc check --all` then `PYTHONPATH=src python3 -m sdlc --version`
Expected: `check` passes with `examples/` and `work/` roots; `--version` prints `1.2.1`.

- [ ] **Step 9: Commit**

```bash
git add -A src scripts tests pyproject.toml pyrightconfig.json .github/workflows/quality.yml
git commit -m "Move the sdlc CLI into a layered src/sdlc package"
```

### Task 2: Adapter registry and route knowledge

Route knowledge (per-kind required fields, validation, worker command construction) moves from the scheduler into the adapters; the scheduler keeps the generic loop and the `external` concept.

**Files:**

- Modify: `src/sdlc/adapters/base.py`, `src/sdlc/adapters/opencode.py`, `src/sdlc/adapters/deepseek.py`, `src/sdlc/core/scheduler.py`, `src/sdlc/core/worker.py`
- Test: `tests/test_sdlc_cycle.py` (new test in this task)

**Interfaces:**

- Consumes: Task 1's module layout.
- Produces: managed-adapter protocol — each module in `MANAGED_ADAPTERS` implements `validate_route(route: dict) -> None` (raises `ValueError` with the scheduler's existing message formats), `worker_command(task: Path, item: dict, route: dict) -> list[str]` (the detached-worker launch command), `check_args(task: Path, item: dict, args) -> None`, and `run(args, item) -> int`. `base.resolve(name: str) -> ModuleType` raises `KeyError` for unknown names. `base.MANAGED_ADAPTERS = {"opencode": sdlc.adapters.opencode, "deepseek": sdlc.adapters.deepseek}` populated by import in `base.py`.

- [ ] **Step 1: Write the failing test**

Add to `tests/test_sdlc_cycle.py` (it already has route fixtures; reuse its route dict style):

```python
def test_route_error_message(self):
    from sdlc.core import scheduler
    from sdlc.adapters import base
    with self.assertRaises(ValueError) as caught:
        scheduler.validate_route("fixer", {"adapter": "nope", "model": "m"})
    self.assertEqual(
        str(caught.exception),
        f"fixer: adapter must be external, {', '.join(sorted(base.MANAGED_ADAPTERS))}",
    )
```

At this task the registry holds `deepseek` and `opencode`, so the expected text is `fixer: adapter must be external, deepseek, opencode`. Task 5 adds `command` to the registry and updates this assertion to `fixer: adapter must be external, command, deepseek, opencode`.

- [ ] **Step 2: Run it to verify it fails**

Run: `python3 -m unittest discover -s tests -p 'test_sdlc_cycle.py' -k test_route_error_message`
Expected: FAIL (`AttributeError` — no `validate_route`).

- [ ] **Step 3: Implement the protocol split**

- `opencode.py` gains `validate_route` (moves the `kind == "opencode"` branch from `scripts/sdlc_scheduler.py:25-40`: required `{"adapter", "model", "plugin", "endpoint"}`, no optional) and `worker_command` (moves the branch from `scripts/sdlc_scheduler.py:117-133` minus the external/deepseek part; returns `[sys.executable, "-m", "sdlc", "cycle", "run", ...]` exactly as Task 1 left it).
- `deepseek.py` gains `validate_route` (required `{"adapter", "model", "launcher", "endpoint"}`) and `worker_command` (builds the external-worker command via `core.worker`: `SimpleNamespace` with `runner=sys.executable`, `runner_arg=["-m", "sdlc.adapters.deepseek", "--launcher", ...]`, `harness="deepseek"`, `approve_tools=False`, `verify_git=True`, then `check_worker_args` + `external_command`).
- `worker.py` loses `configure_deepseek` entirely; nothing in `core/` may reference deepseek or opencode names after this task.
- `scheduler.py` keeps `load_routes` and the shared checks (`required`, non-empty strings, unknown-field rejection) but delegates the per-kind branch: `external` handled in the scheduler (unchanged code), everything else resolved via `base.resolve(route["adapter"])` and the module's `validate_route`; unknown adapters raise `ValueError(f"{role}: adapter must be external, {', '.join(sorted(base.MANAGED_ADAPTERS))}")`. `schedule`'s dispatch calls `worker_command` through the registry. Task 5 later adds `command` to the same registry, which grows the message automatically.

- [ ] **Step 4: Run the tests**

Run: `python3 -m unittest discover -s tests -p 'test_*.py'`
Expected: PASS, including the new message test and the detached-worker fixtures (scheduler behavior unchanged for `external`).

- [ ] **Step 5: Verify the core grep criterion**

Run: `grep -ri 'deepseek\|opencode' src/sdlc/core/ src/sdlc/cli.py`
Expected: only adapter-name strings used for dispatch (the cycle subcommand help texts and registry lookups), no imports.

- [ ] **Step 6: Commit**

```bash
git add -A src tests
git commit -m "Move route knowledge behind the adapter protocol"
```

### Task 3: Shared gateway extraction

`deepseek.py` imports `provider_endpoint` and `start_gateway` from `opencode.py` — unpublished internals between two adapters. Extract what both actually use into `adapters/_gateway.py`.

**Files:**

- Create: `src/sdlc/adapters/_gateway.py`
- Modify: `src/sdlc/adapters/opencode.py`, `src/sdlc/adapters/deepseek.py`
- Test: existing `tests/test_sdlc_opencode.py`, `tests/test_sdlc_deepseek.py` (unchanged; they must still pass with no import edits beyond the Task 1 bootstrap)

**Interfaces:**

- Produces: `_gateway.{provider_endpoint, start_gateway, localhost_port, stop_process}` — the exact set deepseek imports today; opencode keeps whatever only it uses (`bounded_completion`, `completion_tool_calls`).

- [ ] **Step 1: Move the shared functions**

`git mv`-style: cut `provider_endpoint`, `start_gateway`, `localhost_port`, `stop_process` from `opencode.py` into `_gateway.py` (with their module-level imports); `opencode.py` imports them back from `_gateway` where its own code uses them; `deepseek.py` imports from `_gateway`.

- [ ] **Step 2: Run the adapter tests**

Run: `python3 -m unittest discover -s tests -p 'test_sdlc_opencode.py'` and `python3 -m unittest discover -s tests -p 'test_sdlc_deepseek.py'`
Expected: PASS unchanged.

- [ ] **Step 3: Commit**

```bash
git add -A src
git commit -m "Extract the shared provider gateway from the managed adapters"
```

### Task 4: Split cli.py internals into core modules

`cli.py` is 1600+ lines holding task scaffolding, validation, evidence, and the parser. Split by responsibility; each move is mechanical (no behavior change), names preserved so tests keep passing.

**Files:**

- Create: `src/sdlc/core/task.py` (template rendering + manifest: `PLACEHOLDER`, `TASK_ID`, `RISK_LEVELS`, `AUTONOMY_LEVELS`, `SCHEMA_VERSION`, `LEGACY_SCHEMA_VERSION`, `STAGES`, `GATES`, `GATE_STATUSES`, `GATE_EVIDENCE_HINTS`, `clean_text`, `default_autonomy`, `is_nonempty_str`, `validate_task_id`, `render_template`, `without_fenced_code`, `has_heading`, `create_task`, `load_manifest`, `load_task_schema`, `_matches_type`, `_json_equal`, `_resolve_schema_ref`, `_validate_schema_value`, `validate_manifest_schema`, `validate_gates`, `validate_task`, `gate_report`, `next_gate`)
- Create: `src/sdlc/core/check.py` (`find_tasks`, `find_all_tasks`, `task_result`, `print_report`, `cmd_new`, `cmd_check`, `cmd_status`, `display`, `check_command_hint`)
- Create: `src/sdlc/core/evidence.py` (`GATE_LOCK`, `GATE_LOCK_TIMEOUT_SECONDS`, `GATE_LOCK_POLL_SECONDS`, `acquire_task_lock`, `cmd_gate`, `record_gate_decision`, `cmd_evidence`, `cmd_review_packet`, `cmd_learn`, `cmd_migrate`, `cycle_item`, `cycle_queue_items`)
- Modify: `src/sdlc/cli.py` (keeps `build_parser`, `cmd_cycle`, `cmd_run_opencode`, `main`, the path constants block)
- Test: existing suite (assertions unchanged)

**Interfaces:**

- Produces: the names above live in their new modules; `cli.py` imports them (`from sdlc.core.task import create_task, validate_task, ...`). `check.py` consumes `task.py` validation and `evidence.py` consumes both. No signature changes.

- [ ] **Step 1: Move validation and scaffolding into `core/task.py`** — cut the listed functions and constants from `cli.py`, add `from sdlc.core.task import ...` in `cli.py`; fix intra-module references (`evidence`/`check` functions referenced from `task.py` stay in place until their own move).

- [ ] **Step 2: Move the check functions into `core/check.py`** — same style; `display` and `check_command_hint` go here (they read `cli.CHECK_COMMAND` via a parameter or direct import from `sdlc.cli` — choose direct import `from sdlc import cli` to avoid a cycle only if `cli` does not import `check` at module level; since `cli.py` imports `cmd_check` from `check.py`, `check.py` must read `CHECK_COMMAND` through a lazy import inside the function bodies).

- [ ] **Step 3: Move the evidence/gate/migrate functions into `core/evidence.py`** — same style; it may import from `task.py` and `cli` (same lazy-import rule for `CHECK_COMMAND`).

- [ ] **Step 4: Run the full suite**

Run: `python3 -m unittest discover -s tests -p 'test_*.py'`
Expected: PASS unchanged.

- [ ] **Step 5: Commit**

```bash
git add -A src
git commit -m "Split the CLI internals into core task, check, and evidence modules"
```

### Task 5: Generic command adapter

The data-driven tier: a route profile in cycle configuration defines how any headless harness is launched. No Python per harness.

**Files:**

- Modify: `src/sdlc/adapters/base.py`, `src/sdlc/adapters/command.py` (new), `src/sdlc/core/scheduler.py`, `src/sdlc/cli.py` (the `cycle schedule` config surface only if the profile needs a new route field — it does not; profiles are routes)
- Test: `tests/test_sdlc_command.py` (new)

**Interfaces:**

- Consumes: Task 2's protocol (`validate_route`, `worker_command`) and `core.worker` supervision.
- Produces: `sdlc.adapters.command.validate_route(route: dict) -> None`; `sdlc.adapters.command.worker_command(task: Path, item: dict, route: dict) -> list[str]`; registered as `"command"` in `base.MANAGED_ADAPTERS` dispatch (command tier resolves before the managed registry so a same-named profile wins: resolution order = `external` (scheduler) → `command` → managed registry).

Profile schema (a cycle route):

- required: `adapter: "command"`, `model: str`, `runner: str` (executable path or name)
- optional: `args: list[str]` (literal runner arguments; may contain the `{prompt}` placeholder), `prompt: "stdin" | "arg"` (default `"stdin"`)
- `prompt: "stdin"`: the JSON assignment document goes to the runner's stdin (identical to the `external` tier today).
- `prompt: "arg"`: every `{prompt}` placeholder in `args` is replaced with the assignment's instruction text; an assignment without instruction text raises `ValueError(f"{role}: command prompt requires an assignment instruction")`. Route validation requires at least one `{prompt}` in `args` when `prompt: "arg"`.

- [ ] **Step 1: Write the failing tests**

`tests/test_sdlc_command.py` (bootstrap: `sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))`):

```python
def test_arg_prompt_without_instruction_fails(self):
    from sdlc.adapters import command
    route = {"adapter": "command", "model": "m", "runner": "/bin/echo",
             "args": ["-p", "{prompt}"], "prompt": "arg"}
    command.validate_route(route)
    with self.assertRaises(ValueError):
        command.worker_command(Path("/p/work/demo"), {"assignment": "a", "role": "fixer", "attempt": 1, "revision": "r"}, route)

def test_profile_requires_prompt_placeholder(self):
    from sdlc.adapters import command
    with self.assertRaises(ValueError):
        command.validate_route({"adapter": "command", "model": "m", "runner": "x", "prompt": "arg"})

def test_stdin_command_matches_external_shape(self):
    from sdlc.adapters import command
    route = {"adapter": "command", "model": "m", "runner": "python3", "args": ["-c", "pass"]}
    cmd = command.worker_command(Path("/p/work/demo"),
        {"assignment": "a", "task_id": "demo", "role": "fixer", "attempt": 1, "revision": "r"}, route)
    self.assertIn("--runner=python3", cmd)
```

- [ ] **Step 2: Run them to verify they fail**

Run: `python3 -m unittest discover -s tests -p 'test_sdlc_command.py'`
Expected: FAIL (`ModuleNotFoundError: sdlc.adapters.command`).

- [ ] **Step 3: Implement `adapters/command.py` and flip the scheduler message**

`validate_route` checks the schema above (reuse the scheduler's non-empty-string helper via a small shared function in `base.py` — `base.require_strings(route, keys) -> None`); `worker_command` reuses `core.worker.check_worker_args` + `external_command` with `args.runner`/`args.runner_arg`/`args.harness=route.get("harness", "command")`, performing `{prompt}` substitution on `runner_arg` before building the command. Register `command` in `base.MANAGED_ADAPTERS` (registry now `{"command", "deepseek", "opencode"}`) and update the Task 2 message assertion to `fixer: adapter must be external, command, deepseek, opencode`.

- [ ] **Step 4: Run the tests**

Run: `python3 -m unittest discover -s tests -p 'test_*.py'`
Expected: PASS.

- [ ] **Step 5: End-to-end with a fake harness (offline)**

Add to `tests/test_sdlc_command.py` a test that runs a full `sdlc cycle` dispatch against a fake harness: a routes file with a `command` route whose runner is `sys.executable -c "read stdin, print role"`, `sdlc cycle schedule` + detached dispatch until a receipt records `exit_code == 0` — modeled exactly on the CI packaging smoke (`.github/workflows/quality.yml:92-110`) but with the `command` adapter. Assert the receipt file exists with `report == "fixer"`.

- [ ] **Step 6: Commit**

```bash
git add -A src tests
git commit -m "Add the data-driven command adapter tier"
```

### Task 6: Adapter documentation and starter profiles

**Files:**

- Create: `docs/sdlc/adapters.md`, `docs/ru/sdlc/adapters.md`
- Modify: `docs/sdlc/README.md`, `docs/ru/sdlc/README.md` (link the new page)
- Test: `python3 scripts/check_docs.py`, `python3 scripts/check_translations.py`, `npx --yes markdownlint-cli2@0.24.2 "docs/sdlc/adapters.md"`

**Interfaces:** documentation only.

- [ ] **Step 1: Write `docs/sdlc/adapters.md`** — the two tiers, the managed protocol (function list from Task 2), the command-profile schema with a `claude -p` and a `codex exec` example profile, and a starter table of documented one-shot invocations (`claude -p`, `codex exec`, `gemini -p`, `opencode run`, `agent -p` for Cursor, `copilot -p`, `goose run`, `aider --message`, `qwen -p`) each labeled `Fact (checked 2026-12-23)` per the claim-labeling rules; no external URLs, no numbered citations.
- [ ] **Step 2: Write the Russian mirror** `docs/ru/sdlc/adapters.md` and link from `docs/ru/sdlc/README.md`.
- [ ] **Step 3: Run the docs checks**

Run: `python3 scripts/check_docs.py && python3 scripts/check_translations.py && npx --yes markdownlint-cli2@0.24.2 "docs/sdlc/adapters.md" "docs/ru/sdlc/adapters.md"`
Expected: all pass.

- [ ] **Step 4: Commit**

```bash
git add docs/sdlc/adapters.md docs/ru/sdlc/adapters.md docs/sdlc/README.md docs/ru/sdlc/README.md
git commit -m "Document the adapter protocol and starter harness profiles"
```

### Task 7: Invocation sweep, version bump, changelog

Every shipped resource and instruction that names the dead entry point `python3 scripts/sdlc.py` switches to the new invocation. String replacement only — no restructure.

**Files:**

- Modify: `src/sdlc/cli.py` (`__version__ = "1.3.0"`), `docs/sdlc/templates/README.md`, `docs/sdlc/lifecycle.md`, `docs/sdlc/task.schema.json` (the `scripts/sdlc.py` description string), `docs/sdlc/README.md`, `docs/sdlc/roles.md`, plus every remaining match of the sweep below; their `docs/ru/` mirrors; `AGENTS.md`, `AGENTS.ru.md`; `README.md`, `README.ru.md`; `CHANGELOG.md`, `CHANGELOG.ru.md`
- Test: `python3 scripts/check_docs.py`, `python3 scripts/check_translations.py`, installed-wheel smoke

**Interfaces:** none new.

- [ ] **Step 1: Sweep** — `grep -rn 'scripts/sdlc\.py' --include='*.md' --include='*.json' . | grep -v '\.git/' | grep -v docs/superpowers` and replace each product-facing occurrence: source invocation → `python3 -m sdlc` (with `PYTHONPATH=src` in checkout contexts), installed → `sdlc`. In `AGENTS.md`, update the "CLI and OpenCode plugin" section: source CLI is `src/sdlc/` (entry `src/sdlc/cli.py`), source check is `PYTHONPATH=src python3 -m sdlc check --all`, the wheel bundles the same schema/templates. Keep historical records (`docs/plans/*`, CHANGELOG history) untouched.
- [ ] **Step 2: Bump and changelog** — `__version__ = "1.3.0"`; CHANGELOG `[Unreleased]` gains a `[1.3.0] - <date>` section (Added: layered package, adapter protocol, command tier; Changed: module layout and source invocation; Russian mirror updated).
- [ ] **Step 3: Verify**

Run: `python3 scripts/check_docs.py && python3 scripts/check_translations.py && python3 -m unittest discover -s tests -p 'test_*.py'`
Expected: PASS.

- [ ] **Step 4: Commit**

```bash
git add -A
git commit -m "Point shipped instructions at the packaged CLI and release 1.3.0"
```

### Task 8: End-to-end verification

**Files:** none (verification only; fixes go where they belong).

- [ ] **Step 1: Full local CI parity** — `PYTHONPATH=src python3 -m sdlc check --all`; `python3 scripts/check_docs.py`; `python3 scripts/check_translations.py`; `python3 scripts/build_site.py --out site && python3 scripts/check_site.py --site site`; `python3 -m unittest discover -s tests -p 'test_*.py'`; `ruff check src scripts examples tests`; `npx --yes pyright@1.1.410 src scripts examples tests`; `python3 scripts/coverage_report.py --min 85`; `python3 scripts/secret_scan.py`.
- [ ] **Step 2: Final grep gate** — `grep -ri 'deepseek\|opencode' src/sdlc/core/ src/sdlc/cli.py` shows only dispatch strings.
- [ ] **Step 3: Packaging smoke (mirrors CI)** — in a clean temp venv: `python3 -m pip wheel --no-deps --wheel-dir "$tmp" .` then install; `sdlc --version`; `python3 -c 'from sdlc.adapters import opencode'`; `sdlc init ci-smoke --title "Packaging smoke" --owner ci`; assert output line `Check: sdlc check work/ci-smoke`; `sdlc cycle next work/ci-smoke --revision smoke`; then the external routes-fixture block from `.github/workflows/quality.yml:92-110` verbatim; `sdlc evidence test --label packaging --revision smoke work/ci-smoke -- python3 -c 'pass'`; `sdlc review-packet`; `sdlc status` exits `3`.
- [ ] **Step 4: Plugin smoke** — copy `plugins/` and `tests/opencode_plugin_smoke.mjs` to a temp dir with the installed `sdlc` on `PATH`; run `node tests/opencode_plugin_smoke.mjs`. Expected: pass.
