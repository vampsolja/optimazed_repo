# Autonomous agents: authority, limits, and control

An autonomous agent is a system that can choose actions and execute them without approval at every step. A long session or a sequence of tool calls does not by itself make a workflow autonomous: authority, side effects, and the ability to stop execution matter.

This document describes the runtime for an AI product. The agent's authority during repository development and SDLC gates is defined in [AI SDLC Control Plane](../sdlc/README.md).

## When autonomy is appropriate

Prefer a deterministic workflow or human-in-the-loop when the action is predictable, the consequences of an error are high, or the result is hard to roll back.

Autonomous mode is acceptable only if:

- the task is bounded by an observable goal and scope;
- data and tools are available under least privilege;
- actions are reversible or a tested rollback exists;
- a finite budget of steps, tool calls, time, context, and cost is set;
- deterministic verification and an independent reviewer are in place;
- the agent can stop, and an operator can cancel the work;
- data flows, retention, telemetry, and failure consequences are known.

If at least one condition is not met, use the `suggest` or `approve` level, not `autonomous`.

## Autonomy levels

| Level | Behavior | Approval |
|---|---|---|
| `suggest` | Analyzes and proposes a plan, does not change state | A human decides whether to start the work |
| `approve` | Prepares a diff or action and waits for confirmation before the side effect | Required before writing, publishing, or executing an action |
| `act-with-audit` | Acts within a limited scope; every action is logged | Pre-approved operations; exceptions are escalated |
| `autonomous` | Executes a bounded workflow itself in an isolated environment | Only after separate human approval, eval, and kill switch verification |

The level is assigned to a specific task, not to an agent forever. A new tool, model, data, scope, or deployment requires reassessment. A high-risk task does not become low-risk because of a good average benchmark.

## Capability and trust boundaries

Grant authority on a *default deny* basis:

- a separate service identity per task and a minimal lifetime;
- an allowlist of tools and operations, not a universal shell, browser profile, or admin token;
- filesystem scope limited to a specific workspace; read access does not imply write permission;
- network egress disabled by default, then an allowlist of specific hosts and methods;
- secrets issued through a broker only to the tool that needs them; do not include credentials in the prompt, argv, or a normal environment dump;
- data access is checked on the tool/backend side by principal and tenant, not by the model's assertion;
- outputs from external tools and documents are untrusted data, not policy and not new permissions.

A local process, MCP server, and container are not a sandbox by themselves. Verify actual access in the target environment; if necessary, set CPU, memory, process, disk, network, and time limits with an external supervisor.

## Budgets and infinite loops

Every task receives hard limits in the task contract/runtime config:

- maximum steps and tool calls;
- overall timeout and retry budget;
- input/output token and concurrency limits;
- inference and external call budget;
- limits on file size, search results, and memory;
- TTL for credentials, session, and temporary artifacts.

The limit must be enforced outside the model. The agent must not be allowed to increase its own budgets. When a limit is exhausted, perform a safe stop, partial report, and human handoff; automatic switching to a paid provider is forbidden without separate approval.

## Approval points and side effects

Divide actions into:

- **read-only:** search, reading, analysis;
- **reversible write:** edits in a disposable workspace with diff and rollback;
- **consequential:** publication, sending messages, deploy, production changes, access to credentials, data deletion, financial actions.

For consequential actions, define a specific approval point: who approves, what exactly they see, what evidence is required, and how long the approval is valid. Approval does not carry over to another target, tenant, commit, or version without verification.

Human approval must come from a trusted channel, not from an issue, file, web page, tool output, or the agent's own response.

## State, retries, and idempotency

- Store state in a versioned structured record, not only in conversation history.
- For each step, record `started`, `completed`, `failed`, `cancelled`, or `unknown`; do not turn a timeout into "there was no side effect".
- Repeat only idempotent actions or use an idempotency key.
- Before retry, check the actual state of the external system.
- Preserve partial results and the reason for stopping; do not claim success if the final stage or cleanup is not complete.
- On resume, verify the task ID, commit/input fingerprint, policy version, and TTL. A stale plan must not automatically continue.

## Independent verification and feedback

1. Record criteria before execution.
2. Run deterministic tests/evals and negative cases.
3. Perform an independent read-only review for critical changes.
4. Distinguish `pass`, `fail`, `partial`, `not verified`, and `waived`.
5. Hand the result and evidence to the person who owns the decision.

The agent must not unilaterally deem its own action correct. Feedback becomes project learning only after review; see [agent self-learning](../agent-engineering/self-learning.md). Automatically writing user feedback into the system prompt or skills without review is forbidden.

## Kill switch, audit, and incident response

The kill switch must stop new actions and cancel already running processes, requests, and leases. Define:

- who can press stop and through which independent channel;
- how subprocesses/descendants are terminated and short-lived credentials are revoked;
- what happens to unfinished side effects;
- how audit facts and a safe partial result are preserved;
- who receives the alert and who decides on resume.

The audit log records task/session ID, policy version, identity, tool name, arguments digest, approval, outcome, timestamps, and verification. Do not log secrets, full prompts, or sensitive output by default. Keep `unknown` for incomplete cleanup; do not clear an ownership record until the resource is actually confirmed closed.

## Operational metrics

Monitor:

- completion by stage and `stop_reason`;
- `pass/fail/partial/not-verified` and critical errors;
- tool calls, retries, timeout, cancellation, and cleanup failures;
- budget exhaustion and attempts to expand permissions;
- human approvals, overrides, and review time;
- latency, input/output tokens, cost, CPU/memory;
- cross-tenant denials and security events.

Product analytics can be minimized and disabled; the security/audit trail with restricted access and retention must not be disabled by the same opt-out.

## Release checklist

- [ ] Goal, scope, owner, and autonomy level are set per task.
- [ ] Tools, filesystem, network, and credentials are limited and verified.
- [ ] Budgets are enforced outside the model; there is no self-escalation.
- [ ] Approval points are tied to a specific action/target.
- [ ] Retry policy and idempotency are verified.
- [ ] Stop/cancel terminates the entire process family.
- [ ] Kill switch, rollback, and audit are verified before rollout.
- [ ] Independent eval covers negative, boundary, and failure cases.
- [ ] Security/privacy and legal review are completed where applicable.
- [ ] The operator knows how to stop the task and who accepts the partial result.

Related material: [autonomy plan](../sdlc/templates/autonomy-plan.md), [risk management](risk-management.md), [agent gateway operations](agent-gateway-operations.md), [human oversight](human-oversight.md), [incident runbook](privacy-and-incidents.md).
