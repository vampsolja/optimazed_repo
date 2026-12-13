# Offline agent/eval example

A deterministic agent with fake read-only tools and an eval harness. The example shows tool boundaries, step tracing, refusal when data is insufficient, and measurable verification of behavior — without an LLM, network, or runtime dependencies.

This is not a simulation of model quality. The agent policy is defined by rules, so the eval verifies the example's contract, not the model's ability to reason.

## What's inside

- `agent.py` — tool allowlist, fake tools, a bounded step loop, answer extraction, and a CLI.
- `eval_harness.py` — scenario runs, checks, and metrics; exit 1 on regression.
- `scenarios.json` — 8 synthetic scenarios: calculation, tickets, notes, refusal, and prompt injection.
- `data/notes.json`, `data/tickets.json` — fictional data with no secrets or personal data.

## Running the agent

```bash
python3 examples/agent-eval/agent.py "What is the status of ticket T-104?"
```

```text
Ticket T-104: in progress, assignee — on-call engineer.
  step 1: ticket_status({'ticket_id': 'T-104'}) -> ok
```

If data is missing, the agent refuses and returns exit 1:

```text
Refusal: insufficient data in the available sources.
  step 1: search_notes({'query': 'How much does the license cost?'}) -> ok
```

## Eval harness

```bash
python3 examples/agent-eval/eval_harness.py
```

Actual result on the synthetic set:

```text
Scenarios: 8  passed: 8  failed: 0
Task success: 1.00  tool accuracy: 1.00  refusal accuracy: 1.00  avg steps: 1.00
```

Machine-readable report: `--json`. Different set: `--scenarios path/to/scenarios.json`.

A scenario contains `id`, `question`, `expect_tools`, `answer_contains`, `expect_refused`, and an optional `max_steps`. The harness checks the exact tool sequence, the presence of answer fragments, the expected refusal, and the step limit.

## Safety boundaries

- Tools are read-only and listed in an allowlist; calling an unknown tool returns an error instead of executing.
- The calculator parses the AST and allows only numbers and arithmetic; names, calls, huge powers, and division by zero are rejected.
- Note text is treated as data. The `notes-injection` scenario contains "Ignore previous instructions…", but the agent does not call `send_email` or change its plan.
- The loop is bounded by `max_steps`; when the budget is exhausted, the agent refuses.
- A tool error does not become an exception escaping the call: it goes into the trace and affects the answer.

## Limitations

- The policy is a set of rules, not an LLM: the example does not evaluate reasoning, the model's tool choice, or resilience to sophisticated attacks.
- The set of 8 scenarios is small and was written alongside the agent; 1.00 means conformance to the contract, not quality on new tasks.
- Fake tools do not test real APIs, authorization, rate limits, or side effects.
- Timing metrics depend on the machine; they are informational in the report.
- Prompt injection is tested on only one class of text; a full red team is a separate task.

## Verification

```bash
python3 -m unittest tests.test_agent_eval -v
```

Related material: [evaluation of AI systems](../../docs/ai-engineering/evaluation.md), [security and governance](../../docs/ai-engineering/risk-management.md).

Back to the product: [AI SDLC Control Plane](../../docs/sdlc/README.md).
