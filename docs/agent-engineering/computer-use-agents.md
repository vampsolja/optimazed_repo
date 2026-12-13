# Computer use: agents that control the interface

**Snapshot:** 10.12.2026. This material describes the computer use model and practical limitations; verify concrete request fields, supported environments and SDK versions in the primary source `google-computer-use`.

Computer use is a mode in which a model controls an interface: it receives a screenshot, proposes an action (click, type, scroll, navigate) and receives the result of the next step. The model does not perform actions itself: the client application interprets the proposed calls and executes them in a browser, mobile or desktop environment.

## How it differs from tool calling

| Aspect | Tool calling | Computer use |
|---|---|---|
| Input | Structured arguments | Screenshot and step history |
| Action | Explicitly described tool | Coordinates and low-level input operations |
| Contract | Tool schema | Pixel geometry, resolution, UI state |
| Failure | Tool error | A wrong step is often indistinguishable from a "normal" click |
| Verification | Return value | A new screenshot and state comparison |

Tool calling is preferable when a service has an API. Computer use is justified when there is no API, the interface is legacy, or the task is to verify the UI itself.

## The step loop

1. The application sends a request with a goal, a screenshot and environment settings.
2. The model returns a proposed action; in supported versions, with an intent explanation and a safety decision.
3. The client checks the safety decision: allowed, requires confirmation or blocked.
4. The client scales the normalized coordinates to the actual viewport and performs the action.
5. The application captures the new state and sends the result back, after which the cycle repeats.

The key consequence: the quality of the system depends not only on the model but also on the client implementation — coordinate scaling, waiting for loading, handling dialogs and verifying the result.

## Security

- **Isolation.** Run the controlled environment in a sandbox (VM or container) without access to personal files, the local network and saved passwords.
- **Permissions.** Give a separate account with minimal privileges; do not use the user's primary session.
- **Irreversible actions.** Purchases, sending messages, deletion, changing settings and payments require human confirmation.
- **Model safety policy.** Treat "requires confirmation" and "blocked" decisions as mandatory, not as a hint.
- **Prompt injection.** Text on a page is untrusted data. Hidden instructions in the DOM, images and pop-ups can redirect the agent; enable available detection mechanisms but do not consider them complete protection.
- **Domains.** Restrict navigation with an allowlist; an unexpected navigation to another domain is a reason to stop.
- **Secrets.** Do not enter passwords and keys through the model; authentication is performed by a human or a separate protected mechanism.
- **Audit.** Store steps, screenshots and decisions without sensitive data so an incident can be analyzed.

A screenshot may contain personal data, correspondence and tokens in plain text. This is not "just a picture" but processing of sensitive content.

## Reliability

- A hard step limit and a timeout per task; when exhausted, stop rather than loop forever.
- Verify state after every action: the expected element, URL, text, not just "the click was performed".
- Treat downloads, cookie banners, captchas and modal windows as normal situations.
- Resolution and scaling: coordinates are normalized, but the actual viewport, DPI and zoom change the result.
- Wait for DOM or network stability instead of a fixed pause.
- Retry a step only after a confirmed error; a blind retry can submit a form twice.
- Limit the number of parallel sessions and resources per session.

The model may confidently describe a non-existent element or misread an icon. That is why verification against the actual interface state is mandatory.

## Eval

- A set of tasks with deterministic verification of the final state: a created record, a submitted form, a changed status.
- Separate scenarios for failure: an unavailable site, a changed design, a payment requirement, missing permissions.
- Metrics: share of successful tasks, number of steps, number of redundant actions, share of human interventions, error recovery.
- Injection tests: hidden text, fake buttons, instructions in comments and alt text.
- Repeatability check: the same scenario on a clean profile and on a "dirty" state.
- Record the environment separately: browser, version, resolution, locale, time zone.

An average success rate hides failures at critical steps; look at the distribution by task type, not just the overall score.

## Cost and latency

Each step is a screenshot, a model request and a wait. The full cost of a task is the sum of the number of steps, screenshot size, retries and human time for confirmations.

- Measure latency by step, not only in total.
- Reduce the number of steps: direct navigation by URL is cheaper than a series of clicks.
- Do not send full-screen screenshots if a fragment is enough, but verify that the model sees the necessary context.
- Account for retries after errors and "idle" waiting steps.

## When not to use it

- The service has a stable API or export — use them.
- The action is irreversible and costly to get wrong, and a human cannot confirm every step.
- The task requires access to sensitive data without separate consent.
- The interface changes more often than an eval set can be maintained.
- Guaranteed legal validity of the result is required.

## Launch checklist

1. A sandbox and a separate account with minimal privileges are chosen.
2. Actions that require human confirmation are defined.
3. A domain allowlist, a step limit and timeouts are configured.
4. State verification after every action is implemented.
5. Available injection detection mechanisms are enabled and your own tests exist.
6. Screenshots and logs are stripped of sensitive data and have a retention period.
7. An eval set with final-state verification and failure scenarios exists.
8. Steps, latency and cost are measured on typical tasks.
9. A fallback is defined: hand over to a human, stop or suggest an API.
10. An owner and a review procedure after an interface change are recorded.

## Limitations

- Supported environments and capabilities differ by model and version; check the current documentation.
- Injection detection reduces risk but does not eliminate it.
- Examples in the documentation show a minimal loop, not a production wrapper.
- Evaluation on synthetic sites does not transfer to real interfaces without a separate set.
- Legal questions of automating third-party services, consent and liability for agent actions require separate review.

## Materials for verification

- The tool description, supported environments, safety policies and injection detection — source `google-computer-use`.
- [Autonomous agents](../ai-engineering/autonomous-agents.md) — budgets, approval points and kill switch.
- [Human oversight](../ai-engineering/human-oversight.md) — autonomy levels and confirmation UX.
- [Evaluation of AI systems](../ai-engineering/evaluation.md) — eval methodology and release gates.
- [A2A: agent-to-agent interaction](agent-to-agent-protocol.md) — calling another agent as a service.
