# Universal Integration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking. Execute after the `harness-agnostic-core` branch (plan 2026-12-23) is complete and merged: Tasks 2–8 below consume its `src/sdlc/` package, adapter registry, and command tier as their base.

**Goal:** Any IDE, agent, or app integrates with `sdlc` through one contract: a harness-agnostic core, a local MCP server over the same core, shared `AGENTS.md`/skills templates, thin per-app adapters, and a conformance suite that proves every integration produces identical gate results.

**Architecture:** The core keeps zero knowledge of models and IDEs (delivered by the prior plan). A local MCP server (JSON-RPC 2.0 over stdio, hand-rolled, zero runtime dependencies) exposes narrow tools that call the same core functions the CLI calls — never a second implementation. Per-app adapters stay thin: they compose CLI/MCP calls, they do not reimplement gates. The conformance suite treats "same task contract in → same gate result out" as the integration test matrix for every connected app.

**Tech Stack:** Python 3.12 stdlib only; MCP = hand-rolled JSON-RPC over stdio (no SDK dependency); conformance runner = unittest; CI = existing quality.yml.

**Spec:** builds on [docs/superpowers/specs/2026-12-23-harness-agnostic-core-design.md](../specs/2026-12-23-harness-agnostic-core-design.md) (adapter protocol, command tier, layered package) and extends it with the integration surface below.

## Global Constraints

- Offline, zero runtime dependencies, Python 3.12+ (unchanged from the repo's constitution).
- The MCP server is local-only: stdio transport, no listening sockets, no telemetry, no code leaving the machine. It runs with the user's existing permissions — it must not request elevation.
- The MCP server calls core functions directly (`sdlc.core.*` / re-exported `sdlc.cli` names); it never shells out to parse CLI text output, and never reimplements gate logic.
- Every MCP tool result is machine-readable JSON with a stable shape; every shape gets a schema constant and a test pinning it.
- `task.json` schema v2 semantics unchanged; new tool outputs are additive. Version target: 1.4.0 (bumped in the final task, with CHANGELOG and ru mirrors).
- English canonical; every user-facing doc gets its `docs/ru/` mirror in the same task; no external URLs or numbered citations; external claims labeled `Fact (checked <date>)`.
- Per-app adapters are configuration + docs only (the command tier from the prior plan); any Python beyond a profile is out of scope.

## Review Focus

Most likely to bite a person using these integrations, with the test that pins each:

1. **MCP server talks to the same core, not a fork.** If MCP re-implements gate/status logic, gates diverge silently between CLI and IDE. — Pinned in Task 3 (each tool's test asserts the returned value equals what the same core function returns for the same state, not a crafted string).
2. **Machine-readable shapes drift.** A field renamed in `--json` output breaks every adapter and dashboard at once. — Pinned in Task 1 (schema constants + shape tests per command).
3. **MCP tool misuse across task boundaries.** A tool called against a task from another directory or mid-gate must fail loudly, not act on a stale snapshot. — Pinned in Task 3 (cross-task and mid-gate error tests).
4. **Conformance suite passes for the wrong reason.** If apps execute different prompts or skip the gate, "identical result" is vacuous. — Pinned in Task 5 (each app case asserts the recorded evidence records match by content, and a deliberately failing case asserts identical failure output).
5. **Cost and permission accounting gaps.** Resumption, denial, and spend must be observable per integration, not per model. — Pinned in Task 6 (negative-suite tests assert recorded receipt fields exist for every app: exit_code, resume flag, denial reason, cost estimate source).

---

### Task 1: Machine-readable CLI surface audit

Lock the JSON shapes every integration will consume.

**Files:**

- Modify: `src/sdlc/core/check.py`, `src/sdlc/core/evidence.py`, `src/sdlc/cli.py` (add/verify `--json` on `status`, `check`, `gate`, `evidence`, `cycle queue`; no behavior change to text output)
- Test: `tests/test_cli_json_shapes.py` (new)

**Interfaces:**

- Produces: `SHAPES: dict[str, dict]` constants module `src/sdlc/core/shapes.py` — one literal dict per command output (`status`, `check`, `gate`, `evidence`, `cycle_queue`), consumed by Task 3's MCP tools and Task 5's conformance assertions.

- [ ] **Step 1: Inventory which commands already print JSON and which lack it** (`grep -n '"--json"\|json.dumps' src/sdlc/`); record in the report. No code change yet.
- [ ] **Step 2: Write shape tests first** — for each command in the inventory, a test that runs it against a seeded example task (`examples/sdlc-demo` fixtures exist) and asserts the parsed JSON's top-level keys equal the `SHAPES` entry. Expected: FAIL for any command lacking `--json`.
- [ ] **Step 3: Add `--json` only where missing; add `SHAPES` constants; keep text output byte-identical.**
- [ ] **Step 4: Run** `python3 -m unittest discover -s tests -p 'test_*.py'` and the new file with `-p 'test_cli_json_shapes.py'`. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "Pin machine-readable CLI output shapes"`

### Task 2: Local MCP server skeleton

JSON-RPC 2.0 over stdio, hand-rolled, zero dependencies.

**Files:**

- Create: `src/sdlc/mcp/__init__.py`, `src/sdlc/mcp/server.py` (framing + dispatch), `src/sdlc/mcp/protocol.py` (JSON-RPC parse/serialize, error codes)
- Modify: `pyproject.toml` (entry point `sdlc-mcp = "sdlc.mcp.server:main"`), `.github/workflows/quality.yml` (import check `python3 -c 'from sdlc.mcp import server'`)
- Test: `tests/test_mcp_protocol.py` (new)

**Interfaces:**

- Produces: `sdlc.mcp.protocol.{parse_message(data: bytes) -> dict, serialize(message: dict) -> bytes, ERROR_CODES: dict}`; `sdlc.mcp.server.{serve(read, write, tools: dict), main(argv)}` where `tools` maps tool name → callable(payload: dict) -> dict. Framing: line-delimited JSON (one message per line) — matches how stdio MCP clients and trivial test harnesses both work; if a conformance run in Task 5 shows a client needs Content-Length framing, that becomes a ruled amendment, not a silent change.
- [ ] **Step 1: Write failing protocol tests** — parse/serialize round-trip, malformed JSON → error code `-32700`, unknown method → `-32601`, batch tolerance rejected explicitly. Expected: FAIL (module missing).
- [ ] **Step 2: Implement `protocol.py`; rerun.** Expected: PASS.
- [ ] **Step 3: Write failing server test** — a fake in-memory `read`/`write` pair performs `initialize` → `tools/list` (empty) → `ping`; asserts server replies to all three and never writes to stderr on success. Expected: FAIL.
- [ ] **Step 4: Implement `server.py` skeleton (no tools yet); rerun; run full suite.** Expected: PASS (378+ baseline from prior plan stays green).
- [ ] **Step 5: Commit** `git commit -m "Add the local stdio MCP server skeleton"`

### Task 3: MCP tools over the core

Narrow tools: status, task create, check, evidence record. Minimal permissions.

**Files:**

- Create: `src/sdlc/mcp/tools.py`, `src/sdlc/mcp/schemas.py` (input validation per tool)
- Modify: `src/sdlc/mcp/server.py` (register tools)
- Test: `tests/test_mcp_tools.py` (new)

**Interfaces:**

- Consumes: Task 1's `SHAPES`; core functions directly: `sdlc.cli` re-exports for `create_task`/`validate_task`/`cmd_check`-equivalent logic — the tool layer must call the same function the CLI dispatches to (grep-verified: no MCP-only reimplementation).
- Produces: four tools — `sdlc_status(task_dir)`, `sdlc_task_create(work_dir, title, owner, …)` (same args as `sdlc init`), `sdlc_check(task_dir)`, `sdlc_evidence_record(task_dir, label, revision, command, exit_code)`; each returns `{"shape": <SHAPES key>, "data": …}` or a JSON-RPC error with the CLI's own error text. Permission rule: tools accept an explicit `task_dir` and refuse paths outside the process's working directory tree (documented; no allow-list config in this plan).
- [ ] **Step 1: Write failing tests** — seeded example task; each tool returns exactly the Task 1 shape for the same state; `sdlc_check` returns gate-failure JSON for a task with an open gate (exit-path parity); a tool pointed at a path outside the working tree returns the permission error; a tool called on a task mid-gate (existing lock held) returns the lock error, not a stale result.
- [ ] **Step 2: Watch tests fail.** Expected: FAIL (tools missing).
- [ ] **Step 3: Implement tools + input schemas; register in server.**
- [ ] **Step 4: Run** the new file and the full suite. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "Expose status, task, check, and evidence as local MCP tools"`

### Task 4: Shared AGENTS.md and skills templates

One shared instruction surface; apps only add their thin adapter stanza.

**Files:**

- Create: `docs/sdlc/templates/AGENTS.md` (shipped resource), `docs/sdlc/templates/skills/` (two short skills: gate-checking, evidence-recording), `src/sdlc/core/agents_scaffold.py`
- Modify: `src/sdlc/cli.py` (new subcommand `sdlc agents` copying the templates into a repo, idempotent, refuses to overwrite differing files without `--force`)
- Test: `tests/test_agents_scaffold.py` (new); shipped-resource parity in Task 7's sweep

**Interfaces:**

- Produces: `sdlc agents [--force] [--target <dir>]` writes `AGENTS.md` + `skills/` copies; template text is the single shared contract (both IDEs and CLI agents read the same file). Template content states the contract in task-contract terms: where tasks live, which commands/mcp tools mutate state, what gate evidence must contain.
- [ ] **Step 1: Write the failing test** — scaffold into a temp dir twice without `--force` refuses with the overwrite error; with `--force` replaces; idempotent second run (no diff). Expected: FAIL.
- [ ] **Step 2: Implement template copy logic + `sdlc agents`.**
- [ ] **Step 3: Write the template content itself** (the shared AGENTS.md and two skills, Russian mirror handled in Task 7's translation sweep — English canonical first). Template states the integration contract: same task contract, same gate result, thin adapters only.
- [ ] **Step 4: Run** suite + `python3 scripts/check_docs.py`. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "Ship shared AGENTS.md and skills templates via sdlc agents"`

### Task 5: Conformance runner — one contract, every app

The compatibility test matrix: identical task contract → identical gate result.

**Files:**

- Create: `src/sdlc/core/conformance.py` (runner), `docs/sdlc/conformance.md` + `docs/ru/sdlc/conformance.md`
- Create: `conformance/cases/*.json` (one case file per app: `cli`, `mcp`, and one command-tier app, e.g. a `claude -p` profile marked `Requires: claude CLI` and skipped when absent)
- Modify: `src/sdlc/cli.py` (subcommand `sdlc conformance <case>`, exit 0 pass / 1 fail / 2 skipped-app)
- Test: `tests/test_conformance.py` (new)

**Interfaces:**

- Consumes: Task 3's MCP tools (the `mcp` case drives them over stdio); the command tier (the app case runs a fake or real harness through a `command` route); Task 1's shapes for result comparison.
- Produces: a case file = `{app, create: …, execute: …, verify: {gate_result, evidence_records}}`; the runner executes the case in a temp project, then compares the recorded evidence records and gate result **by content** against the `cli` case's output for the same seeded task. Cases for apps whose binary is absent report `2` (skip), never fail.
- [ ] **Step 1: Write the `cli` case and the runner's comparison logic + tests** (cli vs cli = trivially identical; assert the runner detects a deliberately mutated gate result). Expected: FAIL first.
- [ ] **Step 2: Implement runner + `sdlc conformance`.** Expected: PASS.
- [ ] **Step 3: Add the `mcp` case** (same seeded task through MCP tools; gate result compared against the cli case). Expected: PASS without MCP changes — that equality is the point.
- [ ] **Step 4: Add one command-tier app case** with a fake harness binary committed under `conformance/bin/fake-app` (a 10-line Python script reading stdin JSON, writing a report line) — proves app-independence; the real-app skip behavior is covered by a test with `PATH` stripped.
- [ ] **Step 5: Write `docs/sdlc/conformance.md` + ru mirror** (how to add an app case; what "identical" means: same task contract fields, same gate statuses, same evidence-record shapes).
- [ ] **Step 6: Run** suite + docs checks + `PYTHONPATH=src python3 -m sdlc conformance cli` and `… mcp`. Expected: both pass.
- [ ] **Step 7: Commit** `git commit -m "Add the cross-app conformance runner"`

### Task 6: Negative suite — errors, resumption, permissions, denial, cost

The failure modes the Review Focus names, proven per integration.

**Files:**

- Create: `conformance/cases/negative-*.json` (5 case files: `error`, `resume`, `permissions`, `denial`, `cost`)
- Modify: `src/sdlc/core/conformance.py` (negative-case execution: assert recorded receipt fields, not just exit codes)
- Test: `tests/test_conformance_negative.py` (new)

**Interfaces:**

- Consumes: Task 5's runner; existing receipt records (Task 1's prior-plan supervision: `exit_code`, interruption receipts).
- Produces: five negative cases, each asserting the **same fields exist and are populated for every integration path** (cli and mcp at minimum): `error` (malformed task → same error text and code), `resume` (kill a detached dispatch mid-run → receipt on re-dispatch, no replay), `permissions` (tool invoked outside working tree → same refusal), `denial` (gate denied by owner → same recorded denial record), `cost` (each receipt carries the cost-estimate source field, `n/a` allowed, per the repo's no-invented-savings rule).
- [ ] **Step 1: Write the five negative cases + runner support + tests** (each case runs the same scenario through cli and mcp and asserts field parity). Expected: FAIL first.
- [ ] **Step 2: Implement** whatever receipt/record fields are genuinely missing (additive only; shapes updated in `SHAPES`).
- [ ] **Step 3: Run** the negative suite and the full suite. Expected: PASS.
- [ ] **Step 4: Commit** `git commit -m "Prove error, resume, permission, denial, and cost parity across integrations"`

### Task 7: Docs, translation sweep, version 1.4.0

**Files:**

- Modify: `docs/sdlc/README.md`, `docs/ru/sdlc/README.md` (link MCP + conformance pages); `README.md`/`README.ru.md` (integration section: one contract, local MCP, thin adapters); `AGENTS.md`/`AGENTS.ru.md` (mention `sdlc agents`); `CHANGELOG.md`/`CHANGELOG.ru.md` (1.4.0); `src/sdlc/cli.py` (`__version__ = "1.4.0"`)
- Test: `python3 scripts/check_docs.py`, `python3 scripts/check_translations.py`, markdownlint on changed files

- [ ] **Step 1: Write/link the integration docs** (English + ru mirrors; no external URLs; dated fact labels).
- [ ] **Step 2: Bump to 1.4.0; CHANGELOG entries (Added: MCP server, agents scaffold, conformance suite; Changed: none behavioral).**
- [ ] **Step 3: Verify** docs checks + full suite + `PYTHONPATH=src python3 -m sdlc check --all`.
- [ ] **Step 4: Commit** `git commit -m "Document universal integration and release 1.4.0"`

### Task 8: End-to-end verification

- [ ] **Step 1: Full CI parity** — existing quality.yml steps locally: unittest suite, check --all, docs, translations, site build + check, ruff, pyright, coverage (min 85), secret scan.
- [ ] **Step 2: Conformance matrix** — `sdlc conformance cli`, `… mcp`, `… fake-app`; expect pass, pass, pass (fake-app), and a skipped real-app case proving `2` exit.
- [ ] **Step 3: Packaging smoke** — clean venv wheel install; `sdlc --version` = 1.4.0; `sdlc-mcp` starts and answers `initialize`/`tools/list` over a pipe; plugin smoke test still passes.
- [ ] **Step 4: Core purity gate** — `grep -ri 'deepseek\|opencode\|claude\|codex' src/sdlc/core/ src/sdlc/mcp/` finds only dispatch strings.
