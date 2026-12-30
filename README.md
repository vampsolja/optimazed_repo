# AI SDLC Control Plane

`sdlc` is a local CLI for planning, reviewing, and releasing AI features. It scaffolds a task workspace, records the evidence required at each gate, and checks whether the task can move forward. The accompanying knowledge base explains how to produce that evidence.

**Status: development toward `1.4.0`; `1.3.0` is the latest version recorded in the changelog.** The CLI contract and `task.json` schema v2 are fixed; breaking changes require a major version. There is no SLA or support guarantee. See [Status and guarantees](#status-and-guarantees). Full Russian translation: [README.ru.md](README.ru.md).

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

For a published version, open **Releases** in the GitHub repository and download the
`ai-sdlc-install-v<version>.zip` asset. Use the documentation at that release's tag, not the unreleased instructions on `main`.

If the release provides a `SHA256SUMS` asset, download it from the same release and verify the ZIP
in the download directory before extracting it:

```bash
sha256sum -c SHA256SUMS  # Linux
# or, on macOS:
shasum -a 256 -c SHA256SUMS
```

Extract the archive so your project contains `ai-sdlc-install/` with the wheel, license, and OpenCode plugin.
With Python 3.12 or later, run from your project root (or use an existing compatible virtual environment):

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install --no-deps ai-sdlc-install/*.whl
sdlc --version
```

### Try the development version

For a preview from `main`, download the `ai-sdlc-install` artifact from a successful Quality CI run
(`.github/workflows/quality.yml`) and extract its contents into `ai-sdlc-install/`. Actions artifacts require
GitHub sign-in and expire; they are not published releases. Then use the installation commands above.

### Install from source

Install from this checkout with Python 3.12 or later:

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install .
sdlc --version
```

### First task

With the installed environment active, change to the project where you want to track the task. The package includes its templates and schema, so the project does not need a copy of this repository.

```bash
sdlc init input-validation --title "Validate input length" --owner team
sdlc status work/input-validation
```

A fresh task has open gates, so exit code 3 from `sdlc status` is expected. Fill `work/input-validation/task-contract.md`, record evidence with `sdlc evidence`, and record explicit owner gate decisions with `sdlc gate`. Use `sdlc status` to see the next gate, `sdlc check work/input-validation` before review, and `sdlc check --all --json` to check the project's `work/` directory in CI.

From this checkout, try the [reference task](examples/sdlc-demo/README.md) with `sdlc check examples/sdlc-demo`. For development without installing, use `PYTHONPATH=src python3 -m sdlc ...`.

The development version targets 1.4.0 and includes a [local MCP server](docs/sdlc/mcp.md), shared agent templates, and
[conformance checks](docs/sdlc/conformance.md). Their documented limitations remain part of the work in progress.

### Connect to OpenCode

The local OpenCode plugin (`plugins/opencode/index.js`) exposes `sdlc_init`, `sdlc_status`, and `sdlc_check` to agents.
Install the CLI first, then add the plugin directory to the consuming project's `opencode.json`:

```json
{
  "plugins": [
    {
      "package": "./ai-sdlc-install/plugins/opencode",
      "options": { "executable": ".venv/bin/sdlc" }
    }
  ]
}
```

If you installed from source, point `package` to the checkout's `plugins/opencode` directory. The optional executable path is
relative to the consuming project; omit `options` to use `sdlc` from OpenCode's `PATH`. Ask the agent to create a task
and show its status. Tasks live under `work/` in that project. The plugin delegates gate decisions to the CLI.

Use [`sdlc run-opencode`](docs/sdlc/README.md#managed-opencode-launch) on macOS to launch OpenCode with the task's
step, retry, time and network policy.

Use [`sdlc cycle schedule`](docs/sdlc/README.md#agent-handoff-cycle) to route roles to managed OpenCode,
managed DeepSeek Harness, or a trusted external adapter. The scheduler keeps each report for the owner and
can follow clean Git commits through the lifecycle.

## What is inside

- [AI SDLC Control Plane](docs/sdlc/README.md) — the full lifecycle with gates, artifact templates, CLI, and an example.
- [Documentation map](docs/README.md) — where to find guidance and how to read the material.
- [Case study: quality gates](docs/case-studies/quality-gates.md) — what local checks actually catch, with metrics and limitations.
- [Offline self-learning example](examples/learning-cycle/README.md) — a proposed lesson and source-change review without a model or network.
- [Roadmap](docs/ROADMAP.md) — stages and preview publication criteria.

## Status and guarantees

Version `1.3.0` as recorded in the [changelog](CHANGELOG.md):

- **Works:** offline execution without runtime dependencies; commands `init`, `status`, `check`, `evidence`, `gate`, `learn`, and `migrate`; checks `check_docs.py`, `automate.py`, and `coverage_report.py`; ruff and pyright in CI; a docs site on GitHub Pages.
- **Stable:** the CLI contract, `task.json` schema v2, and artifact templates; breaking changes require a major version.
- **May change:** the documentation section structure and guide text, additional gates and checks, and report formats.
- **Managed adapters:** OpenCode and DeepSeek Harness on macOS. External adapters carry their own runtime policy.
- **Scope:** this project provides an offline CLI, lifecycle guidance, and managed integrations. It has no SLA or legal review.

Release criteria and residual risks are in the [remediation register](docs/plans/remediation.md) and the [execution log](docs/plans/remediation-log.md).

## Verification

```bash
python3 scripts/check_docs.py
npx --yes markdownlint-cli2@0.24.2 "**/*.md"
python3 scripts/secret_scan.py
PYTHONPATH=src python3 -m sdlc check --all
python3 -m unittest discover -s tests -p 'test_*.py'
python3 scripts/automate.py --write reports/status.md
```

`check_docs.py` validates structure, internal links and anchors, and rejects external addresses. `markdownlint-cli2` checks Markdown formatting; this repository's rules are in `.markdownlint-cli2.yaml`. `secret_scan.py` searches local files for known token and key patterns; it never prints the matched value. The `sdlc` CLI validates artifacts and closed gates; open gates return exit 1. `automate.py` runs all checks and builds a report with a human review queue; CI does this weekly.

## Contributing and support

- [How to contribute](CONTRIBUTING.md) — scope, environment, checks, and documentation rules.
- [Code of conduct](CODE_OF_CONDUCT.md) — expected behavior and how violations are handled.
- [Security policy](SECURITY.md) — supported versions, private reporting, and disclosure.
- [Support](SUPPORT.md) — where to ask, what to include, and what to expect.
- [Governance](GOVERNANCE.md) — roles, decision-making, and bus factor.
- [Changelog](CHANGELOG.md) — what shipped in each version.

## License

Code and documentation are distributed under the [MIT](LICENSE) license unless a file or directory states otherwise. Third-party material and its licenses are listed in [third-party notices](docs/reference/third-party.md).
