# Project automation

Automation runs deterministic checks and assembles a report for a human. It does not make product, security, legal or release decisions on a human's behalf.

## What is automated

- checking Markdown, links, anchors and structure;
- Markdown lint according to `.markdownlint-cli2.yaml`;
- checking SDLC artifacts and gates;
- searching for committed secrets by token and key patterns;
- unit tests;
- a local repo map;
- an inventory of prompt/config files;
- scanning local technology research records for missing or stale fields and queuing them for review;
- the consolidated `reports/status.md` report.

## What remains with humans

- reviewing findings and assessing their severity;
- accepting residual risk;
- legal/compliance review;
- approving release/rollout for high-risk changes;
- product decisions and roadmap priorities;
- verifying that an automatic `pass` does not hide a substantive problem.

Automation makes gaps visible but does not replace judgement.

## Local run

```bash
python3 scripts/automate.py
python3 scripts/automate.py --write reports/status.md
python3 scripts/automate.py --json
```

`--write` creates a Markdown report. The `reports/` directory is not committed. `--json` prints a machine-readable result. Exit code `0` means the automated checks passed; `1` means a failed check or the report was not written.

## CI

The `Project automation` workflow runs weekly and manually:

- runs `python3 scripts/automate.py --write reports/status.md`;
- publishes the report to the job summary;
- uploads `reports/status.md` as an artifact;
- fails the job if an automated check did not pass.

The research scan only sees the checkout's local `work/` directory. This repository
ignores `work/`, so the hosted workflow does not see a developer's local tasks;
run the audit in that workspace or arrange an explicitly authorized data source.
An incomplete research record is a review item, not an automated check failure;
an unreadable record fails the scan. Configured local source snapshots are compared
with their recorded fingerprints. No source is fetched or verified by the scan.

An operator can opt in to network checks with `--technology-watch sources.json`;
`--technology-root` selects the task root. Changed sources and sources without a
baseline appear in the human queue; probe failures fail the check. See the
[source-watch configuration](agent-engineering/self-learning.md#researching-a-technology).
The default invocation and hosted schedule do not enable this option.

The `Quality` workflow on push and pull request additionally runs unit tests, documentation checks, `markdownlint-cli2` and `scripts/secret_scan.py`. `CodeQL` runs static analysis of Python if code scanning is enabled in the repository; `Dependabot` updates actions and Python dependencies.

Link checking follows the repository policy: internal links and anchors are validated, external URLs are forbidden and count as an error. No network crawl of external links is performed, because such links must not exist in Markdown.

All the listed checks run offline: `check_docs.py`, `secret_scan.py`, `sdlc`, `coverage_report.py` and the unit tests read only repository files.

A human reviews the summary/artifact, works through the `Human review queue` and makes the decision. No separate issue is created, to avoid cluttering the tracker on repeated failures.

## Report structure

- **Automated checks** — pass/fail and execution time.
- **Repository map** — files, languages, tests, docs.
- **Human review queue** — open gates, source changes, compliance/legal, release approval, open roadmap items.
- **Command output** — the actual check output for diagnostics.

The script passes only basic runtime variables to child processes, not provider credentials. But check stdout/stderr is untrusted data: an error or a test may print private content. Review the report before publishing it outside CI; do not add personal data or secrets to test output.

## How to add a check

1. Add the command to `CHECKS` in `scripts/automate.py` (or to the `checks` list in `main`).
2. Make sure the command is deterministic, does not require the network and does not modify files.
3. For a structured result, use `--json` and add a parser to `collect_human_items`.
4. Update this document and `README`.
5. Verify with `python3 scripts/automate.py --write reports/status.md`.

## Limitations

- Automation does not sync external sources and makes no network requests.
- It does not edit code, skills, permissions or CI.
- It does not confirm security, quality or legal compliance.
- The report is not committed by default. It is not guaranteed to be free of secrets if the checks themselves print them; review it before publishing.
- Source `pending_review` items and open roadmap items may be in the human queue while the overall result is `PASS`; this is normal.

Related material: [AI SDLC Control Plane](sdlc/README.md), [quality](QUALITY.md), [keeping content current](MAINTENANCE.md), [subagent workflow](agent-engineering/subagent-workflow.md).
