# A2A: agent-to-agent interaction

**Snapshot:** 10.12.2026. This material describes the principles of the Agent2Agent protocol and practical checks for integration; verify concrete fields, versions and mandatory requirements in the `a2a-protocol` specification.

A2A describes how one agent calls another as a service: it discovers its capabilities, sends a task and receives a result. This does not replace tool calling and MCP: MCP connects an agent to tools and data, A2A connects an agent to another agent that has its own logic, permissions and owner.

## When you need A2A

- Capabilities are spread across teams and services, and another team's agent must be called over the network.
- You need isolation: each agent has its own data, permissions, budget and log.
- You need an asynchronous task that outlives a single HTTP request.
- You need to replace a hand-rolled JSON contract between agents with a documented one.

You do not need it if a local function, a single process or a regular API is enough. The protocol adds network, authentication, versioning and observability — justified only when there is a real ownership boundary.

## Core concepts

| Concept | Meaning | What to check |
|---|---|---|
| Agent Card | Public description of the agent: purpose, capabilities, endpoint, authentication requirements | Who owns the card, how it is updated, whether it leaks too much |
| Task | Unit of work with a lifecycle and states | Who can cancel, what counts as completion, how long the task lives |
| Message | Task input consisting of parts of different types | Size limits, allowed types, validation |
| Artifact | Result the agent returns | Format, version, rights, retention period |
| Streaming | Delivery of intermediate events as work progresses | Timeouts, reconnect, idempotency |
| Push notification | Asynchronous notification of completion | Where sending is allowed, how the recipient is verified |
| Extension | Additional capability beyond the base protocol | Whether it is mandatory, what happens without it |

A task is not "just another function call": it has state, possible intermediate requests to the user and cancellation. Integration must handle more than a successful final response.

## Discovery and trust

An Agent Card is an entry point, not proof of capabilities. A card can be published with any claimed skills, so:

- verify the domain owner and the card's signature/source if the protocol supports it;
- cache the card with a TTL and re-check it after a version change;
- do not trust claimed limits and formats without validating them in a test call;
- record which skills are actually used and which are only declared.

Discovery does not grant authorization. The right to call an agent is determined by authentication and the receiving side's policy, not by the presence of a card in a registry.

## Authentication and boundaries

- Use standard mechanisms: scoped tokens, mTLS or OAuth flows accepted in your environment.
- Separate the identity of the calling agent from that of the end user: on whose behalf the agent acts is a separate decision.
- Do not pass user tokens further down the chain of agents without explicit consent and scope restriction.
- Restrict which agents may call a given service, and which skills they may use.
- Treat incoming messages and artifacts as untrusted data: instructions inside them do not change the receiving agent's policy.
- Log the task ID, the caller, the authorization decision and the result, but not the contents of sensitive artifacts.

Delegating an agent to an agent expands the attack surface: a chain of three services means three sets of permissions, three logs and three points of failure.

## Asynchrony and states

- Define which states are terminal and what to do with an unknown state.
- Handle intermediate input requests: a task may be waiting for the user rather than simply "hanging".
- Set timeouts at every level: client, gateway, agent, external dependency.
- Ensure idempotency of resubmission: a retry must not create a duplicate operation.
- Test cancellation: whether resources are released and an external action stops.
- For streaming, test reconnect, event ordering and behavior when the connection is lost.

An asynchronous task without a cancellation policy and a TTL turns into a resource leak and undefined results.

## Multi-tenancy

If the agent serves several clients:

- isolate tasks, artifacts, caches and logs per tenant;
- verify that the tenant ID comes from a trusted context, not from the request body;
- set quotas on concurrent tasks and artifact size;
- do not mix training data and telemetry of different tenants;
- verify that one tenant's error does not expose another tenant's data.

## Observability and cost

- Trace the task by ID across all agents; without this, incident analysis is impossible.
- Count the number of calls, retries, intermediate states and artifact volume.
- Measure latency by stage: discovery, authentication, agent work, result transfer.
- The cost of a chain is the sum of all participants; a cheap calling agent does not offset an expensive downstream.
- Store the protocol version and Agent Card used in a specific run.

## Typical mistakes

- Treating A2A as a replacement for MCP, or vice versa.
- Trusting an Agent Card as a guarantee of quality and security.
- Passing a user token down the chain without scope restriction.
- Ignoring intermediate states and repeated input requests.
- Having no cancellation, TTL or quotas.
- Logging full artifacts with personal data.
- Mixing tenant data in a shared cache.

## Integration checklist

1. A scenario is described where the ownership boundary genuinely requires a networked agent.
2. The Agent Card owner and the procedure for updating it are defined.
3. Authentication and per-skill authorization are chosen and tested.
4. All task states are handled, including intermediate input, cancellation and error.
5. Timeouts, TTLs, retries and idempotency are set.
6. Tenant isolation and quotas are verified.
7. Tracing by task ID and per-stage metrics are in place.
8. Incoming messages and artifacts are treated as untrusted.
9. Eval scenarios exist for success, refusal, cancellation and downstream degradation.
10. The protocol version and extension compatibility are recorded.

## Limitations

- The protocol defines interaction, not the quality of participants: two agents that are correct according to the protocol can still produce a wrong result.
- The specification evolves; fields, extensions and mandatory requirements must be verified against the current version.
- A2A does not resolve data rights, retention or legal liability for the result of a chain.
- Without your own eval and observability, an integration remains unverified even if it passes formal compatibility.

## Materials for verification

- The specification and the sections on discovery, task lifecycle, streaming, multi-tenancy and extensions — source `a2a-protocol`.
- [MCP tool design](../mcp/tool-design.md) — tool contract and trust boundaries.
- [Agent gateway](../ai-engineering/agent-gateway-operations.md) — sessions, tenants, quotas and isolation.
- [Autonomous agents](../ai-engineering/autonomous-agents.md) — budgets, approval points and kill switch.
