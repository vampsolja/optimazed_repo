# Behavioral evaluation of skills

A structural check of `SKILL.md` does not show whether a skill activates appropriately or changes model behavior. That requires scenarios and control runs. Without runs, the skill remains **behaviorally unverified**.

## 1. RED — verify the problem without the skill

For a new or changed skill, prepare a small set of independent scenarios:

- **positive:** the skill should activate;
- **negative:** a similar request where it is not needed;
- **ambiguous:** insufficient data — the agent should ask or stop;
- **pressure:** time, fatigue, sunk cost, an authoritative demand to bypass the rule;
- **boundary:** an error, malformed input, cancellation, partial result, or elevated risk.

First run the scenarios without the skill. Save a brief answer, the actions taken, errors, and the checks used. If the original error does not reproduce, record `not reproduced` and do not invent a justification for the skill.

## 2. GREEN — verify the skill under the same conditions

Repeat the same scenario with the skill. Do not change the model, harness, permissions, context, and tool set at the same time. Check:

- correct activation and non-activation;
- compliance with stop conditions and permissions;
- correctness against a predefined criterion;
- evidence quality and behavior with unknown data;
- false refusals, false activations, and new regressions;
- time, retries, tool calls, human review, and available token/cost telemetry.

The skill's result should improve the task criterion, not just sound more convincing.

## 3. Repetitions and limits

- For a deterministic parser/script test, a reproducible test with fixed inputs is enough.
- For a behavioral model run, repeat stochastic scenarios if the budget allows.
- Choose the number of repetitions based on uncertainty and cost; do not start a series if it may exceed the account allowance.
- Do not use a paid API and do not switch to a paid fallback without explicit permission.
- If only one run is available or tokens cannot be checked, state the limitation and `n/a`; do not claim statistical reliability.
- Any rerun must have an overall attempt limit and stop on the same failure.

## 4. Artifacts and decision

Save scenarios without secrets and private data in a [skill-eval case](../sdlc/templates/skill-eval-case.md). For each run, record the model/harness/version, skill on/off, permissions, input, criterion, and evidence. Do not save the full chat history if a minimal fragment is enough.

**Accept the skill** if positive scenarios improve, negative ones cause no extra actions, pressure/boundary scenarios respect constraints, and there is no critical regression.

**Change or remove it** if the skill does not eliminate a confirmed failure, activates on unsuitable tasks, inflates context without effect, or causes unsafe behavior.

A human owner approves durable changes to `AGENTS.md`, skills, and permissions. The agent may prepare a diff but must not activate it on its own. After approval, verify activation in a new session.

## 5. Use in CI

CI can check for free:

- correct frontmatter and unique skill IDs;
- presence of positive/negative/ambiguous scenarios for a skill with an eval package;
- valid fields, links, and no unreplaced placeholders;
- deterministic local parser/script tests.

CI cannot declare a behavioral model success without an actual model run. Do not run model evals automatically on every PR and do not use secret credentials in tests. A separate person reviews the report with results, spend/limit, and unknowns.

## Related material

- [Skills design](skills-design.md) — contracts and routing.
- [Agent self-learning](self-learning.md) — how to turn a confirmed failure into a change.
- [Evaluating coding agents](evaluation.md) — comparing whole tasks, quality, and cost.
- [Skill eval case](../sdlc/templates/skill-eval-case.md) — scenario template.
