# Keeping content current

The pages below contain information that depends on the product version, provider terms, legislation, or external sources. The date means the last verification, not a guarantee of indefinite accuracy.

| Material | What becomes stale | Last verified | Re-verification trigger |
|---|---|---|---|
| [OpenCode skills and agents](opencode/skills-and-agents.md) | Discovery, configuration fields and behavior of OpenCode V2 | 24.11.2026 | OpenCode update; before migration |
| [MCP and integrations](mcp/README.md) | Server status, permissions and overhead | 26.11.2026 | Configuration or server version change |
| [Repository practices](ecosystem/repository-patterns.md) | Structure and mechanisms of third-party projects | 24.11.2026 | Quarterly, or on a substantial project change |
| [Agents and cost](agent-engineering/harnesses-and-costs.md) | Provider terms, allowance, limits | 30.11.2026 | Before purchase, setup or provider change |
| [AI SDLC Control Plane](sdlc/README.md) | CLI, gates, autonomy policy, templates and example | 02.12.2026 | On changes to `scripts/sdlc.py` or templates |
| [Coverage threshold](../scripts/coverage_report.py) | `--min` value and measurement scope | 11.12.2026 (threshold 85%) | When adding new tooling or an example |
| [Translation policy](TRANSLATION.md) | Canonical language, Russian layout, parity checker | 12.12.2026 | On changes to the translation rules, script or CI step |
| [Project MCP tools](mcp/README.md) | Graphify/Headroom package versions, local configuration and egress settings | 07.12.2026 | Before an upgrade or MCP config change |
| [InfoSec and legal readiness](ai-engineering/infosec-and-legal.md) | Applicable requirements and wording | 30.11.2026 (intake) | Before release, on a jurisdiction or product change |
| [Legal review tracker](ai-engineering/legal-review-tracker.md) | Status of counsel questions, evidence and release limitation | 09.12.2026 (structure expanded; no counsel answers) | On every scope change or counsel answer |

## Rules

- Do not keep current prices, ratings or model tables in guides; state where and when to verify them.
- Date the verification and record the version/scope; do not move the date without re-verification.
- When a source changes, verify the primary source first, then update the authored text, and only after that mark the review.
- Legal and industry requirements are verified by a qualified specialist; the repository prepares questions and evidence.
