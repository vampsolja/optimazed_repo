# Local MCP integration

Run `sdlc-mcp` from the project root and connect an MCP client over stdio. The server opens no network
listener and runs with the current user's filesystem permissions. It provides `sdlc_status`, `sdlc_check`,
`sdlc_task_create`, and `sdlc_evidence_record`; it does not provide shell execution or gate decisions.
Paths must resolve within the server's working directory. Use only trusted MCP clients: creating tasks and
recording evidence modify local files.

Evidence recorded through MCP is caller-reported. The server stores the supplied command and exit code but
does not execute or authenticate the command. Review packets retain the `caller-reported` source. Read-only
status and check refuse an existing gate lock and detect manifest changes during the read; they do not lock
out a concurrent writer. Use an isolated workspace when consistent snapshots are required.

Run `sdlc agents --target <project>` to install the shared agent instructions and skills. Existing different
files are preserved unless `--force` is supplied. See [conformance](conformance.md) for the tested integration
cases and the differences that remain.
