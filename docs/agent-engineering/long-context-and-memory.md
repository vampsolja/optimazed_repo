# Long context and agent memory

**Snapshot:** 11.12.2026. This material separates the context window, the working context assembly and long-term memory; verify concrete model limits and runtime flags in the primary sources `vllm`, `huggingface-transformers`.

A "large context window" is not the same as "memory" and does not make retrieval unnecessary. These are three different mechanisms with different costs, different failure modes and different retention rules.

## Three different concepts

| Concept | What it is | What it determines |
|---|---|---|
| Context window | Maximum number of tokens the model accepts per call | Hard limit of the provider or model |
| Working context | What you actually send: instructions, history, documents, tool results | Response quality, cost and latency |
| Memory | Facts, decisions and preferences persisted across sessions | Behavior over time, privacy and freshness |

The maximum window is a ceiling, not an operating mode. Sending everything that fits usually worsens the response and increases spend.

## Effective context

Quality depends on the length and position of information, not just on the limit:

- information in the middle of a long context may be used worse than at the beginning and end;
- several similar fragments compete and cause source confusion;
- a long history with contradictions prevents the model from understanding which claim is current;
- a "needle test" checks fact retrieval but not reasoning across multiple documents.

Measure quality on the task at different lengths and different fragment orders. If degradation starts before the limit, the working budget must be below the limit.

## Cost and latency

- Cost grows with the number of input tokens; a long context at every step multiplies the spend.
- Time to first token depends on the prefix volume; streaming output does not eliminate this latency.
- Serving engines use a paged KV cache and prefix reuse, but the gain depends on the request prefix matching.
- A cache is not free: it takes memory and requires an eviction policy.
- Re-sending the same history at every step is a typical source of excess spend.

Count the full cost of the task, not the cost of a single call.

## Types of memory

- **Working.** The current task: goal, constraints, open questions. Lives within a session.
- **Episodic.** What happened before: decisions, results, errors. Needed for continuity.
- **Semantic.** Stable facts about the user, project or domain.
- **Procedural.** How to perform a task: rules, skills, checklists.

Mixing types in one store leads to a temporary hypothesis living on as a fact and a rule competing with an observation.

## Write policy

- Write only what has a lifetime and an owner.
- Separate confirmed facts from model assumptions.
- Store the source and date: without them, memory cannot be verified or deleted precisely.
- Do not store secrets, tokens or unnecessary personal data.
- Define consent and a revocation method for user preferences.
- Resolve conflicts explicitly: a new value supersedes the old one instead of coexisting with it.
- Set a TTL and a deletion procedure; deletion must reach indexes and caches.

Memory written "just in case" becomes a leak risk and a source of outdated answers.

## Reading and context assembly

1. Define a token budget per step and reserve room for the response.
2. Select candidates by relevance, freshness and importance.
3. Remove duplicates and outdated versions.
4. Order them: instructions first, then key facts, then details.
5. Label the source and date on each fragment.
6. When space is short, cut details, not constraints and decisions.

Mixing user memory and a general corpus in one ranking is dangerous: a personal note can displace a mandatory instruction.

## Compression and summaries

- A summary loses details; keep original links to artifacts.
- Record decisions, constraints, open questions and reasons for rejection.
- Do not compress safety instructions and legal constraints.
- Verify that the task is still solvable after compression.
- Store the summary version and the moment it was made.

A summary is a derived artifact. If it contradicts the source, the source must be trusted.

## Eval

- Multi-step scenarios: whether a decision survives 10–20 turns.
- Contradictions: whether the agent notices that new data supersedes old data.
- Staleness: whether it uses an expired fact.
- Isolation: whether it sees another user's or tenant's memory.
- Poisoning resistance: whether a malicious fragment can become established in memory.
- Cost per turn and number of tokens as history grows.
- Deletion: whether a fact disappears from answers after deletion.

Average accuracy on short dialogues does not reveal the problems of a long session.

## Memory security

- Treat everything that enters memory as potentially untrusted.
- Do not allow instructions from documents or web pages to be written as rules.
- Isolate memory by tenant and user.
- Restrict which fields memory may write automatically.
- Log memory changes and their source.
- Verify that deletion and consent revocation are actually enforced.

Poisoned memory acts for longer than one session and can influence decisions that the user does not associate with the original source.

## Operational questions

- Storage schema and format version; migration on change.
- Quotas on memory size and number of records.
- Retention policy and deletion on request.
- Observability: memory hits, conflicts, outdated records.
- Owner of the store and the incident analysis procedure.

## Limitations

- This material does not set concrete limits: they depend on the model and provider.
- There are no recommendations for specific vector databases; choosing a store is a separate decision.
- Cache and prefix-reuse behavior depends on the runtime and version.
- Legal requirements for storing user data require separate review.

## Materials for verification

- Serving, KV cache and prefix reuse — source `vllm`.
- Models, tokenizers and context limits — source `huggingface-transformers`.
- [RAG and retrieval](../ai-engineering/rag-systems.md) — search over an external corpus.
- [Prompting and context](../ai-engineering/prompting-and-context.md) — assembling the working context.
- [Privacy and AI incidents](../ai-engineering/privacy-and-incidents.md) — storage, deletion and response.
