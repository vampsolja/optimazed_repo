---
name: failure-investigation
description: Diagnose a failing test, build, CI job, or reported malfunction; fix its cause and prevent recurrence with evidence
---

## Workflow

1. Capture the exact failure, command, exit code, relevant logs, revision and environment. Preserve user data and distinguish the failing job from successful jobs. Redact secrets from evidence.
2. Reproduce the failure or explain why it cannot be reproduced. Reduce it to a representative case and compare expected with observed behavior. For CI, inspect the failed step and match its tool versions and command locally when practical.
3. Trace the failure to a supported cause. Test competing explanations where useful; distinguish a confirmed cause from a hypothesis and identify unrelated pre-existing failures. Do not retry, disable checks, or weaken assertions as a substitute for diagnosis.
4. Fix the cause within the authorized scope. Add a focused regression check when it can detect a meaningful recurrence; include relevant failure or boundary cases. If no practical check exists, state the limitation and use another proportionate preventive control.
5. Run the regression and relevant project checks on the final state, including applicable CI lint and type checks before pushing. Inspect outputs and exit codes. If a check fails, investigate that failure before claiming completion.
6. Use `sdlc-verify` for an independent evidence review when the task requires one, and `agent-learning` when a durable, generalizable lesson is supported. Do not infer a human gate decision or activate a new policy without the required authorization.

Report the observed failure, confirmed cause or remaining uncertainty, fix, recurrence control, verification and residual limitations. If external input or an unavailable environment prevents verification, say exactly what remains unverified.
