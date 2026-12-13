# MCP: choosing and connecting

The Model Context Protocol (MCP) lets an agent access external tools and data. Connecting one expands capabilities but adds trusted components, overhead and potential data leakage boundaries. How to design the tools themselves is described in [MCP tool design](tool-design.md).

## Selection principle

Connect MCP for a specific workflow, not "for the future". Before connecting, answer:

1. What task does it solve, and is a built-in tool or CLI sufficient?
2. What tools does it provide and what operations can it perform?
3. Where do requests and results go? What data is stored?
4. How are authentication, access scope, updates and disconnection arranged?
5. What is the measured benefit relative to the added context, latency and risk?

Prefer least privilege and project configuration. Pass secrets through the environment or a supported OAuth mechanism, but never commit them to JSONC. Do not connect MCP to private code without verifying the provider policy and having the data owner's permission.

### Built-in tool, CLI or MCP

| Option | Prefer when | Consider |
|---|---|---|
| Built-in tool | The client already safely covers the needed operation | Available capabilities, permissions, result format and constant schema overhead |
| CLI | You need a local, scriptable and repeatable command | Binary/version verification, shell injection, process permission inheritance, output and side effects |
| MCP | You need a reusable, protocolized integration layer between agent and server | Trust in the server, data transfer, scopes, the schema of all tools, additional errors and round trips |

Choose by the full cost of a completed task, not by the number of calls or the popularity of the technology. Compare one workflow, equal permissions, network access, results and checks. MCP is not needed just because it is available; a CLI does not become safe just because it runs locally.

## Configuration of this project

`.opencode/opencode.jsonc` enables remote Context7 for current documentation and local Graphify/Headroom tools for specific workflows. Headroom works MCP-only: proxy and provider routing do not change, and telemetry is disabled. Browser MCP is left disabled (`disabled: true`): the browser extension was previously removed, and browser tooling is not needed for a normal repo workflow. There are no secrets in the project configuration.

Live reload applies `disabled` to new connections, but an already open connection may remain in the `connected` status. After changing the flag, check `opencode mcp list`; if the server is still connected, temporarily remove its block and add it back — this forcibly closes the connection.

Configured project-scoped servers do not replace user/global MCP. In the current environment, `browse` and `serena` are also discovered, but their commands were not found; they are not connected by this project. Do not install them automatically: Browser integration stays disabled by the user's decision, and the current workflow does not require Serena.

### Local development tools

| Server | Purpose | Data/egress policy | Disconnection |
|---|---|---|---|
| Graphify | Find paths, neighbors and related components in a local AST graph; version `0.9.127` is pinned in the command | `GRAPHIFY_BACKEND=none`; the graph is built locally with `--code-only`; `graphify-out/` is ignored by Git | Remove the `graphify` block from the project config; delete the local `graphify-out/` if it is no longer needed |
| Headroom | On-demand compression of large tool outputs and retrieval of the original; version `0.45.0` is pinned | MCP-only without proxy/provider rerouting; `HEADROOM_OFFLINE=1`, beacon/telemetry disabled, CCR store in-memory | Remove the `headroom` block; remove the corresponding skills |

Both servers run via `uvx --offline`; the CLI is installed once beforehand. Graphify code-only does not call a model. Headroom is a manual MCP tool: it does not automatically compress the whole stream and does not guarantee a reduction in paid tokens. Tool schemas add context; call them only in a suitable task.

#### Preparing a new environment

For a new checkout, install `uv` and the pinned CLI versions before starting OpenCode:

```bash
brew install uv
uv tool install --python 3.13 'graphifyy[mcp]==0.9.127'
uv tool install --python 3.13 'headroom-ai[mcp,code]==0.45.0'
```

The project MCP config uses `uvx --offline`: if packages are missing from the local cache, it will fail instead of downloading packages automatically. After installation, check `opencode mcp list`; `graphify` and `headroom` must be connected. Versions are pinned in `.opencode/opencode.jsonc`; update them separately after review.

Build the Graphify graph only when cross-file navigation is needed:

```bash
GRAPHIFY_BACKEND=none uvx --offline --python 3.13 --from 'graphifyy[mcp]==0.9.127' graphify extract . --code-only
```

This uses a local AST pass without an LLM or external indexing. `graphify-out/` is ignored by Git. After significant structural changes, the graph must be rebuilt.

The old Browser MCP remains disabled: this project has no justified browser workflow, and the Browser tool/extension was previously removed by the user's decision. Do not enable it automatically.

### Registry of project integrations

| Server | State and purpose | Main risk/cost | Disconnection | Verified |
|---|---|---|---|---|
| Context7 | Enabled; retrieval of current documentation on request | External request transfer, untrusted response, schemas and network round trips | Remove the `context7` server block from the configuration | 26.11.2026; project config verified, service availability not verified |
| Browser MCP | Configured, disabled by default; only tasks that need a browser | Access to the open browser, prompt injection from pages, local `npx` bridge and tool overhead | Keep `disabled: true` or remove the block; separately disable/revoke pairing | 26.11.2026; project config verified, pairing not verified |
| Graphify | Enabled; pinned `graphifyy[mcp]` for a local AST graph | Code names and paths stay local; the graph may become stale after source edits | Remove the `graphify` block; disable the skill; manually delete the ignored `graphify-out/` | 07.12.2026; code-only build verified locally |
| Headroom | Enabled; pinned `headroom-ai[mcp,code]` for manual compression and retrieval | Tool outputs are passed to the local MCP; originals are stored in-memory; proxy is unavailable and not needed for local compression | Remove the `headroom` block; disable the skill | 07.12.2026; synthetic compression + retrieval verified; overall savings not measured |

## Integration pilot

For each new server:

1. Record the task and success criteria.
2. Check the publisher, source code, license, support, transport, permissions and dependencies.
3. First measure the tasks without MCP; then enable only this server and repeat the same tasks.
4. Compare quality, full cost, latency, output volume, retries and operational risks.
5. Describe the version, required environment variables (names only), access scope and disconnection procedure.
6. Keep the connection only if the benefit is reproducible without degrading security or quality.

## Threat model and permissions

- **MCP is not a security boundary.** The server and its responses should be treated as untrusted input; prompt injection can come through search, an issue, documentation or other external content.
- **A local `stdio` server runs as a process** with the user's permissions. Before launching, check the command, arguments, package publisher, environment and file/network access. Do not pass secrets as command-line arguments.
- **Remote MCP transfers data over the network.** Verify the endpoint, authorization method, access scope, data handling and credential storage. Exact requirements depend on the protocol, client and server version.
- **User consent matters** before sending data or calling a tool with consequences. Pay particular attention to writing, sending messages, shell, production and financial operations.
- **Disconnecting the client does not always revoke the credential.** If a remote server is authorized via OAuth, verify access revocation on the provider side.
- **Browser MCP gains the capabilities of the open browser.** Verify the pairing code in the popup before granting access; do not have the agent enter passwords, payment details or confirm purchases. Treat page content as untrusted.

This repository enables Context7; Browser MCP is disabled by default. For browser tasks it can be enabled in the configuration. The Browser client and local bridge are configured separately; do not commit local credentials and user settings.

## Overhead

Do not count only the number of MCP servers. Account for tool definitions, schemas, instructions, call results, additional round trips and errors. For a large catalog, look for a deferred tool discovery mode if the client and server support it; it can save context but adds a search step and latency.

A large catalog of tool descriptions can significantly increase constant context. Dynamic discovery can reduce it but adds search and latency; the specific effect depends on the client and tool set. Measure the actual overhead in your environment; do not transfer an advertised saving percentage to another implementation.

## Limitations

The security description is intentionally kept at the level of general principles. Authorization and permission details depend on the client and server; verify them in the installed version before enabling an integration.
