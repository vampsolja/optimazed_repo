# Risk register: Input length validation

- ID: sdlc-demo
- Owner: demo-owner
- Risk: low
- Date: 2026-11-30

## Risks

| ID | Risk | Impact | Likelihood | Control | Evidence | Owner | Status |
|---|---|---|---|---|---|---|---|
| R-001 | Client-side validation is bypassed | Medium | Medium | Server-side validation after `strip()` | n/a: synthetic example | demo-owner | planned |
| R-002 | Ambiguous Unicode length | Low | Medium | Explicitly choose code points and cover them with tests | design.md | demo-owner | planned |
| R-003 | A new rejection breaks clients | Medium | Low | Error code, documentation, staged rollout | release-checklist.md | demo-owner | planned |

## Open questions

- Is a separate limit needed for specific languages or scripts? Not in the current scope.
