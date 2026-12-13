# Coding agent workflow

A practical scheme for tasks in an existing codebase. It is not a universal prompt: process complexity should match the task's risk and uncertainty.

## 1. Task definition

Before starting, establish:

- **outcome:** what should change for the user or the system;
- **boundaries:** which files, interfaces, and behavior must not change;
- **acceptance criteria:** a test, a reproducible scenario, a metric, or an explicit `pass/fail`;
- **constraints:** compatibility, deadlines, security, and the acceptable diff size.

If requirements are insufficient, clarify critical ambiguities first. A short plan is enough for a small local fix; a long plan by itself does not guarantee quality.

### Autonomy level

| Level | Examples | Rule |
|---|---|---|
| Low risk | Search, reading, local checks, a reversible edit within the task | The agent may act within the agreed boundaries and report results |
| Medium risk | Changing several modules, adding a dependency, a network request, a bulk transformation | Record the plan, blast radius, and verification method; ask for approval if the action was outside the task |
| High risk | Deleting data, broad rewrites, secrets, production, external publication, payments, sending messages | Do not perform without explicit permission for the specific action; before an irreversible step, confirm the target and consequences |

The level is determined by consequences and reversibility, not by how confidently the agent describes the plan. Permission to change code does not automatically mean permission to push, deploy, transfer data externally, or perform destructive cleanup.

## 2. Reconnaissance with bounded context

1. Check Git status and the project's local instructions.
2. Find entry points with precise search and symbol navigation.
3. Read only the relevant sections, tests, and neighboring implementations.
4. State briefly: where the change is, what the risks are, and what the narrowest test is.
5. Pull in external documentation for a specific API/version rather than loading it wholesale.

A short project map is usually more useful than a full dump of files. But "less context" is not a goal in itself: excessive compression can lose constraints and cause rework.

## 3. Plan and change

- For a predictable task, use a simple fixed workflow; an autonomous loop is useful when the next steps depend on tool results.
- Propose the minimal solution first and preserve the project's style.
- Make risky changes in small, verifiable steps.
- Do not expand the task into unrelated files without need.
- If a destructive action is ambiguous, stop and clarify.

The minimal-change ladder: do not create what is not needed → use an existing helper, component, or pattern → standard library or platform feature → an installed dependency → one clear line → minimal working code. You may shorten the solution, but not validation at a trust boundary, error handling, security, accessibility, or explicitly requested behavior. For non-trivial logic (branch, loop, parser, money, security), leave one small test; mark a known trade-off as `shortcut: <limit>, <when to upgrade>` and state in the report what remains unverified. An example of this discipline and its benchmark limitations is in the [repository practices review](../ecosystem/repository-patterns.md).

## 4. Verification by environment signals

Completion loop:

1. Change.
2. Targeted check (test, lint, build, or a manual scenario).
3. Analysis of actual output, including errors and limitations.
4. Fix based on the result.
5. Review the diff and check for side changes.

For a code change, the agent's "done" is not evidence. Verification must match the risk: a documentation edit requires link/structure checks; a logic change requires appropriate tests.

## 5. Git, review, and recovery

- Before editing, check the active branch, uncommitted changes, and local instructions. Do not include other people's changes in the task or overwrite them.
- Use a separate branch or worktree for isolated work if the project workflow requires it.
- After the change, review the full diff, whitespace, staged file list, and stray artifacts. Stage only the needed paths; before commit/rebase/push, verify the target branch and consequences.
- Split independent changes into small reviewable commits if a commit is part of the request and the team's accepted practice. Do not commit or push without the appropriate permission.
- Check key constraints manually: authorization, data flow, side effects, error handling, and dependencies; tests do not cover every risk.
- For a failing loop, stop after the same error repeats: save the actual error and diff, form a new hypothesis, reduce the change scope, and rerun the narrowest check.
- For an unclear failure, do not "restore" the project with commands that delete or overwrite user changes. Establish the exact scope first; keep the patch and logs needed for diagnosis, without secrets.

After the work, compare the working tree with the initial state and confirm that only the expected files changed.

## 6. Report

State:

- what changed and why;
- which checks ran and their results;
- what was not checked or remains uncertain;
- important limitations, migrations, or risks;
- whether there is a repeatable lesson for [self-learning](self-learning.md).

Avoid restating unchanged code and long logs unless they are needed for the decision.

## 7. Limitations

This workflow is basic engineering discipline, not a guarantee that the agent will solve the task. The autonomy level, context size, and check set are chosen for the risk. Any specific quality estimates should be obtained on your own tasks using a consistent procedure.

For task delegation and independent review, see [subagent workflow](subagent-workflow.md). For the full cycle with artifacts, gates, and release-readiness checks, see [AI SDLC Control Plane](../sdlc/README.md).
