# Context pack: Input length validation

- ID: sdlc-demo
- Owner: demo-owner
- Date: 2026-11-30

## Task

Server-side validation of the user name length in the API: 1–80 Unicode code points, error code `invalid_name_length`.

## Relevant context

- `task-contract.md`, `design.md`, `risk-register.md`, `eval-plan.md`.
- No external sources are used; the example is synthetic.

## Constraints

- Validation on the server, not only on the client.
- Length in Unicode code points.
- The value is not logged.
- Do not change the storage format.

## Commands

- `python3 scripts/sdlc.py check examples/sdlc-demo`

## Out of scope

- Implementing the production API.
- Evaluating name quality.
- Data migration.

## Refresh triggers

- A change to length semantics, the API contract, or the logging policy.
