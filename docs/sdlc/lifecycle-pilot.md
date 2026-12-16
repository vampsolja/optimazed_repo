# SDLC lifecycle pilot: CLI check hint

On 2026-12-16, a clean Git clone used the `sdlc 1.0.0` wheel downloaded from Quality CI run `49723547938` to track and assess a small CLI fix. The pilot task was `quote-check-path`.

| Stage | Evidence |
|---|---|
| Intake | The downloaded CLI printed `Check: sdlc check work/team backlog/repro-path`. The unquoted path was not a single shell argument. |
| Design and plan | Apply POSIX quoting to the path in the text and JSON `init` command hints. Preserve the default hint, raw JSON path fields, and Windows behavior. |
| Implementation | The new regression failed in both modes before the change. The fix and test stayed in the pilot clone. |
| Verification | 318 tests passed. In a separate clean project, the candidate wheel's text and JSON hints reached the correct task through `/bin/sh`. Both returned `1` for open gates. The default hint matched exactly. |
| Review | GPT‑6.1 Terra reviewed the supplied change and inspected the test. It reported no confirmed defects and did not independently run tests or check the Git diff. |
| Release assessment | The pre-change wheel created a valid task in a separate clean directory, verifying the rollback baseline. For the pilot task, `status` returned `3` and `check` returned `1`, with zero validation errors and seven pending gates. The owner has not approved release. |

## Product gaps observed

- **Evidence capture:** The plugin initializes workspaces and reports status and checks. Capturing test results and handing a diff to a reviewer still required separate steps.
- **Release decisions:** The CLI reports open gates, but entry of the owner's decisions remains manual. This pilot recorded evidence without closing gates on the owner's behalf.
- **Autonomy enforcement:** The workspace contains a policy record. This pilot did not verify runtime enforcement of its budgets or stop conditions.

## Follow-up status

The gaps above are kept as the pilot record. Current status in the repository:

- **Evidence capture:** addressed by `sdlc evidence test` and `sdlc evidence review`; recording evidence does not change gate status.
- **Release decisions:** addressed by `sdlc gate` for explicit owner decisions with validation, atomic `task.json` update and concurrent-update locking. It does not authenticate the owner or approve for them.
- **Autonomy enforcement:** partial. The OpenCode plugin checks `autonomy.max_tool_calls` for `sdlc_status` and `sdlc_check` per task and session after permission checks. Other autonomy fields and other tools remain the runtime's responsibility.
- **Before/after measurement:** the pilot did not record per-run time, token or review measurements, so no before/after numbers are claimed. The reproducible [gate measurement protocol](gate-measurement.md) is ready and awaits owner-authorized model runs, quota or budget for repetitions, and an evaluator.
