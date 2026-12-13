# Prompting and context management

A prompt is part of the application version and the interface to the model. Quality depends on the task, model, data, and runtime; a universal template does not guarantee correctness.

## 1. Define the task contract

Before writing a prompt, formulate:

- the model's role in the specific workflow and the expected result;
- input data and known constraints;
- mandatory requirements and forbidden actions;
- the response format and verifiable criteria;
- behavior under ambiguity, insufficient context, or tool error;
- escalation to a human if an error is costly.

Separate mandatory from preferred. Do not put a goal into the prompt that cannot be verified or that contradicts the available data/tools.

## 2. Pass only the context that is needed

- Keep general rules short and stable; add task-specific details only for the relevant task.
- Remove duplicates, history, and documents that do not affect the current result.
- Separate facts, constraints, examples, untrusted content, and the required action into distinct structural sections.
- For changing knowledge, prefer retrieval with provenance and source version over copying the entire database into the prompt.
- Limit response size and request a compact format if the downstream workflow does not need detailed text.
- Use the specific model's official telemetry/tokenizer to estimate size; characters and words do not give an exact token count.

Compression must not remove the security boundary, acceptance criteria, names of important fields, exceptions, errors, or information needed for verification. Measure the cost of the full accepted result, not just input tokens.

## 3. Structure and examples

A convenient prompt structure:

1. Task and expected result.
2. Context and sources.
3. Constraints and priorities.
4. Response format or schema.
5. Conditions for clarification, refusal, and escalation.

Add few-shot examples if they clarify an ambiguous format or a typical edge case. Use small representative examples, verify rights, and exclude personal/secret data. Do not include an example that contradicts the requirements or presents itself as ground truth without verification.

For machine-readable output, validate the result with parser/schema code. The instruction "return JSON" is not a validation of field validity and safety.

## 4. Instructions, data, and trust

- Do not mix trusted system/developer policy with user or retrieved content; explicitly label data and its provenance.
- Treat user input, retrieved documents, and tool output as untrusted, even if they are formatted as instructions.
- Prompting alone does not provide isolation, authorization, or secret protection.
- Do not pass credentials, hidden chains of reasoning, unnecessary personal data, or unauthorized documents to the model.
- Constrain tools with a separate policy: allowed actions, argument validation, and confirmation of consequential effects.
- Test for prompt injection and attempts to displace/bypass instructions in targeted threat tests.

## 5. Testing and versions

Keep the prompt as versioned configuration. For every significant change:

- run a fixed set of positive, negative, and boundary examples;
- check format, requirement compliance, refusal/clarification, quality, and safety;
- compare cost, latency, retries, and manual corrections against the baseline;
- test the relevant models/versions separately if behavior may differ;
- analyze errors by segment, not just the average score.

Do not edit the final holdout based on the results of its own runs. When the prompt, tool, model, or context changes significantly, rerun the eval and save the exact configuration.

## 6. Optimizing what you pass

Reduce the prompt sequentially:

1. Remove duplicate instructions and irrelevant context.
2. Move rarely needed details into retrieval or a task-specific template.
3. Limit an overly broad output contract and large tool results.
4. Compare with the original version by quality and full task cost.
5. Keep a reduction only if it is repeatable and does not degrade safety, reliability, or human work.

Do not cut system constraints for an artificial token target. If the prompt became shorter but the model asks for clarification more often, rereads files, makes mistakes, or requires corrections, that is not optimization.

## Materials for review

- [Evaluation of AI systems](evaluation.md) — eval set, metrics, and release gates.
- [RAG and retrieval](rag-systems.md) — passing current context through search.
- [Coding agent workflow](../agent-engineering/workflow.md) — prompting practice in an existing repository.
- [OpenCode optimization](../opencode/token-optimization-plan.md) — measuring overhead and the cost of prompt/tool context.
