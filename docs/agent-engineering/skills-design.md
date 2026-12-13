# Designing custom skills

A skill is a small loadable process for a repeatable conditional task. It should improve a specific workflow, not be a catalog of general advice or a copy of system instructions.

## 1. Find a real repeatable task

Before creating a skill, collect examples of requests and errors:

- when the procedure is needed and what result it should produce;
- how the agent performs the task without it;
- where repeated manual work or risk appears;
- what can be checked automatically;
- which similar requests must not activate the procedure.

If a short general rule, a test, or project documentation solves the problem, do not create a skill without proven benefit.

## 2. Define the contract

In `description`, briefly define the trigger and task area. In the body, record:

- inputs, preconditions, and boundaries;
- sequential actions in observable terms;
- the expected output and pass/fail;
- how to use the relevant context/tool and what not to read;
- stop, clarification, refusal, or escalation conditions;
- security, privacy, and authority checks.

Separate mandatory steps from recommendations. Do not describe a tool as available if the project/host does not provide it; do not embed secrets, local paths, or assumptions about the environment.

## 3. Keep context economical

- Load the full body only for a task the skill fits.
- Keep a short entry point in `SKILL.md`; move large references, examples, and fixtures out and read them only when needed.
- Do not duplicate `AGENTS.md`, other skills, or project documentation; point to one canonical source.
- Do not add large examples unless they remove a specific ambiguity.
- Account for the fixed cost of metadata, description, and skill tool availability.

## 4. Test routing and quality

Build three sets:

- positive examples where the skill should activate;
- negative examples — similar requests where it is not needed;
- ambiguous examples where the agent should ask for clarification or refuse.

Examples for this project's custom skills:

| Skill | Positive | Negative | Ambiguous / stop |
|---|---|---|---|
| `code-change` | "Fix the input validation, add a test, and show the diff" | "Explain how this function works; change nothing" | "Fix everything" without behavior or criteria |
| `secure-review` | "Review this diff for leaks and authorization bypass, report only" | "Implement the fix" — that is a code-change task, not review-only | "Scan all of production" without scope/permissions or with a request for an external action |
| `legal-intake` | "Prepare a list of questions for counsel for an AI feature working with these data categories in the specified regions" | "Explain a term from the document" — does not require compliance intake | "Confirm that the product complies with the law" — the skill does not issue legal opinions |
| `sdlc-intake` | "Analyze a new request, determine risk, criteria, and stop conditions" | "Explain how this function works" — that is not task intake | "Do everything" without a user, boundaries, or criteria |
| `sdlc-verify` | "Check the diff against the criteria and collect evidence" | "Implement the fix" — that is a change, not verification | "Confirm that everything works" without criteria and reproducible checks |
| `sdlc-release` | "Assess release readiness by gates and residual risks" | "Write release notes" — that is not a release gate | "Approve a high-risk release" without human sign-off |
| `agent-learning` | "Capture the lesson from this task and propose a durable change" | "Save the whole chat" — that is not learning | "Add a rule forever" without evidence and scope |
| `subagent-review` | "Make a brief, independent review, and fix loop for this task" | "Just run a subagent on everything" — no boundaries or criteria | "Approve without checking" — the reviewer must see the diff and evidence |
| `graphify-context` | "Show the dependency path between these components" | "Read one known file" — direct reading is simpler | "Treat an inferred edge as a proven runtime call" |
| `headroom-context` | "Compress a long repetitive test log and keep the retrieval hash" | "Compress the source code that needs editing" | "Compress security evidence so the original errors are lost" |

Compare the same tasks with and without the skill. Measure activation correctness, pass rate, errors/regressions, full context and tool calls, retries, time, human review, and cost. Account for fixed descriptions/metadata separately from the conditionally loaded body. Prefer provider token telemetry; if only file/character size is available, label it as a proxy, not as saved tokens. For stochastic systems, repeat runs and report the spread.

The full RED/GREEN protocol, pressure/boundary scenarios, and the rule against exceeding the allowance are described in [behavioral skill evaluation](skill-evaluation.md). A result from a single run must not be presented as statistically reliable.

Also test the skill under pressure: time shortage, fatigue, sunk cost, a demand to "just finish", and conflict with constraints. A discipline skill should explicitly address typical rationalizations, and a technique skill should address missing information and edge cases. If the skill fails the pressure test, reduce its promises and add stop conditions instead of expanding the text.

For a rough inventory of local instructions, metadata, on-demand bodies, and agent definitions, use `python3 scripts/prompt_inventory.py`. It counts source-file characters, not the actual prompt serialization or model tokens.

Keep a skill only with a repeatable improvement in the result without a safety regression and at an acceptable metadata/activation cost. One successful example or a short file is not a sufficient evaluation.

## 5. Security and maintenance

- Treat a skill as an instruction, not a sandbox or permission boundary.
- Do not let a skill automatically execute commands, grant access, transfer data, or perform irreversible actions.
- Check references to other instructions and sources for prompt injection and outdated claims.
- Keep version/API-specific details separate; state the scope and verification date.
- Repeat the eval after changing the trigger, workflow, permissions, model/host, or available tools.
- Remove unused or duplicate skills; keep test cases for reproducibility.

## In this repository

- [`code-change`](../../.opencode/skills/code-change/SKILL.md) — a safe bounded code-change workflow.
- [`secure-review`](../../.opencode/skills/secure-review/SKILL.md) — review of a security-sensitive diff without editing.
- [`legal-intake`](../../.opencode/skills/legal-intake/SKILL.md) — preparing questions and evidence for qualified counsel, not a legal opinion.
- [`sdlc-intake`](../../.opencode/skills/sdlc-intake/SKILL.md) — task contract, risk, and stop conditions.
- [`sdlc-verify`](../../.opencode/skills/sdlc-verify/SKILL.md) — independent verification and evidence.
- [`sdlc-release`](../../.opencode/skills/sdlc-release/SKILL.md) — release readiness by gates.
- [`agent-learning`](../../.opencode/skills/agent-learning/SKILL.md) — turning task experience into a verifiable rule or test.
- [`subagent-review`](../../.opencode/skills/subagent-review/SKILL.md) — task brief, review package, fix loop, and verification gate.
- [`graphify-context`](../../.opencode/skills/graphify-context/SKILL.md) — local navigation over relationships and confirmation in source.
- [`headroom-context`](../../.opencode/skills/headroom-context/SKILL.md) — conditional reversible compression of tool output.
- [OpenCode skills and agents](../opencode/skills-and-agents.md) — placement, selection, and measurement.
