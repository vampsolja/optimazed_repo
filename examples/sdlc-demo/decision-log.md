# Decision log: Input length validation

- ID: sdlc-demo
- Owner: demo-owner
- Date: 2026-11-30

## Decisions

| Date | Decision | Rationale | Owner | Evidence |
|---|---|---|---|---|
| 2026-11-30 | Validate length on the server | Client-side validation can be bypassed | demo-owner | design.md |
| 2026-11-30 | Measure length in Unicode code points | Predictable for the user | demo-owner | design.md |
| 2026-11-30 | Return the code `invalid_name_length` | Stable contract for clients | demo-owner | task-contract.md |
| 2026-11-30 | Do not use ML | The task is deterministic | demo-owner | system-card.md |
