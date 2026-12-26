# Integration conformance

Run `sdlc conformance cli`, `sdlc conformance mcp`, and `sdlc conformance fake-app` to compare a local
task contract, gate statuses, and the common evidence fields. The fake application uses the command adapter,
requires Git and a POSIX host, and must produce a successful receipt. Unknown cases and missing prerequisites
return exit code `2`; a failed comparison returns `1`.

The CLI runs the test command itself. The MCP case runs the same check externally and registers its result,
which remains caller-reported. Output includes `evidence_source` because matching fields do not make those
sources equally trustworthy. This fixture does not prove compatibility with an untested real application.

To add a trusted command-tier case, copy the bundled `fake-app.json`, set `app`, `runner`, and `args`,
and run `sdlc conformance path/to/case.json`. The command receives the assignment JSON on stdin and must
return the report `planner`. Keep the shared `create`, `execute`, and `verify` values to run the same
fixture. A case file selects an executable and can run it, so use only files you trust.

The `negative-error`, `negative-permissions`, `negative-denial`, `negative-resume`, and `negative-cost`
cases examine failure behavior. A `partial` result returns `2`: CLI accepts outside paths that MCP rejects,
MCP status does not expose a gate's reason, and MCP does not dispatch or recover workers. The recovery
fixture simulates an interrupted marker after stopping two test processes; it is not a test of killing a
detached dispatch. Receipts record `cost_estimate_source` as `not-reported` when no measured cost is available.
