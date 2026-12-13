# Artifact templates

The core templates, including `autonomy-plan.md`, are created by `python3 scripts/sdlc.py init` (`new` is a compatible alias) and can be filled in manually. `learning-record.md` is created by `python3 scripts/sdlc.py learn`; `incident-report.md` is added on an incident. `task-brief.md` and `review-package.md` are copied manually as needed.

Placeholders of the form `{{id}}` are replaced at creation time via `new` or `learn`. When copying manually, replace them yourself: `check` rejects unreplaced `{{...}}` in artifacts.

- [task-contract.md](task-contract.md) — task, users, criteria, non-goals, plan and stop conditions.
- [context-pack.md](context-pack.md) — minimal context, constraints, commands and refresh triggers.
- [design.md](design.md) — context, decision, alternatives, risks and rollback.
- [system-card.md](system-card.md) — a compact system card for gates.
- [autonomy-plan.md](autonomy-plan.md) — autonomy level, scope, limits, approvals and kill switch.
- [risk-register.md](risk-register.md) — risks, controls, evidence and owners.
- [eval-plan.md](eval-plan.md) — criteria, evidence, results and limitations.
- [release-checklist.md](release-checklist.md) — task-level checks, rollback and owner; release policies remain in the dedicated documents.
- [decision-log.md](decision-log.md) — a log of decisions and trade-offs.
- [learning-record.md](learning-record.md) — a learning record: trigger, evidence, lesson, target and verification; created as needed.
- [task-brief.md](task-brief.md) — a brief for an implementer subagent: context, boundaries, criteria and stop conditions.
- [review-package.md](review-package.md) — a package for independent review: diff, tests, focus and limitations.
- [skill-eval-case.md](skill-eval-case.md) — a skill evaluation scenario under fixed conditions; behavioral results require a real run and human review.
- [incident-report.md](incident-report.md) — incident, containment, root cause and follow-up; used as needed.

A template is not evidence. A gate is closed only by completed evidence that can be reproduced.
