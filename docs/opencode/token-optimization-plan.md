# Token and resource optimization in OpenCode

This guide describes a reproducible approach, not a promise of a specific saving percentage. Configuration changes must be verified on the installed OpenCode version, the chosen provider and real tasks.

## 1. Task budgets

Full consumption consists of several parts:

| Part | Examples | What to check |
|---|---|---|
| Constant context | system rules, tool definitions, MCP, skill list | what is actually available on each turn and what is unused |
| Task context | instructions, history, code, documentation | relevance, duplication, length |
| Tool output | commands, tests, search, API responses | whether it can be filtered or summarized before passing to the model |
| Generation and rework | responses, reasoning, fixes, failed attempts | full cost up to the accepted result |

Providers show input, output, cache, reasoning and cost differently. Do not add up incomparable categories; keep the raw available metrics and the method used to compute them.

## 2. Baseline and experiment

1. Choose typical tasks with a verifiable result.
2. Record the OpenCode version, model/provider, settings, permissions and available tools.
3. On the original configuration, measure quality, tokens, cost, time, tool calls and human fixes.
4. Change only one factor at a time.
5. Repeat the same tasks under comparable conditions.
6. Compare the cost of a completed task, quality and time; mark unavailable metrics as `n/a`.
7. Roll back the change if it degrades quality or moves cost into additional steps.

Do not set a target saving percentage without an initial measurement. The result depends on the project, model, context size, retries and billing.

## 3. Context practices

- Start with precise search, then read only the needed files and ranges.
- Do not load the full repository, history or large logs without a specific need.
- Filter output before passing it to the model; keep the full traceback, errors and lines needed for diagnosis.
- Use a batched call for independent operations; do not launch subagents for simple sequential tasks.
- Keep shared instructions short; move reference procedures into skills.
- Separate unrelated tasks; keep only the decisions and limitations needed for continuation.
- Do not disable tests and checks to save tokens.

## 4. Context compression without losing evidence

Compression is useful only if it preserves limitations, errors and the ability to restore the original. Practices:

- Preserve exact error lines, stack traces, security/legal requirements and verification commands; do not "summarize" them.
- Prefer reversible compression: the original must be available via a handle or retrieval tool.
- Compress repetitive JSON, logs and large tool outputs first; do not compress code that needs to be edited.
- If only the tail of the context changes, keep the unchanged prefix so as not to break the provider cache.
- Do not compress user messages and system constraints without explicit permission.
- Set a refusal matrix by reason and size: a safe small transient error may use an explicitly marked passthrough; a timeout or oversized input may require refusal because forwarding the original could cause a second failure. Do not make a blanket fail-open without accounting for the client/provider contract.
- A compressor failure must not lead to an empty or silently partial prompt. If passthrough is unsafe, return an explainable refusal and preserve the reason.
- Measure quality on a holdout and compare with the baseline; for output savings, use a control group, not only a counterfactual estimate.
- State the confidence interval and `n/a` for unavailable metrics; do not transfer someone else's saving percentage to your workload.
- If telemetry sends content or session summaries, verify the opt-out, retention and data policy.

Compression that reduces the prompt but loses a requirement or causes rework is not optimization.

Before connecting a compressor, check not only compression quality but the full data lifecycle: whether the original is retained for retrieval, where cache/logs live, who has access to them, what the retention/deletion and at-rest controls are, whether telemetry is enabled by default and how to disable it. Reversible compression is useful only if a local copy of the source content is permitted by your privacy policy.

## 5. OpenCode: configuration and tools

Some OpenCode versions may offer a limit on stored tool output and automatic context compaction. The exact fields, allowed values and availability depend on the version; they are not set in the current project configuration. Before use, check the documentation for the installed version and do not copy fields from someone else's config without verification.

Practical order:

1. First measure output and context size, rather than choosing arbitrary limits.
2. Limit output so that errors and diagnostic data are not lost.
3. Configure compaction only after it is clear which history is needed for continuation.
4. Check whether aggressive compaction causes files to be reread and new calls.
5. Keep project settings separate from global ones; do not commit secrets and personal paths.

For normal tasks, this repository enables only Context7, which the documentation needs; Browser MCP is disabled by default so that its tool descriptions are not passed into every session. The description of choosing and verifying integrations is in [`docs/mcp/README.md`](../mcp/README.md).

## 6. Skills and agents

Descriptions of available skills take up context; the full body is loaded on request. Separate agents add calls and reports. Keep roles narrow, responses compact, and remove duplicating procedures. Formats and roles are described in [`skills-and-agents.md`](skills-and-agents.md).

## 7. Verifying the result

For a repeatable comparison, use one task set, pass/fail criteria and metrics of full cost, time and fixes. The run record template is in [`docs/agent-engineering/evaluation.md`](../agent-engineering/evaluation.md).

## 8. What not to do

- Do not connect every MCP and plugin found at once.
- Do not treat context length, tool popularity or an advertised compression percentage as proof of efficiency.
- Do not send private data to an external service without permission and clear handling terms.
- Do not compress code that needs to be edited precisely.
- Do not change several parameters between the baseline and the repeated measurement.
- Do not count context reduction as a saving if it caused errors, extra calls or more human time.
