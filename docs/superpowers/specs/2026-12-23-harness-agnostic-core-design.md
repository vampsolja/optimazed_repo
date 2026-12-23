# Harness-agnostic core — design

Date: 2026-12-23. Status: proposed, pending owner approval.

## Intent and why

The owner's complaint: the project must be universal and provide a clear toolkit; the repository has turned into a mix. The code confirms it: the core CLI imports harness-specific modules by name, one generic worker carries a DeepSeek-named function, and `scripts/` mixes the product with repository tooling.

This change makes the `sdlc` core harness-agnostic. OpenCode and DeepSeek become two built-in adapters behind one explicit protocol instead of names the core knows. Repository tooling stops shipping inside the product.

## Goals, non-goals, anti-goals

Goals:

- No module of the core imports an adapter or mentions a harness name.
- One adapter protocol, documented, that any harness can implement.
- Package layout that mirrors the layers: core, adapters, repository tooling.
- The installed `sdlc` CLI, its commands, flags, and `task.json` schema v2 stay unchanged.
- The OpenCode plugin keeps working through `execFile("sdlc", ...)` with no edits.

Non-goals:

- No change to `task.json` schema or gate semantics (schema v2 is fixed).
- No documentation restructure; that is a separate follow-up.
- No new adapters beyond the two that exist today.
- No dynamic plugin discovery or third-party package loading.

Anti-goals:

- Keeping compatibility shims for the old flat module names.
- Making the wheel depend on network access, new runtime dependencies, or Python below 3.12.

## Current state (facts from the checkout)

- `scripts/sdlc.py` (1631 lines, 44 functions) holds the CLI surface: `task`, `check`, `status`, `gate`, `cycle`, `evidence`, `review-packet`, `learn`, `migrate`, `run-opencode`. It imports harness modules lazily inside command handlers: `sdlc_cycle`, `sdlc_scheduler`, `sdlc_worker`, `sdlc_opencode` (`scripts/sdlc.py:1286`–`1424`).
- `scripts/sdlc_worker.py:15` defines `configure_deepseek`, a harness-named function in the generic worker.
- `scripts/sdlc_deepseek.py:14-16` imports `REPORT_LIMIT` from `sdlc_cycle` and `provider_endpoint`, `start_gateway` from `sdlc_opencode`, so two adapters share unpublished gateway internals.
- `pyproject.toml` ships seven flat `py-modules` from `scripts/` plus the `optimazed_sdlc_resources` package mapped onto `docs/sdlc`; the entry point is `sdlc = "sdlc:main"`.
- `plugins/opencode/index.js` runs the CLI only via `execFile` and never imports Python modules.
- `scripts/` also contains repository tooling unrelated to the CLI: site build and audit (`build_site.py`, `check_site.py`, `check_docs.py`, `check_translations.py`, `site_output.py`, `create_ru_copies.py`), quality reports (`coverage_report.py`, `case_study_quality.py`, `repo_map.py`, `prompt_inventory.py`, `secret_scan.py`, `automate.py`), and the offline gate-measurement analyzer (`gate_measurement.py`).
- `.github/workflows/quality.yml:77` sanity-checks the installed wheel with `python3 -c 'import sdlc_opencode'`.

## Approaches considered

**A. Minimal in-place split.** Keep flat modules; move `configure_deepseek` into the DeepSeek module and document the protocol. Cheapest, but the flat namespace keeps mixing product, adapters, and repo tooling, and the wheel keeps shipping whatever sits in `scripts/`. Does not fix the mix.

**B. Layered source package (chosen).** Move the product into a real package under `src/` with `core/` and `adapters/`, leave repository tooling in `scripts/`, and switch the wheel to package-based layout. Clean boundaries that mirror the documentation structure; the move touches packaging, CI, and tests in one coordinated change.

**C. Pluggable adapter architecture.** Adapters become separately discovered entry points (`sdlc.adapters` group), loadable from installed packages. Most extensible, but premature: two adapters exist, and dynamic discovery adds failure modes an offline, dependency-free CLI does not want.

## Design

### Target layout

```text
src/sdlc/
  __init__.py            # exposes main
  cli.py                 # argparse surface; commands unchanged
  core/
    task.py, gates.py, evidence.py, check.py   # extracted from sdlc.py
    cycle.py             # queue, assignments, receipts, ROLES, REPORT_LIMIT, require_clean_git
    workspace.py         # runtime policy, scoped writes, tool filters (from sdlc_workspace.py)
    worker.py            # generic launch/collect/recover; no harness names
  adapters/
    base.py              # protocol: types, adapter registry, dispatch used by `sdlc cycle`
    command.py           # generic command adapter: builds and supervises a profile's command line
    _gateway.py          # start_gateway, provider_endpoint, process helpers shared by managed adapters
    opencode.py          # managed OpenCode adapter (from sdlc_opencode.py)
    deepseek.py          # managed DeepSeek adapter (from sdlc_deepseek.py)
docs/sdlc/adapters.md    # profile format + starter profiles for known headless harnesses
scripts/                 # repository tooling only; nothing here ships in the wheel
```

`scripts/sdlc.py` stops existing as a product entry point; the repository instructions that name it are updated to the new layout. The scheduler's generic loop lives in `core/` (for example `core/scheduler.py`); route knowledge for the two managed adapters moves into the adapters themselves.

### Adapter protocol

The protocol formalizes behavior that already exists; nothing is new at runtime:

- An adapter receives one assignment (JSON) and must produce exactly one report record (JSON on stdout, bounded by `REPORT_LIMIT`) and an exit code. Interruptions produce a receipt, not a replay.
- An adapter validates its own arguments (`check_args`) and runs via `run(args, item) -> int`, matching today's `sdlc_deepseek.run` and `sdlc_opencode.run`.
- An adapter owns its route knowledge: the per-kind required fields, route validation, and command construction that `sdlc_scheduler.py:25-133` hardcodes today move behind the protocol, so the scheduler keeps a generic loop in `core/` and stops enumerating harness names.
- An external harness is a core concept, not an adapter: it integrates as a plain command in a role route and never enters the adapter registry. The existing `external` route kind and its error messages stay byte-for-byte.
- `adapters/base.py` holds the shared types, the registry, and the dispatch used by the `cycle` subcommands; core dispatch resolves adapters through the registry, never by import.

### Adapter tiers: managed and command adapters

There are two ways to connect a harness; neither requires touching the core:

1. **Managed adapters** (Python, full protocol). For harnesses that need extra machinery: a provider gateway, scoped workspace writes, tool-call guards. The two existing managed adapters (`opencode`, `deepseek`) stay the built-in examples of this tier.
2. **Command adapters** (data-driven, no Python). A command adapter is a route profile in the project's cycle configuration, not code: it maps an assignment onto one shell command through a small template with named placeholders — the launcher, the prompt transport (`argument`, `stdin`, or `prompt file`), the workspace directory, optional model/agent flags, and permission/approval flags chosen per run mode (read-only vs. workspace-write). The generic runner in `core/` builds the command line, spawns the process with the same supervision machinery as today, captures stdout, and records the report. Adding a harness means adding a profile, not shipping a module.

This split is grounded in how the harness ecosystem actually works. Fact (checked 2026-12-23): every widely used coding-agent CLI ships a one-shot, non-interactive mode with the same shape — prompt in, final report on stdout, exit code, plus flags for permission/approval behavior and JSON output. Documented one-shot invocations include `claude -p` (`--permission-mode`, `--output-format json`), `codex exec` (`--sandbox`, `--json`), `gemini -p` (`--approval-mode`), `opencode run` (`--agent`, `--format json`, `--auto`), `agent -p` for Cursor CLI, `copilot -p` with `--allow-tool`, `goose run`, `aider --message` with `--yes-always`, and `qwen -p`. These flags differ in name but not in role, which is exactly what a profile captures.

Known harness profiles are documented (not hardcoded): `docs/sdlc/adapters.md` describes the profile format and lists starter profiles for the harnesses above, each labeled and dated per the repository's claim-labeling rules. The core stays empty of harness names; profiles live in project or user configuration.

### Packaging and entry point

- `pyproject.toml`: `packages = ["sdlc", "sdlc.core", "sdlc.adapters", "optimazed_sdlc_resources"]`, `package-dir = { "" = "src", optimazed_sdlc_resources = "docs/sdlc" }`, entry point `sdlc = "sdlc:main"`.
- The wheel ships the package plus templates/schema resources only; site and quality scripts stay out.
- The canonical in-checkout invocation is `PYTHONPATH=src python3 -m sdlc ...`; CI and tests use it. There is no shim in `scripts/`.
- Source-versus-installed detection (which decides whether `check --all` scans `examples/`) uses a checkout marker: source mode only when `pyproject.toml` exists at the package's grandparent directory (`src/../pyproject.toml`). An installed wheel in site-packages has no such file, so the CI assertion about installed-mode check roots cannot flip.

### Compatibility

- CLI commands, flags, output shapes, and `task.json` schema v2 are unchanged, so this is a minor version: 1.3.0, with a CHANGELOG entry.
- Old flat module names (`sdlc_opencode`, `sdlc_deepseek`, …) are not kept as shims. No known external importer exists: the plugin shells out, and the install bundle is the wheel.
- `quality.yml` import check becomes `python3 -c 'from sdlc.adapters import opencode'`.
- Tests keep their behavioral coverage; imports and file names move with the modules (`test_sdlc_opencode.py` and peers may keep their file names while importing the new paths). Tests that spawn the CLI by file path switch to `python3 -m sdlc` with `PYTHONPATH=src`.
- The detached-worker gate child and the adapters launch as modules (`python3 -m sdlc.core.worker`, adapters launched through the registry via module path) with the environment propagated by `launch_worker`, not by absolute file path; supervision behavior (gate pipe, process-group kill, receipts) is unchanged.

### Shipped resources and invocation strings

- Text inside resources the wheel ships (`docs/sdlc/templates/*.md`, `docs/sdlc/lifecycle.md`, `docs/sdlc/task.schema.json`, and their Russian mirrors under `docs/ru/`) that names the old source invocation `python3 scripts/sdlc.py` is updated in place to the new invocation. This is a string sweep, not a documentation restructure; `check_translations.py` and `check_docs.py` must stay green. The owner's call below decides whether this sweep is in 1.3.0 or deferred.

### Open owner decision

- **Scope of the invocation-string sweep.** Deferring it ships a 1.3.0 wheel whose templates tell users to run a command that no longer exists (the shipped `templates/README.md` is already wrong for installed users today). Including it adds edits to ~a dozen shipped files plus their Russian mirrors. Owner's recommendation: include it, because a "clear toolkit" should not ship dead instructions.

### Constraints

- Offline, zero runtime dependencies, Python 3.12+.
- Behavior-preserving: the full test suite must pass without edits to assertions beyond import paths.
- `sdlc-demo` example task must still pass `check`, and the OpenCode plugin smoke test must pass with the installed wheel on `PATH`.

## Left to the builder

- The exact split of `sdlc.py` internals into `core/` modules, keeping each move mechanical.
- The name and contents of `_gateway.py` (whatever both adapters actually share).
- The placeholder set and validation rules of the command-adapter profile (minimum: launcher, prompt transport, workspace, model/agent flags, mode flags), designed so the existing `external` route remains valid input.
- The starter profiles in `docs/sdlc/adapters.md`, each labeled and dated; only flags that can be re-verified against vendor docs go in.
- Whether `gate_measurement.py` and `automate.py` stay in `scripts/` (default: they stay; they are standalone analyzers, not CLI features).
- Test file organization inside `tests/`; command-adapter tests use a fake harness command, never a network or real vendor binary.

## Acceptance criteria

1. `grep -ri 'deepseek\|opencode' src/sdlc/core/ src/sdlc/cli.py` finds only adapter-name strings used for dispatch (cycle subcommand names), no imports and no harness logic.
2. `python3 -m unittest discover -s tests -p 'test_*.py'` passes.
3. The wheel builds and installs in a clean venv; `sdlc --version` works; the `ai-sdlc-install` bundle check and the plugin smoke test pass.
4. `python3 -m unittest discover -s tests -p 'test_sdlc_demo*'`-equivalent `check` on `examples/sdlc-demo/` passes via the installed wheel.
5. No site or docs tooling regressed: `build_site.py`/`check_site.py` still run from `scripts/`.
6. A command adapter defined purely in project configuration runs a fake harness end to end in tests: assignment in, one report record out, receipt on interruption, same supervision as managed adapters.
