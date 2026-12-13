# Self-review 1.0.0

- Date: 2026-12-11.
- Performed by: agent, by the owner's decision (task `T27`); no external reviewer was involved.
- Scope: the entire repository against the `v1.0.0` criteria from the [remediation registry](remediation.md).
- Method: reading the diff history `v0.1.0-preview` → `main`, running all checks, reviewing every new artifact, and looking for inconsistencies between documentation and code.

## Findings and actions

| # | Finding | Severity | Action |
|---|---|---|---|
| 1 | 91 ruff violations (SIM117, EXE001, ISC004, TRY004, etc.) after the linter was enabled | medium | All fixed; ruff config added to `pyproject.toml`; scripts received the executable bit |
| 2 | 66 pyright errors (typing of `dict[str, object]`, Optional, ModuleSpec) | medium | All fixed; `pyrightconfig.json` added (basic, Python 3.12) |
| 3 | Coverage was not measured | high | `scripts/coverage_report.py` added (stdlib trace), threshold 50%, actual 60.9% |
| 4 | CodeQL 5 alerts after the first run | medium | Closed by code changes, 0 open (log 2026-12-11) |
| 5 | Packaging smoke in CI failed with exit 3 | high | Workflow fixed; Quality green |
| 6 | `try/except Exception` in the sync script | low | Narrowed to `URLError, OSError, RuntimeError` (the script was removed 2026-12-11 together with the source registry, T32) |
| 7 | The sync script changed module constants without checking `ModuleSpec` | low | Asserts added, tests updated (the script was removed 2026-12-11, T32) |
| 8 | CHANGELOG `[Unreleased]` did not reflect the preview release | low | `[0.1.0-preview]` section created; `[Unreleased]` is empty |
| 9 | The README quick start mentioned only `new` | low | README updated to `init` earlier (T26) |

## Residual risks (do not block 1.0.0)

1. **Bus factor.** One owner; critical only for operations outside git (settings, Pages, billing). Mitigation: all checks are reproducible, decisions are recorded in the log.
2. **Coverage 60.9%.** Below 70%; the task was moved to issue #2 with a plan for `v1.1.0`.
3. **Russian-language guides.** Deep content is not translated (decision on `T24`); an English summary is available.
4. **Legal review.** Counsel answers on `T06` have not been received; the documentation explicitly marks the boundary. For an AI product in the owner's jurisdiction, an applicability check remains mandatory before commercial use.
5. **rag-real eval.** The numbers depend on the macOS model version; they are documented as a measurement of 2026-12-11, not as a guarantee.
6. **Docs site.** A stdlib generator instead of MkDocs (PyPI unavailable); search and nav are limited compared to Material.

## Verdict

The repository meets its own `v1.0.0` criteria: all P0/P1/P2 are closed or moved to tasks/decisions, CI is green (quality, code scanning, reference review, automation), the CLI contract and `task.json` schema v2 are fixed, the examples are reproducible, and the documentation is checked by linters. Recommendation: the `v1.0.0` release is acceptable; external review — at the next major or a substantial change of gates.
