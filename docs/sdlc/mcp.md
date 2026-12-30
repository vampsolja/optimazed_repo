# Local MCP integration

Run `sdlc-mcp` from the project root and connect an MCP client over stdio. The server opens no network
listener and runs with the current user's filesystem permissions. It provides `sdlc_status`, `sdlc_check`,
`sdlc_task_create`, and `sdlc_evidence_record`; it does not provide shell execution or gate decisions.
Paths must resolve within the server's working directory. Use only trusted MCP clients: creating tasks and
recording evidence modify local files.

Each incoming stdio frame, including its terminating newline, is limited to 1 MiB. An oversized frame returns a
parse error. To resume at the next frame, the server discards up to one additional MiB; if no newline is found,
it closes the session. An unterminated frame at EOF is discarded without executing its contents. This bounds
the bytes read for oversized input, not the time a blocking read can wait for a stalled client.

To enable background tools, the owner starts `sdlc-mcp --routes <trusted-routes.json>` from the project root.
The server loads routes once at startup; clients cannot supply or change them. `sdlc_cycle_schedule` may launch
a configured worker for the project's `work` directory and incur provider charges. It is not a read-only queue
inspection. `sdlc_cycle_recover` removes the current assignment's active claim after the worker and runner
have stopped; it preserves a published receipt or writes an interrupted-attempt receipt if absent. It does
not restart or retry the worker. Configured adapters can execute their
commands with the owner's permissions: grant access only to trusted clients and choose adapters that enforce
the task policy. Restart the server to change routes.

The tool catalog's `readOnlyHint` annotation describes behavior; it does not enforce permissions.
For read-only discovery, omit `--routes` and allow only `sdlc_status` and `sdlc_check` in the client's tool
permissions. Deny task creation, evidence recording and background tools; if the owner enables any of them in
a write session, require explicit approval. Omitting routes does not disable create or evidence writes. Client
permissions apply to that client, not to other shell or direct MCP access. To discover assignments without
launching a worker, use the CLI commands `sdlc cycle queue` and `sdlc cycle next` with the required revision
in an authorized shell. Status and check require a known task directory.

Evidence recorded through MCP is caller-reported. The server stores the supplied command and exit code but
does not execute or authenticate the command. Review packets retain the `caller-reported` source. Read-only
status and check refuse an existing gate lock and detect manifest changes during the read; they do not lock
out a concurrent writer. Use an isolated workspace when consistent snapshots are required.

Run `sdlc agents --target <project>` to install the shared `AGENTS.md` and two skills under `skills/`. Installation
refuses differing existing files unless `--force` is supplied; review and preserve project-specific instructions
before replacing anything. Use `sdlc agents --target <project> --check` for a read-only comparison against the
bundled templates. Exit code `0` means all three files match; exit code `1` identifies missing or different
files, or a path or operation error. This check does not start an agent or use a model.

The file check does not verify that a particular client discovers or follows the instructions. Review the client's
instruction and skill-loading configuration separately. See [conformance](conformance.md) for the tested
integration cases and the differences that remain.
