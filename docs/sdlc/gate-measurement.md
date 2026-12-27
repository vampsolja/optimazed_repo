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

## Preflight for controlled runs

Complete and retain this preflight before starting the first controlled run:

- Freeze the identical task prompt, evaluation checks, scoring rules and gated
  task contract, including the distinction between pending gates and validation
  errors. A completed reference task must pass; `check --all` on a valid task
  with pending gates may return 1. Final acceptance still requires the full
  check to pass after the required gates are closed. Do not revise the frozen
  criteria in response to run results; record any protocol amendment and treat
  affected attempts as exploratory. Preserve exact prompts for both arms,
  hashes of hidden checks, commands and expected outcomes. Specify how to score
  timeouts, refusals, invalid attempts, defects and rework before starting.
- Capture the executable paths and versions available to both arms, including
  Python, the harness and the SDLC CLI, and verify the same effective `PATH`,
  permissions, dependencies, model/provider identity, timeout and network mode.
  Record the CLI wheel hash and commit rather than relying on a moving branch;
  disclose any server-side model changes that cannot be verified. The gated
  arm alone uses the SDLC workflow; installing its CLI must not remove tools
  available to the baseline.
- Give each attempt a fresh workspace and isolated local session and cache
  directories. Record how isolation was checked, including any provider-side
  cache behavior that cannot be verified. If isolation or environment parity
  cannot be established, label the attempts exploratory instead of pooling them
  into a controlled comparison.
- Arrange an independent evaluator and owner participation before execution.
  Record elapsed owner review and each actual gate decision; an absent response
  or an agent's claim of approval is not an owner decision. Keep review and
  decision records distinct from model execution time. Predefine the stop and
  resume procedure, and bind each decision and review to its exact snapshot.
  Freeze the arm order or random seed and evaluator identity; document any
  limits on blinding. Define non-overlapping execution, active review, rework
  and waiting intervals before collecting timings, including rejected or
  unfinished gates.

## Procedure

1. Freeze the base commit, prompt, hidden tests and scoring rules before the first run. Keep one evaluator for both arms and, where practical, hide the arm label during scoring.
2. Start an elapsed-time clock before sending the prompt. Record active agent execution intervals separately, excluding owner review, waiting and separately counted rework; stop the clock at final answer or timeout. If these intervals cannot be separated, disclose the limitation and do not report their sum as comparable end-to-end time.
3. Run the hidden acceptance checks and the repository's full relevant test suite in a clean environment. Record pass/fail, failed checks and regressions.
4. Record human review time, defects found in review and time spent on fixes or rework. For the gated arm this includes the owner's gate evaluation and `sdlc gate` decisions.
5. Export the provider/session token and tool-call data, or record `n/a` for unavailable fields. Store the raw transcript and test log outside the repository if they contain secrets or private data.
6. Enter each attempt in a [single-run record](../agent-engineering/evaluation.md#template-for-recording-a-single-run) with the arm and repetition. Token and duration records that match the strict format can be analyzed with the [cost harness](../../examples/cost-harness/README.md), one input file per arm.
7. Summarize each arm with `n`, median and min-max. Show raw per-attempt values next to aggregates.

## Record format and offline aggregation

Store one JSON object per line. Required fields: `run_id`, `pair_id`, `arm` (`baseline` or `gated`), `task_id`, `repetition` (positive integer), `agent_ms`, `review_ms`, `fix_ms`, `acceptance_failures`, `suite_regressions`, `review_defects`, `rework_cycles`. Resource fields `prompt_tokens`, `completion_tokens`, `tool_calls`, `retries`, `reasoning_tokens`, `cache_read_tokens` and `cache_write_tokens` are nullable optional integers; omit them or set `null` when unavailable, and the aggregate is `n/a`. `total_tokens` is derived when both prompt and completion tokens are available. Extra metadata fields such as `model` or `notes` are allowed.

Record `outcome` as `completed`, `timeout`, `refused`, `incomplete`, or
`unknown`, and each of `acceptance_check`, `suite_check`, and `review` as
`completed`, `not_run`, or `unknown`. Use `completed` for the run only when it
reached the predefined accepted outcome; for the gated arm this includes actual
owner gate decisions. These are assertions by the recorder, not verified facts.
Missing status fields in older records default to `unknown`: preserve the originals and
add statuses only from evidence, never infer completion from zero counts. The
three defect counts may be `null` when the corresponding check or review was
not completed or its status is unknown; a completed assessment requires its
count. An aggregate count is `null` if any contributing count is unknown. Until
all outcomes and checks in an arm are completed, its defect-free rate is `n/a`;
the numerical benefit is `null` if any record is incomplete or unknown. Known raw
count totals remain descriptive and may be incomplete when an assessment was not
completed. Record observed failures and review defects over the attempt, including those
found before rework; freeze that counting rule before execution and apply it to
both arms. Record checks as completed only when their evaluation was performed,
including a failed check. A run can be accepted after rework while retaining its
earlier observed defect counts. Record a timeout or refusal without representing
it as a clean result.

Each `pair_id` must contain exactly one `baseline` and one `gated` record with the same `task_id` and `repetition`; duplicate run ids, arm entries and task/repetition/arm units are rejected. Validate and aggregate the file offline:

```bash
python3 scripts/gate_measurement.py runs.jsonl
python3 scripts/gate_measurement.py runs.jsonl --json
```

The script reports per-arm medians, ranges and totals for time and resources, defect-free rate and defect counts. It applies the numerical decision rule to `gate_benefit` only for at least three pairs of the same task; smaller or mixed-task datasets produce `null` (`insufficient, mixed or incomplete data` in text). A numerical result does not establish that runs completed or that preflight and the rest of the protocol were followed; these require separate evidence. Its total time is the sum of `agent_ms`, `review_ms` and `fix_ms`; record waiting and actual elapsed time separately because the sum does not include them. Exit code `0` means valid input; `2` means an invalid argument or record. It computes no prices or currency, and the raw JSONL remains the source for per-attempt inspection.

## Metrics

| Dimension | Fields to record | How to compute |
|---|---|---|
| Time | Agent wall-clock, active human review, fix/rework, waiting, elapsed time | Record non-overlapping intervals. Report the active-time sum (agent + review + fix), waiting and actual elapsed time separately; disclose unmeasured intervals. |
| Defects | Acceptance failures, suite regressions, review defects, rework cycles | Defect-free requires a completed accepted run, completed assessments, and zero accumulated acceptance failures, suite regressions and review defects across the attempt. Report failure counts and defect-free rate per arm. |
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
