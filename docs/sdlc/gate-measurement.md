# Measuring SDLC gates on a real task

**Date:** 2026-12-16
**Status:** exploratory runs completed; controlled measurement pending.
**Task:** `quote-check-path` from the [lifecycle pilot](lifecycle-pilot.md).

## Question

On one real repository task, does working through SDLC gates change the time to an accepted result, the number of defects and the resource cost compared with the same agent working without gates? Report all three dimensions. Lower token use with more defects or review time is not an improvement.

## Task

Use the real pilot task, frozen to two repository commits:

- Base state: clean checkout of `62dd5d1d6290edbfbcbd58f053ec1222016b09cb`, the parent of fix `74c9a67b0b5bc706303a34a94979c697ec1da6ee`.
- Prompt: fix `sdlc init` command hints so a workspace path with spaces or apostrophes works as one argument through POSIX `/bin/sh`. Preserve the default hint, JSON path values and Windows behavior.
- Hidden acceptance checks: the regression test from `74c9a67` and the clean-project `/bin/sh` check from the pilot, kept outside the agent workspace until evaluation. The agent may run the repository's existing tests and checks.

The task is small enough for repeated runs and has an objective pass/fail check. Its [pilot record](lifecycle-pilot.md) did not store wall-clock, token or review time, so this protocol does not backfill those numbers.

## Arms

| Arm | Workspace and instructions |
|---|---|
| Baseline | Fresh base checkout. The agent receives the fixed prompt and repository instructions, with no `work/` task and no required SDLC commands. |
| Gated | Fresh base checkout with the same prompt, model, harness and permissions. Create a task with `sdlc init`, work through the [lifecycle](lifecycle.md), and record tests and reviews with `sdlc evidence`. The owner evaluates the artifacts and records gate decisions with `sdlc gate`; the agent must not approve gates or declare release. |

Install the SDLC CLI from the current `main` commit used for the experiment (record its commit and wheel version) in a separate environment on `PATH`. The target checkout stays at `62dd5d1` and is not modified with the newer CLI; tests still validate the target checkout's own `scripts/sdlc.py`.

Example gated setup:

```bash
sdlc init quote-check-path --title "Quote POSIX workspace paths in SDLC init hints" --owner <owner>
```

## Control variables

- Fix the model and provider variant, harness and version, agent instructions, tool permissions, network mode, time limit and machine. Record all of them, plus the SDLC CLI commit/version for the gated arm.
- Use a fresh clone and a clean session for each attempt. Do not share a cache or workspace between attempts or arms.
- Include at least three repetitions per arm for a stochastic model; more repetitions improve the signal. Alternate or randomize arm order.
- Change only the SDLC gated workflow between arms. Do not change the prompt, repository state or evaluation criteria after seeing results.
- If the model provider does not expose a measurement, record it as `n/a`; do not estimate it as if it were measured.

## Procedure

1. Freeze the base commit, prompt, hidden tests and scoring rules before the first run. Keep one evaluator for both arms and, where practical, hide the arm label during scoring.
2. Start a timer before sending the prompt. Stop it when the agent returns its final answer or hits the time limit; record agent wall-clock time.
3. Run the hidden acceptance checks and the repository's full relevant test suite in a clean environment. Record pass/fail, failed checks and regressions.
4. Record human review time, defects found in review and time spent on fixes or rework. For the gated arm this includes the owner's gate evaluation and `sdlc gate` decisions.
5. Export the provider/session token and tool-call data, or record `n/a` for unavailable fields. Store the raw transcript and test log outside the repository if they contain secrets or private data.
6. Enter each attempt in a [single-run record](../agent-engineering/evaluation.md#template-for-recording-a-single-run) with the arm and repetition. Token and duration records that match the strict format can be analyzed with the [cost harness](../../examples/cost-harness/README.md), one input file per arm.
7. Summarize each arm with `n`, median and min-max. Show raw per-attempt values next to aggregates.

## Record format and offline aggregation

Store one JSON object per line. Required fields: `run_id`, `pair_id`, `arm` (`baseline` or `gated`), `task_id`, `repetition` (positive integer), `agent_ms`, `review_ms`, `fix_ms`, `acceptance_failures`, `suite_regressions`, `review_defects`, `rework_cycles`. Resource fields `prompt_tokens`, `completion_tokens`, `tool_calls`, `retries`, `reasoning_tokens`, `cache_read_tokens` and `cache_write_tokens` are nullable optional integers; omit them or set `null` when unavailable, and the aggregate is `n/a`. `total_tokens` is derived when both prompt and completion tokens are available. Extra metadata fields such as `model` or `notes` are allowed.

Each `pair_id` must contain exactly one `baseline` and one `gated` record with the same `task_id` and `repetition`; duplicate run ids, arm entries and task/repetition/arm units are rejected. Validate and aggregate the file offline:

```bash
python3 scripts/gate_measurement.py runs.jsonl
python3 scripts/gate_measurement.py runs.jsonl --json
```

The script reports per-arm medians, ranges and totals for time and resources, defect-free rate and defect counts, and applies the decision rule to print `gate_benefit`. Exit code `0` means valid input; `2` means an invalid argument or record. It computes no prices or currency, and the raw JSONL remains the source for per-attempt inspection.

## Metrics

| Dimension | Fields to record | How to compute |
|---|---|---|
| Time | Agent wall-clock, human review, fix/rework, end-to-end | End-to-end = agent + review + fix time. Report each part and total. |
| Defects | Acceptance failures, suite regressions, review defects, rework cycles | Defect-free = hidden checks and suite pass with no review defect. Report failure counts and defect-free rate per arm. |
| Cost | Prompt, completion, reasoning and cache read/write tokens; tool calls; retries; runtime | Sum available token fields per attempt; report money only if the provider reports an exact amount. Otherwise use `n/a` and no prices. |

## Decision rule

Call the result a gate benefit only when the gated arm has no lower defect-free completion rate and at least one defect measure improves; report the time and resource overhead together with that result. A single small task and a few repetitions can show a case-study signal, not a universal effect. If no arm difference is observed, report that result and keep the gates as governance controls whose benefit is not demonstrated by this task.

## Current status

**Observation, 27.12.2026:** in temporary archives of the two frozen commits,
the regression test from the fixed commit failed on the base and passed on the
fix under Python 3.12. The test was copied into each archive and run with
`python3 -m unittest discover -s tests -p 'test_sdlc.py' -k test_init_check_hint_preserves_posix_path_argument`.
This validates that one check distinguishes those revisions; it is not a model
run, a complete evaluation of the hidden checks, or a measurement of gate effect.

In a separate temporary archive for each revision, an `init` text hint for a path
containing a space and apostrophe was run through `/bin/sh`. The base exited 2
before reporting open gates; the fix exited 1 and reported them. This exercises
one shell case against source checkouts, not the installed-wheel pilot or a model.

**Exploratory observation, 27.12.2026:** one baseline and one gated agent run
completed with the same free OpenCode model. An independent evaluator ran the
held-out regression and a POSIX shell check against copies of both outputs; both
passed. The `test_sdlc.py` suite also passed on Python 3.12: 85 tests for the
baseline and 89 for the gated output. These counts include the tests added by
each agent and are not a comparison of coverage or quality.

These are exploratory runs, not a valid measurement pair: Python availability
on `PATH` differed between the agents, cache isolation was not confirmed, and
the protocol requires at least three repetitions per arm. In the gated run all
seven gates remained pending; the claimed reviewer verdict was not supported
by an observable completed reviewer response. Owner review and decisions were
not recorded. Agent durations alone therefore cannot establish a benefit or
overhead, and must not be presented as end-to-end measurements.

After the exploratory run, the owner returned its task contract for correction:
`check --all` is expected to exit 1 while gates are pending. The contract now
requires the completed reference task to pass separately and the full check to
pass after the required gates close. This retrospective correction does not
approve intake or make the exploratory run protocol-compliant.

No protocol-compliant before/after measurement has been completed. The owner
authorized exploratory model use; completing the protocol still requires
controlled repetitions, a held-out evaluator and measured owner review and gate
decisions. The offline `sdlc` CLI does not produce model token traces. After
valid runs complete, attach the raw records and update this page, the
[roadmap](../ROADMAP.md) and the [pilot](lifecycle-pilot.md).

Related material: [evaluation methodology](../agent-engineering/evaluation.md), [lifecycle pilot](lifecycle-pilot.md), [cost harness](../../examples/cost-harness/README.md).
