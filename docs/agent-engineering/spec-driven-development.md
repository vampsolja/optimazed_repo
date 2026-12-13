# Spec-driven development with a coding agent

**Snapshot:** 2026-12-11. This material describes a method, not a specific CLI; verify the artifact set and commands against the primary source `spec-kit`.

Spec-driven development (SDD) is an approach in which the specification becomes the primary artifact and the code is its implementation. For a coding agent, this matters for a practical reason: an agent follows an explicit description well and guesses implicit expectations poorly. A specification turns "make it nice" into a verifiable contract.

## When the approach is justified

- The task touches several files, layers, or teams.
- Requirements must be agreed before implementation.
- The result is verified by tests, not taste.
- Traceability is needed: requirement → change → check.
- The work repeats or is handed to another executor.

Reverse cases: a one-line fix, an urgent hotfix, an exploratory prototype with throwaway code. Here a full artifact set costs more than it is worth; a short task brief is enough.

## Artifacts

| Artifact | Purpose | Readiness signal |
|---|---|---|
| Principles | Project constraints: quality, tests, security, style | Do not conflict with repository policy |
| Specification | What and why, for whom, acceptance criteria | Every requirement is verifiable |
| Plan | How to implement: components, data, dependencies | Accounts for constraints and risks |
| Tasks | An ordered list of changes | Each task is small and verifiable |
| Implementation | Code and tests | Matches the plan, or the plan is updated |
| Reconciliation | Check spec ↔ code ↔ tests | No discrepancies, or they are recorded |

Principles are set once per project. The other artifacts are per task. They can be combined into one document, but then it is harder to notice that a requirement was lost.

## What makes a specification good

- **User and scenario.** Who gets the value and in what situation.
- **Acceptance criteria.** Observable behavior, not internal implementation.
- **Examples.** Input, expected output, and important exceptions.
- **Non-goals.** What is deliberately not done so the agent does not expand scope.
- **Constraints.** Compatibility, performance, privacy, licenses.
- **Data contracts.** Schemas, required fields, errors, versions.
- **Failures.** What happens on timeout, empty input, or an unavailable service.
- **Authority and security.** Who may invoke the operation and what requires confirmation.
- **Observability.** Which events and metrics are needed to verify behavior.

"The product works fast and is convenient" is not a criterion. "p95 response time is below the agreed budget on the target set" is a criterion, if the budget is actually measured.

## Specification as eval

An acceptance criterion is a future test. It is useful to link them immediately:

1. the requirement gets a stable ID;
2. a check is formulated for it: unit, integration, eval, or a manual scenario;
3. the report records exactly what confirmed completion;
4. an unverified requirement is marked open rather than considered done.

The trace "requirement → test → evidence" protects against the typical error where the agent implemented something similar but not the right thing, while all tests are green.

## Working with the agent

- Give one bounded step at a time and verify the result before the next.
- Explicitly state which files and areas may be changed.
- Require a plan before implementation if the task affects architecture.
- Do not let the agent silently change acceptance criteria to fit finished code.
- Record assumptions and open questions in the specification, not in the chat.
- For ambiguity, stop and ask rather than choosing the convenient option.
- Check the diff for extra changes and weakened checks.

The agent tends to optimize for the visible wording. The more precise the contract, the less room there is for a plausible but incorrect implementation.

## Changing the specification

- The specification is versioned together with the code.
- A requirement change needs a reason and a re-check of the affected tests.
- An outdated specification is worse than a missing one: it creates a false sense of a contract.
- When code and specification diverge, decide first what the source of truth is.
- For large changes, a separate reconciliation after implementation is useful, not only at the start.

## Anti-patterns

- A specification for the sake of process that nobody reads.
- A giant document without priorities and boundaries.
- Requirements that cannot be verified.
- Implementation leaking into the specification ("do it with a specific class").
- Criteria rewritten after the result is obtained.
- No non-goals and no open questions.
- Automatic trust in the agent's report that "everything is done".
- A specification without an owner and without updates.

## Checklist

1. The user, scenario, and value are defined.
2. Acceptance criteria are verifiable and do not describe implementation.
3. There are examples and edge cases.
4. Non-goals and constraints are recorded.
5. Data contracts and failure behavior are described.
6. Authority, confirmations, and sensitive data are accounted for.
7. Every requirement is linked to a check.
8. The plan and tasks do not expand scope.
9. Specification changes are versioned.
10. The result is reconciled with the original contract, not only with the plan.

## Limitations

- The method does not guarantee a correct specification: a wrong requirement leads to wrong code.
- A full artifact set is excessive for small tasks.
- Tools and templates change; specific commands and formats are not fixed here.
- SDD does not replace code review, tests, and security review.
- For research tasks, the boundary between specification and hypothesis is blurred.

## Material to verify

- The spec-driven development process, templates, and extensions — the `spec-kit` source.
- [AI development lifecycle](../sdlc/lifecycle.md) — intake, design, verification, and release.
- [Task contract](../sdlc/templates/task-contract.md) — the minimal task contract.
- [Subagent workflow](subagent-workflow.md) — brief, review package, and fix loop.
- [Evaluating AI systems](../ai-engineering/evaluation.md) — criteria, sets, and release gates.
