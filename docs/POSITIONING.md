# Product positioning

- Status: the owner decision from 2026-12-11 (task `T28`) defines the product scope. The commercial and adoption experiments below are proposals, not commitments.
- Positioning: **methodology + local CLI**. The open, MIT-licensed product is an evidence-first quality control layer for AI development, with an AI SDLC knowledge base and the `sdlc` tooling. An agent reports work; the CLI checks the recorded evidence and gate state; the maintainer makes release decisions.

## What is the product

1. **Methodology.** Guides on the AI system lifecycle, artifact templates, source quality policy, legal/compliance tracker.
2. **`sdlc` CLI.** Local tool: task workspaces, JSON Schema, gates, evidence checks, schema migration, learning records. Installed from the checkout, runs without network or runtime dependencies.
3. **Runnable examples.** RAG (offline and on a real corpus), agent/eval, cost harness — reference procedures that can be reproduced and adapted.

## What is not the product

- **A SaaS platform.** There is no hosted service, accounts, tenants, billing or web UI. If a SaaS appears later, it is a separate product with its own backlog, not an evolution of this repository.
- **A ready-made CI platform.** Workflows in `.github/` check this repository; they can be copied, but they are not delivered as a service.
- **A compliance substitute.** The materials are not a legal opinion; legal review remains with the relevant specialist.

## Who we serve and how we measure success

- Existing audience: engineers and tech leads adopting AI features, ML/AI specialists, and teams standardizing agent workflows.
- Initial buyer hypothesis: the tech lead or maintainer of a small team already using a coding agent in a Git repository, spending time checking completion claims, regressions and release readiness. The developer is the user; the person responsible for releases is the likely buyer.
- First-use value: the team can initialize one task in its own repository, record checks against the exact revision and identify what still blocks release without changing its preferred coding agent. Success is a useful, repeatable check rather than merely a green badge or another prompt library.
- Measure time to first useful check, verified tasks, repeat usage, review effort and rework. Count failed attempts and maintenance effort when comparing against the manual process. Do not infer willingness to pay from stars, downloads or a passing synthetic test.

## Capability and evidence boundaries

This matrix describes repository capabilities and the scope of their recorded evidence, not simultaneous support for every agent product.

| Capability | Current scope and evidence | Next validation |
|---|---|---|
| Local task state and gates | CLI owns task artifacts, checks and explicit gate decisions; the [reference task](../examples/sdlc-demo/README.md) is runnable offline. | Repeat in an externally maintained project. |
| Local MCP | Stdio server exposes task creation, status, checks and evidence recording. Evidence supplied by the client is caller-reported. | Verify each real MCP client independently. |
| OpenCode and DeepSeek Harness | Managed adapters exist; their runtime controls are scoped to the documented macOS profiles. See the [lifecycle pilot](sdlc/lifecycle-pilot.md). | Rerun against the target installation and document its actual limits. |
| Other agent clients | The external runner and generic command adapter provide extension points. Starter profiles are examples, not bundled or certified integrations. | Start with Codex and Claude Code, then evaluate Cursor, Gemini/Antigravity and other clients according to pilot demand. |
| Cross-client contract | [Conformance](sdlc/conformance.md) compares CLI, MCP and a fake command application. Matching evidence fields do not establish equal trust or real-client compatibility. | Add reproducible evidence for each client, including permissions, errors and recovery. |
| Quality and effort | [Local quality gates](case-studies/quality-gates.md) demonstrate synthetic defect coverage, not measured savings on real AI development. | Run controlled, comparable tasks with independent evaluation and maintainer review. |

The core can run offline without a separate LLM API; integrations may use their own providers, network or paid services. The CLI checks recorded artifacts and gate decisions; it does not establish that every caller-reported command was actually executed, eliminate defects, certify compliance or replace human review.

## Commercial hypotheses and adoption funnel

Keep the existing MIT code and documentation open. Offer paid work around adoption rather than charging for access to the existing open-source core. All offers below require owner approval, and demand has not been established.

| Hypothesis | Value to the buyer | Evidence of demand |
|---|---|---|
| Community edition | Local CLI, documentation, examples and existing integrations, distributed under their existing licenses. | Independent teams complete a real check and use it again. |
| Fixed-scope audit | Review one repository's agent workflow and deliver prioritized, reproducible quality findings. | A maintainer accepts a paid pilot and the audit deliverable. |
| Implementation service | Configure task templates, required checks and integration with the team's existing CI and agent tools. | A team pays for an implementation and continues using the workflow. |
| Optional team tooling | Potential separate commercial tooling for cross-repository local dashboards, policies and review history. Not available today. | Recurring need validated in paid pilots and ongoing support demand. |

Proposed funnel: a reproducible demo leads to installation, a useful check on a real change, repeat usage, and then an opt-in conversation about a paid audit or implementation. Validate the service first; do not build a hosted billing platform or a premium dashboard before establishing demand. Collect only information voluntarily supplied by maintainers; the local product does not require usage telemetry.

For the first four-week experiment, aim for 10 independent installations, 5 maintainer conversations and 2 paid pilots. These are proposed learning targets, not forecasts. An installation counts only when a maintainer confirms it works in their repository; conversations and paid pilots count separately. Track conversion and time to first useful check in an opt-in record. If people install but do not reach a useful check, improve onboarding. If check users do not return, examine task fit and review cost. If users return but no team needs paid assistance, revise the buyer or offer before expanding commercial tooling.

## Implications for releases

- `v1.0.0` fixes the CLI contract and `task.json` schema v2 format: backward-compatible changes until `1.1.0`, breaking changes only with a major version.
- The docs site is a methodology showcase, not the product; deployment does not create SaaS obligations.
- Delivery: Git tag and GitHub release. Publishing to PyPI is possible later as a convenience channel and does not change the positioning.
