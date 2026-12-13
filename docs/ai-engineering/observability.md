# Observability of AI systems

**Snapshot:** 11.12.2026. This material describes telemetry, attributes, and operating practices; verify specific attribute names and the status of the conventions in the `opentelemetry-genai` primary source.

A conventional APM answers the questions "is the service available", "how long does a request take", and "where is the error". For an AI system this is not enough: the same code with the same model can produce different quality, and cost and latency depend on prompt length, retrieval, and the number of agent steps. Observability must cover not only the infrastructure but also model behavior.

## Three signals and a fourth

| Signal | What it provides | Limitation |
|---|---|---|
| Traces | The path of a request through components and steps | Expensive to store in full, sensitive to cardinality |
| Metrics | Aggregates: latency, errors, tokens, cost | Does not explain the cause |
| Logs | Event details and errors | Volume, risk of content leakage |
| Eval/feedback | Quality and policy compliance | Lags behind, depends on labeling |

The fourth signal — evaluation results and feedback — links technical metrics to product meaning. Without it, a system can be "green" on availability and degrade in quality.

## What differs from classic APM

- **Non-determinism.** A repeated request does not have to produce the same answer; comparing versions requires a set of tasks, not a diff of responses.
- **Unit of work.** For an agent this is not a single HTTP call but a chain of steps with tools, retries, and confirmations.
- **Cost as an SLI.** Tokens and the number of steps are full-fledged metrics, not just an infrastructure bill.
- **Content.** The prompt, response, documents, and tool outputs may contain personal data and secrets; they must not be written by default.
- **Behavior version.** The model, prompt, retrieval index, tool schema, and policy change the result; telemetry must let an observation be linked to a version.

## Span model

A reasonable hierarchy for a typical request:

```text
request
├── auth / policy check
├── retrieval (query, filters, top-k)
├── context assembly (prompt template, budget)
├── model call (model, version, tokens, finish reason)
├── tool call (name, status, duration, retry)
├── postprocessing (validation, redaction)
└── response (status, latency breakdown)
```

For an agent, planning steps, tool calls, waiting for human confirmation, and retries are added. Long chains should be limited by the number of steps, and a budget overrun should be marked with a separate event.

## Attributes

Useful and safe attributes:

- operation: `chat`, `embed`, `retrieve`, `tool`, `agent_step`;
- model and version, provider, region;
- prompt template version and tool schema;
- input/output tokens, cached tokens if available;
- time to first token and total time;
- finish reason, status, error code, number of retries;
- tenant/route identifier (no personal data);
- cache hit and route type (local/remote).

Do not use prompt text, user identifiers, URLs with parameters, or arbitrary strings as metric labels: cardinality explodes storage and cost. Such values are acceptable only in traces or logs with restricted access.

## GenAI conventions

Conventions for generative AI describe operations, models, and tokens, but do not override local policy. When adopting them:

1. Record the version of the conventions and the mapping to your attributes.
2. Enable content recording only by an explicit decision and for a limited set of scenarios.
3. Check how the SDK handles errors and streaming: some attributes appear only at the end.
4. Make sure the tools do not duplicate spans (double export distorts latency and cost).
5. Add your own attributes for the prompt, index, and policy version.

Conventions change; do not hardcode them into dashboards without a version, and do not assume that a "standard" automatically covers quality and security.

## Telemetry privacy

- Do not write prompt/response content by default.
- Redact secrets and personal data before writing, not when displaying.
- Separate access: engineers see aggregates, an investigation gets a limited set with justification.
- Define the retention period and deletion procedure, including backups and indexes.
- Isolate telemetry by tenant; a configuration error must not mix data.
- For debugging, use sampling and a short window, not continuous recording of everything.

Telemetry is data processing. If its purpose is not described, collection still creates risk.

## Cost and cardinality

- Head-sampling makes collection cheaper but may miss rare errors; tail-sampling keeps interesting traces.
- Separate metrics (low cardinality) and traces (high detail).
- Limit the number of attributes per span and string length.
- Include the cost of the observability control plane itself: log volume, retention, storage queries.
- Sample successful requests more aggressively than errors and policy refusals.

## Quality, drift, and feedback

- Compute evaluation metrics on a fixed set and on live traffic separately.
- Track the share of refusals, empty responses, schema violations, and complaints.
- Compare segments: language, task type, tenant, context length.
- Link quality changes to the model, prompt, index, and tool schema version.
- Do not turn user feedback into a label without verification.
- For RAG, measure retrieval metrics and groundedness separately: a response can be polite and wrong.

Degradation often shows up earlier in one segment than in the overall average. An average score without a breakdown hides the problem.

## Agents and distributed calls

- Propagate the correlation ID through MCP calls, A2A tasks, and background jobs.
- Record steps, tools, arguments (with redaction), results, and the reason for stopping.
- Mark human confirmations and policy refusals as separate events.
- Limit and measure retries: a blind retry can execute a side effect twice.
- For asynchronous tasks, store the task ID and a link to its trace.
- Do not mix traces of different tenants in one stream without explicit isolation.

## SLOs and alerts

| SLI | Example signal | What it catches |
|---|---|---|
| Availability | Share of successful responses | Infrastructure and provider failures |
| Latency | p95 TTFT and full response | Model and retrieval degradation |
| Quality | Pass rate in online evaluation | Prompt/model regression |
| Security | Policy violations, injection triggers | Attacks and guardrail errors |
| Cost | Tokens and cost per task | Context leaks and agent loops |
| Errors | Tool and schema errors | Incorrect contracts |

Set alerts on symptoms that matter to the user, not on every internal metric. Every alert must have an owner, a threshold, a runbook, and a way to test the hypothesis.

## Anti-patterns

- Logging the full prompt "because it is convenient".
- Building a dashboard on average latency without p95/p99 and segments.
- Treating the number of model calls as a quality metric.
- Using user text as a label.
- Storing traces forever without retention and deletion.
- Mixing evaluation results from different versions and sets.
- Alerting on every guardrail refusal without triaging false positives.

## Adoption checklist

1. SLIs/SLOs and owners are defined for latency, errors, quality, security, and cost.
2. The span and attribute schema is fixed together with the version of the conventions.
3. Content recording is off by default; there is an exception policy.
4. Redaction, access, retention, and deletion are configured.
5. Metric cardinality and trace volume are limited.
6. Sampling and error retention are configured.
7. Observations are linked to the model, prompt, index, and tool schema version.
8. Distributed calls and tenant isolation are verified.
9. Alerts have a runbook and have been tested on a training incident.
10. Telemetry metrics and cost are reviewed regularly.

## Limitations

- The material does not fix specific attribute names and SDK versions: they change.
- There are no own measurements of telemetry cost and export latency.
- The conventions cover technical signals but do not replace quality evaluation and legal review.
- Provider behavior during streaming and errors requires separate verification.

## Materials to verify

- Conventions and telemetry tools for generative AI — source `opentelemetry-genai`.
- Serving metrics, KV cache, and latency — source `vllm`.
- Experiments, metrics, and artifacts — source `mlflow`.
- [Serving and operations](serving-and-operations.md) — rollout, SLOs, and incidents.
- [AI system evaluation](evaluation.md) — offline/online evaluation and release gates.
- [Privacy and incidents](privacy-and-incidents.md) — storage, deletion, and response.
- [Cost and efficiency](cost-and-efficiency.md) — the full spend, not just the price of a call.
- [Autonomous agents](autonomous-agents.md) — budgets, approval points, and kill switch.
