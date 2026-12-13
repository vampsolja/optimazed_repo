# Release audit: 0.1.0-preview

- Status: release completed 2026-12-11 (tag and GitHub release); the audit is kept as evidence.
- Date: 2026-12-11.
- Decision owner: `vampsolja`.
- Risk: medium; tag and GitHub release without publishing a package or deploy.
- Related task: `T29` in the [remediation registry](remediation.md).

## Release boundaries

The `0.1.0-preview` release means a Git tag and a GitHub release for the current state of `main`. It does not include:

- publishing to PyPI;
- deploying the docs site (`T23` is blocked);
- the `v1.0.0` tag and external review (`T27`);
- legal conclusions on `T06`.

## Version identity

| Check | Value | Result |
|---|---|---|
| `pyproject.toml` | dynamic version from `sdlc.__version__` | correct |
| `scripts/sdlc.py` | `0.1.0` | correct |
| `CHANGELOG.md` | `0.1.0` dated 2026-12-09 and an Unreleased section | requires release notes |
| README | preview `0.1.0` | correct |
| Python | `requires-python >=3.12` | locally verified on 3.12.16 |
| Entry point | `sdlc` | CI built an editable wheel and ran `sdlc --version` |

## Local gates

The checks were run on commit `0879771` before the audit edits; they need to be repeated after the CI smoke fix.

| Gate | Command | Result |
|---|---|---|
| Docs | `python3 scripts/check_docs.py` | 123 Markdown files, pass |
| Markdown | `npx --yes markdownlint-cli2@0.24.2 "**/*.md"` | 121 files, 0 issues |
| Tests | `python3 -m unittest discover -s tests -p 'test_*.py'` | 200 tests, OK |
| Tests on 3.12 | the same via Python 3.12.16 | 200 tests, OK |
| SDLC | `python3 scripts/sdlc.py check --all` | gates pass/waived |
| Secrets | `python3 scripts/secret_scan.py` | 209 files, 0 findings |
| References | check of external materials | external page texts are not mirrored; the source registry was removed 2026-12-11 (T32) |
| Automation | `python3 scripts/automate.py` | pass |
| RAG eval | `python3 examples/rag-real/rag.py eval` | hybrid hit@1 0.79, hit@3 1.00, MRR 0.89 |

## CI

Current status:

| Workflow | Result | Comment |
|---|---|---|
| Quality | success | the packaging smoke checks `status` with code `3` and `check --json` with code `1` |
| CodeQL | success | code scanning is enabled; there are no open alerts, and the first 5 found were closed by code changes |

On `0879771` Quality failed on packaging: the smoke did not expect the documented code `3`; the fix was verified by a green run. CodeQL failed because code scanning is unavailable to a private repository without GitHub Advanced Security; the repository became public, code scanning was enabled, and the CodeQL workflow was restarted and completed successfully.

## P0 readiness

| Task | Status | Comment |
|---|---|---|
| T00 | done | registry and baseline |
| T01 | done | MIT, copyright holder `vampsolja` |
| T02 | done | reference review, baseline |
| T03 | done | packaging and entry point |
| T04 | done | product scaffolding |
| T05 | done | README and preview positioning |
| T06 | done with a limitation | counsel questions prepared; answers not received |
| T29 | in progress | audit ready; tag and release await permission |

## Release blockers

1. **Owner permission.** Explicit permission is required for the `v0.1.0-preview` tag and GitHub release.
2. **Legal boundary.** `T06` remains `pending counsel`; the release notes and documentation must not create the impression of a legal assessment.
3. **Docs site.** `T23` is not part of the preview; deploy requires separate dependencies and permission.
4. **Public repository.** As of 2026-12-11 the repository is public; the commit history is available to everyone, so secrets and personal materials must not be committed before the tag.

## Release notes (draft)

### Added

- AI SDLC control plane: stages, gates, evidence, templates and the `sdlc` CLI.
- JSON Schema `task.json`, structural validation and schema migration v1 → v2.
- CLI contract: `init`, `check`, `status`, `learn`, `migrate`, `--json` and stable exit codes.
- Offline RAG example with hybrid retrieval, rerank, access filtering and eval.
- RAG example on a real corpus: on-device embeddings, SQLite vectors, BM25 and an entity graph.
- Offline agent/eval example with fake tools, an allowlist and tracing.
- Cost harness without prices or currencies.
- Case study of quality gate coverage on synthetic probes.

### Documentation

- Practical guides on training/PEFT, multimodal, A2A, computer use, SLM/on-device, long context, observability, guardrails, spec-driven development and AI product UX.
- Guides with verified conclusions and dating; the source registry was removed 2026-12-11 (T32).
- Legal/compliance tracker with questions for counsel, without legal conclusions.

### Quality

- Supply chain: SHA pins for GitHub Actions, Dependabot, CodeQL workflow, a local secret scan.
- Markdownlint, docs check, tests and deterministic automation.
- MIT license and third-party inventory.

## Rollback

Before publication: delete the tag and GitHub release, return `T29` to `todo`. The code does not change.

After an erroneous tag: create a new patch/preview tag; do not rewrite the `main` history. The package is not published to PyPI, so no version recall is required.

## Verdict

Owner permission was received on 2026-12-11. Before the tag, a full run over the repository was performed: compileall on Python 3.9 and 3.12, 200 tests on both versions, check_docs, markdownlint, secret scan, reference review, automate, SDLC check and smoke of all examples. The tag and GitHub release were created after green CI. For `v1.0.0` the project is not ready: there is no external reviewer, no docs site, no counsel answers and no full CI history.
