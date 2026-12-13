# AI SDLC Control Plane

A practical knowledge base for the ML lifecycle and a local CLI for AI SDLC: task workspaces, artifacts, gates, and evidence. The focus is verifiable guidance and visible gaps, not a promise of complete coverage.

**Status: release `1.0.0`.** The CLI contract and `task.json` schema v2 are fixed; breaking changes require a major version. There is no SLA or support guarantee. See [Status and guarantees](#status-and-guarantees). Full Russian translation: [README.ru.md](README.ru.md).

## What this is

Two parts that check each other:

- **Knowledge base** — guides across the full lifecycle: problem framing, data, training and adaptation, RAG, agents, eval, security, operations, and governance.
- **Local tooling** — the `sdlc` CLI, artifact templates, gate validation, the `automate.py` report, and test coverage measurement. It runs offline with no runtime dependencies on Python 3.12+.

## Who it is for

- engineers and tech leads introducing AI features who want a process with evidence, not a checklist without verification;
- ML/AI specialists who need procedures for data, training, serving, and eval in one place;
- people configuring agents and skills in a repository who want to constrain them with checks;
- authors of internal standards: gates and templates can serve as a starting point and be adapted.

It does not replace a SaaS platform, legal advice, an audit, or certification.

## Why

Decisions about an AI system are usually spread across chats, and "done" means different things to the author, reviewer, and owner. This project makes the process explicit:

- gates with a stop criterion and evidence, not just a status in a tracker;
- artifacts — task contract, risk register, eval plan, release checklist — that a script validates;
- labeled claims: fact, observation, estimate, recommendation, unverified;
- volatile data is re-checked against the primary source instead of being copied into tables;
- bounded agent autonomy: high-risk decisions require explicit human approval;
- evaluation of the whole system — quality, security, latency, cost, reliability, maintainability — not a single metric;
- synchronized sources are treated as untrusted input, not as confirmed guidance.

## Quick start

The install is editable: the CLI reads templates from `docs/sdlc/templates` in the current checkout.

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -e .
sdlc --version
```

```text
sdlc 1.0.0
```

Validate the reference task (no network required):

```bash
sdlc check examples/sdlc-demo
```

```text
Task: sdlc-demo — Input length validation
Owner: demo-owner; risk: low; stage: release
  intake         pass
  design         pass
  plan           pass
  implementation waived
  verification   waived
  review         waived
  release        waived
All gates are pass or waived.
SDLC check passed (1 task(s)).
```

Create your own task:

```bash
sdlc new demo-task --title "Input validation" --owner "team-or-person"
sdlc status work/demo-task
```

A new task starts with open gates and intentionally fails `check` until its artifacts are filled in. Without installation, the same commands are available as `python3 scripts/sdlc.py ...`.

## What is inside

- [AI SDLC Control Plane](docs/sdlc/README.md) — the full lifecycle with gates, artifact templates, CLI, and an example.
- [Documentation map](docs/README.md) — where to find guidance and how to read the material.
- [AI/ML lifecycle map](docs/ai-engineering/README.md) — areas of AI system development and gaps in the guides.
- [Quality and source principles](docs/QUALITY.md) — how recommendations, numbers, and configurations are verified.
- [Project automation](docs/automation.md) — what runs automatically and what stays with a human reviewer.
- [Case study: quality gates](docs/case-studies/quality-gates.md) — what local checks actually catch, with metrics and limitations.
- [Offline RAG example](examples/rag-offline/README.md) — hybrid retrieval, rerank, access filtering, and eval with source links.
- [Offline agent/eval example](examples/agent-eval/README.md) — fake tools, tracing, refusal, and an eval harness with metrics.
- [A2A: agent interoperability](docs/agent-engineering/agent-to-agent-protocol.md) — discovery, tasks, trust, and multi-tenancy.
- [Computer use](docs/agent-engineering/computer-use-agents.md) — interface control, sandboxing, and security checks.
- [Small models and on-device](docs/ai-engineering/small-models-on-device.md) — quantization, runtimes, privacy, and on-device eval.
- [Long context and memory](docs/agent-engineering/long-context-and-memory.md) — windows, memory, compression, and security.
- [AI system observability](docs/ai-engineering/observability.md) — traces, metrics, telemetry privacy, and SLOs.
- [Guardrails and red team](docs/ai-engineering/guardrails-and-red-team.md) — threat models, defense layers, and bypass testing.
- [AI product UX](docs/ai-engineering/ai-product-ux.md) — trust, control, refusals, and interaction metrics.
- [Spec-driven development](docs/agent-engineering/spec-driven-development.md) — the specification as a contract for a coding agent.
- [Cost harness](examples/cost-harness/README.md) — tokens, time, and retries from recorded runs, without prices or currencies.
- [Agent self-learning](docs/agent-engineering/self-learning.md) — turning corrections and failures into verifiable rules.
- [OpenCode skills and agents](docs/opencode/skills-and-agents.md) — roles and procedures built for working with the knowledge base.
- [Choosing MCP](docs/mcp/README.md) — project policy for integrations and security.
- [Keeping content current](docs/MAINTENANCE.md) — which pages to re-check and when.
- [Roadmap](docs/ROADMAP.md) — stages and preview publication criteria.
- [Remediation register](docs/plans/remediation.md) — tasks, dependencies, blockers, and evidence.

## Status and guarantees

Release `1.0.0`:

- **Works:** offline execution without runtime dependencies; commands `init`, `status`, `check`, `learn`, and `migrate`; checks `check_docs.py`, `automate.py`, and `coverage_report.py`; ruff and pyright in CI; a docs site on GitHub Pages.
- **Stable:** the CLI contract, `task.json` schema v2, and artifact templates; breaking changes require a major version.
- **May change:** the documentation section structure and guide text, additional gates and checks, and report formats.
- **Not promised:** an SLA, support for third-party models, providers, or harnesses.
- **Limitations:** the material is not legal advice; legal review is not closed; there is no external reviewer, and the release is confirmed by self-review.

Release criteria and residual risks are in the [remediation register](docs/plans/remediation.md) and the [execution log](docs/plans/remediation-log.md).

## Verification

```bash
python3 scripts/check_docs.py
npx --yes markdownlint-cli2@0.24.2 "**/*.md"
python3 scripts/secret_scan.py
python3 scripts/sdlc.py check --all
python3 -m unittest discover -s tests -p 'test_*.py'
python3 scripts/automate.py --write reports/status.md
```

`check_docs.py` validates structure, internal links and anchors, and rejects external addresses. `markdownlint-cli2` checks Markdown formatting; this repository's rules are in `.markdownlint-cli2.yaml`. `secret_scan.py` searches local files for known token and key patterns; it never prints the matched value. `sdlc.py` validates artifacts and closed gates; open gates return exit 1. `automate.py` runs all checks and builds a report with a human review queue; CI does this weekly.

## Contributing and support

- [How to contribute](CONTRIBUTING.md) — scope, environment, checks, and documentation rules.
- [Code of conduct](CODE_OF_CONDUCT.md) — expected behavior and how violations are handled.
- [Security policy](SECURITY.md) — supported versions, private reporting, and disclosure.
- [Support](SUPPORT.md) — where to ask, what to include, and what to expect.
- [Governance](GOVERNANCE.md) — roles, decision-making, and bus factor.
- [Changelog](CHANGELOG.md) — what shipped in each version.

## License

Code and documentation are distributed under the [MIT](LICENSE) license unless a file or directory states otherwise. Third-party material and its licenses are listed in [third-party notices](docs/reference/third-party.md).
