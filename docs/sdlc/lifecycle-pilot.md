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

## Follow-up pilot: review handoff

On 2026-12-16, a clean Git project tracked the real `review-packet` CLI change using locally built baseline and
candidate wheels. The evidence revision used the SHA-256 of the candidate wheel.

| Stage | Observed result |
|---|---|
| Intake and design | Defined a read-only export of test outcomes for one revision, with release decisions in the task manifest. |
| Verification | 321 tests passed on Python 3.12. The installed CLI recorded two exit-0 results and an expected exit-1 CI probe. The exported packet contained all three outcomes and excluded records for the previous candidate. |
| Independent review | DeepSeek via OpenCode reviewed the CLI and plugin changes. Fixes covered missing-task diagnostics, literal command arguments, and malformed test fields in records for another identifiable revision. A targeted re-review found no confirmed regressions. |
| Runtime | In OpenCode 2.4.5, with a call limit of one, the first status call reached the installed CLI and the second was blocked. OpenCode rejected task creation by edit policy, and the task directory was absent. The final candidate also passed the plugin smoke with concurrent calls. |
| Rollback | Reinstalling the baseline wheel in the same environment removed the candidate command and preserved both the manifest checksum and the task status. |
| Release decision | Blocked. The manifest had zero validation errors and seven pending gates. The owner has yet to review and close the gates. |

The live run exercised the shared read-tool counter in one plugin instance and an explicit OpenCode edit denial. The
counter resets when the plugin reloads. General step, retry, network, runtime and kill-switch enforcement remain
unverified. The pilot recorded results for the release owner and left the gates pending.

## Runtime follow-up

On 2026-12-16, live OpenCode 2.4.5 ran a deterministic local provider. The provider issued tool calls, returned
HTTP 503, and delayed response headers. OpenCode and the plugin executed these probes without model tokens.

| Control | Observed result |
|---|---|
| Persisted tool-call limit | A new standalone process resumed the original session. The first process had used the sole slot, and the second process was blocked at 1/1. The packaging smoke also checked two plugin instances reserving concurrently. |
| Agent steps | With OpenCode's build-agent `steps` set to 2, the host refused a further tool execution. |
| Provider retries | A tool-enabled provider request returned HTTP 503 and OpenCode retried it. The task manifest set `max_retries` to 0. |
| Timeouts | A stalled plugin CLI child was terminated at the plugin deadline. A delayed provider produced a header-timeout error. An external 8-second supervisor stopped a live run and its child. The manifest's `max_runtime_minutes` still needs a production supervisor. |
| Network | A macOS sandbox allowed the local provider. From the plugin's child, a TCP connection to a reachable public address failed with EPERM. An address assigned to the host remained reachable in the preliminary probe. |
| Emergency stop | SIGINT stopped the standalone OpenCode process with exit 130 and the active CLI child exited. |
| Release check | The installed CLI accepted the completed example and returned exit 1 for the active task, with zero validation errors and seven pending gates. |

The release decision remains blocked. The owner must review the seven gates. Full-policy release also needs an
enforced provider retry budget and a production launch configuration that applies the agent step and session time
limits and the required network policy.

## Managed launch release check

On 2026-12-16, an installed candidate wheel ran `sdlc run-opencode` against OpenCode 2.4.5 on macOS and a local
deterministic provider. The provider generated controlled failures without model tokens.

| Check | Result |
|---|---|
| Steps | With `max_steps=2`, the first status call reached the installed CLI and OpenCode blocked the next tool execution. |
| Retries | With `max_retries=1`, the provider received exactly two failing requests before the terminal budget error. The zero-retry probe reached the provider once. |
| Network | The exact sandbox generated by the installed command denied direct TCP access to the reachable provider port. OpenCode used the authenticated gateway. |
| Time and shutdown | A stalled run reached its one-minute manifest deadline and returned 124 in 60.1 seconds. In a separate run, SIGTERM returned 130, removed the temporary configuration, and closed both local ports. |
| Rollback | Reinstalling the baseline wheel removed the managed command and preserved the task manifest checksum and status. |
| Release check | The reference task passed. The installed candidate returned exit 1 for the active task, with zero validation errors and seven pending gates. |

The managed launch checks passed for the documented macOS profile. The release remains blocked on owner review and
the seven gate decisions. No release was published.

## Managed edit and shell pilot

On 2026-12-16, an installed candidate wheel used OpenCode 2.4.5 in a separate Git project on macOS. A local
deterministic provider requested the tool calls. The actual change fixed title trimming so that interior whitespace
was preserved. The shell check failed before the edit and passed afterward.

| Policy | Observed behavior |
|---|---|
| Launch approval | An `approve` task exposed the two workspace tools only in the launch with `--approve-tools`. |
| Filesystem | The edit succeeded inside the declared scope and preserved the file mode. An out-of-scope edit was denied. The shell could neither read nor write an out-of-scope file through a symlink, and it could not write the task manifest. |
| Network and execution | Bash could not connect directly to the reachable provider port or start `curl`. The workspace process received neither the provider credential nor the OpenCode service password. |
| Shared budget | The sixth managed tool request was blocked at 5/5 after calls to both tools. |
| Shutdown and rollback | SIGTERM stopped and reaped an active sandboxed shell. The previous managed wheel returned the same task status and preserved the manifest checksum. |
| Release check | The reference task passed. The pilot task remained at seven pending gates with zero validation errors. |

A targeted independent review of the workspace sandbox through DeepSeek did not report confirmed defects. The
managed profile uses macOS Seatbelt. The pilot exercised its approved utility set and local provider.

## Portable cycle pilot

On 2026-12-17, a managed OpenCode implementer repaired the Git snapshot proof in the SDLC repository.
A fixture reproduced changed tracked content hidden from Git status by index flags. The managed agent wrote
the correction, an independent local verifier exercised both flags, and DeepSeek reviewed the patch.
The cycle recorded all three receipts against their input revisions and reached the owner release decision.

The implementation used a deterministic local provider to exercise real OpenCode tool calls without model tokens.
DeepSeek independently reviewed the Git status handling. Git's documentation distinguishes assume-unchanged tags
from fsmonitor tags, and the regression uses actual Git to check both assume-unchanged and skip-worktree states.
The local Quality checks passed. The pilot coordinator's decisions covered the trial workspace, and the release
gate stayed open.
