# Evaluating coding agents on your own tasks

A public benchmark is useful as a reference point, but the decision about a working agent should be made on representative project tasks.

## Task set

Start with a small set of tasks that reflect actual work:

- a small bug with a clear test;
- a local feature with acceptance criteria;
- a change across several modules;
- code or documentation analysis;
- a task with tools/an external API;
- a task where it is safer to ask a clarifying question than to act blindly.

For each task, store a description, the initial project state and an independent success criterion. Do not use secrets or private code in external services without permission. Keep some tasks outside the agent's examples and instructions to reduce answer leakage.

## Comparison protocol

1. Fix the task set, model/provider/harness versions, configuration, permissions, network mode and the image/environment for the run.
2. Define a deterministic pass/fail and separate quality criteria in advance.
3. Run a baseline with several repetitions for stochastic models.
4. Change one variable: model, skill, MCP, context, tool or limit.
5. Repeat the tasks under the same conditions.
6. Compute the success rate, full cost and time per completed task; account for the number of attempts and human review.
7. Store the run ID, test logs and artifacts. Do not reuse a cache across different tasks, patches, environments or test sets.
8. Store not only the average but also the spread, infrastructure failures, failures, limitations and changed conditions.

Do not mix results from different model versions, prompts, harnesses or access rights in one table without a label. Low cost does not mean efficiency if errors or manual fixes have increased.

Use LLM-as-a-judge only as an additional evaluation for open-ended criteria. Report test results and expert review separately; a judge does not replace a reproducible pass/fail.

## Minimum metrics

| Measurement | What to record |
|---|---|
| Quality | pass rate, test results, requirement compliance, critical errors |
| Cost | input/output, cache read/write, reasoning and retries, where available; end-to-end task price |
| Time | wall-clock, tool wait time and verification time |
| Agent work | steps, tool calls, retries, refusals/clarifications |
| Human work | review time, fixes after the agent, rejected changes |
| Risk | access to network/files/secrets, external calls, stateful actions |

If a metric is unavailable from the provider, mark it `n/a`; do not substitute an estimate without labeling it.

## Limitations of public benchmarks

- Results apply to specific tasks, version, harness and run procedure.
- Each benchmark covers a limited task distribution and is not a universal measure of programming skill.
- Set filtering and cleaning do not guarantee that the tasks are disjoint from the training data of all models.
- Different attempt limits, context, network access and scoring rules make percentages incomparable.
- A ranking by itself does not show the full cost and time to an accepted result.

## Template for recording a single run

```text
Date:
Run ID:
Task / set version:
Model and provider:
Harness and version:
Skills / MCP / configuration:
Permissions and network:
Image / environment / runner:
Attempt:
Result: pass | fail | partial
Tests:
Tokens / cost:
Time:
Tool calls / retries:
Review and fix time:
Errors and notes:
```

Benchmark conditions and sets change. Before comparing, record the set name and version, the run date and the configuration. Do not derive a universal ranking from a single task set.
