# Repository remediation plan

**Created:** 2026-12-09
**Mode:** one task per run, one PR per task.
**Process owner:** agent-assisted; human decisions are recorded in the "Human decision" column.
**Source of rules:** `AGENTS.md`, `docs/QUALITY.md`, `docs/MAINTENANCE.md`, `docs/ROADMAP.md`.

## How to use

1. `STATUS` — show the table without changes.
2. `NEXT` — execute the task with the lowest ID whose `status: todo` and whose dependencies are all `done` or `waived`.
3. `Txx` — execute a specific task.
4. `AUDIT` — update the baseline and facts without fixes.
5. One run — one task. Do not start the next task.

Statuses: `todo`, `in_progress`, `blocked`, `done`, `waived`.

- `waived` requires a reason, owner, date and residual risk.
- `blocked` requires what we are waiting for and who will unblock it.
- `done` is set only after checks and evidence are recorded.
- Newly found gaps are added as `T31+` but are not fixed in the current run.

## Baseline as of 2026-12-09

Checked in the repository root:

| Check | Result |
|---|---|
| `git ls-files` | 131 tracked files |
| Documents in `docs/` | 62 Markdown files, about 37k words |
| `python3 scripts/check_docs.py` | PASS, 96 Markdown files |
| `python3 -m unittest discover -s tests -p 'test_*.py'` | PASS, 92 tests |
| `python3 scripts/sdlc.py check --all` | PASS, 1 task, gates pass/waived |
| `python3 scripts/automate.py` | PASS after T02 |
| Git tags | none |
| History | 35 commits, single main author, plus bot |
| `pyproject.toml`, `SECURITY`, `CONTRIBUTING`, `CHANGELOG` | missing; `LICENSE` added in `T01` |

Checked on 2026-12-09 and added to the baseline: `google-genai`, `huggingface-transformers`, `langchain`, `vllm`.

Known gaps: no runnable examples and no measured effect; trend coverage is uneven (A2A, computer use, voice/realtime, SLM/on-device, GraphRAG/vector DB, synthetic data, EU AI Act/GDPR/ISO 42001 and others); no docs site and no English version; bus factor is one.

## Task registry

| ID | P | Task | Depends on | Status | Owner | Updated | Acceptance criterion | Human decision | Evidence |
|---|---|---|---|---|---|---|---|---|---|
| T00 | P0 | Remediation registry and baseline | — | done | agent-assisted | 2026-12-09 | Registry and log created; `check_docs` pass | — | `docs/plans/remediation.md`, `docs/plans/remediation-log.md` |
| T01 | P0 | License | T00 | done | agent-assisted | 2026-12-09 | `LICENSE`, `NOTICE`/third-party, section in README; `check_docs` pass | MIT (chosen 2026-12-09) | `LICENSE`, `docs/reference/third-party.md`, README |
| T02 | P0 | Green reference review | T00 | done | agent-assisted | 2026-12-09 | 4 sources checked; baseline updated; `automate.py` PASS | Review confirmed; advisory not required | historical record; the source registry was removed 2026-12-11 (T32) |
| T03 | P0 | Packaging and version | T00 | done | agent-assisted | 2026-12-09 | `pyproject.toml`, entry point, `--version`, `CHANGELOG.md`; tests pass | No dev deps: stdlib only, setuptools backend | `pyproject.toml`, `CHANGELOG.md`, CI job `packaging`, `automate.py` PASS |
| T04 | P0 | Product scaffolding | T00 | done | agent-assisted | 2026-12-09 | CONTRIBUTING, SECURITY, CODE_OF_CONDUCT, issue templates, SUPPORT, GOVERNANCE | — | root documents, `.github/ISSUE_TEMPLATE/`, README |
| T05 | P0 | README and positioning | T01, T03, T04 | done | agent-assisted | 2026-12-09 | README answers 5 questions; demo; ROADMAP updated | Preview 0.1.0 (chosen 2026-12-09) | `README.md`, `docs/ROADMAP.md` |
| T06 | P0 | Legal/compliance map | T00 | done | agent-assisted | 2026-12-09 | EU AI Act/GDPR/ISO 42001 questions in the tracker; no conclusions; release limitation | Questions prepared; counsel answers remain an open dependency of the release | `docs/ai-engineering/legal-review-tracker.md`, `docs/MAINTENANCE.md`, `docs/README.md` |
| T07 | P1 | Citation policy | T05 | done | agent-assisted | 2026-12-10 | Decision on `AGENTS.md:4`; citations registry or inline links; QUALITY updated | ID registry without external links (chosen 2026-12-10) | `AGENTS.md`, `docs/QUALITY.md`, `docs/QUALITY.md`, `docs/agent-engineering/research-pipeline.md` |
| T08 | P1 | Expand sources | T02, T07 | done | agent-assisted | 2026-12-10 | +10–15 primary sources; sync; review log; reference green | 13 sources approved (2026-12-10) | materials incorporated into the guides; registry removed 2026-12-11 (T32) |
| T09 | P1 | Supply chain | T03, T04 | done | agent-assisted | 2026-12-10 | actions by SHA, Dependabot, CodeQL, secret scan, pin `@latest`, offline docs; CI green | Full set approved: CodeQL, Dependabot, local secret scan (2026-12-10) | `.github/workflows/*` (SHA pins), `codeql.yml`, `dependabot.yml`, `scripts/secret_scan.py`, `tests/test_secret_scan.py` |
| T10 | P1 | Python quality | T03 | done | agent-assisted | 2026-12-11 | ruff, mypy/pyright, coverage, CI; violations fixed | venv-only: `.venv` with Python 3.12.16 (owner's decision) | `pyproject.toml` (ruff config, dev extra), `pyrightconfig.json`, `scripts/coverage_report.py`, steps in `quality.yml` |
| T11 | P1 | Docs lint/link check | T03 | done | agent-assisted | 2026-12-10 | markdownlint + external link check; CI; no false positives | — | `.markdownlint-cli2.yaml`, `quality.yml` (lint step), formatted `remediation-log.md` |
| T12 | P1 | Evidence/case study | T02, T05 | done | agent-assisted | 2026-12-10 | reproducible before/after; metrics; limitations; tracked | — | `docs/case-studies/quality-gates.md`, `quality-gates.json`, `scripts/case_study_quality.py` |
| T13 | P1 | RAG example | T03, T12 | done | agent-assisted | 2026-12-10 | offline runnable RAG + tests + README + synthetic data | — | `examples/rag-offline/`, `tests/test_rag_example.py` |
| T14 | P1 | Agent/eval example | T03, T12 | done | agent-assisted | 2026-12-10 | runnable agent + fake tools + eval harness + tests | — | `examples/agent-eval/`, `tests/test_agent_eval.py` |
| T15 | P1 | Cost harness | T12 | done | agent-assisted | 2026-12-10 | script measures tokens/time/retries; tests; no prices | — | `examples/cost-harness/`, `tests/test_cost_harness.py` |
| T16 | P2 | Deepen RAG | T13 | done | agent-assisted | 2026-12-10 | vector DB/hybrid/rerank/GraphRAG; eval; security | Scope: toy hybrid/rerank/graph; real DB/GraphRAG → T31 | `examples/rag-offline/` (hybrid, eval, access), `tests/test_rag_example.py`, `tests/test_rag_eval.py` |
| T17 | P2 | Deepen training | T00 | done | agent-assisted | 2026-12-10 | PEFT/LoRA/DPO/RLHF/synthetic/distill/speculative; no prices | — | `docs/ai-engineering/training-and-adaptation.md`, `huggingface-peft`, `huggingface-trl` |
| T18 | P2 | Deepen multimodal | T00 | done | agent-assisted | 2026-12-10 | generation/understanding, voice/realtime, eval, privacy, limits | — | `docs/ai-engineering/multimodal-systems.md` |
| T19 | P2 | Trends: A2A + computer use | T07, T08 | done | agent-assisted | 2026-12-10 | 2 docs; sources; navigation | — | `docs/agent-engineering/agent-to-agent-protocol.md`, `computer-use-agents.md`, `google-computer-use` |
| T20 | P2 | Trends: SLM/on-device + long context/memory | T07, T08 | done | agent-assisted | 2026-12-11 | 2 docs; sources; navigation | — | `small-models-on-device.md`, `long-context-and-memory.md`, `ollama`, `onnxruntime` |
| T21 | P2 | Trends: observability + guardrails/red team | T07, T08 | done | agent-assisted | 2026-12-11 | 2 docs; sources; navigation | — | `observability.md`, `guardrails-and-red-team.md`, `opentelemetry-genai`, `owasp-genai` |
| T22 | P2 | Trends: spec-driven + AI product UX | T07, T08 | done | agent-assisted | 2026-12-11 | 2 docs; sources; navigation | — | `spec-driven-development.md`, `ai-product-ux.md`, `spec-kit`, `microsoft-hax` |
| T23 | P2 | Docs site | T05, T11 | done | agent-assisted | 2026-12-11 | Docs site: build + search + nav; CI build; deploy | MkDocs replaced by the stdlib generator `scripts/build_site.py` (PyPI unavailable); deploy permitted by the owner | `scripts/build_site.py`, `.github/workflows/docs-site.yml`, Pages enabled (workflow build) |
| T24 | P2 | English | T05, T07 | done | agent-assisted | 2026-12-11 | EN summary + README; scope note; links | Scope: EN summary in `README.en.md`, the deep guides remain Russian (owner's decision 2026-12-11) | `README.en.md`, links in `README.md`, a line in `docs/MAINTENANCE.md` |
| T25 | P2 | JSON Schema | T03 | done | agent-assisted | 2026-12-11 | `task.schema.json`; `sdlc` validation; tests; migration | — | `docs/sdlc/task.schema.json`, `scripts/sdlc.py`, 6 schema tests |
| T26 | P2 | CLI UX | T03 | done | agent-assisted | 2026-12-11 | `--version`, `init`, help, exit codes, JSON consistency; tests | — | `scripts/sdlc.py`, `docs/sdlc/README.md`, 7 CLI tests |
| T27 | P2 | Governance/bus factor | T04 | done | agent-assisted | 2026-12-11 | GOVERNANCE, maintainers, labels, good-first-issues, review | The owner assigned self-review instead of an external reviewer | `docs/plans/self-review-1.0.0.md`, labels `quality-gates`/`docs-site`, issues #2 and #3, updated `GOVERNANCE.md` |
| T28 | P2 | Product decision | T05 | done | agent-assisted | 2026-12-11 | positioning doc: methodology vs CLI vs SaaS | Positioning: methodology + CLI (owner's decision 2026-12-11) | `docs/POSITIONING.md` |
| T29 | P0 | Release v0.1.0-preview | T01–T06 | done | agent-assisted | 2026-12-11 | full P0 audit, CHANGELOG, release notes, tag; all checks pass | Permission for tag/release received 2026-12-11 | `docs/plans/release-audit-0.1.0-preview.md`, tag `v0.1.0-preview`, GitHub release, CHANGELOG `[0.1.0-preview]` |
| T30 | P2 | Release v1.0.0 | all P1/P2 | done | agent-assisted | 2026-12-11 | full audit, all checks, docs site, evidence, tag | Permission for release received 2026-12-11 | tag `v1.0.0` on `145c9ae`, GitHub release, `CHANGELOG.md` `[1.0.0]`, Pages deploy |
| T31 | P2 | Real vector DB/GraphRAG | T16 | done | agent-assisted | 2026-12-11 | real embeddings/vector DB, entity graph, eval on a real corpus | Apple on-device provider; remote — by key | `examples/rag-real/`, `tests/test_rag_real.py`, eval of 14 questions |
| T32 | P1 | Remove links to third-party repositories and fingerprints | T08, T22 | done | agent-assisted | 2026-12-11 | remove the source registry, fingerprints, mentions of third-party repositories; keep the conclusions | Owner's decision 2026-12-11: repositories and fingerprints are not mentioned, the meaning is preserved | `docs/QUALITY.md`, `docs/ecosystem/repository-patterns.md`, `docs/reference/` (except third-party), registry scripts and workflow removed |
| T33 | P2 | Raise the coverage threshold | T10 | done | agent-assisted | 2026-12-11 | tests for tooling and examples; threshold 85% | closed good-first-issue #2 | `scripts/coverage_report.py --min 85`, actual 89.8%, CI `quality.yml` |
| T34 | P2 | English summary in the SDLC README | T24 | done | agent-assisted | 2026-12-12 | 10–15 lines, links to artifacts, CLI contract; lint and check_docs pass | closed good-first-issue #3 | `docs/sdlc/README.md` (English summary section), issue #3 |
| T35 | P1 | Reliability and freshness check | T07, T10 | done | agent-assisted | 2026-12-12 | skill and read-only agent; 14-day window; stale blocks release; lint and check_docs pass | owner's decision 2026-12-12 | `.opencode/skills/claim-freshness/`, `.opencode/agents/freshness-reviewer.md`, `docs/QUALITY.md` |
| T36 | P0 | English-canonical migration | T24, T35 | done | agent-assisted | 2026-12-12 | All canonical Markdown in English; complete Russian copies; parity and Cyrillic-leak checks in CI; docs site language switch | owner's decision 2026-12-12: English is canonical, Russian is a maintained secondary translation | `docs/TRANSLATION.md`, `scripts/check_translations.py`, `tests/test_check_translations.py`, `docs/ru/**`, `*.ru.md`, `examples/ru/**`, `build_site.py` |
| T37 | P1 | Safe translation scaffolding | T36 | done | agent-assisted | 2026-12-13 | Existing translations preserved; no recursive Russian copies; checked Git invocation; regression tests and idempotence verification | Repository improvement request | `scripts/create_ru_copies.py`, `tests/test_create_ru_copies.py`, `docs/TRANSLATION.md` |
| T38 | P1 | Repair bilingual site language switches | T36, T37 | done | agent-assisted | 2026-12-13 | Canonical mappings round-trip; Russian root pages built; no language switches to missing pages; bilingual integration test | Repository improvement request | `scripts/check_translations.py`, `scripts/build_site.py`, `tests/test_build_site.py`, `tests/test_check_translations.py` |
| T39 | P1 | Audit rendered links and repair sidebar home navigation | T38 | done | agent-assisted | 2026-12-13 | Audit generated internal targets and anchors; fix the highest-impact cause; language-aware relative home links and regression test | Repository improvement request | `scripts/build_site.py`, `tests/test_build_site.py`, `docs/plans/remediation-log.md` |
| T40 | P1 | Resolve remaining rendered content and asset links | T39 | done | agent-assisted | 2026-12-13 | Resolve 80 missing content/asset link occurrences; publish only intended documentation and assets; preserve secret exclusions; add regression coverage | Found in T39 audit | Explicit publication allowlists; symlink exclusion; nested search paths; build-time link/anchor gate; `scripts/check_site.py`, regression tests |
| T41 | P0 | Prevent destructive site output handling | T40 | done | agent-assisted | 2026-12-13 | No recursive deletion of existing output; source/external/symlink/unknown/modified paths refused; staged validation and safe rebuild tests | Repository safety improvement request | `scripts/site_output.py`, `scripts/build_site.py`, `tests/test_site_output.py`, `tests/test_build_site.py`, `docs/TRANSLATION.md` |
| T42 | P0 | Audit and constrain remaining cleanup paths | T41 | done | agent-assisted | 2026-12-13 | SDLC rollback preserves unrelated/modified/replaced files; exclusive writes refuse collisions; scratch allocation failures clean only owned temporary directories; regression tests | Repository safety improvement request | `scripts/sdlc.py`, `scripts/case_study_quality.py`, `tests/test_sdlc.py`, `tests/test_case_study.py`, `docs/sdlc/README.md` |
| T43 | P0 | Prevent search-result HTML injection | T40 | done | agent-assisted | 2026-12-13 | Safe DOM text rendering; confined result URLs; malicious-content regressions; real-browser verification of injection prevention and nested search | Repository security improvement request | `scripts/build_site.py`, `tests/search_dom_test.cjs`, `tests/test_search_js.py`, `docs/TRANSLATION.md` |
| T44 | P1 | Handle search index loading failures and retry | T43 | done | agent-assisted | 2026-12-13 | Loading and localized failure states with explicit retry; HTTP status checked before parsing; rejected requests, invalid JSON, and malformed index shapes handled; in-flight loads shared; no unhandled rejections; Node and real-browser recovery evidence | Search review found unhandled failures | `scripts/build_site.py`, `tests/search_dom_test.cjs`, `tests/test_search_js.py`, `docs/TRANSLATION.md` |
| T45 | P2 | Make generated heading IDs unique and audited | T44 | done | agent-assisted | 2026-12-13 | Duplicate headings receive `-2`, `-3`, … suffixes; site audit rejects repeated IDs and anchor names; changelog pages dropped from three repeated IDs each to zero; regression tests | Site audit found duplicate IDs | `scripts/build_site.py`, `scripts/check_site.py`, `tests/test_build_site.py`, `tests/test_check_site.py`, `docs/TRANSLATION.md` |
| T46 | P1 | Fit the published site to phone and tablet widths | T45 | done | agent-assisted | 2026-12-13 | Compact mobile padding and stacked pager; flex `main` can shrink and inline code wraps; 1024px horizontal overflow removed; verified at 320–1280px across content-heavy pages; CSS regression assertions | Published layout review at narrow widths | `scripts/build_site.py`, `tests/test_build_site.py` |
| T47 | P1 | Cover task-schema and CLI error paths | T46 | done | agent-assisted | 2026-12-13 | Tests for `$ref` resolution and failures, `uniqueItems`, `maxLength`, `maximum`, boolean/null/tuple types, `additionalProperties` schemas, symlinked/non-object schemas, semantic rules, artifact errors, and CLI failures; non-object refs no longer raise; nested uniqueness distinguishes booleans from numbers; sdlc coverage 84.8% → 96.9% | Least-covered module review | `scripts/sdlc.py`, `tests/test_sdlc.py` |
| T48 | P2 | Add site meta descriptions and color-independent content links | T47 | done | agent-assisted | 2026-12-13 | every page gets a bounded plain-text `meta description` from its first prose paragraph, with placeholder templates replaced by a localized fallback; content links are underlined, so color is not the only distinction; Lighthouse 1.0 accessibility/best-practices/SEO on five sampled pages | Lighthouse audit of the built site | `scripts/build_site.py`, `tests/test_build_site.py` |
| T49 | P2 | Serve robots.txt and a favicon without 404s | T48 | done | agent-assisted | 2026-12-13 | the build emits `robots.txt` and an inline SVG favicon at the site root, and every page links the icon with a depth-correct path; HTTP checks return 200 with `text/plain` and `image/svg+xml`; audit 250 pages, 33,654 references, 0 errors | HTTP 404s in the delivered build log | `scripts/build_site.py`, `tests/test_build_site.py` |
| T50 | P2 | Add a sitemap and an ICO favicon fallback | T49 | done | agent-assisted | 2026-12-13 | `--base-url`/`SITE_BASE_URL` emits an absolute `sitemap.xml` for all 250 pages and declares it in `robots.txt`; a generated 32×32 ICO fallback is linked and served; HTTP 200 for robots, sitemap, ICO, and SVG; 4 new regressions; workflow derives the Pages URL | T49 notes on the missing sitemap and `/favicon.ico` 404s | `scripts/build_site.py`, `tests/test_build_site.py`, `.github/workflows/docs-site.yml` |
| T51 | P2 | Add sitemap lastmod dates from git history | T50 | done | agent-assisted | 2026-12-13 | each sitemap entry gets `<lastmod>` from the newest commit touching its Markdown source, omitting the field when git history is unavailable; `check_site.py` validates sitemap XML, absolute locs, unique entries, and real ISO dates; all 250 pages dated; CI checks out full history; 7 new regressions | T50 recorded missing `lastmod` hints | `scripts/build_site.py`, `scripts/check_site.py`, `tests/test_build_site.py`, `tests/test_check_site.py`, `.github/workflows/docs-site.yml` |
| T52 | P2 | Check sitemap coverage against published HTML | T51 | done | agent-assisted | 2026-12-13 | Offline audit rejects unexpected or duplicate page URLs and reports omitted HTML pages; regression covers project prefixes and encoded filenames | T51 audited sitemap structure only | `scripts/check_site.py`, `tests/test_check_site.py` |
| T53 | P2 | Reject a declared but missing sitemap | T52 | done | agent-assisted | 2026-12-13 | Offline audit fails when `robots.txt` declares `sitemap.xml` and the file is absent; previews without a declaration still pass | T52 returned early if the sitemap was absent | `scripts/check_site.py`, `tests/test_check_site.py` |
| T54 | P2 | Generate both favicon formats from one mark | T53 | done | agent-assisted | 2026-12-13 | SVG and ICO use shared geometry and colors; a build regression changes the mark and inspects both generated files | Separate favicon definitions could drift | `scripts/build_site.py`, `tests/test_build_site.py` |
| T55 | P2 | Pass the Pages base URL as a shell argument | T54 | done | agent-assisted | 2026-12-13 | Build step receives the resolved URL through its environment and passes it as one quoted argument | Workflow embedded the resolved URL in shell source | `.github/workflows/docs-site.yml` |
| T56 | P2 | Validate the Pages base URL before generating crawler files | T55 | done | agent-assisted | 2026-12-13 | The build rejects credentials, invalid ports, control characters, and other malformed URL inputs; the workflow resolves the URL within the build step | Invalid base URLs could reach generated crawler files or the step output | `scripts/build_site.py`, `.github/workflows/docs-site.yml` |
| T57 | P1 | Make the CLI usable outside the source checkout | T56 | done | agent-assisted | 2026-12-13 | The wheel includes the schema and templates; installed CLI works in a consumer project's `work/` directory; CI checks the wheel in a separate workspace | Editable install was required to find resources | `pyproject.toml`, `scripts/sdlc.py`, `.github/workflows/quality.yml` |

## Decisions taken

- **2026-12-09 — T01.** MIT license chosen for code and documentation. Copyright holder: `vampsolja`.
- **2026-12-09 — T02.** 4 changed sources checked, baseline updated, advisory not required.

## Blockers

- **T06 — legal review.** Preparing the tracker is not blocked, but the final conclusions are made by a qualified specialist. Until then the status remains `pending counsel` or `not assessed`.
- **Public repository.** The commit history is available to everyone; secrets and personal materials are prohibited in the history.
- **T23 — docs site.** Access to PyPI (MkDocs and theme) and explicit permission to deploy are required; without them only a local static build after installing dependencies is possible.
- **Public repository (2026-12-11).** The repository was made public by the owner; secrets and personal materials must not be added to the history.

## Release acceptance criteria

### v0.1.0-preview

- All P0 closed or waived with an owner and a date.
- Audit and release notes: [release-audit-0.1.0-preview.md](release-audit-0.1.0-preview.md).
- `automate.py` PASS.
- LICENSE, SECURITY, CONTRIBUTING, CHANGELOG present.
- README answers 5 questions.
- No secrets, local paths or red checks.
- Legal review either closed or explicitly limits the release.

### v1.0.0

- All P1/P2 closed or waived.
- CI green, including reference review, lint, types and coverage.
- There is a runnable example and a measured case study.
- Docs site builds and deploys; English summary is available.
- JSON Schema and CLI UX are ready.
- Trend gaps are closed or explicitly moved out of scope with an owner.
- Review: self-review against the checklist ([self-review-1.0.0](self-review-1.0.0.md)); external review is a recommendation for the next major.

## Task execution rules

### Documentation

- Russian language, English API and technical names are preserved.
- Internal links are relative; external addresses are not added to Markdown until `T07`.
- No changing prices, ratings, model tables or tariffs.
- Claims are labeled according to `docs/QUALITY.md`.
- Fast-changing pages are updated in `docs/MAINTENANCE.md`.
- After edits, `python3 scripts/check_docs.py` is run.

### Code

- The style of the surrounding code is preserved and tests are added.
- Narrow checks first, then the full unit test suite.
- No new runtime dependencies are added.
- Dev dependencies are pinned only, documented, and added after permission.
- `--help`, README and CHANGELOG are updated if behavior changes.

### CI and security

- Minimal `permissions`.
- Actions are pinned by SHA.
- Secrets do not get into logs and artifacts.
- Network checks are moved to a separate opt-in job; unit tests run offline.
- New actions and dependencies require human permission.

## Log entry format

After each task, an entry is added to `docs/plans/remediation-log.md`:

```text
## YYYY-MM-DD — Txx — done|blocked|waived

What changed:
- ...

Checks:
- command -> exit code -> key output

Evidence:
- ...

Residual risk / limitations:
- ...

Rollback:
- ...

Next task:
- Tyy (do not start in this run)
```

## Next step

- `T29` closed: owner permission received, a full run performed, tag `v0.1.0-preview` and GitHub release created.
- Audit and release notes: [release-audit-0.1.0-preview.md](release-audit-0.1.0-preview.md).
- `T10`, `T23`, `T24`, `T27` and `T28` closed 2026-12-11; decisions recorded in the log.
- `T30` closed: all P0/P1/P2 tasks completed, `v1.0.0` released (tag, GitHub release, docs site).
- `T32` closed: the source registry, fingerprints and mentions of third-party repositories removed; conclusions incorporated into the guides, QUALITY policy preserved.
- `T33` closed: coverage threshold raised to 85% (actual 89.8%), CI checks it on every run.
- `T34` closed: English summary added to `docs/sdlc/README.md`.
- `T35` closed: skill `claim-freshness` and subagent `freshness-reviewer` with a 14-day freshness window added.
- Tag, GitHub release and publication are prohibited without separate permission.
