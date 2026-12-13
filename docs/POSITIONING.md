# Product positioning

- Status: owner decision from 2026-12-11 (task `T28`).
- Positioning: **methodology + local CLI**. The product is an open repository with an AI SDLC knowledge base and the `sdlc` tooling.

## What is the product

1. **Methodology.** Guides on the AI system lifecycle, artifact templates, source quality policy, legal/compliance tracker.
2. **`sdlc` CLI.** Local tool: task workspaces, JSON Schema, gates, evidence checks, schema migration, learning records. Installed from the checkout, runs without network or runtime dependencies.
3. **Runnable examples.** RAG (offline and on a real corpus), agent/eval, cost harness — reference procedures that can be reproduced and adapted.

## What is not the product

- **A SaaS platform.** There is no hosted service, accounts, tenants, billing or web UI. If a SaaS appears later, it is a separate product with its own backlog, not an evolution of this repository.
- **A ready-made CI platform.** Workflows in `.github/` check this repository; they can be copied, but they are not delivered as a service.
- **A compliance substitute.** The materials are not a legal opinion; legal review remains with the relevant specialist.

## Who we sell to and how we measure success

- Primary audience: engineers and tech leads adopting AI features, and teams standardizing the process through agents.
- Success is measured by usage: the number of tasks that passed `sdlc check`, template adoption in other repositories, green local gates and CI.
- Product metrics do not include prices, rankings or model tables; volatile data is rechecked against the primary source.

## Implications for releases

- `v1.0.0` fixes the CLI contract and `task.json` schema v2 format: backward-compatible changes until `1.1.0`, breaking changes only with a major version.
- The docs site is a methodology showcase, not the product; deployment does not create SaaS obligations.
- Delivery: Git tag and GitHub release. Publishing to PyPI is possible later as a convenience channel and does not change the positioning.
