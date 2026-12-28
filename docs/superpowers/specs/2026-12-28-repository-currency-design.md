# Repository currency update

## Intent and scope

Review the repository for current, verifiable guidance and working integrations while preserving existing user-facing contracts. Cover source code, packaged CLI and MCP/OpenCode integrations, dependencies, CI, site, English documentation and Russian counterparts. Treat passing tests as evidence about their tested scenarios, not proof that all external claims are current.

## Approaches

The owner selected a compatibility-preserving update. It checks current primary sources and existing behavior, applies compatible changes with regression tests, and identifies changes that cannot be made compatibly. The alternative permits breaking migrations and would require separate migration decisions; it was not selected.

## Design

1. Inventory version-sensitive claims, dependencies, protocol versions, open dependency updates and release evidence. Record verification dates only after checking the relevant source or reproducing behavior; mark unavailable or ambiguous claims unverified rather than guessing. Keep external addresses and machine-local paths out of repository Markdown.
2. Review dependency and workflow updates against their primary documentation, existing constraints and checks. Use pinned versions and preserve supported behavior. Investigate failed checks before applying updates. Do not use paid models.
3. Compare the MCP and OpenCode integrations against their applicable specifications and actual supported clients. Maintain a compatibility matrix for existing clients, installed wheels and the plugin; verify existing manifest versions, schema and templates, exit codes, CLI output, privacy guarantees and gate semantics. Protocol negotiation changes require real client interoperability and error-path tests, not just changing a version string. Escalate genuinely incompatible changes separately.
4. Update documentation, translations and the site reference inventory consistently. Preserve historical observations as historical; do not turn them into fresh claims without rechecking. Legal conclusions remain subject to qualified review.
5. Verify Python 3.12 tests, documentation and translation checks, Markdown lint after tests, Ruff, Pyright, source gate checks, site build and audit, clean wheel installation and OpenCode plugin smoke. Run an independent review and inspect CI. Record failures, skipped checks and unverified environments honestly.

Inspect pinned action SHAs and build and npm dependency changes for compatibility and supply-chain impact. Preserve unrelated working-tree changes and follow the site's owned-output rules.

## Boundaries

No automatic owner gate approvals, fabricated measurements, release, new paid service, destructive migration or changes to unrelated repositories. Controlled gate measurement and a consuming-project pilot remain open until their required participants and evidence exist. Publishing changes to the already authorized repository is separate from declaring a product release.

## Acceptance and rollback

Each changed claim or behavior has traceable evidence and an appropriate check; compatible existing workflows continue to pass. Unverified items remain explicitly open. Changes are grouped so individual updates can be reverted without discarding unrelated work. If an upstream change cannot be reconciled with compatibility, document the conflict and ask for a decision rather than silently breaking an integration.
