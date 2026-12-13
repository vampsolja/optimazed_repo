# MCP tool design: contract, lifecycle and evidence

An MCP tool is not just a function available to the model. It is a contract with an untrusted calling agent, with its own lifecycle, permissions and cost. A bad tool returns too much, silently changes state, leaves processes behind or hides uncertainty.

This document complements [choosing MCP](README.md): that one covers when to connect a server, this one covers how to design its tools.

## 1. Start with the user's question

One tool should answer one clear question or perform one bounded action. Do not combine search, modification, publication and cleanup into a "universal" tool.

Record:

- who calls the tool and with what permissions;
- what result the agent needs, not only the human;
- which inputs are mandatory and which have safe defaults;
- what counts as success, refusal and a partial result;
- what side effects exist and how they are canceled.

## 2. Schema and result

- Use stable field names and explicit types; do not rely on free text where a machine-readable result is needed.
- Limit the size of the inline response; store the full result under a handle or path available only within the session.
- Return evidence: the source, version, time, command, digest or fragment on which the conclusion is based.
- Mark provenance: `observed` (read directly), `derived` (computed), `inferred` (produced by a resolver), `unknown`.
- Distinguish `no-results` from `partial`, `timeout`, `auth-failed`, `rate-limited`, `schema-drift`, `unreachable`, `skipped-unconfigured` and `error`; use the canonical set from [QUALITY](../QUALITY.md#source-status). Source silence does not mean absence of data.
- For errors, use stable codes and actionable recovery; do not return a stack trace with secrets.

## 3. Lifecycle ownership

If a tool starts a process, job or temporary resource, it owns it until cleanup completes:

- set a timeout, cancellation and maximum output size;
- track the process family, not just the PID; a PID can be reused;
- on cancellation, stop child processes and release leases/locks;
- do not return success if cleanup is not complete;
- record the late handshake and finalization errors, not only the result of the main operation;
- on retry, account for idempotency and possible duplicate side effects.

A local MCP is not a sandbox. It runs with the user's permissions, so minimal permissions and external resource limits are mandatory.

## 4. State and sessions

- A session must have an explicit identifier and owner; do not mix the state of different users or tenants.
- Do not pass transport-specific fields like `chat_id` into the shared tool contract; the output adapter owns delivery details.
- For long-running tasks, use a handle, status and cancel instead of holding a connection.
- For a repeated call with the same parameters, define whether the result will be cached, reused or executed again.
- Do not keep the ambient environment and secrets "just in case".

## 5. Gateway and capacity

If tools run through a gateway:

- authenticate and authorize before reading data and calling the model;
- isolate sessions and threads by principal/tenant;
- limit concurrency, queue, turn timeout and cost;
- account for metering per turn/tool, not only per message;
- do not let one transport import another's code or bypass the shared dispatch;
- under overload, return an explicit refusal, not an incomplete result without a marker.

## 6. Security

- Treat tool results as untrusted input; prompt injection can come from a file, web page or issue.
- Do not pass secrets as command-line arguments, in JSONC or in a prompt.
- Do not automatically inherit the entire process environment into a child command: pass a minimal allowlist of runtime variables; add credentials only when explicitly necessary and through a secret manager.
- Redact credentials by structural fields/formats at the protocol boundary; do not delete arbitrary strings just because they look like a secret — this can corrupt evidence.
- Validate the path, shell arguments and URL; prevent path traversal and SSRF.
- Require explicit confirmation for writes, publication, payments and production actions.
- Disabling a server does not always revoke an OAuth credential; verify the revoke.
- Log error codes and metadata, but not full prompts, documents and personal data.

## 7. Checklist

- [ ] The tool answers one question and has an explicit boundary.
- [ ] The schema is stable, the result is bounded, the full result is retrievable.
- [ ] Evidence and provenance are returned together with the conclusion.
- [ ] `no-results` is distinguished from partial/error.
- [ ] Timeout, cancellation, cleanup and resource limits are verified.
- [ ] Permissions are minimal; side effects require approval.
- [ ] Sessions and tenants are isolated.
- [ ] Errors are actionable and contain no secrets.
- [ ] There is a test for malformed input, cancellation and cleanup.
- [ ] It is described how to disable the tool and revoke access.

Related material: [choosing MCP](README.md), [subagent workflow](../agent-engineering/subagent-workflow.md), [serving and operations](../ai-engineering/serving-and-operations.md), [InfoSec](../ai-engineering/infosec-and-legal.md).
