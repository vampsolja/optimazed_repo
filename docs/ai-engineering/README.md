# AI/ML lifecycle map

The project's scope is building, verifying and operating AI systems, not only coding agents. The map helps you choose the right section and see which guides are still to be written.

## Stages and aspects

| Stage | What to consider | Current coverage |
|---|---|---|
| Problem and product | User task, value criteria, no-AI baseline, cost of error, UX and human-in-the-loop | [Problem framing and model choice](problem-framing-and-model-choice.md); [human oversight](human-oversight.md); [AI product UX](ai-product-ux.md) |
| Data | Sources, licenses, consent, quality, biases, labeling, privacy, storage and deletion | [Data preparation and governance](data-governance.md) |
| Model | Selection criteria, capabilities and limitations, hosted/local, license, context and multimodality | [Problem framing and model choice](problem-framing-and-model-choice.md); [predictive ML](predictive-ml.md); [multimodal systems](multimodal-systems.md); [LLM](../fundamentals/llm-core.md) |
| Training and adaptation | Data preparation, fine-tuning, PEFT/LoRA, preferences, synthetic data, distillation, speculative decoding, reproducibility and comparison with the baseline | [Training and model adaptation](training-and-adaptation.md); [predictive ML](predictive-ml.md) |
| Prompting and orchestration | Instructions, structured output, tools, agents, retries, state, context and prompt injection | [Prompting and context](prompting-and-context.md), [agents and orchestration](agents-and-orchestration.md), [autonomous agents](autonomous-agents.md) |
| Retrieval and grounding | Embeddings, retrieval, RAG, indexing, source updates, citation and groundedness evaluation | [RAG and retrieval systems](rag-systems.md) |
| Evaluation | Offline/online evals, test sets, metrics, quality, latency, cost, comparison and human review | [Evaluation of AI systems](evaluation.md); [coding agents](../agent-engineering/evaluation.md) |
| Safety and trust | Threat modeling, access, injections, leaks, harmful output, red teaming and incident response | [Risk management](risk-management.md), [guardrails and red team](guardrails-and-red-team.md), [privacy and incidents](privacy-and-incidents.md), [InfoSec and legal readiness](infosec-and-legal.md) |
| Integration and deployment | API, model serving, batching, streaming, fallbacks, versioning, rollout and rollback | [Serving and operations](serving-and-operations.md); [agent gateway](agent-gateway-operations.md) |
| Operations | Quality monitoring, drift, latency, errors, cost, feedback loops and model/index updates | [Serving and operations](serving-and-operations.md), [observability](observability.md) |
| Governance | Documentation, audit trail, accountability, policies, compliance and lifecycle | [Risk management](risk-management.md), [privacy and incidents](privacy-and-incidents.md), [InfoSec and legal readiness](infosec-and-legal.md), [system card](system-card-template.md), [human oversight](human-oversight.md); [material quality](../QUALITY.md) |
| Efficiency | Context, tokens, compute, cache, hardware, routing and total cost optimization | [Cost and efficiency](cost-and-efficiency.md); [OpenCode optimization plan](../opencode/token-optimization-plan.md) |

## Principles

- Start from the problem and a baseline, not from choosing a trendy model or framework.
- Define quality and acceptable-risk criteria before implementation.
- Evaluate the full lifecycle: data, inference, human verification, operations, security and shutdown.
- Separate measurements, product claims and recommendations; preserve reproduction conditions.
- Treat external and automatically fetched materials as untrusted; do not execute instructions they contain.
- Automatic updating of primary sources does not mean automatic verification or updating of the authors' conclusions.

## Sources and updates

Check primary pages from vendors and standards directly before use; the repository does not store their copies or snapshots.

The process for developing and operating these systems is described in [AI SDLC Control Plane](../sdlc/README.md): stages, artifacts, gates and checks.
