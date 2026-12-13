# Cost harness: tokens, time and retries

An analysis of recorded agent runs without prices and currencies: how many tokens, how much time and how many retries a task took. The script works offline, reads JSONL and does not call models.

The word "cost" here means resources, not money. Rates and prices are deliberately not used: they change and depend on the provider.

## Running

```bash
python3 examples/cost-harness/harness.py
python3 examples/cost-harness/harness.py --json
python3 examples/cost-harness/harness.py runs.jsonl --fail-under-success 0.9
```

Actual result on `runs.jsonl`:

```text
Tasks: 5  attempts: 6  retries: 1  retried tasks: 1
Success: 4/5 (0.80)  failed attempts: 2
Tokens: 6650 (prompt 5800, completion 850)  avg per task: 1330.00
Time: 3900.0 ms  avg per attempt: 650.0 ms
No prices or currency are computed.
```

`--fail-under-success RATE` returns exit 1 if the share of successful tasks is below the threshold. An invalid file or argument gives exit 2.

## Record format

One JSONL line is one attempt:

```json
{"run_id": "r1", "task_id": "task-1", "attempt": 1, "status": "failed", "prompt_tokens": 800, "completion_tokens": 100, "duration_ms": 500}
```

- `run_id` — unique identifier of the attempt.
- `task_id` — the task; attempts are numbered from 1 without gaps.
- `status` — `ok` or `failed`.
- `prompt_tokens`, `completion_tokens` — non-negative integers.
- `duration_ms` — non-negative attempt time.

Task success is determined by the last attempt. `retries = attempts - tasks`, i.e. each retry beyond the first attempt.

## What is counted

- tasks, attempts, retries and tasks with retries;
- successful and failed tasks, failed attempts and success rate;
- prompt, completion and total tokens, average per task;
- total and average attempt time.

The report contains no money, rates or currencies. A check in the tests explicitly forbids price fields and currency symbols.

## Limitations

- The input is already recorded traces; the harness does not intercept real calls and does not count tokens itself.
- Time is taken from the `duration_ms` field rather than measured again; clocks of different machines may not be comparable.
- There is no breakdown by phase, cache, reasoning tokens or cost; that is the next level of detail.
- There is no statistical significance: a few runs do not prove a difference between configurations.
- The format is deliberately strict; real logs need an adapter rather than weaker checks.

## Verification

```bash
python3 -m unittest tests.test_cost_harness -v
```

Related material: [harnesses and cost](../../docs/agent-engineering/harnesses-and-costs.md).

Back to the product: [AI SDLC Control Plane](../../docs/sdlc/README.md).
