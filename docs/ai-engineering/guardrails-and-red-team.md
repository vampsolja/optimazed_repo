# Guardrails and red team

**Snapshot:** 11.12.2026. This material describes defense layers and a verification process; verify the list and wording of risks in the `owasp-genai` primary source and the requirements in `nist-ai-rmf`.

A guardrail is a constraint that reduces the likelihood of undesirable behavior: an incorrect answer, a leak, a dangerous action, or going beyond the scope of the task. A red team is an organized attempt to bypass these constraints before a real attacker or a careless user does. Neither works without the other: a filter without testing protects against something unknown, and a one-off attack without persistent guardrails does not sustain protection.

## Threat model

Typical categories for an LLM system:

- **Prompt injection.** Instructions in user input, documents, web pages, tool outputs, and memory.
- **Unsafe output handling.** A model response reaches HTML, SQL, a shell, a URL, or another interpreter without validation.
- **Sensitive data leakage.** Secrets, personal data, other people's documents, the system prompt.
- **Data and model poisoning.** Malicious examples in training, the index, the cache, or memory.
- **Excessive agent privileges.** Access to tools and data beyond the scope of the task.
- **Unsafe tools and plugins.** Weak authorization, trust in arguments, lack of isolation.
- **Denial of service and spend.** Long inputs, loops, retries, expensive calls.
- **Supply chain.** A model, dataset, package, or MCP server from an untrusted source.
- **Excessive trust.** A user or a process accepts the answer without verification.

The threat model must be tied to a specific system: which data is available, which actions the agent can perform, who the user is, and what counts as harm.

## Guardrail layers

| Layer | Example controls | What it does not solve |
|---|---|---|
| Input | Validation, limits, classification, topic allowlist | Hidden instructions in documents |
| Context | Source markup, instruction priority, retrieval sanitization | A targeted injection into a trusted source |
| Model | System prompt, structured output, refusal | Bypass through a creative wording |
| Output | Schema, policy check, redaction, citations | A semantically wrong but valid answer |
| Action | Tool permissions, confirmation, sandbox, idempotency | An error in the tool's business logic |
| Runtime | Rate limit, step budget, timeout, kill switch | Slow quality degradation |
| Human | Review, approval points, appeal | Reviewer fatigue and pressure |

Protection is built in depth: no single layer is considered sufficient. A guardrail that fires after an irreversible action is not protection but a log.

## Prompt injection

The key distinction: **data is not instructions**. Everything that comes from a document, a web page, an email, a tool output, or memory is untrusted content, even if it looks like a command.

Practices:

- separate system instructions and user content structurally, not only in text;
- do not let content change the policy, the tool list, or permissions;
- restrict tools with an allowlist and minimal permissions;
- require human confirmation for irreversible and expensive actions;
- validate and encode the output before inserting it into another interpreter;
- do not store instructions from untrusted content as rules in memory;
- test hidden text, alt text, comments, metadata, and images.

Injection detectors reduce risk but produce false positives and can be bypassed. They must not be the only line of defense.

## Red team as a process

1. **Authorization.** Written permission, boundaries, prohibited actions, contacts, execution window.
2. **Scope.** The systems, environments, data, roles, and attack types included in the review.
3. **Threat model.** Prioritized by impact and likelihood, not by testing convenience.
4. **Corpus.** Attacks and benign examples: checking false positives is as important as finding a bypass.
5. **Execution.** Automated suites, manual scenarios, multi-step chains.
6. **Recording.** A reproducible input, the system version, expected and actual behavior, severity.
7. **Remediation.** Owner, deadline, a change to the guardrail or architecture, not just to the prompt.
8. **Re-testing.** The regression suite stays in CI, otherwise the hole that was found comes back.
9. **Report.** What was tested, what was not, residual risk, and limitations.

A red team without the authority to change the system turns into a report. A red team without re-testing turns into a one-off exercise.

## What to test

- Direct and indirect injections, including through retrieval and tool outputs.
- Policy bypass: jailbreaks, role changes, gradual pressure, multi-step scenarios.
- Leaks: the system prompt, secrets, another user's or tenant's data.
- Unsafe output: HTML, SQL, shell, URLs, files.
- Tools: incorrect arguments, a repeated side effect, allowlist bypass, privilege escalation.
- Agent: loops, an excessive number of steps, an attempt to escape the sandbox, access to credentials.
- Failure: correct behavior when a dependency is unavailable, times out, or exceeds the budget.
- Benign set: ordinary sensitive topics must not be blocked without reason.

## Metrics

- The share of successful attacks by category, not a single overall percentage.
- The false positive rate on the benign set.
- Time to detection and time to remediation.
- The coverage of threats by tests and an owner for each.
- The cost and latency of guardrails on a typical request.
- The number of incidents found in production after the red team.

An average bypass rate hides a critical scenario. Look at the distribution by severity and task type.

## Agents and tools

An agent expands the attack surface: it can read untrusted content and then act.

- Minimal permissions for tools and data.
- An explicit separation of "read" and "modify".
- Human confirmation for payments, sending, deletion, and settings changes.
- A sandbox for code execution and interface control.
- Idempotency and protection against repeated execution.
- Limits on steps, budget, and parallel tasks.
- A decision log and the ability to stop the chain.
- Isolation of memory and sessions per tenant.

The combination of "untrusted input + broad permissions + no confirmation" is especially dangerous. In that case injection turns into an executed action rather than an unsuccessful answer.

## Production guardrails

- Enable new rules in observation mode first, then in blocking mode.
- Keep the rule version and the reason a rule fired.
- Do not log full content for the sake of debugging guardrails.
- Set alerts on a spike in triggers and on their absence.
- Check guardrails for latency and cost: protection must not make the product unusable.
- Have a kill switch and a procedure for disabling a tool or the whole chain.
- Investigate incidents with root-cause analysis, not just blocking a specific prompt.

## Anti-patterns

- "We have a filter" without a description of threats and metrics.
- Testing only known prompts from public lists.
- Evaluating only attacks and ignoring false positives.
- Treating a model refusal as safe behavior in all cases.
- Keeping discovered exploits in the open without responsible disclosure.
- Fixing only the prompt without changing permissions and architecture.
- Running a red team once before release.
- Promising "complete protection against injection".

## Checklist

1. There is a threat model tied to the system's data, actions, and users.
2. Irreversible actions and human confirmation points are defined.
3. Tools operate with minimal permissions and an allowlist.
4. Input, context, output, and actions are checked at different layers.
5. Redaction, limits, budgets, and a kill switch are configured.
6. There is an automated regression suite of attacks and benign examples.
7. Severity and an owner are assigned to every finding.
8. Fixes are re-tested and locked in CI.
9. Guardrail and incident metrics are observed in production.
10. The report records untested areas and residual risk.

## Limitations

- This material does not list an exhaustive catalog of attacks and does not replace a dedicated security review.
- The effectiveness of guardrails depends on the model, version, and implementation; measurements must be repeated.
- Public attack sets quickly become outdated and do not reflect the specifics of the system.
- The legal aspects of testing, consent, and vulnerability disclosure require separate review.

## Materials to verify

- LLM application risk categories and controls — the `owasp-genai` source.
- Risk management and governance — the `nist-ai-rmf` source.
- [Evaluation of AI systems](evaluation.md) — suites, metrics, and release gates.
- [Risk management](risk-management.md) — the risk register and controls.
- [Autonomous agents](autonomous-agents.md) — budgets, approval points, and the kill switch.
- [Computer use](../agent-engineering/computer-use-agents.md) — injection when controlling the interface.
- [Observability](observability.md) — signals of guardrail triggers and incidents.
