# Agent gateway: sessions, capacity and metering

The agent gateway accepts messages from several surfaces (web, chat, CLI, scheduler), associates them with a session and starts an agent turn. A gateway error can mix tenants, lose history, bypass approval or create unbounded load. That is why the gateway is a separate product with contracts, not a "thin wrapper" around the model.

## 1. Separate surfaces and producers

- **Surface** accepts external input: web, Slack, Telegram, Discord, CLI. The surface handles authentication, parsing and response delivery.
- **Producer** starts background jobs: digest, scheduled job, PR runner. A producer must not pretend to be a chat surface.
- **Turn runner** is the single point for starting a turn: capacity gate, session, tools, approvals, timeout, cancellation and terminal outcome.
- **Session resolver** creates, finds, rotates and restores a session; the surface does not keep it itself.

One turn contract is better than several ad-hoc paths. If each transport calls the agent its own way, approvals and limits are easily bypassed.

## 2. Identity and tenancy

- Authenticate the user before reading data and calling the model.
- Verify the principal and tenant on every turn, not only when opening the connection.
- Store sessions and artifacts in the tenant namespace; do not allow cross-tenant resume.
- Separate roles: user, operator, admin, service identity.
- For action tools, check permissions for the specific action, not just for the chat.
- Revoking access must stop new turns and invalidate old handles.

## 3. Capacity and queue

- Set a global and per-tenant limit on concurrent turns.
- Bound the queue, wait time and turn timeout; under overload return an explicit refusal.
- Stop an in-flight turn on cancel without losing session state.
- Do not run unbounded retries; account for side effects already performed.
- For long tasks use a job/handle and status instead of holding an HTTP connection.
- Separate model capacity from gateway and downstream tool capacity.

## 4. Turn dispatch

Every turn must have:

- input and a normalized role;
- session/thread ID and tenant;
- selected tools and permissions for this turn;
- approval policy for consequential actions;
- timeout, token/cost budget and cancellation;
- an output sink that owns the transport details;
- a terminal outcome: completed, failed, cancelled, at-capacity.

Do not include `chat_id` or a transport token in the shared tool contract. The output adapter must know where to deliver the response itself.

## 5. Metering and cost

- Count usage per turn, not only per incoming message.
- Account for model input/output, cache, tools, retries and human review.
- Separate `answered` from `not_run`, `error` and `cancelled`; a failed model call must not look like a successful response.
- Store aggregates per tenant and scenario, but do not log full prompts or personal data.
- Set budget alerts and a hard stop; when quota is exhausted, return a safe refusal.

## 6. Transports and package boundaries

- Transports must not import each other or a shared composition root.
- Move shared dependencies into core instead of copying them between Slack/Telegram/Discord.
- A surface may start, stop or query the gateway, but must not manage the internal agent pool.
- Border tests must check import rules, not only behavior.
- The health endpoint, readiness and graceful shutdown must be separate from business turns.

## 7. Observability and privacy

- Correlation ID, tenant, session, turn outcome, latency, tokens/cost and error type.
- Do not write full messages, documents or tool output by default.
- Redact before writing; limit retention and access.
- Product analytics must have opt-out, minimization and aggregation; do not send session content unless necessary.
- Security/audit logs (auth failures, cross-tenant attempts, admin actions, incidents) are mandatory for investigation and compliance. Product opt-out must not disable them; set separate retention, access and redaction.
- Alerts: growth in error rate, at-capacity, timeouts, cost, auth failures and cross-tenant attempts.

## 8. Deployment

- Separate the stateless gateway from shared state (DB/queue); otherwise a replica cannot continue a session.
- For multiple replicas you need sticky routing or a shared session store.
- Secrets go through a secret manager; not in env dumps or logs.
- Verify graceful shutdown: new turns are not accepted, in-flight turns complete or are cancelled with a recorded outcome.
- Rollback must preserve state-schema compatibility or have a migration plan.

## 9. Local proxy: safe defaults

A local proxy is convenient when one router serves several harnesses and providers. But it sees credentials and request content, so its defaults are part of the security boundary, not a convenience detail. An example analysis of a specific implementation is in the [repository practices review](../ecosystem/repository-patterns.md).

- **Listen on loopback by default.** `127.0.0.1`/`::1`, not all interfaces. Access from the LAN is a separate explicit flag, not the behavior after installation.
- **Require auth on any non-loopback bind.** Do not rely on the user enabling it themselves. If the bind is not loopback, refusing without a token is safer than a warning in the log.
- **Generate a token, do not set a default.** A random token on first start, stored with `0600` permissions, rotation and delivery to clients over a secure channel. A static token like `freecc` is a public password.
- **Separate the admin surface from the API.** Admin UI on loopback, `Host` and `Origin` checks, CSRF protection; the API token must not grant admin rights.
- **Keep secrets out of plaintext config.** Keychain/secret manager; dotenv only as a fallback for headless with `0600` permissions, without cloud sync or backups.
- **Limit egress.** Allowlist providers and web tools, block localhost and non-public addresses for fetch, handle proxy variables explicitly. The proxy must not become a universal relay.
- **Set retention and purge.** Session history and logs contain code and prompts; you need a retention period, a deletion command, redaction before writing and, if necessary, encryption at rest.
- **Limit remote surfaces.** Bots and webhooks are off by default, user and channel allowlists, a sandbox for permitted directories, approval for writes and a separate identity for the bot.
- **Verify installation and updates.** Checksums/signatures, a lockfile and a reproducible build; an unsigned install script must not be the only path.
- **Log the boundary, not the secrets.** At startup record the bind address and auth mode; mask `Authorization`, API keys and OAuth tokens; do not write request bodies by default.

## 10. Checklist

- [ ] Surface, producer and turn runner are separated.
- [ ] Principal/tenant are verified on every turn.
- [ ] The session resolver owns create/resolve/rotate/restore.
- [ ] Capacity, queue, timeout and cancel are verified.
- [ ] Metering distinguishes answered from not_run/error/cancelled.
- [ ] Transport details do not leak into the shared tool contract.
- [ ] The proxy listens on loopback, auth is enabled on a non-loopback bind, there is no default token.
- [ ] Border tests and health/readiness exist.
- [ ] Logs are redacted, retention is limited, telemetry has opt-out.
- [ ] Graceful shutdown and rollback are verified.

Related materials: [serving and operations](serving-and-operations.md), [risk management](risk-management.md), [privacy and incidents](privacy-and-incidents.md), [MCP tool design](../mcp/tool-design.md).
