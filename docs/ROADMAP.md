# Roadmap

The goal is to create a practical, verifiable reference on the full ML lifecycle: from problem framing and data to training, integration, evaluation, operations and governance of AI systems. Coding agents and resource optimization are one of the areas, not the entire subject of the repository.

## Stages

### 1. Repository foundation

- [x] Add navigation and define the project scope.
- [x] Distribute existing notes across topical sections while preserving their content.
- [x] Separate LLM technical fundamentals from the practice of choosing an agent workflow.
- [x] Mark rapidly aging information and check links: currency registry and anchor check.
- [x] Expand the project map to the full AI system development and operations cycle.
- [x] Add a baseline data governance process for AI systems.
- [x] Add a process for choosing and verifying model training/adaptation.
- [x] Deepen training: PEFT/LoRA, preference optimization and RLHF, synthetic data, distillation and speculative decoding without prices.
- [x] Add the architectural and operational cycle of RAG/retrieval systems.
- [x] Add a guide on model serving, rollout, observability and production operations.
- [x] Add an eval methodology for AI systems, separate from coding-agent benchmarks.
- [x] Add a risk-oriented guide on AI system security and governance.
- [x] Add a unified risk register template for threats, controls, evidence and residual risk.
- [x] Add a system card template for release review and operations.
- [x] Add a guide on human oversight and review UX.
- [x] Add criteria for framing an AI task and choosing a model/architecture.
- [x] Describe measurable model routing/escalation with a budget and preservation of safety/privacy gates.
- [x] Describe subscription/Go allowance control and safe fallback without bypassing privacy/safety gates.
- [x] Add shared practices for prompting, context engineering and measurable prompt optimization.
- [x] Describe agentic orchestration, tool use boundaries, state and human handoff in AI products.
- [x] Add checks and operational considerations for multimodal AI systems.
- [x] Deepen multimodal material: understanding vs generation, frame sequences, voice and real-time, privacy and typical limitations.
- [x] Add a baseline predictive/classical ML workflow so coverage is not limited to generative models.
- [x] Describe full cost estimation and protection against runaway cost for AI systems.
- [x] Add privacy checks and a runbook for responding to AI incidents.
- [x] Assemble InfoSec controls and a legal/compliance checklist for specialist review.
- [x] Prepare legal intake and a tracker for questions to a specialist.
- [ ] Obtain review of applicable industry and regional compliance requirements from a specialist.

### 2. Agent workflow

- [x] Task and acceptance criteria: plan, minimal diff, checks.
- [x] Choose a model and harness by task type.
- [x] Working with Git, review and recovery from failed attempts.
- [x] Security: sandbox, least privilege, secrets and untrusted code.
- [x] Add a read-only code-review agent with explicit edit and shell prohibitions.

### 3. Measuring tokens and resources

- [x] Describe a reproducible baseline and task set format.
- [x] Count the cost of a completed task, including cache read/write, reasoning and retries.
- [x] Account for time, quality, memory, CPU/GPU and network calls in AI system efficiency evaluation.
- [x] Add a run record template and before/after comparison rules.

### 4. Skills and instructions

- [x] Define criteria for a good skill: narrow task, explicit input/output, verifiable steps.
- [x] Add the first set of skills for research, knowledge curation, efficiency evaluation and MCP.
- [x] Describe comparing a shared `AGENTS.md` with procedures loaded on demand.
- [x] Record eval of skill repeatability and full cost.
- [x] Add custom skills for bounded code change and security-focused review.
- [x] Add a custom skill for legal intake without legal opinions.
- [x] Add the agent-learning skill and a self-learning process in the project.

### 5. MCP and integrations

- [x] Separate MCP, CLI and built-in tools; compare total cost of ownership.
- [x] Describe access rights, network boundaries, secret handling and trust in results.
- [x] Describe adding integrations only for a specific scenario and measurable benefit.
- [x] Maintain an integration registry with verification date, risks and removal method.

### 6. AI SDLC Control Plane

- [x] Describe stages, gates and stop criteria for the full cycle.
- [x] Close the AI weakness map with controls and evidence.
- [x] Add templates for task contract, design, system card, risk register, eval plan, release checklist and decision log.
- [x] Add a CLI for creating a workspace, status and gate checks.
- [x] Add intake/verify/release skills and a read-only release reviewer.
- [x] Add a demo example of artifacts, pass/waived gates and a CI check.
- [x] Add an optional learning record and the `learn` CLI command for self-learning.
- [x] Add an autonomy plan, structured autonomy policy and high-risk release approval check.
- [x] Describe runtime safety for autonomous agents and verify the autonomy policy in the CLI.

### 7. Agent tooling patterns

- [x] Add a subagent workflow with task brief, review package and fix loop.
- [x] Add verification-before-completion and cannot-verify rules.
- [x] Add a local repo map without LLM or an external index.
- [x] Describe the MCP tool contract, lifecycle, bounds and evidence.
- [x] Describe the agent gateway: sessions, tenant, capacity, metering and borders.
- [x] Add a research pipeline with source status, relevance and citations.
- [x] Strengthen provenance and source coverage in QUALITY.
- [x] Add safe context compression and savings measurement in the token plan.
- [x] Automate the summary report, weekly CI audit and human review queue.
- [x] Describe autonomous agents: capability boundaries, budgets, approval points, kill switch and audit.
- [x] Add a RED/GREEN methodology for behavioral eval of skills, accounting for model allowance and human approval.

### 8. Maintaining currency

- [x] Introduce a unified format for fact checking and update dates.
- [x] Set up weekly synchronization of primary sources into separate generated files.
- [x] Review sources and update authored guides: all 14 current sources verified on 02.12.2026; the OWASP registry points to the 2026 page, no version-specific API claims.
- [x] Remove remnants of unconfirmed historical data from current pages: the audit of 30.11.2026 found no prices, rankings or historical tables; dates in README/MCP are verification dates.
- [x] Set up lightweight checking of Markdown, links and structure.
- [x] Run documentation checks and unit tests in CI on push/pull request.
- [x] Publish changes with a brief rationale and measurement results: PR template and a section in QUALITY.
- [x] Compare practices in similar repositories and transfer only verifiable approaches.

### 9. Publishing preview 0.1.0 and release 1.0.0

- [x] Fix the positioning and status: preview, without a backward compatibility promise until `1.0.0`.
- [x] Package the CLI: `pyproject.toml`, entry point `sdlc`, `--version`, `CHANGELOG.md`.
- [x] Add required repository documents: license, contributing, security, support, governance, issue templates.
- [x] Verify CLI installation in a separate CI job.
- [x] Publish the `v1.0.0` tag and release after explicit owner permission (2026-12-11).
- [ ] Attract an external reviewer and a second maintainer.
- [ ] Close legal review or explicitly limit the scope of the materials.

### 10. Evidence and case studies

- [x] Reproducible case study of local quality gate coverage: metrics, limitations and a saved artifact.
- [ ] Measure the effect of AI SDLC gates on a real task: before/after by time, defects and cost. The [protocol and exploratory results](sdlc/gate-measurement.md) document two non-comparable probes; controlled repetitions and measured owner review remain necessary.

### 11. Runnable examples

- [x] Offline RAG example: hybrid retrieval, rerank, access filtering, graph expansion over explicit links, eval and tests.
- [x] Add real embeddings/vector DB and entity GraphRAG instead of a toy proxy: [rag-real](../examples/rag-real/README.md) uses on-device or OpenAI-compatible embeddings, a SQLite vector index and an entity relation graph.
- [x] Offline agent/eval example: fake read-only tools, allowlist, refusal, prompt injection and a harness with metrics.
- [x] Add a harness for measuring tokens/time/retries from JSONL traces without prices or currencies.

### 12. Trends and protocols

- [x] A2A: discovery, tasks, authentication, multi-tenancy and observability.
- [x] Computer use: step loop, sandbox, injection, eval and cost.
- [x] SLM/on-device: quantization, runtimes, memory, privacy and on-device eval.
- [x] Long context and memory: window, memory, compression and security.
- [x] Observability: traces, metrics, telemetry privacy and SLO.
- [x] Guardrails and red team: defense layers, injection and the verification process.
- [x] Spec-driven development: specification, acceptance criteria and traceability.
- [x] AI product UX: trust, control, refusals and interaction metrics.

## Product acceptance

The initial product targets a maintainer using an AI coding harness in an existing Git repository. The CLI owns
task state and evidence. The harness executes bounded coding work. The maintainer owns release decisions.

| Workflow | Acceptance evidence |
|---|---|
| Start from a clean project | Install the wheel, initialize a task, and find the next gate from the CLI and OpenCode. |
| Implement and verify | Run project checks, record passing and failing outcomes against an exact snapshot, and reproduce the result. |
| Hand off and review | Export the snapshot's test records, provide an approved code selection to an independent reviewer, and import the findings. |
| Decide and release | Record the maintainer's decision, block an open gate in CI, and verify rollback on a real pilot. |
| Operate within limits | Demonstrate runtime enforcement of configured actions and stop conditions, and measure completed-task effort against a manual baseline. |

Use the [lifecycle pilot](sdlc/lifecycle-pilot.md) as the prior end-to-end baseline. The next acceptance run should use
a real change in a consuming project and record its review, release decision, and rollback evidence.

## Next milestones

1. Run the [controlled gate measurement](sdlc/gate-measurement.md) with comparable baseline and gated repetitions,
   independent evaluation and recorded owner decisions. The exploratory probes are not a completed measurement.
2. Complete a consuming-project acceptance run, including a maintainer decision and a demonstrated rollback.
3. Obtain specialist legal/compliance review or an owner decision limiting the materials' scope; recruit an external
   reviewer and a second maintainer.
4. Continue evaluating the self-learning workflow with verified sources, experiments and human review before
   activating any proposed change. The workflow records and checks research; it does not update model weights or
   automatically adopt conclusions.

## Proposed adoption experiment

The [positioning](POSITIONING.md) defines the buyer hypothesis, capability boundaries and proposed commercial offers. The following are open validation milestones, not launch commitments:

- [ ] Week 1: record a reproducible demo using a real change and its open/closed gate evidence; show how to try it in an existing repository. Record time to first useful check and any onboarding blockers.
- [ ] Week 2: start client-specific validation with Codex and Claude Code alongside the existing OpenCode path. Publish only tested capabilities, with versions, evidence sources and limits; do not equate a generic runner or MCP connection with a verified client.
- [ ] Week 3: seek owner approval for public technical case studies and community outreach; invite maintainers to try the workflow and provide voluntary feedback. Do not disclose consuming-project internals without permission.
- [ ] Week 4: target 10 independent installations, 5 maintainer conversations and 2 paid pilots; record the actual funnel results and review effort against the manual baseline. Decide whether to improve onboarding, revise the offer or continue service pilots before any separate commercial tooling is built.

No promotional publication, commercial terms, billing or hosted service is authorized by this roadmap.

## Priority rule

Reproducibility and security first, then result quality, then cost and speed. Reducing tokens that leads to errors or rework is not considered optimization.

## Engineering status and open decisions

- **Engineering work:** the offline CLI, test suite, docs checks, site build/audit and packaging checks pass in CI; evidence and explicit owner gate-decision commands are implemented; the gate-measurement protocol is documented.
- **Owner decisions and resources:** participate in and record gate decisions for the measurement; provide any additional run resources needed; decide any new version, tag or release and publication actions; decide the legal scope. These are not engineering blockers and are not approved by default.
- **External inputs:** obtain specialist legal/compliance review if required for the chosen scope, and attract an external reviewer and second maintainer.
