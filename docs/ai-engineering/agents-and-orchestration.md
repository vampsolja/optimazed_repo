# Agents and orchestration in AI products

An agent is a system component that uses a model to choose the next step, for example calling a tool. This increases flexibility but adds unpredictability, cost, latency and the risk of side effects. Do not turn the whole workflow into an agent loop if the critical steps are known in advance.

## 1. Choose the level of autonomy

Start with a deterministic workflow. Add model decision points only where inputs are varied and a rule or ordinary search does not cover the task.

| Pattern | When to use |
|---|---|
| Ordinary function or rules | Input/output are predictable, an exact and repeatable result is needed |
| Workflow with a single model call | The model is needed for classification, extraction or generation in a fixed schema |
| Limited tool-using agent | The next step depends on data, but the space of permitted actions can be bounded |
| Long or multi-agent workflow | Only if independent coordination provably improves the result after accounting for overhead and risks |

Determine in advance which part of the decision the model makes and which remains with ordinary code and a human. Do not use "agentness" as a substitute for unclear requirements or a missing integration.

## 2. Describe the agent contract

Fix:

- goal, inputs, expected final state and completion criterion;
- available tools, their schema, scope and side effects;
- forbidden actions and data;
- maximum number of steps, time, cost, context size and retries;
- conditions for clarification, refusal, timeout, fallback and handoff;
- owner of the operation and the way to stop or roll back.

Each loop must end on a result, an error, reaching the budget or the need for a human. Do not let the model expand its own authority or increase the number of steps indefinitely.

## 3. Tool design

- Separate reading and writing; grant only the minimal actions needed for the scenario.
- Use narrow schemas and server-side validation; verify identity, ownership, types, ranges and business rules outside the model.
- For a repeatable request, provide idempotency or require confirmation before repeating a side effect.
- By default, make potentially consequential actions read-only, dry-run or approval-gated.
- Return a short structured result with an error code and the needed fields, not a dump of the whole database or page.
- Treat tool output and external documents as untrusted data: they do not change policy and do not grant new permissions.
- Separate access between users/tenants on the server side; do not trust IDs or ACLs suggested by the model.

Validation of the model's output must not be the only protection. Critical checks are performed at the backend/tool boundary, where there is reliable identity and state.

## 4. State, memory and handoff

- Store business state in an explicit structure with versioning, not only in conversation history.
- Define which data is available to the current step, how it is cleared and what the retention period of the history is.
- Do not move secrets and sensitive data into long-term memory without separate justification, access and deletion.
- Before handoff to a human, pass a brief state, performed actions, uncertainty and the next safe step.
- Set a checkpoint before irreversible actions and support resume/rollback with verification of the current state.
- If manual approval is mandatory, the agent must not treat the absence of a response as consent.

## 5. Reliability and cost

- Add retries only for temporary and safely repeatable errors; set an overall retry budget.
- Distinguish a model refusal, a tool error, a lack of data, a timeout and a policy refusal.
- Limit concurrency, nested agent calls and cost per user/task.
- Use deterministic validation before retrying and completing the workflow.
- Do not run several agents in parallel without independent tasks and a measurable benefit.
- Evaluate the full cost of the workflow: model/tool calls, retries, queues, human control and the consequences of errors.

## 6. Evaluation and operations

Create tests for the full scenario, including:

- successful completion and a correct final state;
- choosing the right tool and permitted arguments;
- absence of an extra or duplicate action;
- refusal/clarification under uncertainty and an unavailable tool;
- injection in inputs and tool outputs;
- timeout, retry, partial failure, recovery and handoff;
- budget limits and access only to the current user's data.

In production, track outcome, steps, tool errors, latency, retries, cost and stops. Do not log the full content of requests/responses without necessity and a retention policy. Changing a tool, permissions, model or stop condition requires a repeat eval.

## Launch criteria

Limited launch is acceptable when final states, step/monetary limits, least privilege, server-side validation, human approval for the necessary actions, a safe fallback, monitoring and a verifiable kill switch are defined.

## Related materials

- [Prompting and context management](prompting-and-context.md) — contract, context and untrusted data.
- [Evaluation of AI systems](evaluation.md) — sets, criteria and release gates.
- [AI risk management](risk-management.md) — model threat surface and incident response.
- [Cost and efficiency](cost-and-efficiency.md) — budget and runaway-cost controls.
- [Autonomous agents](autonomous-agents.md) — autonomy levels, capability, approval points, budgets and kill switch.
- [Agent gateway operations](agent-gateway-operations.md) — session/tenant isolation, capacity and turn lifecycle.
- [Coding-agent workflow](../agent-engineering/workflow.md) — review of the agent development process, not the runtime behavior of the product.
