# Framing an AI task and choosing a model

Model selection begins after verifying that AI is needed for the user's task. Do not substitute interest in a particular model, framework, or benchmark for measurable value.

## 1. Define the task

Record:

- the user and the decision/work the system must support;
- inputs, the required result, frequency, and criticality of use;
- the non-AI baseline: a manual process, search, rules, or an existing system;
- the cost of an error, acceptable refusals, the need for explanation, and human review;
- privacy, rights, latency, availability, and budget constraints;
- go/no-go criteria, the owner, and a shutdown plan.

Check a deterministic solution, search, workflow, or ordinary automation first. AI is justified if it gives a verifiable improvement with acceptable errors and risks, not just a more impressive demonstration.

## 2. Describe the capability profile

Build a short requirements matrix instead of a general "we need the smartest model":

- task and input type: text, code, image, audio, table, frame sequence, or a combination;
- required languages, input/response length, and accuracy on domain terms;
- structured output, tool use, streaming, batch, or latency constraints;
- access to current/private knowledge and citation requirements;
- refusal, confidence calibration, safety, and behavior on ambiguous requests;
- acceptable provider/runtime dependency and portability requirements.

Separate mandatory capabilities from desirable ones. Do not choose based on a single public score, a model card claim, or a demo.

## 3. Hosted, managed, or local

Evaluate more than answer quality:

| Factor | What to determine |
|---|---|
| Data and privacy | What data is transferred/stored, in which region, who can access it, and for how long |
| Rights and terms | Permitted use, weight/output license, restrictions on commercial use |
| Quality | Eval on your representative tasks, languages, formats, and critical segments |
| Reliability | Availability, rate limits, latency, quotas, version policy, and failure options |
| Cost | Full task cost: inference, retries, data, hardware, monitoring, review, and support |
| Operations | Updates, observability, security, on-call, regionality, and rollback |
| Exit | Data export, model change, interface compatibility, and migration plan |

A hosted API usually reduces the amount of self-managed model infrastructure but introduces provider dependency and data transfer under the provider's terms. Local/self-hosted may give more control but shifts responsibility for hardware, updates, security, and on-call to the system owner. Verify the actual configuration and contracts.

## 4. Choose the adaptation method

- Stable behavior and constraints — start with a concise prompt and examples.
- Changing/private facts — use retrieval and verifiable sources.
- A repeating task pattern — evaluate fine-tuning only after a baseline and data checks.
- A small budget/low latency — compare a smaller model, a cache, or routing by quality on the target task.
- High consequences of error — add deterministic checks, human approval, and safe refusal; "a larger model" is not a control.

A detailed selection algorithm is in the [training and adaptation guide](training-and-adaptation.md) and [RAG](rag-systems.md).

## 5. Compare candidates

1. Create an eval set independent of prompt examples and public benchmarks.
2. Compare the same interface, prompt, tools, context, and permissions where possible.
3. Account for scenario success, critical errors, safety, latency, and full task cost.
4. Repeat stochastic runs and record sample size, version, spread, and limitations.
5. Run a limited pilot; check load, provider failure, quota, and rollback.
6. Record a decision record: why the option was chosen, which trade-offs were accepted, and when to revisit the decision.

Changing the model or version may change behavior, output format, and risk. The pinning/rollout strategy, compatibility tests, and rollback must be defined for the API or runtime in use.

## Acceptance criterion

Choose the least complex option that passes predefined quality, safety, privacy, latency, and cost gates on the target workload. If no option passes, revisit the task, UX, human control, or abandon automation.

## Routing and escalation

Routing is a separate part of the system, not a free optimization. Start with a fixed baseline model; add a cascade only if task separation repeatably improves cost/latency without a quality or safety regression.

1. **Do not use a model where it is not needed.** A deterministic format, rule, cache, or search may be cheaper and more reliable.
2. **Define workload classes by observable features:** input type, schema, length, mandatory capabilities, consequences of error, and acceptable latency.
3. **Set explicit routes:** the minimally sufficient configuration for each class; the rules must be testable, understandable, and versioned.
4. **Limit escalation:** permitted reasons include a validation/test failure, a missing mandatory capability, or uncertainty calibrated on an eval. Set a maximum number of transitions and an overall cost/time budget.
5. **Do not escalate a policy refusal around the refusal.** Changing the model must not change a prohibition or expand permissions without a separate policy and approval.
6. **Preserve privacy/security invariants:** all routes must pass the same data, region, retention, license, and access gates; do not silently move data to another provider.
7. **Do not treat model confidence text as ground truth.** Use the signal only after evaluating calibration and false-escalation rate on representative data.

On one eval set, compare: one fixed baseline model, routing/cascade, and, if needed, a direct call to the more expensive candidate. Measure end-to-end pass rate, critical errors by class, the share/reasons for escalation, router cost, duplicated input tokens, p95 latency, retries, and human review. If the router adds a model call, include its cost in the calculation.

Keep routing only with a repeatable benefit to the accepted result. Otherwise return to the simple fixed option — a more complex scheme does not by itself improve quality.

## Material to verify

- Verify the terms, versions, and content of materials directly in the primary sources; the repository does not store copies or snapshots.
- [Evaluating AI systems](evaluation.md) — building evals and release gates.
- [Human oversight](human-oversight.md) — autonomy levels, review UX, and control metrics.
- [Risk management](risk-management.md) — rights, threats, controls, and incidents.
- [LLM: a practical base](../fundamentals/llm-core.md) — context, tokens, inference, and local execution.
