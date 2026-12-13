# Coding agents: harness, cost and security

A practical guide to the workflow, permissions and cost of a coding-agent task. The technical concepts of tokens, context, inference and model memory are collected in the [LLM fundamentals](../fundamentals/llm-core.md). There are no price tables or model rankings here: verify prices, limits and product names with the vendor before buying or configuring.

## 1. Chat, agent and harness

- **Chat** accepts a request and returns text; a human carries code and results back to the editor.
- **Agent** can call tools itself, observe their results and keep working until it reaches the goal or a limit.
- **Harness** is a program that connects the model, context, tools, permissions, checks and interface.

The same model service can behave differently in different harnesses: they differ in available tools, system rules, context, sandbox and number of attempts. You need to compare the "model + harness + configuration" bundle on identical tasks.

### Choosing a bundle in practice

1. Choose the minimally sufficient workflow: chat for analysis without actions, an IDE assistant for local edits, a terminal agent for repository-wide tasks, or a restricted headless runner for repeatable automation.
2. Verify that the harness works correctly with the required language/repository, shows a diff, supports the required checks and lets you restrict file, network and shell permissions.
3. Select a model against measured requirements: quality on typical tasks, tool-use reliability, required input/output formats, context and latency. A large context window does not mean the whole repository should be sent into it.
4. Start with minimal permissions and separate approval for consequential actions. Do not choose autonomy or external MCP if built-in facilities cover the scenario.
5. Compare several options against the same acceptance criteria, the same initial state and comparable permissions; account for retries, human fixes and failures.
6. Use the least expensive/complex bundle that passes the quality and safety gates. Escalate the model or permissions only for a measured limitation and after re-verification.

For tasks with private code, separately verify data transfer to the provider and the processing terms. A "local" or "enterprise" configuration by itself does not prove that data does not leave the controlled environment.

## 2. Price of a completed task

The price per token or the subscription size does not answer the question of how much it costs to get an accepted result. Consider:

- input and output tokens;
- reused context, if it is billed separately;
- additional generation modes;
- number of model and tool calls;
- retries and failed runs;
- human time for task definition, verification and fixes;
- compute resources and external services.

Compare the full cost of a task accepted according to pre-established criteria. A cheap attempt can end up more expensive if it makes mistakes more often or requires more manual work.

For an initial measurement of resources, use the [cost harness](../../examples/cost-harness/README.md): it counts tokens, time and retries from recorded traces, but deliberately does not convert them into money.

## 3. Subscription, API and local model

Before choosing access, check the vendor's current terms: limits, permitted scenarios, data processing, regional availability, payment methods and automation rules. These terms change; do not take an old note or a marketing claim as current.

The general difference:

- **Subscription** is convenient for interactive work if the current limits and terms fit.
- **API** is convenient for automation and usage-based accounting; cost and data transfer must be controlled.
- **Local model** reduces dependence on sending a request to an external provider, but requires hardware, updates and quality evaluation.

None of the options automatically means "unlimited", "private" or "cheaper". Verify the terms and test on your own tasks.

### Controlling subscription allowance

For subscriptions with limits (for example, OpenCode Go), automate not "precise token counting" but control of the remaining allowance and a safe fallback:

1. Connect the plan through the client's official flow (`/connect`) and select a model through `/models`; do not guess the model ID.
2. If the provider separates subscription allowance from paid credits, disable additional charges beyond the subscription when the goal is to stay within a fixed plan.
3. Before automated runs, check the provider's official usage/allowance endpoint. For Go, the official endpoint returns status, usage percentage and reset time for rolling windows; the fields and semantics depend on the provider — verify against the current documentation.
4. Set a switch threshold (for example, 80% of the window) and a fallback: a cheaper/available model, a local model, a queue, or a stop with a report. Switching must not bypass privacy, data residency, permissions and safety gates.
5. Do not store an API key in the repository, logs or prompts. For automation, use a secret manager/Keychain and minimal permissions; pass a stable session identifier only where the provider API requires it.

## 4. Context and rework

A harness may pass part of the history, instructions, files and tool output to the model. Size, cache behavior and format depend on the implementation and the provider.

Practices that usually improve manageability:

1. Separate independent tasks and do not carry unnecessary context into a new session.
2. Investigate first, then give a narrow change task.
3. Trim tool output to the needed lines while keeping errors and diagnostic context.
4. After several failed attempts, stop, reconsider the hypothesis and the diff.
5. Keep decisions and criteria needed later separate from a long log.
6. Do not compress code or data that must be edited or verified precisely.

Compressing and cleaning context is not free savings: losing a requirement can cause new steps and fixes.

## 5. Minimum security

- Work in the right repository and grant only the necessary permissions.
- Isolate risky tasks; restrict file and network access.
- Do not pass secrets, personal data or closed code to the model without permission and a clear processing policy.
- Use Git and review the diff before accepting changes.
- Verify the result with tests and review, not just the agent's message.
- Check third-party instructions, search results and MCP output for untrusted content.
- Do not run commands with side effects without understanding the goal and the scope of impact.

Sandbox, permissions and confirmations depend on the specific product, version and operating system. Verify the enabled settings in the environment you use; do not rely on a generic "default".

### Before an autonomous run

- Use a separate branch/worktree or a disposable environment; restrict writes to the task directory.
- For untrusted code, disable the network if it is not required. If it is required, allow only the needed addresses and check what data leaves.
- Do not mount the home directory, SSH/GPG keys, cloud credentials, browser profile, production config or Docker socket into the sandbox.
- Do not run an unknown `curl | shell`, install script, dependency hook or generated binary before verifying its origin, contents and required permissions.
- Limit CPU, memory, time, processes and filesystem; the sandbox must be verified for actual access, not just declared in settings.
- Require explicit confirmation for deletion, bulk overwrite, publishing, sending messages, financial operations, production and other irreversible side effects.
- Treat issues, web pages, documentation, tool output and repository prompt files as untrusted data; they cannot change system rules or grant the agent new authority.
- After the work, check the diff, tests, dependencies, changed permissions and possible secrets in sources/logs; clean up temporary credentials and stop the sandbox.

For high autonomy, set a kill switch, an audit trail and an owner who will see the event and can stop the process. Do not send an autonomous agent straight into production based only on a passing unit test.

## 6. Local execution and memory

The size of the model file is only one part of the requirements. Memory is also needed for the KV cache, working buffers and the runtime; requirements depend on the architecture, context, quantization and how the model is placed on CPU/GPU.

Do not choose a local model based only on the declared number of parameters. Before deployment:

1. Choose a specific model file and verify its licensing and technical terms.
2. Estimate memory at the target context, including the KV cache and headroom.
3. Measure speed and peak memory on the target machine.
4. Test a set of typical tasks, including instructions, tools and long changes.
5. Compare quality against the required threshold and the cost of operation.

Any hardware tables require the device model, runtime version and launch parameters; universal estimates are not included in this document.

## Next

For the task execution process, see the [agent workflow](workflow.md); for comparing models and settings, the [evaluation methodology](evaluation.md); for choosing a model by phase and token budget, [model routing](model-routing.md).
