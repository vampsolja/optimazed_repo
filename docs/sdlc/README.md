# AI SDLC Control Plane

The local [MCP integration](mcp.md) exposes narrow tools over the same core. The
[conformance checks](conformance.md) describe verified behavior and remaining differences.

An operating control plane for managing the full development lifecycle with AI. This is not a course or a link catalog: the product defines artifacts, roles, gates and checks that make bypassing verification, security, privacy, legal and human oversight visible, and that require evidence.

## English summary

AI SDLC Control Plane is an operating model and a local CLI for keeping AI-assisted software delivery auditable. It defines task artifacts, roles, gates and the evidence each gate requires, so skipped verification, security, privacy, legal and human-oversight checks stay visible.

- Start with `sdlc init <task-id>` (`new` is an alias); it creates `work/<task-id>/` from templates.
- `check` validates artifacts and gates, `status` shows one task, `evidence` records test/review records, `gate` records an explicit owner decision, `learn` records a lesson, `migrate` upgrades schema v1 to v2.
- Exit codes: `0` success, `1` validation or operational error, `2` usage error, `3` open gates for `status`.
- Read the [lifecycle](lifecycle.md), [AI weaknesses and controls](weaknesses.md), [roles](roles.md), [templates](templates/README.md) and [`task.schema.json`](task.schema.json).
- Validation is structural: it does not authenticate approvers, prove evidence or sandbox execution, and it does not replace legal, security or domain review.

## Why it matters

AI speeds up generation but systematically errs in planning, verification, security and evaluation of its own output. The product reduces the risks of these weaknesses not with promises but with mandatory artifacts and evidence. The control map is in [AI weaknesses](weaknesses.md); the full process is in the [lifecycle](lifecycle.md).

## Quick start

Create a task workspace:

```bash
sdlc init demo-task --title "Input value validation" --owner "team-or-person"
```

The command creates `work/demo-task/` with `task.json` and artifact templates. `new` remains a compatible alias. The `work/` directory is not committed. For a separate example in the repository, you can pass `--output examples/demo-task`; the existing `examples/sdlc-demo` is already populated and is not recreated.

Check the state:

```bash
sdlc status work/demo-task
```

`status` shows gates and returns `0` if everything is closed, `3` for open gates and `1` for a structural error. After filling in the artifacts and closing the gates, run:

```bash
sdlc check work/demo-task
```

`check` validates the required fields of `task.json`, the presence of artifacts, required sections and gate closure; open gates produce exit 1. `check --all` in source mode checks `examples` and `work`, in installed mode only `work` — unless `--root` names other directories. The check is structural: a human or a separate reviewer evaluates whether the evidence is substantive.

## CLI contract

| Command | Purpose | JSON |
|---|---|---|
| `init <id>` (`new`) | Create a workspace from templates | `--json`: `path`, `schema_version`, `files`, `next` |
| `check [path\|--all]` | Validate artifacts and gates | `--json`: array of reports |
| `status <path>` | Show the gates of one task | `--json`: an object with the same fields as a `check` item |
| `evidence test` / `evidence review` | Save test outcomes or an independent review report | One JSON record per invocation |
| `gate <path> <gate>` | Record an explicit owner decision for one gate; `--by-quorum` refuses unless the reviewer quorum passed for HEAD (quorum is `autonomy.quorum` in `task.json`, default 3) | `--json`: `path`, `gate`, `status`, `updated_at` |
| `cycle queue\|next\|record\|run` | Prepare a portable handoff, record a result or run the OpenCode adapter | `next` prints JSON |
| `review-packet` | Collect recorded test outcomes for an exact revision | Versioned JSON on stdout |
| `learn <path>` | Create a learning record | `--json`: `path`, `task`, `created` |
| `migrate <path>` | Upgrade schema v1 to v2 | `--json`: `path`, `schema_version`, `migrated`, `autonomy_created`, `release_blocked` |

Exit codes: `0` — success; `1` — validation or execution error; `2` — usage error (for example, a path was not passed); `3` — open gates for `status`. With `--json`, only a JSON document is printed to stdout, and diagnostics stay on stderr. The `path` and `files` fields contain the path as it was passed or constructed and are suitable for automation.

Task creation uses exclusive file creation and refuses collisions, including symlinks. On failure it removes only completed files whose identity and bytes still match this invocation, and removes a newly created workspace only if it is empty. Pre-existing directories, `.DS_Store`, unrelated additions, edited or replaced files, and uncertain partial writes are preserved. Review any retained partial workspace before retrying; this is not protection against hostile concurrent filesystem mutation.

`sdlc agents --target <project>` publishes each new instruction file without replacing an existing path.
This requires hard-link support on the target filesystem (including Windows and macOS volumes); if unavailable,
installation fails rather than falling back to an unsafe overwrite. Forced replacement is atomic per file,
not a transaction across all instructions. Review any partial installation before retrying. This is not a
sandbox against hostile concurrent parent-directory changes.

## What is included

- [Lifecycle](lifecycle.md) — stages, entry/exit criteria, artifacts and gates.
- [AI weaknesses and controls](weaknesses.md) — which risks the product reduces and what evidence it requires.
- [Roles and skills](roles.md) — who makes the decision and which procedures they use.
- [Harness adapters and starter profiles](adapters.md) — the two adapter tiers, the managed adapter protocol, the command-profile schema and starter one-shot profiles for headless harnesses.
- [Gate measurement](gate-measurement.md) — reproducible before/after protocol for time, defects and resource cost on a real task.
- [Templates](templates/README.md) — task contract, context pack, design, system card, autonomy plan, risk register, eval plan, release checklist, decision log and optional task/review/learning/incident records.
- [`task.schema.json`](task.schema.json) — JSON Schema for `task.json`; structural validation is performed by the `sdlc` CLI.
- [Example](../../examples/sdlc-demo/README.md) — a synthetic task with pass and waived gates, showing the boundary of evidence.
- `sdlc` — workspace creation, status, gate checking, evidence and gate-decision recording, schema migration and learning record.
- `scripts/gate_measurement.py` — offline validation and aggregation of paired baseline/gated measurement records for [gate measurement](gate-measurement.md).

## Task model

Each task is a separate directory:

```text
work/<task-id>/
├── task.json
├── task-contract.md
├── context-pack.md
├── design.md
├── system-card.md
├── autonomy-plan.md
├── risk-register.md
├── eval-plan.md
├── release-checklist.md
└── decision-log.md
```

`task.json` stores the identifier, owner, risk, autonomy level, budgets, the optional `autonomy.quorum` (reviewers required to close a gate, default 3) and gate statuses. Its structure is described in [`task.schema.json`](task.schema.json) (JSON Schema 2020-12): `sdlc check` validates types, required fields, enum values, ranges and the prohibition of extra properties, and then applies semantic rules that the schema cannot express (evidence hints, release gate order, approval for high risk). `autonomy-plan.md` defines allowed actions, scope, approvals, stop conditions and the kill switch. The CLI validates the policy structure and the presence of an approver/evidence before a high-risk release, but it does not authenticate the approver, verify the reliability of evidence, create a sandbox or enforce runtime tools/budgets. A reviewer must verify approval through a trusted channel, and the runtime must enforce the policy. For schema v1, the `sdlc migrate <task-dir>` command is available; the default is `approve` (for high risk, `suggest`). `learning-record.md` is created by the `learn` command; `incident-report.md` is added on an incident.

Migration preserves an existing `autonomy-plan.md`. If a plan appears after migration has decided to create a
missing one, publication fails before replacing the legacy manifest; review the plan and retry. Publishing a missing plan requires hard-link
support on the target filesystem, and migration is not an atomic transaction across both files.

## Automation

A consolidated report on documentation, gates, sources, tests and the repo map is assembled by `python3 scripts/automate.py --write reports/status.md`; CI does this weekly. A human works through the `Human review queue` and makes decisions. Details: [project automation](../automation.md).

### Record task evidence

Use the same revision identifier for the tested and reviewed code. The example uses a clean checkout: `HEAD` does
not identify uncommitted changes. If testing a working diff, use an identifier for the exact snapshot instead.
Run the test command from the project directory, then send the independent reviewer's report to the task:

```bash
revision=$(git rev-parse HEAD)
sdlc evidence test --label unit --revision "$revision" work/demo-task -- python3 -m unittest discover -s tests
sdlc review-packet work/demo-task --revision "$revision" > review-packet.json
sdlc evidence review work/demo-task --reviewer independent-reviewer --revision "$revision" < review.md
```

The test command runs directly with the supplied arguments and retains its normal output streams. SDLC records its exit
status and returns that status after writing the record. It records the arguments but does not store the test output. A review report
comes from standard input (up to 65,536 characters); its reviewer and revision are supplied by the caller.

Each invocation writes a separate `test-evidence-*.json` or `review-evidence-*.json` file in the task directory.
Test evidence records the command arguments; do not pass secrets in those arguments. Reference
the records from `eval-plan.md` or `risk-register.md`. The task owner evaluates the evidence and updates gate decisions in
`task.json`. Recording evidence neither authenticates the reviewer nor changes gate status.

The review packet contains the task ID, revision label, current gate states and matching test labels, timestamps and exit
codes. Both successful and failed runs are included. An empty test list means there are no records with that exact
label. The caller is responsible for matching the revision label to the code under review. Gate states reflect the
current manifest and are independent of the selected revision. Provide the code changes and review criteria separately.
Inspect the packet before sharing it because task IDs and test labels can disclose project details.

### Record a gate decision

The owner records each decision explicitly; the CLI does not infer or approve a gate. For example:

```bash
sdlc gate work/demo-task intake --status pass --owner demo-owner --evidence "task-contract.md: criteria"
sdlc gate work/demo-task implementation --status waived --owner demo-owner \
  --evidence "decision-log.md: diff/commit" --reason "Demonstration task"
```

`--status` is `pending`, `pass`, `fail` or `waived`. A `pass` or `waived` decision needs a non-empty `--owner` and
`--evidence`; `waived` also needs `--reason`. The command validates the resulting task against the schema and gate rules
before atomically replacing `task.json`, updates `updated_at`, and refuses tasks that already have validation errors.
Concurrent gate commands are serialized with a short-lived `.gate.lock` directory and wait up to five seconds; remove that
directory manually if a prior process crashed. The command does not authenticate the owner, edit `decision-log.md` or
other artifacts, or execute tests. Use `--json` for machine-readable output. The release gate still requires prior gates
and, for high risk, recorded human approval evidence.

### OpenCode tool-call limit

The OpenCode plugin reads `autonomy.max_tool_calls` before invoking `sdlc_status`, `sdlc_check`, or a managed workspace
tool. They share the limit for the same project, task ID, and OpenCode session. Authorization is checked first. Calls reserve a slot before
starting the CLI, including calls whose CLI command later fails. Schema v1 tasks without an autonomy section use the
compatibility default of 40 calls.

The project-local `.sdlc-runtime/` directory stores reservations. The same session keeps its spent slots and lowest
recorded limit across plugin restarts. Parallel workers on the same checkout reserve distinct slots. Keep this directory
out of version control and restrict agent writes and shell access that could change it. A new task or session has its own
budget. Task creation, direct CLI use and other OpenCode tools are outside this counter.

The plugin limits a CLI subprocess to 15 seconds and forwards cancellation from the host.

### Managed OpenCode launch

Use the installed CLI, bundled plugin directory and an OpenAI-compatible provider on macOS with OpenCode V2.
Set the provider base URL in `SDLC_MODEL_ENDPOINT` and its model ID in `SDLC_MODEL_ID`. If the upstream requires a
bearer token, supply it as `SDLC_PROVIDER_API_KEY`. The launcher keeps this credential out of the OpenCode environment.

```bash
sdlc run-opencode work/demo-task --plugin ai-sdlc-install/plugins/opencode \
  --endpoint "$SDLC_MODEL_ENDPOINT" --model "$SDLC_MODEL_ID" \
  --prompt "Inspect the task and identify the next gate."
```

The launcher creates a private OpenCode configuration and applies the task policy before starting a session.
Use this entry point for managed runs. It limits SDLC tools to the assigned task.

For an `approve` task, add `--approve-tools` to approve scoped writes and shell for that launch. The
`act-with-audit` and `autonomous` policies enable these tools by default. A `suggest` task stays read-only.
Set `filesystem_scope` to existing project-relative directories or the special value `task workspace`.

- `sdlc_edit` writes UTF-8 text to a project-relative path in scope and preserves the mode of an existing file.
- `sdlc_shell` runs Bash with a restricted set of system utilities such as `grep`, `sed`, and `diff`. Its working
  directory defaults to the first approved scope and can be set with a project-relative path.
- Workspace tools run in a separate OS sandbox. Their shared call budget includes denied attempts after tool
  authorization. The sandbox blocks direct network access, other tasks' files, writes to the policy manifest,
  Git metadata, and the budget directory. OpenCode invokes the tools through the gateway.

- `max_steps` sets the OpenCode build agent's step limit. `max_runtime_minutes` covers startup and the whole run.
  At the deadline the launcher terminates both OpenCode processes and returns 124. Interrupting returns 130.
- An authenticated local gateway forwards chat completions to one configured endpoint. It applies `max_retries`
  across failed upstream calls, also caps repeated identical requests, and returns a terminal error when the limit is
  exhausted. It neither follows redirects nor forwards provider error bodies.
- The OS sandbox limits OpenCode to two local TCP ports for its private service and gateway. With `disabled`, the
  gateway accepts only a provider on `127.0.0.1`. With `allowlisted`, the provider origin must appear exactly in
  `network_allowlist`. With `required`, the operator selects the single endpoint. Remote endpoints require HTTPS.
  Unsupported hosts fail before launching OpenCode.

## Agent handoff cycle

Use `sdlc cycle queue --revision "$revision"` to list the next actions for a whole project's `work/` directory.
The queue prints JSON with agent assignments, owner decisions, active attempts, completed tasks and invalid entries.
It makes no model calls. Invalid entries produce exit code 1 while leaving other entries visible.

Use `sdlc cycle next` to prepare a JSON assignment for the first pending gate. The planner, architect,
implementer, verifier and reviewer receive different instructions and artifact references. Failed gates and the
release gate require an owner decision. Once a receipt exists for an assignment, the cycle returns it to the owner.

```bash
sdlc cycle next work/demo-task --revision "$revision" > assignment.json
```

Pass the assignment to a harness authorized for the project. Its policy fields describe the constraints to enforce.
Use the same revision label for test evidence, review and the assignment. After an implementation changes the code,
identify the resulting snapshot before recording verification evidence. The CLI uses the label supplied by the caller.

```bash
sdlc cycle record work/demo-task --revision "$revision" --assignment "$assignment_id" \
  --harness "$harness" --model "$model" --exit-code "$exit_code" < report.md
```

The CLI writes one receipt per assignment under the task's `.sdlc-cycle/` directory and rejects duplicates. The receipt names the harness, model, input revision
and reported exit code. External harnesses supply their own results. The owner checks the evidence, references the receipt from the
appropriate task artifact and records a decision with `sdlc gate`. Changed manifest state or revision invalidates an
earlier assignment for new submissions. The next invocation after a gate decision picks up the next handoff.
Use a higher `--attempt` value explicitly to prepare another run for the same gate and revision.

On POSIX, `sdlc cycle schedule` selects the next ready assignment and routes it by role. Give it a
trusted local JSON file with a `version` of `1` and a `roles` object. Each role has one explicit route.
The supported roles are `planner`, `architect`, `implementer`, `verifier` and `reviewer`.

```json
{
  "version": 1,
  "roles": {
    "planner": {
      "adapter": "external",
      "harness": "local-harness",
      "model": "local-model",
      "runner": "sdlc-local-adapter",
      "args": ["--profile", "planner"]
    },
    "architect": {
      "adapter": "opencode",
      "model": "local-model",
      "plugin": "ai-sdlc-install/plugins/opencode",
      "endpoint": "PROVIDER_BASE_URL"
    }
  }
}
```

Replace `PROVIDER_BASE_URL` with the configured provider address. Run from the project root. Relative plugin paths are resolved from the caller. An external runner uses
the project root as its working directory. Keep the routing file outside the checkout or track it without
credentials. Scheduled adapters verify that the supplied revision is the complete commit ID of clean Git HEAD.

```bash
sdlc cycle schedule --config "$routes" --revision "$revision" --interval 5
```

Omit `--interval` for a single poll. A scheduler starts one assignment at a time per checkout and waits
while an assignment is active or interrupted. A worker continues when the scheduler stops. Missing role
routes leave those assignments queued. A writable `approve` implementation requires a separate owner
launch with tool approval. Owner decisions advance the queue after the report has been checked. Use
`--follow-head` in place of `--revision` to stay running across commits. The scheduler waits while the
checkout has uncommitted changes and preserves pending owner decisions from earlier commits.

On POSIX, use `sdlc cycle dispatch` to run the current assignment through a trusted external adapter.
The worker continues after the calling scheduler exits. Use `sdlc cycle exec` with the same arguments for a
foreground run.

```bash
sdlc cycle dispatch work/demo-task --revision "$revision" --assignment "$assignment_id" \
  --harness "$harness" --model "$model" --runner "$adapter"
```

The adapter runs from the project root, reads the JSON assignment on stdin and writes a plain-text report
to stdout. Use repeated `--runner-arg=VALUE` options to pass arguments directly to the adapter. The worker
applies the manifest's wall-time limit to the adapter process group and records the report and exit code.
Choose an adapter that enforces the assignment's filesystem, shell, network, step and retry policy before
giving it access to the workspace. The assignment's `tools_approved` field carries the owner's explicit
`--approve-tools` decision for a writable implementation at policy level `approve`.

If the worker crashes before publishing its receipt, the queue keeps that assignment at `wait`.
Once its worker and adapter process group have stopped, close the interrupted attempt with a receipt before
deciding whether to retry. If the receipt was published but the active claim was not removed, the queue shows
`owner` while the scheduler waits. Recover the same current assignment to remove its stale claim without
replacing the published receipt.

```bash
sdlc cycle recover work/demo-task --revision "$revision" --assignment "$assignment_id" \
  --reason "The worker stopped before it could record the report."
```

The managed DeepSeek Harness adapter runs on macOS with an isolated headless profile and gateway. Supply the
installed app's `dsh` executable, the provider address and the model ID. To schedule this adapter, set a role's
`adapter` to `deepseek` and supply `launcher`, `endpoint` and `model` in its route.

```bash
sdlc cycle deepseek work/demo-task --revision "$revision" --verify-git \
  --launcher "$dsh" --endpoint "$SDLC_MODEL_ENDPOINT" --model "$SDLC_MODEL_ID"
```

For a writable implementation at policy level `approve`, add `--approve-tools`. The macOS sandbox enforces
filesystem scopes and permits network connections only to the SDLC model gateway. The gateway enforces the
provider policy, caps distinct model requests and retries, and checks the session tool-call count before
returning each completion to the harness. The managed DeepSeek adapter disables Bash; run shell commands and tests
separately under the operator's control. DeepSeek Harness uses its bundled headless profile and a fresh home
directory for each assignment, so an existing session or user configuration has no role in the launch.

Managed adapters reject pre-existing hard links in readable scopes, and the OpenCode workspace checks again before
each operation. These checks do not protect against another local process changing the workspace concurrently;
use a workspace isolated from untrusted local processes.

The managed OpenCode adapter runs the same assignment on macOS and saves its response as a receipt.

```bash
sdlc cycle run work/demo-task --revision "$revision" --plugin ai-sdlc-install/plugins/opencode \
  --endpoint "$SDLC_MODEL_ENDPOINT" --model "$SDLC_MODEL_ID"
```

Add `--verify-git` when the revision is a full Git commit ID. It checks that HEAD matches and the worktree is clean
before the launch. Git index flags that hide tracked paths, including sparse-checkout flags, block this check.
Read-only runs check the snapshot again before recording the receipt. Receipts record the checks actually
performed. A report imported from an external harness carries a caller-supplied revision.

Managed runs force read-only access for planning, design, verification and review. For implementation, the manifest
and the optional `--approve-tools` flag govern workspace access. An already recorded assignment returns the existing
receipt without calling the provider. An active marker yields `wait` and blocks report import for that attempt. A crash
can leave this marker under `.sdlc-runtime/`. Check that the run has stopped before removing it. CI continues to check owner gate decisions.

## Self-learning

If a trigger from [agent self-learning](../agent-engineering/self-learning.md) fires, create a learning record:

```bash
sdlc learn work/demo-task
```

Fill in the trigger, evidence, lesson, target, scope/expiry and verification. A rule becomes part of the project only after human review, especially for `AGENTS.md` and skills; the effect is measured after activation. One record per task; `--force` replaces it, so keep the previous version.

Find records relevant to a later task with `sdlc learning-search work "retrieval" --verify`.
The result is a review queue, not proof that a lesson is approved or current. See
[agent self-learning](../agent-engineering/self-learning.md#9-how-to-apply-what-has-been-accumulated)
for the search limits and review procedure.

Use `sdlc technology init work/demo-task "retrieval"` to prepare a technology
research record and `sdlc technology check work/demo-task` to find missing or
outdated fields. After the check passes, `sdlc technology propose work/demo-task`
creates a draft learning record without replacing an existing one. A successful
check is not evidence verification or approval;
the [research workflow](../agent-engineering/self-learning.md#researching-a-technology)
describes the limits and the handoff to a learning record.

An explicit `sdlc technology probe` can compare an allowlisted HTTPS source with
a baseline fingerprint. It does not save or verify the source content. See the
research workflow for network policy, status and timeout limitations.
An explicit `sdlc technology inspect` returns a bounded untrusted text excerpt
for research; it neither verifies the source nor changes project instructions.

## Scenario with an agent

1. The agent applies [sdlc-intake](../../.opencode/skills/sdlc-intake/SKILL.md) and fills in the task contract.
2. You create the workspace via `new` or manually and confirm the boundaries and risk.
3. The agent makes the minimal diff and updates the decision log.
4. The agent applies [sdlc-verify](../../.opencode/skills/sdlc-verify/SKILL.md) and fills in the eval plan only with real evidence.
5. Before release, the agent or a human applies [sdlc-release](../../.opencode/skills/sdlc-release/SKILL.md).
6. For independent verification, use the read-only [sdlc-release-reviewer](../../.opencode/agents/sdlc-release-reviewer.md).

The agent does not gain the right to mark a gate `pass` without evidence. If there is no evidence, the correct result is `pending` or `fail`.

## Gates

| Gate | When pass | Minimum evidence |
|---|---|---|
| intake | Task, users, criteria and non-goals are recorded | task-contract |
| design | Decision, alternatives, risks and rollback are described | design, system card |
| plan | Plan, stop conditions and owners are defined | task-contract |
| implementation | The change is limited and reproducible | decision-log.md with diff/commit |
| verification | Criteria are verified by tests or eval | eval-plan |
| review | Risks, security and privacy are checked independently | risk-register, review notes |
| release | Rollback, monitoring and owner are ready | release-checklist |

A gate with status `pass` requires non-empty `owner` and `evidence`, and the evidence must reference the expected artifact; for implementation, the evidence is `decision-log.md` with a diff/commit inside. `waived` additionally requires a reason. Release cannot be `pass` while previous gates are not `pass` or `waived`. Conformance of evidence to the table is checked structurally; a human evaluates its sufficiency.

## Rules

- Do not mark a gate `pass` if the evidence is not reproducible.
- Do not replace eval, security review and legal review with a link to this document.
- Do not use automatic source updates as confirmation of content.
- Do not publish secrets, personal data or local paths in artifacts.
- High-risk decisions require human approval and specialist review.

## Limitations

The product helps organize work and makes gaps visible. It does not guarantee model correctness and does not replace a legal opinion, a security audit or domain expertise. The checks do not execute code from the workspace and reject symlink artifacts; they do not confirm the safety of content. Recording evidence or a gate decision does not authenticate the reviewer or owner. If evidence is missing, the correct status is `pending` or `fail`, not `pass`.
