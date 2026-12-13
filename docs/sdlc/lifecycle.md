# AI development lifecycle

The process from request to operation. Stages 0–7 have an input, artifact, gate and evidence; stages 8–9 provide evidence and a learning loop without a separate gate. If a stage cannot be verified, it remains `pending`, even if the agent considers the work complete.

## Overview

| Stage | Goal | Primary artifact | Gate |
|---|---|---|---|
| 0. Intake | Understand the request and boundaries | task-contract | intake |
| 1. Discovery | Collect facts, constraints and baseline | task-contract, context-pack, decision-log | — (refines intake) |
| 2. Design | Choose a solution and describe risks | design, system-card | design |
| 3. Plan | Break down the work and define stop conditions | task-contract, context-pack | plan |
| 4. Implementation | Make a minimal verifiable diff | diff/commit, decision-log | implementation |
| 5. Verification | Prove conformance to criteria | eval-plan | verification |
| 6. Review | Check code, security and privacy independently | risk-register, review notes | review |
| 7. Release | Prepare rollout, rollback and owner | release-checklist | release |
| 8. Operate | Observe quality, drift, latency and cost | monitoring notes | — |
| 9. Learn | Analyze incidents and update guidance | postmortem, decision-log | — |

## 0. Intake

**Input:** a user request, ticket or incident.

**Actions:**

1. State the user task and the expected result.
2. Identify the users, affected parties and decision owner.
3. Record non-goals and what will not be automated.
4. Assess the risk: `low`, `medium`, `high`. `high` requires human approval.
5. Separate known facts from assumptions and open questions.

**Output:** `task-contract.md` with goal, users, acceptance criteria, non-goals, risks and stop conditions.

**Intake gate:** the task, boundaries, criteria and owner are recorded. Evidence is a completed task contract.

## 1. Discovery

**Input:** task contract.

**Actions:**

1. Find existing solutions, documentation and constraints in the repository.
2. Check the baseline without AI: a rule, search, workflow or manual process.
3. Collect data on quality, availability, privacy, licenses and the cost of error.
4. Determine which facts need verification against the primary source.
5. Record decisions and rejected options in the decision log.

**Output:** updated task contract, context pack and decision log.

**Failure:** if the value is not proven or the baseline is sufficient, stop the work and return the decision.

## 2. Design

**Input:** task contract and discovery results.

**Actions:**

1. Describe the context, the chosen solution and the alternatives.
2. Define the components: model, retrieval, tools, data, permissions.
3. Draw trust boundaries and data flows.
4. Describe fallback, refusal and rollback.
5. Fill in the system card and `autonomy-plan.md`: purpose, data, eval, allowed actions, scope, budgets, approval points and kill switch.

**Output:** `design.md`, `system-card.md`, `autonomy-plan.md` and a structured `autonomy` policy in `task.json`.

**Design gate:** the decision, alternatives, risks and rollback are described; the system card and autonomy plan are filled in and the unknown is marked. The script validates the policy structure, not runtime budget enforcement.

## 3. Plan

**Input:** design.

**Actions:**

1. Break the work into small verifiable steps.
2. Define a pass/fail criterion for each step.
3. Determine which checks and approvals are needed.
4. Define stop conditions: when the agent must stop and ask.
5. Limit the scope and do not add "useful" changes without a criterion.

**Output:** the Plan and Stop conditions sections in the task contract; an updated context pack.

**Plan gate:** steps, criteria, owners and stop conditions are defined.

## 4. Implementation

**Input:** the approved plan.

**Actions:**

1. For a subagent, prepare a [task brief](templates/task-brief.md) with boundaries and criteria.
2. Make the minimal diff sufficient for the criteria.
3. Do not change unrelated files and do not expand permissions.
4. Record decisions and trade-offs in the decision log.
5. After a failed attempt, stop and revisit the hypothesis and the diff.
6. Run narrow checks as you change.

**Output:** diff/commit, notes on checks.

**Implementation gate:** the change is limited, reproducible and contains no secrets or local paths.

## 5. Verification

**Input:** the implemented diff.

**Actions:**

1. Verify each acceptance criterion separately.
2. Run tests, eval, static checks and security checks.
3. For subjective criteria, use a rubric and an independent verifier.
4. Record commands, results, versions and limitations.
5. Check negative and boundary cases separately.

**Output:** `eval-plan.md` with criteria, evidence and results.

**Verification gate:** the evidence is reproducible; failures and limitations are listed; the user result is not substituted with a proxy metric.

## 6. Review

**Input:** the diff and verification results.

**Actions:**

1. Prepare a [review package](templates/review-package.md) with the brief, diff, tests and limitations.
2. Conduct an independent code review.
3. Check security: permissions, secrets, injection, supply chain, egress.
4. Check privacy: data, retention, logs, tenant isolation.
5. Verify that risks and residual risk are accepted by the owner.
6. For high-risk decisions, involve a qualified specialist.

**Output:** `risk-register.md` and review notes.

**Review gate:** findings are addressed; residual risk has an owner and a review date; critical risks are not hidden.

## 7. Release

**Input:** the verified diff and risk register.

**Actions:**

1. Check the release checklist: tests, rollback, monitoring, on-call.
2. Determine the rollout: canary, limited or full.
3. Prepare rollback and the kill switch.
4. Assign the owner and the escalation channel.
5. Make sure high-risk legal/compliance questions are not left unanswered.

**Output:** `release-checklist.md`.

**Release gate:** previous gates are closed; rollback and monitoring are verified; the owner is ready. For high risk, the task must contain a human approver and approval evidence in `task.json`; the runtime must enforce the declared policy.

## 8. Operate

**Actions:**

1. Observe quality, drift, latency, errors and cost.
2. Monitor the override rate and human review.
3. Respond to incidents according to the runbook and fill in an [incident report](templates/incident-report.md).
4. Update the model, prompt, index and configuration only through re-evaluation.

**Evidence:** monitoring notes, incident reports, measurements.

## 9. Learn

**Actions:**

1. Conduct a blameless postmortem.
2. Create a [learning record](templates/learning-record.md) with `python3 scripts/sdlc.py learn <task-dir>` if there is a repeatable lesson.
3. Update the guidance, eval set, skill or template in the minimal suitable place.
4. Delete outdated data instead of keeping it next to current data.
5. Check whether the control has become formal.

**Evidence:** postmortem, decision log, learning record, updated documents.

The rules for choosing when to learn and when not to are described in [agent self-learning](../agent-engineering/self-learning.md).

## Stop conditions

Stop and request a decision if:

- user data must be deleted or overwritten;
- an irreversible action, publication or production access is required;
- a new credential or expanded permissions are needed;
- acceptance criteria contradict each other;
- a high-risk decision has no owner or specialist review;
- evidence cannot be reproduced.

## Related material

- [AI weaknesses and controls](weaknesses.md).
- [Roles and skills](roles.md).
- [Templates](templates/README.md).
- [Example](../../examples/sdlc-demo/README.md).
