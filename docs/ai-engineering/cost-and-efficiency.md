# Cost and efficiency of AI systems

Optimize the cost of an accepted result under given quality, safety, and latency constraints. A cheap request is inefficient if it leads to an error, a retry, data loss, or additional manual work.

## 1. Choose the unit of result

Define a unit that is useful to the product: a successfully completed workflow, an accepted answer, a correctly processed record, or another independently verifiable result. Record the acceptance rate, errors, and human time together with the spend.

## 2. Count the full path

Account for the applicable components:

- inference: input/output, cache, embeddings, reranking, model routing, and retries;
- training/adaptation: data preparation/labeling, compute, failed runs, and eval;
- data: ingestion, indexing, storage, updates, and deletion;
- infrastructure: GPU/CPU, memory, network/egress, storage, idle capacity, and reservation;
- operations: observability, retries, support, incident response, and human review;
- the cost of errors: corrections, fallback, re-execution, and the consequences of an unsuccessful result.

Separate the actual bill, estimates, and internal cost. If a source does not provide a metric, mark it `n/a`; do not construct a price from incomparable rates or an approximate token count.

## 3. Establish a baseline

Before optimization, record:

- a single version of the system, data, model/runtime, and scenario;
- pass/fail criteria and quality across critical segments;
- the cost per unit of result and the full budget for the period;
- p50/p95 latency, throughput, memory, compute, network, and retries;
- human time and observability limitations.

Change one factor at a time and repeat comparable loads. Preserve variance, measurement errors, and infrastructure failures. Compare accepted results under identical criteria, not the average price per call.

## 4. Optimize in order

1. Remove work that does not create value: do not call the model if a rule, a cache, search, or a short workflow is enough.
2. Cut unnecessary loops, retries, and handoffs between components; define a shared retry/time budget.
3. Pass only the necessary context and tool result; check that the constraints and quality have not suffered.
4. Use retrieval or an updatable store for large and changing knowledge instead of resending the entire corpus.
5. Evaluate caching only for requests with safe reuse semantics; account for the data version, the user, privacy, invalidation, and cache leakage.
6. Compare routing or a smaller model for simple scenarios; route complex, risky, and ambiguous tasks by explicit rules.
7. Consider batching, quantization, a local runtime, or model adaptation only after checking the SLO, quality, infrastructure costs, and support.

After each change, repeat the quality, safety, latency, and cost evaluation. Do not combine several optimizations before measuring the effect of each if otherwise the cause of a regression cannot be understood.

## 5. Budgets and protection against runaway cost

- Set limits on input/output size, duration, retries, the number of tool calls, concurrency, and the spend per user/scenario.
- Configure alerts and a hard stop; for background queues, define priorities and acceptable deferred execution.
- Limit expensive loops; do not let untrusted input start tools indefinitely or expand the context.
- Establish a safe fallback when the quota is exhausted: refusal, deferred processing, or a manual workflow; do not switch silently to a model with a different data policy/quality.
- Regularly reconcile the estimate with actual bills and resource utilization, accounting for idle capacity and infrastructure costs.

## Optimization criterion

Accept a change if the reduction in the total price/latency is repeatable, quality and safety have not degraded, and the new operational and migration costs are justified. If tokens are saved but errors, latency, retries, or human review increase, that is not proven savings.

## Related materials

- [Evaluating AI systems](evaluation.md) — criteria, measurements, and holdout.
- [Framing an AI task and choosing a model](problem-framing-and-model-choice.md) — routing and escalation without a hidden change of privacy/safety conditions.
- [Prompting and context management](prompting-and-context.md) — reducing handoffs without losing constraints.
- [Serving and operations](serving-and-operations.md) — latency, throughput, infrastructure, and fallback.
- [Agents and cost](../agent-engineering/harnesses-and-costs.md) — subscription allowances, the full task budget, and safe fallback.
- [OpenCode optimization plan](../opencode/token-optimization-plan.md) — a concrete case of agent context management.
