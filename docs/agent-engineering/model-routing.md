# Model routing and token budget

A practical guide for coding agents: how to split models by task phase and avoid paying for excess context. This is not a pricing overview or a model ranking; verify specific prices, limits and names with the provider. General principles of task cost are collected in [agents and cost](harnesses-and-costs.md), and working with context in OpenCode in [token optimization](../opencode/token-optimization-plan.md).

## 1. What to optimize first

In an agent task, the dominant factor is usually not response generation but the repeatedly sent input: system rules, tool schemas, history, file contents and command output. That is why a cheap model by itself rarely yields savings: if it makes mistakes more often, retries eat the gain.

Order of levers:

1. Do not resend the unnecessary: stable prefix, provider cache, history compaction.
2. Reduce tool output: precise search, range reads, diff instead of whole files, limits on logs.
3. Isolate context: subagents and phases with short handoff summaries.
4. Replace a model call with a deterministic check: tests, linter, formatter, search, AST.
5. Limit output and reasoning effort for mechanical operations.
6. And only then change the model or provider.

First measure which part of the spend dominates. If it is test output and repeated file reads, changing the model will barely help.

## 2. Routing by phase, not by message

The model is chosen at a phase boundary. Switching within a phase breaks the provider cache and adds overhead, so "smart" per-message selection is often more expensive than a fixed model.

| Phase | Model class | Effort | What to send | Budget and stop |
|---|---|---|---|---|
| Planning | strong reasoning model | high | repository map, task, 3–5 key files | limited output; stop after the plan and criteria |
| Reconnaissance | cheap/fast or deterministic search | off | query and short snippets | do not read whole files unnecessarily |
| Edits | mid-tier model | low/off | target file, diff, relevant tests | step limit; escalate on conflicting requirements |
| Test-fix | cheap model | off | failing test, error, diff | a few iterations at most, then escalate |
| Review | strong model | medium | only the diff and acceptance criteria | do not send the whole repository |
| Compression and summarization | small or local model | off | only tool output | keep a link to the original |

Rules:

- A strong model is for planning, ambiguity and review. An error there costs more than the tokens saved.
- A cheap model is an executor in a narrow phase, not an architect.
- Review should not be done by the same weak model that wrote the code if independent verification is required.
- If the harness does not support phases explicitly, use separate subagents with different models and short reports.
- An explicit hint from the client (`plan`, `edit`, `review`) is more reliable than hidden heuristics.

## 3. How to choose a model and provider

- Compare not the price per token but the cost of an accepted task: input, output, cache, retries, tool calls and human fixes.
- A cheap provider with a small context and no cache can increase the total spend: context truncation leads to repeated reads and errors.
- For the main loop, a large context window, predictable tool use and caching matter more; for limited subtasks, price and speed matter.
- Do not mix providers within one phase without a reason: different formats, caches and tool behavior make comparison harder.
- A fallback should preserve the phase and, where possible, the model; switching to another provider may reset the cache and change quality.

### Escalation

Escalate the model only on an observable signal:

- several failed test-fix iterations;
- the diff or the number of files exceeds a threshold;
- the agent repeats the same step;
- a test fails for a reason the cheap model cannot explain;
- the task touches security, data migrations or irreversible operations.

Escalating "just in case" turns savings into a permanent spend on the stronger model.

## 4. Budget and stopping

Set a budget for the task, not just for an individual request:

- maximum input and output tokens;
- maximum tool calls and repeated reads of the same file;
- maximum retries and test-fix iterations;
- maximum time and parallel subagents;
- a hard stop when there is no progress or an action repeats.

The budget is tracked per phase. If a phase has exhausted its limit, the agent must return an explainable refusal or ask for a human decision instead of silently continuing with a truncated context.

## 5. Cache and stable prefix

- Keep a fixed order: system rules, tools, project constraints, then the task and dynamics.
- Do not insert time, random IDs, search results and other changing data into the cacheable prefix.
- Change only the tail of the context if the task allows it.
- Verify that a proxy or harness does not reorder messages or lose cache markup when converting between APIs.
- Do not switch models within a phase: the cache is usually tied to the model and provider.
- Count cache read/write separately from regular input; providers show them differently.

## 6. What belongs in the harness and what in the proxy

| Layer | What to do | What not to expect |
|---|---|---|
| Harness | phases, subagents, per-agent model selection, short handoff summaries, stop conditions | a proxy will not fix a noisy loop and redundant file reads |
| Proxy/router | tier mapping, phase hint, budgets, usage and cache normalization | a proxy does not replace planning and quality verification |
| Local tools | grep, tests, linters, AST/graph, diff | do not send to the model what can be verified deterministically |

A proxy is useful as transport and accounting, but the main savings lie in the harness and context discipline.

## 7. Metrics and effect verification

Minimum set:

- cost and tokens per accepted task, not per call;
- input, output, cache read/write and reasoning, where available;
- number of retries, tool calls and repeated reads;
- share of escalations and their reasons;
- time to an accepted result and number of human fixes.

Experiment order:

1. Establish a baseline on 15–20 typical tasks with a verifiable result.
2. Change one factor at a time: cache, output limits, then routing.
3. Repeat the same tasks under comparable conditions.
4. Compare the cost of an accepted task and quality; mark unavailable metrics as `n/a`.
5. Roll back the change if it increases retries or moves spend into extra steps.

Do not set a target savings percentage without measurement: the result depends on the project, harness, context and billing. The evaluation methodology is described in [agent evaluation](evaluation.md).

## 8. Anti-patterns

- An LLM classifier on every request: it spends tokens itself and adds latency; use an explicit hint or a cheap heuristic.
- Changing the model on every message: breaks the cache and complicates comparison.
- Compressing code that will be edited: saves input but increases the risk of errors and rework.
- Moving the main loop to a free provider with a small context: truncation and retries may cost more.
- A strong model for mechanical edits without a measured need.
- Estimating "tokens per request" instead of the cost of an accepted task.
- Treating code reduction as automatic savings: a rule injected every turn adds input, and on large tasks may increase the number of tool calls; verify the full session spend.
- Transferring savings percentages from another project's README to your own workload.
- Disabling tests or review to save money: the price of an error is higher than the token bill.

## 9. Conclusion

Maximum savings come not from "a model for every action" but from one strong model for planning and review, a cheap executor for limited phases and strict context discipline. Splitting models is effective only at phase boundaries, where it does not break the cache and does not increase the number of retries.

## Next

- [Agents and cost](harnesses-and-costs.md) — the price of a completed task and choosing a bundle.
- [Token optimization in OpenCode](../opencode/token-optimization-plan.md) — baseline, compression and context settings.
- [Subagent workflow](subagent-workflow.md) — context isolation and reports.
- [Agent evaluation](evaluation.md) — metrics, retries and acceptance criteria.
