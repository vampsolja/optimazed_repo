# Subagent workflow: brief, review, and fix loop

A subagent is useful when a task needs an independent context or a separate review. It is not needed for simple sequential work: a new context, a report, and coordination cost tokens and time. Use subagents to isolate a task, explore in parallel, and get independent review, not for "more autonomy" at any cost.

## 1. Roles

| Role | Task | Constraint |
|---|---|---|
| Coordinator | Holds the plan, task order, and ledger | Does not write the implementation instead of the implementer |
| Implementer | One bounded task per brief | Does not start its own subagents or expand scope |
| Reviewer | Checks the brief, diff, and evidence | Read-only; does not rewrite code |
| Verifier | Runs checks and records the result | Does not edit the code under test |

One agent may combine roles on a small task, but review independence is lost if the reviewer saw only the implementer's report and not the diff.

## 2. Task brief

Before dispatch, write a brief for one task. It must contain:

- the specific outcome and boundaries;
- relevant context and file paths, not the whole session history;
- constraints: style, compatibility, permissions, what must not change;
- pass/fail criteria and the verification method;
- stop conditions and a prohibition on expanding scope;
- the report path and report format;
- an explicit prohibition on starting other subagents unless allowed.

A brief is not a transcript of the chat. If a task cannot be described without the full history, split it first.

Template: [task brief](../sdlc/templates/task-brief.md).

## 3. Dispatch and report

1. Run one implementer per task to avoid file conflicts.
2. Save the base/head commit or diff so the review is reproducible.
3. The implementer returns: what changed, which checks ran, what was not checked, risks, and stop conditions.
4. The coordinator checks the report against the brief, not against the implementer's confidence.
5. If the implementation is incomplete, return the task with a specific gap, not general guidance.

The ledger or [decision log](../sdlc/templates/decision-log.md) must make it possible to reconstruct the order of tasks and commits after context compression.

## 4. Review package

The reviewer receives not only the diff but also context:

- the brief and acceptance criteria;
- the base/head SHA or a diff file;
- the list of commands run and their results;
- known limitations and open questions;
- the review focus: correctness, security, privacy, tests, compatibility;
- a prohibition on open-ended "check everything" and on rerunning already completed checks without reason.

Template: [review package](../sdlc/templates/review-package.md).

The reviewer classifies findings: critical, important, minor. Critical and important findings are fixed before proceeding; minor ones can go to a separate list. Do not ask the reviewer to confirm a decision that was made in advance.

## 5. Fix loop

1. Read the findings in full without reacting immediately.
2. Restate the requirement and check it against the code/tests.
3. If the finding is correct, fix it one item at a time, running a narrow check after each.
4. If the finding is incorrect, respond with a technical argument, a test, or a reference to a constraint; do not agree out of politeness.
5. After fixes, request re-review only of the changed places and regressions.
6. Stop after the same error repeats: save the diff and actual output, and reduce scope.

Do not add "professional" improvements that the criteria do not need. YAGNI applies to review too.

## 6. Verification before completion

Before any claim of "done", "fixed", or "passes":

1. **Identify:** which command proves the claim?
2. **Run:** run the full command against the current state.
3. **Read:** read the entire output, exit code, and failure count.
4. **Verify:** does the output actually support this claim?
5. **Claim:** only then report the result.

Do not use "should work", "probably", or "looks right" as evidence. If a check is unavailable, write `not verified` and explain what is needed to verify it.

## 7. Receiving review

- Do not start with "you are absolutely right" or "great comment".
- First read, restate, and verify the finding.
- Respond technically: what is confirmed, what needs clarification, what conflicts with constraints.
- Fix one item at a time and verify each one.
- If the reviewer is wrong, explain it with facts and tests; do not silently ignore it.

## 8. Economics and security

- A fresh context per task reduces pollution, but every dispatch and review costs tokens.
- Choose the model by complexity: a simple task with a complete brief is cheaper; an architectural or broad task needs a stronger model.
- Do not pass secrets, personal data, or unnecessary production data to a subagent.
- Reviewers and verifiers should have read-only permissions; the implementer should have the minimum necessary permissions.
- Do not let a subagent change `AGENTS.md`, skills, permissions, or CI without human approval.
- Keep the brief, review package, findings, and checks; without them, "learning" and recovery are impossible.

Related material: [agent workflow](workflow.md), [self-learning](self-learning.md), [AI SDLC Control Plane](../sdlc/README.md), [evaluation](../sdlc/templates/eval-plan.md).
