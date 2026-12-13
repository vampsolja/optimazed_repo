# Roles, skills and autonomy

A role is responsible for the decision and the evidence, not for "writing more". One person or agent can hold several roles on a small task, but high-risk decisions require independent verification.

## Roles

| Role | Decision | Artifacts | Limitations |
|---|---|---|---|
| Product owner | Why the system is needed and what is out of scope | task contract | Does not approve security/legal matters without a specialist |
| Architect | Which solution and which trade-offs | design, system card | Does not expand permissions silently |
| Implementer | How to make the minimal diff | code, decision log | Does not change unrelated files |
| Verifier | Whether conformance to criteria is proven | eval plan, verification notes | Does not edit the code being verified |
| Security reviewer | Which threats and residual risk exist | risk register, findings | Does not replace a specialist audit |
| Release owner | Whether it is ready for rollout and rollback | release checklist | Does not ship with an open critical risk |
| Incident owner | How to stop, contain and recover | [incident report](templates/incident-report.md), postmortem | Does not hide the incident |
| Knowledge curator | Whether the guidance is current and free of duplicates | docs, maintenance, [learning record](templates/learning-record.md) | Does not rewrite history without a date |

## Skills

| Skill | When to use | Result |
|---|---|---|
| [sdlc-intake](../../.opencode/skills/sdlc-intake/SKILL.md) | A new request, ticket or unclear task | Task contract, risk, open questions |
| [sdlc-verify](../../.opencode/skills/sdlc-verify/SKILL.md) | Conformance to criteria needs to be proven | Verification notes and evidence |
| [sdlc-release](../../.opencode/skills/sdlc-release/SKILL.md) | Before rollout or handover | Release readiness and open risks |
| [code-change](../../.opencode/skills/code-change/SKILL.md) | A bounded code change | Minimal diff and checks |
| [secure-review](../../.opencode/skills/secure-review/SKILL.md) | A security-sensitive diff | Findings without edits |
| [knowledge-curation](../../.opencode/skills/knowledge-curation/SKILL.md) | New or updated documentation | Placement without duplicates |
| [legal-intake](../../.opencode/skills/legal-intake/SKILL.md) | Questions for counsel are needed | Intake without legal conclusions |

A skill does not replace a role. If a skill returns a recommendation, the decision and evidence remain with the role owner.

## Autonomy levels

| Level | What is allowed | When |
|---|---|---|
| `suggest` | Suggestion only, no changes | Unclear task, high risk, unfamiliar repository |
| `approve` | Prepare a diff, wait for confirmation | Changes to code, configuration, publication |
| `act-with-audit` | Act within a limited scope with a log | Repeatable task with tests and rollback |
| `autonomous` | Full cycle in a sandbox | Low risk, isolated environment, kill switch available |

Increase autonomy only after successful runs and verification that the limits work. A high-risk decision does not become low-risk because the agent is confident in its answer. For each SDLC task, record a concrete runtime contract in the [autonomy plan](templates/autonomy-plan.md): level, tools/actions, scope, budgets, approval points, stop conditions, kill switch and audit.

The detailed procedure for managing autonomous agents: [autonomous agents](../ai-engineering/autonomous-agents.md). `scripts/sdlc.py` validates the policy structure, but the harness/runtime must enforce budgets and permissions.

## Stop conditions

The canonical list of stop conditions is in the [lifecycle](lifecycle.md#stop-conditions). Do not duplicate it here: when the rules change, update a single source.

## Release reviewer

For independent readiness verification, use the read-only [sdlc-release-reviewer](../../.opencode/agents/sdlc-release-reviewer.md) agent. It does not edit files and does not run a shell; its job is to check gates, evidence and residual risks.

Related material: [lifecycle](lifecycle.md), [AI weaknesses](weaknesses.md), [templates](templates/README.md).
