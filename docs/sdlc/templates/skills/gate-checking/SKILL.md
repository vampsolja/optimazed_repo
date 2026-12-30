---
name: gate-checking
description: Inspect an SDLC task for validation errors and open gates without deciding gates
---

# Gate checking

Use one read per unchanged snapshot: `sdlc status <task-dir> --json` for orientation, or
`sdlc check <task-dir> --json` when a check is required by the workflow. For one task, both
validate the same artifacts and return the same report fields (`check` wraps the report in an
array). Do not run both just to duplicate the report.

Alternatively, call `sdlc_status` or `sdlc_check` on the local MCP server. Report errors, warnings,
open gates and recorded gate decisions; a failed tool call is not a valid snapshot.
CLI `status` exits 3 for open gates and 1 for validation or operational failure;
`check` exits 1 for either open gates or failure. Inspect `ready` and `errors` in MCP results.

Run a fresh check after changes to the workspace or evidence, and whenever the workflow requires
one (including CI/release checks). An earlier status is not current release evidence.
Leave gate decisions to the owner.
