# Repository Currency Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans to implement the plan task by task. Record completed checks and limitations.

**Goal:** Update the repository against current evidence while preserving existing contracts.

**Architecture:** Audit sources and compatibility before making targeted changes. Validate each independent change and finish with packaging, integration and repository-wide checks.

**Tech Stack:** Python 3.12, OpenCode V2, MCP, Markdown, GitHub Actions.

**Spec:** [Approved design](../specs/2026-12-28-repository-currency-design.md).

## Global Constraints

- Preserve user-facing behavior, existing schemas, gate semantics and privacy; do not use paid models.
- Verify claims from primary sources and date them; do not include external addresses in repository Markdown.
- Keep unverified claims and outstanding owner decisions explicit; do not manufacture approval.
- Test packaging in a clean project and run Markdown lint only after tests finish.

## Review Focus

- Existing MCP clients: verify initialization and tool calls with existing protocol versions and actual clients.
- Old manifests and schema: run migration and validation tests against existing fixtures.
- Pending gates: verify existing exit codes and completed example behavior.
- Unavailable sources: retain unverified status instead of advancing verification dates.
- Installed wheel and OpenCode: exercise clean installation and plugin smoke independently of source checkout.

## Tasks

### 1. Inventory and source verification

**Files:** `docs/MAINTENANCE.md`, `docs/QUALITY.md`, relevant English and Russian guides.

- [ ] Inventory dated claims, dependencies and open dependency updates; record actual source status and compatibility concerns.
- [ ] Check primary sources for each changed volatile claim; update only supported claims and corresponding translations.
- [ ] Run `python3 scripts/check_docs.py` and `python3 scripts/check_translations.py`; both must pass.

### 2. Compatibility and dependency updates

**Files:** `src/sdlc/`, `plugins/opencode/`, `.github/workflows/`, `pyproject.toml`, affected tests.

- [ ] Compare supported behavior and dependency changes with current primary documentation before selecting updates.
- [ ] For each confirmed defect or compatible change, add a meaningful failing regression check, implement the fix and rerun it.
- [ ] Exercise existing MCP, migration, gate and OpenCode tests; retain old contracts and flag changes that cannot be reconciled.
- [ ] Run `uvx --from ruff==0.17.8 ruff check src scripts examples tests` and `npx --yes pyright@1.1.410 src scripts examples tests`, adjusting pinned commands only when a compatible upgrade is verified.

### 3. Site and project instructions

**Files:** `scripts/build_site.py`, relevant site tests, English and Russian docs.

- [ ] Check whether reviewed project skills and translated counterparts are included consistently; add a regression check and a minimal fix if needed.
- [ ] Build with `python3 scripts/build_site.py --out site` and run `python3 scripts/check_site.py --site site`; both must pass.

### 4. Final verification and independent review

**Files:** changed files and existing test suite.

- [ ] Run Python 3.12 `python -m unittest discover -s tests -p 'test_*.py'`, source `PYTHONPATH=src python -m sdlc check --all`, and `python scripts/secret_scan.py`; record skips and exit codes.
- [ ] Run `npx --yes markdownlint-cli2@0.24.2 "**/*.md"` after tests; require no issues.
- [ ] Build and install the wheel in a clean temporary project, run conformance checks and the OpenCode plugin smoke with installed `sdlc` on PATH.
- [ ] Request independent review, fix confirmed findings, rerun affected checks and inspect CI before reporting completion. Do not mark external review, legal review or controlled pilot complete without their evidence.
