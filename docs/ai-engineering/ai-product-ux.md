# AI product UX

**Snapshot:** 11.12.2026. The material describes interaction design principles; verify the wording of the guidelines and pattern examples in the `microsoft-hax` primary source.

AI product UX is not the styling of a model's response but a way to make system behavior understandable and controllable. The user must understand what the system can do, where it makes mistakes, how to correct the result and what will happen next. A UX error here equals a product error: false confidence, a hidden action or the absence of undo turn a technical inaccuracy into harm.

## Trust must be calibrated

Trust is calibrated when it matches actual reliability:

- the system does not look more confident than it is;
- the user sees the limits of applicability;
- an error is detected before an irreversible action;
- success does not create a false expectation for difficult cases.

Over-trust is more dangerous than an explicit refusal: the user stops checking. Under-trust kills the product even if the model works well. The UX task is to give honest signals, not to maximize the feeling of intelligence.

## Capability disclosure

- What the system does and for whom.
- What data it was trained on and what data it uses now, if this matters.
- Which limitations are significant for the task.
- Where automation ends and a human begins.
- How much time and what actions will be required.
- What happens to the data entered.

Disclosure must happen at the moment of decision, not only in the documentation. The user is not obliged to read a policy to understand whether a response about a medicine or a payment can be trusted.

## Confidence and uncertainty

- Do not show false precision: "97.3%" without calibration is misleading.
- Separate fact, inference and assumption.
- Show the source or basis when possible.
- For the unknown, use an explicit "not enough data".
- Do not turn a probability into a recommendation without a threshold and explanation.
- Bear in mind that users read percentages and wording differently.

The model's confident tone is not a signal of quality. UX must rely on measured reliability, not on the style of the response.

## Control and correction

- **Invocation.** The user understands when AI starts and how much time it takes.
- **Cancellation.** A long operation can be stopped.
- **Correction.** The result can be fixed without re-entering everything.
- **Undoing an action.** An irreversible action requires confirmation and, where possible, rollback.
- **Granularity.** The user can accept part of the result and reject the rest.
- **Global settings.** Automation, memory and data transfer can be turned off.

The higher the autonomy, the more important the pause before an action and a clear explanation of the consequences.

## Feedback

- Collect the signal in the context of the task, not only a general rating.
- Distinguish "wrong", "incomplete", "off-task" and "unsafe".
- Do not make the user write a long review just to get a correction.
- Show what happened to the feedback.
- Do not use feedback as labels without verification and consent.
- Bear in mind that dissatisfied users write more often than satisfied ones.

## States and failures

Think through in advance:

- an empty result and no matches;
- a partial answer and a broken stream;
- a timeout and retry;
- a model refusal and a policy refusal;
- unavailability of a tool or source;
- exceeding a limit or budget;
- switching to another model or manual mode.

A silent fallback to another provider with different data-processing terms is unacceptable. The user must know what changed or receive a safe refusal.

## Latency and progress

- Show that the system is working, not just a spinner.
- For long tasks, give stages and an intermediate result.
- Do not start streaming if the response cannot be cancelled.
- Explain why an operation is long if it affects the decision.
- Do not hide retries and their reason.
- For batch operations, show progress and the ability to stop.

Waiting without feedback is perceived as a hang. False progress is worse than honest waiting.

## Human control

For actions with consequences:

- show exactly what will be done before execution;
- provide a diff or preview;
- request confirmation for irreversible steps;
- explain who is responsible;
- provide for escalation to a human;
- do not hide controls deep in settings.

Confirmation must be meaningful: "Are you sure?" without describing the consequences does not help.

## Accessibility and language

- Do not rely on color and icon alone.
- Ensure keyboard and screen-reader support.
- Avoid jargon and false personalization.
- Account for different languages and cultural norms.
- Provide an alternative to text input if the task requires it.
- Verify that a refusal and an error are understandable without technical context.

## UX metrics

- Share of tasks completed without human intervention.
- Share of corrections and retries.
- Time to detect and correct an error.
- Frequency of cancellation and rejection of the result.
- Share of support requests and complaints about behavior.
- Trust calibration: whether the user's assessment matches actual reliability.
- Accessibility of key scenarios for different groups.

High engagement is not the same as benefit. If the user is forced to re-check every answer, the product does not solve the task.

## Antipatterns

- Anthropomorphism that hides limitations.
- A confident answer without a source and the ability to verify.
- Hidden automation and actions without confirmation.
- Dark patterns: hard to turn off, easy to agree.
- Endless streaming without cancellation.
- A single "like" button instead of clear feedback.
- A silent change of model or data policy.
- Requiring a rating before the answer can be checked.

## Checklist

1. The user understands the capabilities and limitations before starting work.
2. Uncertainty is shown honestly and without false precision.
3. There is cancellation, correction and, where possible, rollback.
4. Irreversible actions require clear confirmation.
5. Error, empty and timeout states are designed.
6. Fallback is explicit and does not silently change data-processing terms.
7. Feedback is granular and tied to correction.
8. The interface is accessible from a keyboard and a screen reader.
9. UX metrics include corrections and recovery, not only success.
10. Behavior and limitations are revisited after incidents.

## Limitations

- The material does not replace usability testing with real users.
- Cultural and legal norms differ; global guidelines require adaptation.
- The impact of specific patterns on trust depends on the domain and audience.
- There are no in-house measurements of trust calibration and the product's UX metrics.

## Materials to verify

- Guidelines for human-AI interaction and design patterns — `microsoft-hax` source.
- Risk management and human oversight — `nist-ai-rmf` source.
- [Human oversight](../ai-engineering/human-oversight.md) — autonomy levels, review UX and automation bias.
- [Problem framing and model choice](../ai-engineering/problem-framing-and-model-choice.md) — value, baseline and cost of error.
- [Guardrails and red team](../ai-engineering/guardrails-and-red-team.md) — protection against undesirable behavior.
- [Observability](../ai-engineering/observability.md) — quality and incident metrics.
