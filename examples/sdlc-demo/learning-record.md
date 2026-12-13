# Learning record: Input length validation

- ID: sdlc-demo
- Owner: demo-owner
- Risk: low
- Date: 2026-11-30

## Trigger

Review of the demo example showed that a synthetic task can easily be mistaken for production evidence.

## Observation

In the first version of `task.json`, the `implementation`, `verification`, and `release` gates were closed as `pass`, even though there was no code, eval, or release.

## Evidence

- Commit `9dc821c`: the example was added with `pass` for gates that had no implementation.
- `git show 9dc821c:examples/sdlc-demo/task.json` — the reproducible first version.
- The current `task.json` — `pass` replaced with `waived` and a reason.
- `python3 scripts/sdlc.py check --all` — structural check.

## Lesson

For non-applicable gates, the correct status is `waived` with a reason, not `pass`. `pass` means the evidence exists and is reproducible.

## Proposed change

- Target: the example, the template, and the `sdlc-release` skill.
- Minimal change: replace false `pass` values with `waived`, add a reason, and check that release cannot close without evidence.
- Why this level: the rule concerns the SDLC process, not a single task.

## Scope and expiry

- Applies to: AI SDLC Control Plane tasks and demo workspaces.
- Does not apply to: real tasks where evidence exists.
- Review when: the gate model or templates change.

## Verification

- Structural check: `python3 scripts/sdlc.py check --all`.
- Comparison: `git show 9dc821c:examples/sdlc-demo/task.json` and the current `task.json`.
- Regression criterion: `pass` without evidence or `waived` without a reason.
- Effect on future tasks: `n/a`; no separate measurements were performed.

## Decision

- Status: accepted for the documentation and example.
- Decision owner: demo-owner.
- Reason: the example must show the evidence boundary, not imitate a release.
- Review date: 2027-02-28.
- Limitation: the rule's effect on real tasks has not been measured.
