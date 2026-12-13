# Model serving and production operations

A successful offline evaluation does not guarantee safe and reliable production inference. Plan the path from request to response, resource limits, observability, and a way to disable the model before a public launch.

## 1. Fix the requirements

Describe before choosing a serving stack:

- the type and size of requests, expected peaks, and concurrency;
- acceptable latency, error rate, and degradation mode;
- requirements for availability, processing region, and data placement;
- constraints on the model/license, environment, hardware, and network access;
- the budget for inference, storage, monitoring, and human support;
- the risks of an incorrect or malicious answer and the required human review.

Define the end-to-end SLO and failure scenarios. Average latency or maximum benchmark throughput alone does not describe the user experience under real load.

## 2. Choose a deployment model

| Option | When to consider | What to check |
|---|---|---|
| Hosted API | A fast start is needed without your own infrastructure | Data handling, region, limits, model versions, cost, SLA, and failure behavior |
| Managed endpoint | Managed placement and deployment parameters are needed | Responsibility boundaries, autoscaling, network, updates, support, and downtime cost |
| Self-hosted inference | Control over the runtime, placement, or specialization is needed | Hardware budget, capacity planning, patching, on-call, model updates, and fallback |

Choose on measurements of the accepted task and production load; do not transfer the throughput of different models, hardware, batch sizes, and runtimes as a direct comparison.

## 3. Request path

A typical setup may include an API gateway, authentication and quota, input validation, routing, model serving, post-processing, and a safe response to the client. Keep responsibility boundaries explicit:

- Verify identity, tenant, and rights before reading data or calling the model.
- Limit the input/output size, execution time, number of parallel requests, and cost per user/scenario.
- Validate structured output against the schema; do not treat generated text as trusted data or executable code.
- For tool calls, validate permissions and parameters separately from the model text; actions with consequences require the appropriate confirmation.
- Separate internal networks from public endpoints; do not expose an inference endpoint without authentication and limits.
- Pass only the necessary data; keep secrets and sensitive values out of URLs, traces, and diagnostic messages.

## 4. Latency, throughput, and cost

Measure end-to-end distributions in the target environment, including queue wait and external calls:

- latency to the first useful result and to full completion;
- p50/p95/p99 latency, throughput, queue depth, timeouts, and error rate;
- context/answer size and input/output tokens where available;
- concurrency, peak memory, GPU/CPU usage, and cold starts;
- repeated requests, retries, fallback, and cost per successful task.

Test the load at the expected traffic profile and a sharp spike. Change batching, caching, quantization, routing, or model size one factor at a time, re-run the quality/safety eval, and compare the total cost, not just utilization or the price of one request.

## 5. Timeouts and fault tolerance

- Set an upper time bound and an overall retry budget; retries must not endlessly amplify overload or duplicate side effects.
- Use queues, rate limits, and backpressure only where they match the latency requirements and the task semantics.
- Define fallback and circuit-breaker behavior; when switching to another model, verify format compatibility, quality, data policy, and cost.
- Separate model/provider failure from validation, access, overload, and downstream-system errors.
- Have a safe failure mode: refuse, ask to retry, or hand over to a human — instead of returning an unmarked incomplete answer.

## 6. Release and version management

Pin the model ID/revision, tokenizer/template, runtime, configuration, prompt/tool schema, and eval version. Run smoke, load, security, and quality checks; then apply a gradual rollout or shadow evaluation where permitted.

Before increasing traffic, check the metrics, degradation in important segments, incidents, and real cost. Keep the previous working version, automate and regularly test rollback. A change of model, prompt, runtime, or data policy is a change in system behavior that requires re-evaluation.

## 7. Observability and privacy

Correlate requests through safe request IDs and record technical parameters: model/runtime version, route, latency, tokens/cost where available, response status, and error type. Avoid logging full prompts, answers, retrieval documents, and personal data by default.

If the content is needed for debugging:

- set a minimal sample, a justified retention period, access, and a deletion procedure;
- redact secrets and personal data before logging, not only when displaying;
- notify data owners and check the provider/organization policy;
- do not use logs as training data without a separate permission and process.

Set alerts on SLOs, quality, load, spend, and security. A single aggregate dashboard does not replace investigation by version and segment.

## Launch criteria

Do not expand the production rollout until the owner and SLO are defined, rights and access are verified, real load is measured, timeouts/fallback/rollback are tested, privacy-aware monitoring works, and an incident response process is assigned.

## Materials to verify

- Check the content, versions, and status of the relevant primary sources directly with the producers; verify API details, versions, and the status of standards in the primary sources.
- [RAG and retrieval systems](rag-systems.md) — the lifecycle of connected knowledge and the index.
