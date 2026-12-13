# SDLC demo

A synthetic example of a task taken through the product's gates. It is not a production system and does not confirm the behavior of a real API.

## Contents

- `task.json` — manifest, owner, risk, stage, and gate statuses.
- `task-contract.md` — task, criteria, non-goals, and stop conditions.
- `context-pack.md` — minimal context, constraints, and commands.
- `design.md` — decision, alternatives, and rollback.
- `system-card.md` — boundaries, data, evaluation, oversight, and security.
- `autonomy-plan.md` — conservative `approve` level, scope, restrictions, approvals, and stop conditions; this is documentation, not a working sandbox.
- `risk-register.md` — risks and controls.
- `eval-plan.md` — criteria, evidence, and limitations.
- `release-checklist.md` — release readiness.
- `decision-log.md` — decision log.
- `learning-record.md` — optional learning record: why non-applicable gates became `waived` rather than `pass`.

## Verification

```bash
python3 scripts/sdlc.py status examples/sdlc-demo
python3 scripts/sdlc.py check examples/sdlc-demo
```

Every `pass` or `waived` status has an owner and evidence. The `implementation`, `verification`, `review`, and `release` gates are marked `waived` because the example contains no production code, runs no eval, and performs no real release; the reason is recorded in `task.json`. This shows how to distinguish a completed check from a deliberate exclusion without presenting the template as a finished product.

For a new task, use `python3 scripts/sdlc.py new`.

Back to the product: [AI SDLC Control Plane](../../docs/sdlc/README.md).
