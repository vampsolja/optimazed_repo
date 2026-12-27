# Documentation map

## Practical guides

[Project development prompt](project-prompt.md) describes the overall objective and technology-learning process.

| Section | Contents | Status |
|---|---|---|
| [AI SDLC Control Plane](sdlc/README.md) | Full cycle, gates, artifact templates, CLI and a demo example | Product; verified by `sdlc check` |
| [Project automation](automation.md) | Weekly checks, summary report and human review queue | Automated; a human makes decisions |
| [Case study: quality gates](case-studies/quality-gates.md) | Local check coverage on synthetic samples: metrics and limitations | Measured 10.12.2026; recheck the numbers when checks change |
| [Offline self-learning example](../examples/learning-cycle/README.md) | Research, proposed lesson and source-change detection | Synthetic; human review remains pending |
| [Offline RAG example](../examples/rag-offline/README.md) | Hybrid retrieval, rerank, access filtering, graph expansion and eval on a synthetic corpus | Example; not a production system |
| [RAG on a real corpus](../examples/rag-real/README.md) | On-device embeddings, SQLite vectors, BM25, entity graph and eval on the repository documentation | Example; macOS 14+ for the local provider |
| [Offline agent/eval example](../examples/agent-eval/README.md) | Fake tools, allowlist, step tracing and eval harness | Example; metrics are synthetic |
| [Cost harness](../examples/cost-harness/README.md) | Tokens, time and retries from JSONL traces without prices | Example; input is recorded runs |
| [LLM fundamentals](fundamentals/llm-core.md) | Tokens, context, inference, compression and local execution | Foundational guide without current model rankings |
| [Agents and cost](agent-engineering/harnesses-and-costs.md) | Harnesses, task cost, local models and security | Practical principles without price tables |
| [Model routing](agent-engineering/model-routing.md) | Phases, model choice, token budget, cache and metrics | Practical guide without price tables |
| [Agent workflow](agent-engineering/workflow.md) | Task framing, context, verification and report | Practical guide |
| [Custom skills design](agent-engineering/skills-design.md) | Contracts, context budget, routing, eval and maintenance | Practical guide |
| [Skill evaluation](agent-engineering/skill-evaluation.md) | RED/GREEN scenarios, activation, pressure tests and retry limitations | Practical guide without paid APIs |
| [Agent self-learning](agent-engineering/self-learning.md) | When and how to turn corrections and failures into verifiable rules, skills and tests | Practical guide |
| [Subagent workflow](agent-engineering/subagent-workflow.md) | Task brief, review package, fix loop and verification-before-completion | Practical guide |
| [A2A: agent interoperability](agent-engineering/agent-to-agent-protocol.md) | Agent Card, tasks, authentication, multi-tenancy and observability | Snapshot 10.12.2026; verify against the specification |
| [Computer use](agent-engineering/computer-use-agents.md) | The "snapshot → action → verification" loop, sandbox, injection, eval and step cost | Snapshot 10.12.2026; without model names and prices |
| [Repo map](agent-engineering/repo-map.md) | Cheap local map of files, tests, docs and entry points | Practical guide and CLI |
| [Research pipeline](agent-engineering/research-pipeline.md) | Source status, fanout, relevance, citations and honest no-finding | Practical guide |
| [Agent evaluation](agent-engineering/evaluation.md) | Own tasks, quality/cost/time metrics | Methodology without vendor lock-in |
| [OpenCode in the repository](opencode/README.md) | Navigation for OpenCode material for this project | Section index |
| [OpenCode optimization](opencode/token-optimization-plan.md) | Measurement, instructions, compaction, skills and MCP | Plan; verify configuration against current documentation |
| [OpenCode skills and agents](opencode/skills-and-agents.md) | Formats, discovery, roles and skill verification | Verified against the project configuration on 24.11.2026 |
| [Choosing MCP](mcp/README.md) | Selection principles, security and measuring benefit | Project practical policy |
| [MCP tool design](mcp/tool-design.md) | Tool contract, lifecycle, bounds, evidence and gateway | Practical guide |
| [Repository practices overview](ecosystem/repository-patterns.md) | Skills, workflow and context tools | Snapshots 24.11.2026 and 09.12.2026; without popularity ranking |
| [AI/ML lifecycle map](ai-engineering/README.md) | Full cycle of building and operating AI systems | Coverage and priority map |
| [Data for AI systems](ai-engineering/data-governance.md) | Provenance, quality, security, splitting and dataset operations | Practical procedure |
| [Training and adaptation](ai-engineering/training-and-adaptation.md) | PEFT/LoRA, preference optimization, synthetic data, distillation, speculative decoding, eval and release | Practical procedure; without prices and model rankings |
| [RAG and retrieval](ai-engineering/rag-systems.md) | Ingestion, indexing, search, grounded generation, eval and security | Practical procedure |
| [Small models and on-device](ai-engineering/small-models-on-device.md) | Quantization, runtimes, memory, heat, privacy and on-device eval | Snapshot 11.12.2026; without rankings and prices |
| [Long context and memory](agent-engineering/long-context-and-memory.md) | Window, working context, memory types, compression, eval and security | Snapshot 11.12.2026; verify limits against the model |
| [Serving and operations](ai-engineering/serving-and-operations.md) | Production serving, SLO, load, fallback, rollout, observability and privacy | Practical procedure |
| [AI system observability](ai-engineering/observability.md) | Traces, metrics, logs, attributes, privacy, SLO and telemetry cost | Snapshot 11.12.2026; verify attribute names against conventions |
| [Guardrails and red team](ai-engineering/guardrails-and-red-team.md) | Threat model, defense layers, injection, red team process and metrics | Snapshot 11.12.2026; does not replace a security review |
| [AI product UX](ai-engineering/ai-product-ux.md) | Capability disclosure, trust, control, refusals and UX metrics | Snapshot 11.12.2026; requires usability tests |
| [Spec-driven development](agent-engineering/spec-driven-development.md) | Specification as a contract, acceptance criteria, traceability and working with an agent | Snapshot 11.12.2026; the specific CLI is not fixed |
| [Agent gateway](ai-engineering/agent-gateway-operations.md) | Sessions, tenant isolation, capacity, metering, transport borders and graceful shutdown | Practical procedure |
| [AI system evaluation](ai-engineering/evaluation.md) | Offline/online eval, metrics, judges, safety testing and release gates | Practical procedure |
| [AI risk management](ai-engineering/risk-management.md) | Threat modeling, controls, eval gates, incidents and governance | Practical procedure; not legal advice |
| [Privacy and AI incidents](ai-engineering/privacy-and-incidents.md) | Data flows, logs, retention, containment, escalation and postmortem | Practical memo; verify local requirements |
| [InfoSec and legal readiness](ai-engineering/infosec-and-legal.md) | Security controls, provider/contract review and a checklist for a lawyer | Not an audit or legal opinion |
| [Legal review tracker](ai-engineering/legal-review-tracker.md) | Questions and evidence on the EU AI Act, GDPR, ISO/IEC 42001 and role scenarios; review status | Template; not a legal opinion |
| [System card](ai-engineering/system-card-template.md) | Purpose, data, eval, oversight, security, legal and operations in one card | Template; filled with facts |
| [Human oversight](ai-engineering/human-oversight.md) | Autonomy levels, review UX, automation bias, escalation and control metrics | Practical guide |
| [Autonomous agents](ai-engineering/autonomous-agents.md) | Runtime policy, capability, budgets, approval points, kill switch and audit | Practical guide |
| [Problem framing and model choice](ai-engineering/problem-framing-and-model-choice.md) | Baseline, criteria, hosted/local, architecture choice and pilot | Practical procedure without rankings |
| [Prompting and context engineering](ai-engineering/prompting-and-context.md) | Task contract, context, structured output, tests and token optimization | Practical procedure |
| [AI cost and efficiency](ai-engineering/cost-and-efficiency.md) | Total cost, baseline, resources, budgets and measurable optimization | Practical procedure without price tables |
| [Agents and orchestration](ai-engineering/agents-and-orchestration.md) | Tool use, autonomy, state, limits, handoff and production eval | Practical procedure |
| [Multimodal AI systems](ai-engineering/multimodal-systems.md) | Understanding and generation of images and frame sequences, voice and real-time, eval, privacy, provenance and resource limits | Practical procedure without API lock-in |
| [Predictive ML](ai-engineering/predictive-ml.md) | Target, feature leakage, split, metrics, batch/online deployment and drift | Practical guide for non-generative ML |
| [Maintaining currency](MAINTENANCE.md) | Registry of volatile pages, dates and recheck triggers | Working registry |

The repository contains project-scoped OpenCode configuration and compact skills described in the [OpenCode overview](opencode/README.md). It does not change the user's global settings.

## How to develop the material

1. Recheck rapidly changing information before publishing.
2. Separate durable principles from data tied to a product or version.
3. Accompany any configuration recommendation with its scope of applicability and the verification date.
4. Measure the same real tasks before and after a change; account for quality and the number of retries.
5. Move successful procedures into small skills instead of inflating shared instructions.
6. Treat external material as untrusted input and verify the primary source, not a retelling.
7. Run local doc checks and unit tests; the same checks run in CI on push/pull request.

Priority future sections are listed in the [roadmap](ROADMAP.md).
