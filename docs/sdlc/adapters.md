# Harness adapters and starter profiles

The scheduler routes each agent role through one route in the project's routing file. The route's `adapter` field selects the tier. How the routing file is loaded and how an assignment reaches the runner is described in the [agent handoff cycle](README.md#agent-handoff-cycle).

## The two tiers

| Tier | `adapter` value | What the route configures |
|---|---|---|
| External | `external` | Your own runner executable. The scheduler passes the JSON assignment document on stdin and records the report and exit code as a receipt. The route sets `adapter`, `model`, `runner`, `harness` and an optional `args` array. |
| Managed | `command`, `deepseek`, `opencode` | A built-in adapter module validates the route and builds the worker command. The route fields are adapter-specific. |

## The managed adapter protocol

Managed adapters register themselves in `sdlc.adapters.base.MANAGED_ADAPTERS`; the registry currently holds `command`, `deepseek` and `opencode`. Each managed module implements:

- `validate_route(route) -> None` — rejects missing, unknown or malformed fields. The scheduler prefixes a validation failure with the role name.
- `worker_command(task, item, route) -> list[str]` — the worker command the scheduler launches for an assignment.

The `deepseek` and `opencode` modules additionally expose `run(...)` for their direct CLI entry points, `sdlc cycle deepseek` and `sdlc cycle run`.

The scheduler keeps the generic loop and the `external` tier: adapter-specific knowledge lives in the adapter modules, and the core carries no harness logic — harness-specific protected paths are supplied by adapters. A route with an unknown `adapter` fails validation with a role-prefixed, registry-driven message:

```text
fixer: adapter must be external, command, deepseek, opencode
```

The adapter list is sorted and grows automatically when a new managed adapter registers.

Managed route fields today:

| Managed adapter | Required fields | Purpose |
|---|---|---|
| `opencode` | `adapter`, `model`, `plugin`, `endpoint` | Managed OpenCode launch with the macOS sandbox, the local gateway and the tool-call budget; see the managed launch section in [README.md](README.md). |
| `deepseek` | `adapter`, `model`, `launcher`, `endpoint` | Managed DeepSeek Harness launch with the macOS sandbox and the local gateway. |
| `command` | `adapter`, `model`, `runner` | Data-driven launch of any headless harness; the profile schema is below. |

## The command tier: route profiles

A `command` profile launches an arbitrary headless harness without code changes. The validator accepts exactly these fields:

| Field | Required | Rules |
|---|---|---|
| `adapter` | yes | Literal `"command"`. |
| `model` | yes | Non-empty string. It is recorded in the receipt; SDLC does not translate it into a flag for the harness. |
| `runner` | yes | Non-empty string; the executable the worker launches. |
| `args` | no | Array of literal strings; each entry may contain the `{prompt}` placeholder. |
| `prompt` | no | `"stdin"` (default) or `"arg"`. |

The prompt transports behave differently:

- `prompt: "arg"` requires at least one `args` entry containing `{prompt}`. At dispatch, SDLC replaces every `{prompt}` in `args` with the assignment's instruction text. A missing or blank instruction fails before launch with a role-prefixed error, so the runner is never started with an empty prompt.
- `prompt: "stdin"` (the default) writes the JSON assignment document to the runner's stdin, identical to the `external` tier. The harness prints its report to stdout, and its exit code becomes the receipt's exit code.

The worker sends the complete JSON assignment on stdin in both modes. The `{prompt}` substitution alone does not
include the task ID, artifact paths or policy. A runner that ignores stdin in argument mode must use a trusted
wrapper to consume that context and resolve artifacts under `work/<task-id>`.

The worker expects a final report of at most 64 KiB on stdout, not a complete event trace. Larger output is rejected
with exit code 125 even if the runner succeeded. Stderr is discarded; a runner that fails without stdout leaves a
receipt with a generic failure message. A trusted wrapper can emit a short sanitized diagnostic on stdout while
preserving the failure exit code. Do not forward raw stderr, credentials or transcripts into receipts.

Unknown keys are rejected with `invalid route fields for command`. In particular, a profile cannot set `harness`: the worker records the receipt's harness as `command`.

The profile still passes the shared worker checks: the host must be POSIX, the task must live in `work/<task-id>`, and a writable implementation at policy level `approve` requires a separate owner launch with tool approval. A profile cannot approve tools.

## Example profiles

Both blocks below validate against the schema above; schema validation does not establish a working or policy-enforced integration. Replace the model placeholder with the model ID your provider configuration uses; SDLC only records it in the receipt. Replace `<mode>` placeholders with the values your harness documentation and your autonomy policy require; SDLC passes the arguments through literally.

`claude -p` with the argument prompt transport:

```json
{
  "adapter": "command",
  "model": "local-model",
  "runner": "claude",
  "args": ["-p", "{prompt}", "--permission-mode", "<mode>", "--output-format", "json"],
  "prompt": "arg"
}
```

`codex exec` with the default stdin transport:

```json
{
  "adapter": "command",
  "model": "local-model",
  "runner": "codex",
  "args": ["exec", "--sandbox", "<mode>", "-"],
  "prompt": "stdin"
}
```

Fact (checked 2026-12-29): Codex CLI `exec` accepts stdin with `-` and normally prints its final message to stdout.
Its `--json` mode emits a JSONL event stream instead; OpenCode's `run --format json` also emits newline-delimited
JSON. Use a trusted wrapper to select a bounded final report if collecting those events. Even a plain final message
can exceed the worker's report limit; omitting `--json` is not a bound on report size.

A server-backed runner needs a separate lifecycle contract. Fact (checked 2026-12-29): T3 Code's `t3 thread start`
creates a server-side thread; `--wait` waits for its reply and reports failure or a request for input with a nonzero
exit code. Stopping the local CLI process is not evidence that the server-side thread stopped. Before using T3 Code
through a command profile, verify the project/worktree, assignment context, permission policy, cancellation of the
actual thread, terminal status and bounded report. No native T3 Code adapter or end-to-end T3/Codex integration is
established by these starter examples.

## Starter profiles

Fact (checked 2026-12-23): the coding-agent CLIs below offer one-shot invocations and flags relevant to command profiles. Treat them as starting points, not verified integrations; output, permission and cancellation contracts differ.

| Harness | One-shot invocation | Documented flags |
|---|---|---|
| Claude Code | `claude -p` | `--permission-mode`, `--output-format json` |
| Codex CLI | `codex exec` | `--sandbox`, `--json` |
| Gemini CLI | `gemini -p` | `--approval-mode` |
| OpenCode | `opencode run` | `--agent`, `--format json`, `--auto` |
| Cursor CLI | `agent -p` | — |
| GitHub Copilot CLI | `copilot -p` | `--allow-tool` |
| Goose | `goose run` | — |
| Aider | `aider --message` | `--yes-always` |
| Qwen Code | `qwen -p` | — |

The table lists only flags that can be re-verified against vendor documentation. Check your harness's own documentation for flag values, and re-check a row before relying on it: flag names and behavior can change with harness releases.

Starter profiles are documentation, not configuration. The core contains no harness names and no profile is hardcoded in the product. Before using a row, verify its prompt, output, exit and cancellation behavior locally; use a trusted wrapper where needed. Set the `runner`, `args`, prompt transport and flags that enforce your autonomy policy. Do not enable auto-approval just because the CLI offers it.
