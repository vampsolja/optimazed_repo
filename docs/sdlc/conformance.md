# Integration conformance

Run `sdlc conformance cli`, `sdlc conformance mcp`, and `sdlc conformance fake-app` to compare a local
task contract, gate statuses, the test command arguments, and the common evidence fields. The fake application uses the command adapter,
requires Git and a POSIX host, and must produce a successful receipt. Unknown cases and missing prerequisites
return exit code `2`; a failed comparison returns `1`.

The CLI runs the test command itself. The MCP case runs the same check externally and registers its result,
which remains caller-reported. The command application's evidence is app-reported; the runner cannot prove
that the application executed the test. Output includes `evidence_source` because matching fields do not make
those sources equally trustworthy. This fixture does not prove compatibility with an untested real application.

On macOS with OpenCode installed, an opt-in integration test runs the real managed OpenCode process with an
isolated home directory, the local sandbox and a deterministic loopback provider:

```bash
SDLC_TEST_REAL_OPENCODE=1 python3 -m unittest discover -s tests -p 'test_real_opencode_*.py'
```

The managed test compares an existing task's gates through the OpenCode plugin, CLI and MCP. A separate
sandboxed test runs OpenCode with the plugin outside managed mode, creates the task through `sdlc_init` and
compares its contract and gates with CLI and MCP. A third test makes OpenCode execute the shared smoke command
through its shell tool and record evidence; it compares the common fields with CLI-executed and MCP-caller-reported
records and verifies the command's filesystem effect. The managed plugin itself remains restricted to an assigned
existing task. The local provider is a fixture, so these tests do not measure a real model or its reliability. The test
supervisor cleans up its process groups; independently detached descendant sessions are not covered.

To add a trusted command-tier case, copy the bundled `fake-app.json`, set `app`, `runner`, and `args`,
and run `sdlc conformance path/to/case.json`. The command receives the assignment JSON on stdin and must
create `work/app/conformance` using the shared task parameters, record the `smoke` test at revision `rev`,
and return the report `planner`. The runner checks the resulting task and evidence. Keep the shared `create`,
`execute`, and `verify` values to run the same fixture. A case file selects an executable and can run it,
so use only files you trust. File contents alone cannot prove how an application produced its evidence. The command
fixture gives its worker a one-minute runtime budget. If a receipt is still absent after the grace period,
the runner reports and retains the temporary workspace for inspection; it does not signal a PID read from a file.

The `negative-error`, `negative-permissions`, `negative-denial`, `negative-resume`, and `negative-cost`
cases examine failure behavior. A `partial` result returns `2`: CLI accepts outside paths that MCP rejects by default.
For a single task, `sdlc status PATH --project-only` and `sdlc check PATH --project-only` apply
the same path restriction. With `check --all --project-only`, explicit `--root` paths must be inside
the working directory; otherwise the scan uses local `work` and `examples`. Symlinked scan entries are
rejected. Restricted CLI reads and MCP reads reject a locked or changing manifest; this does not
provide an atomic snapshot. The path check is not a sandbox and does not prevent concurrent filesystem changes. Status and check expose gate
decisions, including reasons. The recovery fixture schedules and interrupts a detached test dispatch through
each interface, then compares recovery receipts and checks the owner handoff.
Receipts record `cost_estimate_source` as `not-reported` when no measured cost is available.
