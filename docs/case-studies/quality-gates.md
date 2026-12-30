# Case study: coverage of local quality gates

**Date:** 2026-12-10
**Environment:** macOS (darwin), CPython 3.12.16, markdownlint-cli2 0.24.2
**Artifact:** [quality-gates.json](quality-gates.json)
**Script:** [`scripts/case_study_quality.py`](../../scripts/case_study_quality.py)

## Question

Which typical documentation defects and secret leaks do local checks catch, and which slip through? The answer is needed without network services and without paid APIs.

## Method

Synthetic probes with a known expected result. This is a coverage check, not an evaluation of a real corpus.

- Markdown: five files — a clean document, a broken internal link, an external address, trailing whitespace, a non-existent anchor. Expectations are set in advance.
- Formatting: a file with an MD032 violation (a list without a blank line before it).
- Secrets: eight tokens of different formats (private key, AWS, GitHub token, GitHub PAT, OpenAI, Anthropic, Google API key, Slack) and three benign samples (placeholder, short value, plain text).
- Repository scanning: tracked and untracked-unignored files, without network calls.

A single run collects metrics and rewrites the `docs/case-studies/quality-gates.json` artifact itself; only a brief status without scanner metrics is printed to stdout. This separation removes the CodeQL warning about logging data derived from scanning files with synthetic keys.

## Results

| Probe | Expectation | `check_docs.py` | `markdownlint` | `secret_scan.py` |
|---|---|---|---|---|
| Clean document | no errors | 0 | — | — |
| Broken internal link | error | 1 | — | — |
| External address | error | 2 | — | — |
| Trailing whitespace | error | 1 | — | — |
| Non-existent anchor | error | 1 | — | — |
| List without a blank line (MD032) | error | 0 | MD032, exit 1 | — |
| Eight synthetic secrets | detected | 0 | — | 8 of 8 |
| Three benign samples | no false positives | — | — | 0 |

Measured in this run:

| Metric | Value |
|---|---|
| `check_docs.py`, 5 probes | 5 of 5 as expected, 1.3 ms |
| `secret_scan.py`, 11 probes | TP 8, FN 0, FP 0, 1.7 ms |
| Repository scan | 164 files, 0 findings, 44.3 ms |
| `markdownlint` on the MD032 probe | MD032 report, exit 1 |

## Before/after inside the repository

- **Formatting.** Before `T11`, the remediation execution log (since removed) had 73 MD032 violations, and `check_docs.py` still passed: the structure and links were fine. After `T11` there are 0 violations, and the MD032 probe confirms that the linter catches them.
- **Secrets.** Before `T09` there was no local scanner: the eight synthetic tokens were not checked by any check. After `T09` the scanner finds 8 of 8 with zero false positives on benign samples.

This is a before/after for the tools, not for the product: the effect on real tasks was not measured.

## Limitations

- The sample is synthetic and small: it checks known branches but does not evaluate detection completeness on real data.
- `check_docs.py` was tested on five classes of defects; complex links, frontmatter, skills and agent configuration are covered by separate checks, but not by this probe.
- `secret_scan.py` works on patterns of known formats. It will not find arbitrary passwords, private keys in a non-standard form, or secrets in base64; 0 findings means there are no matches, not that there are no secrets.
- Timing depends on the machine, the npx cache and the Node version; this is not a performance benchmark.
- `markdownlint` requires Node and npm; without them the probe is unavailable and the metric is incomplete.
- Do not carry the numbers from the artifact over to another commit or environment: rerun the script.

## Conclusion

The checks are complementary: `check_docs.py` is responsible for structure, internal links and source policy, `markdownlint` for formatting, and `secret_scan.py` for known token formats. None of them replaces another, and semantic, legal and security decisions remain with humans.

Related materials: [project automation](../automation.md), [quality principles](../QUALITY.md), [security policy](../../SECURITY.md).
