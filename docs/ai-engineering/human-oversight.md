# Human oversight and review UX

Human oversight is not a final "approve" button but a distribution of decisions between the system and a person: who has the authority, what information is needed for review, what happens under uncertainty, and how the quality of oversight itself is measured. A formal confirmation without the ability to understand and correct the result does not reduce risk.

## 1. Define the mandatory human decisions

For each scenario, record:

- the consequences of an error, reversibility, and the cost of a miss;
- the autonomy level: `suggest`, `approve`, `act-with-audit`, `autonomous`;
- who makes the final decision and who can stop the system;
- which actions are prohibited without explicit confirmation;
- what happens on refusal, low confidence, or conflicting sources.

Do not add human review as a formality. If a person cannot verify the basis of a decision, or lacks the time or information, that is not oversight but a transfer of responsibility.

## 2. Design the review interface

The reviewer must see:

- the input, the result, and the proposed action;
- the sources, the version of data, model, and configuration;
- limitations and known conditions under which the result is unreliable;
- the difference between fact and assumption, and a confidence estimate if it is calibrated;
- alternatives or the reason for refusal;
- a way to correct, reject, and record the reason for the decision.

Do not show false precision and do not mix the model's estimate with evidence. For bulk decisions, use sampling and risk rules, but do not hide which records were reviewed by sampling and which were reviewed in full.

## 3. Account for automation bias and workload

People tend to agree with automation, especially when tired, rushed, and facing a large flow. Reduce the risk:

- require independent review for critical decisions;
- vary the order and composition of reviews to reduce the expectation effect;
- show evidence before the final recommendation, not just the finished answer;
- limit the queue and the time of continuous review;
- record when the reviewer did not have time to study the materials;
- do not use a high approval rate as proof of quality.

## 4. Escalation and safe refusal

Define explicit escalation triggers: low confidence, conflicting sources, a prohibited scenario, a high cost of error, incomplete data, or technical degradation. For each trigger, define:

- who the decision is escalated to;
- the SLA and what the person sees;
- which fallback is available: a manual workflow, another model, refusal;
- how the decision taken is recorded and verified.

The safe default must be understandable to the user. Silent switching to another workflow or a model with different privacy/quality conditions is unacceptable.

## 5. Measure oversight quality

Collect, where permissible and protected:

- override/correction rate and the reasons for corrections;
- the share of critical errors detected;
- false escalation and time to decision;
- review time, queue size, and the share of overdue reviews;
- agreement between reviewers and discrepancies in the rubric;
- audit trail coverage and the share of decisions without sufficient evidence;
- the cost of human review per accepted result.

Compare against a baseline and segments. A very high speed with a low correction rate may indicate not quality but superficial confirmation. Do not publish metrics that can be linked to a specific person without necessity and legal grounds.

## 6. Accessibility, explanation, and feedback

- Use clear language and accessible formats; do not overload the interface with technical details unnecessarily.
- Disclose that the interaction involves AI and which limitations apply.
- Give the user a channel to contest, correct, and reach a person.
- Do not promise accuracy or safety that is not confirmed by eval and operational data.
- For high-risk decisions, verify the need for explanation, appeal, and human decision under applicable requirements with a specialist.

## 7. Release checklist

- [ ] For each scenario, the autonomy level and the decision owner are defined.
- [ ] The reviewer sees the evidence, the limitations, and a way to correct.
- [ ] Critical decisions require independent review.
- [ ] Escalation triggers and the safe fallback are verified.
- [ ] Oversight metrics and the review queue are observable.
- [ ] Automation bias and fatigue are accounted for in the process design.
- [ ] Disclosure of AI interaction and a feedback channel are available.
- [ ] Human review is not used as a replacement for eval, security, or legal review.

Related materials: [system card](system-card-template.md), [evaluating AI systems](evaluation.md), [risk management](risk-management.md), [privacy and incidents](privacy-and-incidents.md), [InfoSec and legal readiness](infosec-and-legal.md).
