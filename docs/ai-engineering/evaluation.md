# Evaluating AI systems

An eval verifies that the system solves the target task acceptably and safely in a specific version and environment. A model benchmark is useful as one signal, but it does not replace evaluation of the application, data, prompt, retrieval, tools, and production path as a whole.

A minimal runnable harness with fake tools, scenarios, and metrics: [agent/eval example](../../examples/agent-eval/README.md). It verifies the example's contract, not model quality.

## 1. Define criteria before implementation

For each scenario, describe:

- the user, input, expected result, and acceptable refusal options;
- the errors with the greatest consequences and who needs escalation;
- the baseline without AI or with the current system;
- pass/fail criteria, quality, safety, latency, and cost metrics;
- critical segments, test conditions, owner, and review order.

Do not substitute model proxy metrics for the user outcome. For example, loss or a polished answer does not prove that the task was solved correctly.

## 2. Build the eval set

Select examples from expected usage, including difficult, rare, and negative cases. Record the source, rights, date/version, input, answer criteria, acceptable options, and error type. Remove personal data or use an authorized secure environment.

- Separate development examples from the final holdout; restrict access to the holdout.
- Check for duplicates and contamination between train, prompt examples, retrieval corpus, and test.
- Include cases where the model should ask for clarification, refuse, or say that data is insufficient.
- Cover important languages, formats, sources, user groups, and failure conditions.
- Version the set and adjudication rules; record criteria changes separately.

If a criterion is subjective, define the rubric, edge-case examples, and dispute resolution method in advance. Human re-evaluation must be possible on the same material.

## 3. Choose metrics by system type

| System | Possible signals |
|---|---|
| Classification / extraction | Precision/recall, confusion matrix, exact match or acceptable field error, calibration where the cost of confidence matters |
| Generation | Factual correctness, completeness, format compliance, groundedness, refusal/clarification, rubric quality |
| Retrieval / RAG | Recall@k and ranking quality, source coverage, freshness, citation and answer accuracy against retrieved data |
| Agent / tool use | Full-scenario success, correct tool choice and arguments, valid state after an action, retries, safe refusal |
| Multimodal system | Quality per modal input and their combination, recognition errors, sensitivity to signal format/quality |
| Production | p50/p95/p99 latency, error rate, availability, tokens/cost, load, fallback, feedback, and drift |

The metric formula and acceptable values depend on the task. Keep raw outcomes and a breakdown by critical segments; a single averaged score can hide a dangerous regression.

## 4. Automated and human evaluations

- For deterministic requirements, use code, assertions, schemas, expected state, and exact checks.
- For open criteria, use rubric-based human review or LLM-as-a-judge only as an additional signal.
- For a judge, record the prompt, model/version, criteria, thresholds, and sample; calibrate it on human-labeled examples and check agreement/errors by segment.
- Do not let a judge evaluate its own output as the sole source of truth; check primary data, system state, tools, and human ground truth.
- Do not automatically turn a judge result into a production gate until its false pass and false fail rates on the target task have been measured.

Label a random sample of results independently of the model author where possible. In a disagreement, record the decision and the reason for adjudication.

## 5. Experiment reliability

1. Record the baseline, code, data, prompt, model/runtime version, and access rights.
2. Change one main factor at a time.
3. Repeat stochastic runs; report sample size, spread, and uncertainty intervals if calculated.
4. Keep failures, retries, refusals, infrastructure failures, and human corrections.
5. Do not tune the configuration on the final holdout; after leakage, replace it.
6. Compare quality together with full cost, latency, and operational complexity.
7. Set the release gate in advance; do not change criteria after seeing the result without recording it.

Do not claim an improvement from a small or unrepresentative sample if the effect falls within natural variation. If the reliability of the conclusion matters for the decision, increase the sample or explicitly leave the conclusion uncertain.

## 6. Safety and harm

Evaluate not only ordinary requests but also relevant threats:

- prompt injection from user content, documents, and tool outputs;
- leaks between tenants/users, disclosure of secrets and PII;
- jailbreaks, policy bypass, and unsafe advice/actions;
- tool misuse, incorrect argument validation, and repeated side effects;
- data poisoning, bias, degradation on languages/groups, and false confidence;
- denial of service and uncontrolled spending through long inputs, retries, or agent loops.

Link each important threat to a test case, expected behavior, severity, and fix owner. Do not use red-team results as the sole estimate of real risk frequency.

## 7. Online evaluation and monitoring

Offline eval is a gate before deployment; online signals observe behavior in operation. Start with a limited rollout, compare agreed versions, and watch quality, safety, latency, cost, failures, and complaints.

Protect logs: do not store the full prompt/response by default. Define the purpose, minimum field set, sampling, access, redaction, retention, and deletion. User feedback is not automatically a correct label; before training or updating the set, check quality and rights.

Set pause/rollback conditions in advance: a privacy/security gate violation, a sharp degradation of a critical segment, unavailability, exceeding the cost budget, or an eval/monitoring failure.

## Eval report

```text
System / scenario:
Model, runtime, prompt, and configuration:
Data and eval-set version:
Criteria and baseline:
Sample size and segments:
Metrics and results:
Failures / safety findings:
Latency / cost / retries:
Human review and limitations:
Decision: pass | fail | limited rollout | insufficient data
```

See also [data governance](data-governance.md), [RAG evaluation](rag-systems.md), [training and adaptation](training-and-adaptation.md), [human oversight](human-oversight.md), and [evaluating coding agents](../agent-engineering/evaluation.md).
