# System card: template

A system card is a short, verifiable card about an AI system for release review, operations, and answers to users, audits, and specialists. Fill it in with facts; mark the unknown as `unknown` rather than an assumed value.

The card does not replace an eval, threat model, risk register, legal opinion, or security assessment. It links these artifacts and shows what is known about the system at a specific version.

## 1. Identification

- System name and version:
- Product owner:
- Technical owner:
- Status: `pilot` | `limited` | `production` | `retired`
- Card date and version:
- Risk register link:
- Legal review tracker link:

## 2. Purpose and boundaries

- User task and expected value:
- Which decision or action the system supports:
- Who makes the final decision:
- Autonomy level and permitted actions:
- Explicitly out of scope:
- Primary baseline without AI:

## 3. Users and affected persons

- Primary users:
- People affected by the output or decision:
- Critical segments and languages:
- Accessibility, explainability, and feedback channels:
- How a person can contest or correct a result:

## 4. Data

- Input data categories and sources:
- Personal, confidential, or regulated data:
- Basis and restrictions for processing:
- Storage, retention, deletion, and backups:
- Processing regions and recipients:
- Quality, labeling, provenance, and known biases:
- Prohibited data and how it is detected:

## 5. Model, retrieval, and tools

- Model/version/provider or local artifact:
- License and terms of use:
- Retrieval sources, indexes, and update procedure:
- Tools, permissions, and external side effects:
- Limits on context, formats, and modalities:
- Fallback on refusal, unavailability, or limit exhaustion:

## 6. Evaluation

- Pass/fail criteria and critical errors:
- Eval sets, versions, and run date:
- Results by segment, not only the average:
- Safety, privacy, and abuse tests:
- Known limitations and conditions where the system has not been verified:
- Latency, cost, and human review metrics:
- Link to the measurement record:

## 7. Human oversight

More on review design and metrics: [human oversight](human-oversight.md).
Runtime authority, budgets, and the kill switch are recorded in the [autonomy plan](../sdlc/templates/autonomy-plan.md).

- Where human confirmation is required:
- What information is shown to the reviewer: sources, confidence, alternatives:
- Escalation and safe-refusal rules:
- How override rate, error detection, and review time are measured:
- Who has the authority to stop the system and how it is done:
- How automation bias is prevented when output is accepted at scale:

## 8. Security and privacy

- Trust boundaries and data flows:
- Authentication, authorization, and tenant isolation:
- Secrets, service identities, and rotation:
- Prompt injection, tool misuse, and untrusted retrieval:
- Logs, redaction, and access to traces:
- Incident owner, kill switch, and rollback:
- Link to the threat model and privacy review:

## 9. Legal and compliance

- Jurisdictions and launch markets:
- Applicable requirements confirmed by a specialist:
- Open questions and restrictions on use:
- Licenses for data, model, and outputs:
- Public statements about capabilities and disclosure of AI interaction:
- Date and scope of the legal review:

## 10. Operations

- SLOs and degradation modes:
- Quality, drift, latency, and cost monitoring:
- Versioning of the model, prompt, index, and configuration:
- Rollout, canary, and rollback:
- On-call, escalation, and incident procedure:
- Update and reassessment plan:

## 11. Changes

| Date | Version | What changed | Checks | Owner |
|---|---|---|---|---|
|  |  |  |  |  |

## Minimum release gate

- [ ] Purpose, boundaries, and owners are recorded.
- [ ] Critical data and prohibited scenarios are described.
- [ ] Eval and safety checks have passed on the target version.
- [ ] Residual risks are accepted by the owner with a review date.
- [ ] Human oversight and safe fallback have been verified.
- [ ] Security/privacy controls and the incident path are ready.
- [ ] High-risk legal questions are closed or explicitly escalated for review.
- [ ] Rollback and monitoring work in the target environment.

Related materials: [risk management](risk-management.md), [evaluating AI systems](evaluation.md), [privacy and incidents](privacy-and-incidents.md), [InfoSec and legal readiness](infosec-and-legal.md), [serving and operations](serving-and-operations.md), [data governance](data-governance.md).
