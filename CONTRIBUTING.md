# How to contribute

This repository combines a practical knowledge base for the AI/ML lifecycle with local AI SDLC tooling. Changes that can be verified are valued: a fact with a source or a reproducible test, a procedure with an acceptance criterion, a script with a test.

## What you can contribute

- a correction to outdated or incorrect guidance with evidence;
- a new section or guide that follows the structure of existing material;
- a skill, agent, template, or script with a check;
- closing a gap from the [remediation register](docs/plans/remediation.md).

## Before you start

1. Check whether an issue or a task in the register already covers the topic.
2. For a large change — a new section, a structure change, a new dependency — agree on the scope in an issue first.
3. Do not add user secrets, local paths, or content from other projects.

Issue templates: [`bug_report.yml`](.github/ISSUE_TEMPLATE/bug_report.yml) and [`feature_request.yml`](.github/ISSUE_TEMPLATE/feature_request.yml).

## Environment

Python 3.12+ is required. There are no runtime dependencies.

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -e .
sdlc --version
```

Without installation, run the commands as `PYTHONPATH=src python3 -m sdlc ...`. A detached cycle dispatch in this mode requires an absolute `PYTHONPATH` (or the working directory at the checkout root), because module-mode children re-cwd to the project root.

## Checks before a pull request

```bash
python3 scripts/check_docs.py
npx --yes markdownlint-cli2@0.24.2 "**/*.md"
python3 scripts/secret_scan.py
python3 -m unittest discover -s tests -p 'test_*.py'
PYTHONPATH=src python3 -m sdlc check --all
python3 scripts/automate.py
```

Quality tools (Python 3.12; pip installs do not work without PyPI, so the local setup uses a venv and pinned versions):

```bash
source .venv/bin/activate
python3 -m pip install -e ".[dev]"      # ruff 0.17.7 when PyPI is available
ruff check scripts examples tests       # otherwise: the ruff binary from the astral-sh/ruff release in .venv/bin
npx --yes pyright@1.1.410 scripts examples tests
python3 scripts/coverage_report.py --min 85
```

`pyrightconfig.json` fixes Python 3.12 and import paths for `scripts` and `examples`. `coverage_report.py` measures line coverage with the stdlib `trace` module and fails below the 85% threshold.

### Local workflow preflight

For changes to `.github/workflows/`, an optional additional static preflight is recommended before opening the pull request. The repository's Markdown and Python checks do not validate GitHub Actions job references and expressions.

Obtain the standalone `actionlint` executable for your operating system and architecture from the official `rhysd/actionlint` release `v1.7.12`, and verify the archive against that release's checksum manifest before extracting it into a local tools directory. This is a pinned development tool, not a runtime dependency. From the repository root, with that executable on `PATH`, run:

```bash
actionlint -version
actionlint -shellcheck= -pyflakes=
```

Confirm the first command reports `1.7.12`. The second command checks local workflow files; the two empty options disable optional ShellCheck and Pyflakes integrations for a consistent baseline. It does not execute workflows, contact a runner or use an LLM. The preflight covers static workflow syntax and references, not runtime behavior. A nonzero exit blocks this local check; if the executable is missing or the check was not run, record that it was not verified rather than treating it as a pass. Investigate unexpected diagnostics against the workflow and official documentation. If a diagnostic is a false positive, report the evidence and residual uncertainty for review; do not silently ignore it or change the workflow merely to make the check green.

Observation (2026-12-29, Linux x86-64, `actionlint` 1.7.12): a temporary workflow in a disposable checkout (`on: [push]`, a single `test` job on `ubuntu-latest`, `needs: missing_job`, and a step `run: echo fixture`) passed `check_docs.py` but failed `actionlint` with `job-needs`. The fixture was removed. This is evidence of complementary coverage, not proof that workflow execution succeeds.

In a pull request, list the actual commands and results. If a check was not run, explain why and state the residual risk.

## Documentation rules

- Write in English. Russian is a secondary translation under `docs/ru/` and `*.ru.md`; keep both versions in sync.
- Internal links are relative. Do not add external addresses or numbered citations to Markdown.
- Volatile prices, ratings, limits, and model tables only after verification; if you cannot verify them, remove the data.
- Label conclusions according to [quality and source rules](docs/QUALITY.md): fact, observation, estimate, recommendation, unverified.
- Include the verification date and scope when a claim depends on tool behavior or a version.
- When you change a volatile page, update the [re-verification register](docs/MAINTENANCE.md).
- Do not present automatically fetched material as verified conclusions.

## Commits and pull requests

- One pull request — one task or one logical change.
- Commit message: a short imperative summary; the body explains what changed and why.
- Do not mix reformatting and semantic changes in one diff.
- Fill in the [pull request template](.github/pull_request_template.md); include the acceptance criterion, risk, and rollback.
- Changes reach the main branch through a pull request.

## Review

The reviewer checks the acceptance criterion, reproducibility of checks, risk, and compliance with the documentation rules. The author responds to comments and updates the evidence; disputed decisions are recorded in the pull request description.

## Contribution license

Contributions are accepted under MIT; there is no separate CLA. When you add third-party material, record its license and source in the [third-party inventory](docs/reference/third-party.md).

## Behavior and security

- Participation is governed by the [code of conduct](CODE_OF_CONDUCT.md).
- Vulnerabilities are not discussed in public issues; the process is described in the [security policy](SECURITY.md).
- Usage questions go to [support](SUPPORT.md).
- Roles and decision-making are described in [governance](GOVERNANCE.md).
