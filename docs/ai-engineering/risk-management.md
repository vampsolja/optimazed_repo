# Risk management for AI systems

The safety of an AI system is determined not only by the model: data, prompt, retrieval, tools, permissions, infrastructure, users, and the consequences of an answer matter. This procedure helps organize the work; it is not a legal opinion or a substitute for industry requirements.

## 1. Context and responsibility

Before development, assign:

- the product owner and the technical owner;
- intended users, affected parties, and the context of use;
- the benefit, limitations, and scenarios in which the system must not be used;
- possible harm, severity of consequences, reversibility, and the human control available;
- requirements for privacy, security, data integrity, and availability;
- the person/team able to pause the system and make an incident decision.

The level of scrutiny must match the consequences of an error and the degree of autonomy. A high-risk decision needs stricter checks, specialized expertise, and human oversight; the mere presence of a model or a benchmark score does not establish acceptable risk.

## 2. Threat model

Describe trust boundaries and data flows:

- where requests, documents, models, packages, and tool outputs come from;
- which data and actions are available to the system, the user, and each component;
- where inputs and answers are processed, cached, and logged;
- which external services, MCP, models, and providers are involved;
- which operations change state, disclose data, or have real consequences.

For each threat, record the asset, preconditions, attack/failure path, consequences, existing controls, residual risk, and owner. Consider at a minimum prompt injection, source/data poisoning, secret/PII leakage, authorization bypass, harmful or incorrect output, tool misuse, denial of service, dependencies, and provider failures.

### Risk register template

```text
System / version:
Risk ID / date:
Asset and affected users:
Threat or harm scenario:
Preconditions and trust boundary:
Impact / severity:
Likelihood and confidence:
Preventive / detective controls:
Evidence and test result:
Residual risk:
Mitigation owner / due date:
Acceptance owner / rationale:
Monitoring signal / stop condition:
Status: open | mitigated | accepted | closed
```

Separate a confirmed fact from an assumption. "Accepted" requires an explicit decision owner, rationale, and review date; it is not equivalent to eliminating the risk.

## 3. Controls by layer

- **Data:** provenance and rights, minimization, access on a need-to-know basis, retention periods, and verifiable deletion.
- **Model and prompt:** pinned versions, verifiable rules, protection against disclosure of internal context; the prompt is not an authorization boundary.
- **Retrieval and memory:** ACL before passing context to the model, tenant isolation, management of stale/poisoned sources, and deletion of derived data.
- **Tools:** allowlist of capabilities, schema validation, least privilege, limits, sandbox for untrusted input, and confirmation of consequential actions.
- **API and infrastructure:** authentication, rate limit, network isolation, secret protection, patch management, quota, and safe log settings.
- **Output:** validation of format and permitted actions, failure handling, escalation to a human, and a ban on treating model text as an executable instruction.
- **Providers:** verification of authorship and updates, licenses, data access, support periods, and the disable/replace procedure.

No single filter or system prompt replaces defense in depth, testing, and organizational controls.

## 4. Pre-launch checks

Tie each risk to an observable check:

1. Positive and negative tests for normal scenarios, errors, and refusal when data is insufficient.
2. Security tests for injection, ACL bypass, cross-user leaks, and unsafe tool calls.
3. Quality and harm evals across critical segments, languages, and formats.
4. Integration tests for provider failure, timeout, overload, and data deletion.
5. Verification of rights/licenses, configuration, dependencies, and logging.
6. Limited rollout with an owner, monitoring, rollback, and a way to disable.

Record the result, environment, versions, severity, and accepted exceptions. A risk exception must have an owner, justification, and review date; "tests passed" without a list of tests and residual risk is not enough.

## 5. Operations and incidents

Monitor technical errors and risk signals: complaints, incorrect/harmful answers, privacy/security events, attempts to bypass controls, anomalous spend, drift, and unavailability. Data collection must be minimal and comply with the privacy policy.

The response plan must define:

- how to detect, classify, and escalate an event;
- who is authorized to restrict access, switch to fallback, or stop the system;
- how to preserve minimal evidence without uncontrolled copying of sensitive data;
- how to notify owners and affected parties where required by applicable rules;
- how to fix the cause, verify the fix, and decide when to resume operation.

Re-assess risks when the model, data, retrieval, prompt, tools, provider, region, users, or purpose of the system change.

## 6. Governance and documentation

Maintain an up-to-date system card: purpose, owner, versions, data sources, dependencies, scope, limitations, eval results, risks, controls, retention, contacts, and rollback. Keep separate provenance and terms of use for each model/dataset.

Review applicable laws, internal policies, contracts, and industry requirements in the relevant jurisdiction together with the responsible specialists. A general framework or a public checklist by itself does not confirm compliance.

## Materials to verify

- Check the content, versions, and status of the relevant primary sources directly with the producers; verify status, license, and applicability directly in the primary sources.
- [Evaluation of AI systems](evaluation.md) — eval suites and release gates.
- [Serving and operations](serving-and-operations.md) — production controls, observability, and rollback.
- [RAG and retrieval systems](rag-systems.md) — risks of retrieval and external documents.
