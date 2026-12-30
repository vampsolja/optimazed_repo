# Changelog

All notable changes to the project. The format is based on Keep a Changelog; versions follow SemVer.

## [Unreleased]

## [1.4.0] - 2026-12-31

### Added

- Reviewer quorum: `agent_may_close_gate` lets an agent close a gate only when three independent reviewers reach a majority pass for the same revision.
- A local stdio MCP server exposes task status, checks, task creation and caller-reported evidence. An owner can enable background scheduling and recovery using trusted routes.
- Shared agent instructions and a conformance runner compare CLI, MCP and command-adapter scenarios.
- Optional `--project-only` path checks for `sdlc status` and `sdlc check`, including project-scoped scans.
- Technology research records, review proposals and learning-record search, with offline freshness and snapshot checks.
- An opt-in HTTPS source probe restricted by the task's network allowlist; its result is unverified metadata.
- An opt-in bounded source watch can add changed sources to the automation report's human review queue.
- An explicit source inspection returns a bounded untrusted UTF-8 excerpt without persisting it.

### Changed

- Test evidence records the executed command arguments. Avoid passing secrets as arguments. Existing evidence without this field remains readable.
- CLI and MCP status results include gate decisions. The permission conformance case remains partial because their default path boundaries differ.

## [1.3.0] - 2026-12-23

### Added

- The product lives in a layered `src/sdlc/` package: `cli.py`, core modules for tasks, checks, evidence, cycles, workspaces, workers and scheduling, and an `adapters/` tier with a managed-adapter protocol.
- A data-driven command adapter for headless harnesses joins the managed OpenCode and DeepSeek adapters, with starter one-shot profiles and [adapter documentation](docs/sdlc/adapters.md).

### Changed

- The CLI moved from `scripts/sdlc.py` to `src/sdlc/cli.py`; the in-checkout invocation is `PYTHONPATH=src python3 -m sdlc ...` and the source check command is `python3 -m sdlc check`. Installed usage (`sdlc ...`) is unchanged, and there are no compatibility shims for the old flat module names.
- Shipped templates and product documentation reference the packaged CLI.

## [1.2.1] - 2026-12-17

### Fixed

- The managed DeepSeek gateway rejects asynchronous Bash lists before the harness can start a background command.

## [1.2.0] - 2026-12-17

### Added

- Schedule agents across OpenCode, DeepSeek Harness, and external adapters using one role-based queue.
- Follow clean Git commits during a continuous run and retain pending owner decisions across revisions.
- Run DeepSeek Harness on macOS with scoped writes, a restricted provider gateway, and task budgets.
- Record detached worker receipts and recover interrupted assignments without replaying them automatically.

## [1.1.0] - 2026-12-16

### Added

- Managed OpenCode on macOS applies task budgets, network policy and scoped edit and shell tools.
- Revision-scoped test and review evidence, review packet export, and explicit gate decisions.
- OpenCode tool-call reservations persist across plugin restarts.

- `scripts/gate_measurement.py` validates paired baseline/gated JSONL runs and aggregates time, defect and resource metrics offline, alongside the reproducible [gate-measurement protocol](docs/sdlc/gate-measurement.md); it reports no prices or currency.
- `sdlc gate <path> <gate>` records an explicit owner decision for one gate, validates the resulting manifest, supports `--json`, serializes concurrent updates, and atomically updates `task.json` without authenticating the owner or editing artifacts.
- The Quality CI `ai-sdlc-install` bundle combines the CLI wheel, OpenCode plugin, and license; the English and Russian quick starts document installation without a checkout.
- `sdlc evidence test` and `sdlc evidence review` store separate JSON evidence records with revision and caller-supplied metadata without changing gate statuses.
- The OpenCode plugin enforces `autonomy.max_tool_calls` for `sdlc_status` and `sdlc_check` per task and session in memory, after permission checks; direct CLI use and other tools remain outside the counter.
- Quality CI builds and audits the static documentation site on pull requests and pushes; README references to excluded repository paths render as inline code.
- The offline site audit now verifies that each published HTML page appears exactly once in the sitemap and reports unexpected URLs and missing pages.

- Sitemap entries now carry `<lastmod>` dates taken from the newest commit per Markdown source, and the offline site audit validates sitemap XML, absolute locations, uniqueness, and ISO dates. The Docs site checkout fetches full history so dates stay per page.
- Static site emits an absolute `sitemap.xml` and declares it in `robots.txt` when `--base-url` or `SITE_BASE_URL` is set, and always serves a generated 32×32 ICO favicon fallback alongside the SVG icon. The Docs site workflow derives the deployed base URL.
- Static site emits `robots.txt` and an inline SVG favicon, and every page declares the icon with a depth-correct path; requests for both now return 200 instead of 404.
- Coverage threshold raised to 85% (actual 89.8%): tests for `check_docs.py`, `secret_scan.py`, `prompt_inventory.py`, `repo_map.py`, `case_study_quality.py`, `build_site.py`, and the RAG examples.
- English summary in `docs/sdlc/README.md`: purpose, CLI contract, exit codes, and links to artifacts.
- `claim-freshness` skill and read-only `freshness-reviewer` subagent: reliability checks and a 14-day freshness window for volatile claims; stale content blocks the release gate.
- Quality tools: ruff 0.17.7, pyright 1.1.410, stdlib coverage `scripts/coverage_report.py` with a configurable threshold; CI steps.
- Static docs site: `scripts/build_site.py` (99 pages, navigation, client-side search), `docs-site.yml` workflow with GitHub Pages deployment.
- Product positioning: `docs/POSITIONING.md` (methodology + CLI, not SaaS).
- `v1.0.0` self-review instead of an external reviewer: `docs/plans/self-review-1.0.0.md`, labels, and good-first-issue issues #2 and #3.
- All P0/P1/P2 tasks in the register are closed; `v1.0.0` fixes the CLI contract and `task.json` schema v2.
- English-canonical migration: all canonical Markdown, examples, skills, and agents are in English; complete Russian translations live under `docs/ru/`, `*.ru.md`, and `examples/ru/`.
- Translation policy in `docs/TRANSLATION.md`, parity checker `scripts/check_translations.py`, tests, and a CI step.
- The docs site builds English and Russian pages with a language switch.

### Fixed

- Preserved validation of system cards generated by the v1.0.0 templates after upgrading.

- SDLC `init` command hints quote POSIX workspace paths containing spaces or apostrophes.
- Non-editable CLI installs now bundle the task schema and templates, create tasks in the caller's `work/` directory by default, and can operate outside the source checkout.

- The site builder rejects malformed base URLs before writing crawler files, and the Docs site workflow resolves the URL in the build step.

- The SVG and ICO favicons now share one mark definition, including colors, rounded corners, and stroke geometry.

- The offline site audit now fails if `robots.txt` declares a missing `sitemap.xml`.

- Task schema validation now reports a non-object `$ref` target instead of raising, and unique-item checks distinguish booleans from numbers inside nested objects and arrays.
- The docs site now fits narrow screens: compact page padding, a stacked pager, and wrappable inline code prevent horizontal scrolling at phone and tablet widths, including the 1024px sidebar layout that previously overflowed on the Russian SDLC page.
- Repeated page headings now receive unique in-page IDs (`-2`, `-3`, …), and the site audit fails on duplicate IDs; the changelog pages previously repeated `added` and `changed` IDs.

### Changed

- Generated pages now carry a bounded plain-text `meta description` from their first prose paragraph, with localized fallbacks for placeholder-only templates; links in page content are underlined instead of distinguished by color alone.
- Search results now render titles, snippets, loading, failure, and empty messages as text rather than HTML; unsafe or out-of-site result URLs and malformed index entries are rejected. Added executable malicious-content regressions.
- Search now reports loading and localized failure states with a retry button; rejected requests, HTTP error statuses, invalid JSON, and malformed index shapes fail once without unhandled rejections, and in-flight loads are shared.
- SDLC creation now uses exclusive writes and ownership-checked, nonrecursive rollback; case-study scratch contexts also clean up when the second allocation fails.
- Site builds no longer recursively delete output directories. Source, external, symlinked, unowned, or edited outputs are refused; staged builds use a hash-verified ownership manifest and file-scoped updates.
- Resolved omitted site policies, reviewed reference pages, and allowlisted downloads; fixed nested search asset paths. Site builds now fail on broken local links, assets, or anchors; `scripts/check_site.py` also runs the audit independently.
- Fixed sidebar home links on nested documentation and example pages; Russian pages retain their language when returning home, with an English fallback for partial builds.
- Fixed bilingual site navigation: restored Russian-to-English documentation paths, included Russian root pages, and omitted language switches without a published counterpart.
- Translation scaffolding now preserves existing files and symlinks, skips Russian source paths, and works independently of the caller's working directory.
- `docs/QUALITY.md`: rules for working with primary sources without a registry; `docs/ecosystem/repository-patterns.md` is anonymized without losing conclusions.
- The RAG example corpus, questions, output, and tests are in English; the lexer keeps optional Russian ending normalization.

### Removed

- The external-source registry, fingerprints, synchronization scripts, and workflow were removed; references to third-party repositories were removed from the documentation, while the conclusions were preserved.

## [1.0.0] - 2026-12-11

### Added

- Remediation register and execution log in `docs/plans/`.
- Supply chain: actions pinned by SHA, Dependabot and CodeQL added, local `scripts/secret_scan.py`.
- `markdownlint-cli2` with rules in `.markdownlint-cli2.yaml`; the check runs locally and in CI.
- A case study of quality-gate coverage with a reproducible script and a metrics artifact.
- An offline RAG example: hybrid retrieval, rerank, access filtering, graph expansion, an eval set, and tests without runtime dependencies.
- An offline agent/eval example: fake read-only tools, allowlist, tracing, refusal, and an eval harness on synthetic scenarios.
- A cost harness: parsing JSONL traces with tokens, time, and retries, without prices or currencies.
- A deeper training guide: PEFT/LoRA, preference optimization and RLHF, synthetic data, distillation, and speculative decoding; sources `huggingface-peft` and `huggingface-trl` added.
- Deeper multimodal material: understanding and generation, frame sequences, voice and real-time, privacy and provenance.
- Material on A2A and computer use; sources `a2a-protocol` and `google-computer-use`.
- Material on small on-device models and long context/memory; sources `ollama` and `onnxruntime` verified.
- Material on AI system observability and guardrails/red team; sources `opentelemetry-genai` and `owasp-genai`.
- Material on spec-driven development and AI product UX; sources `spec-kit` and `microsoft-hax`.
- JSON Schema for `task.json` and structural validation in `scripts/sdlc.py`; v1 migration is covered by tests.
- The CLI gained `init` (alias `new`), `--json` for `init`, `status`, `learn`, and `migrate`, consistent exit codes, and a documented contract.
- A RAG example on a real corpus: on-device embeddings, SQLite vectors, BM25, an entity graph, and eval on the documentation.

### Fixed

- The packaging smoke test in CI checks the documented exit code `3` for open gates and code `1` for `check`.

## [0.1.0] - 2026-12-09

### Added

- MIT license for code and documentation.
- Inventory of third-party material in `docs/reference/third-party.md`.
- `pyproject.toml` packaging and the `sdlc` console entry point.
- The `sdlc --version` flag.
- A CLI installation section in the README.

### Changed

- The baseline reference review was updated after checking four changed sources.
