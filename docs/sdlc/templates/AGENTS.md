# SDLC integration instructions

Keep each task under `work/<task-id>` and use the shared task contract. Use `sdlc status` or `sdlc check`
(or the corresponding local MCP tool) for one unchanged task snapshot. Run a fresh check when
the workflow requires it or the workspace/evidence changes. Adapters must use the same core and
must not implement their own gate decisions.

`sdlc init`, `sdlc gate`, `sdlc evidence`, and the MCP create and evidence tools modify task files.
Record reproducible evidence with a revision and a result. A caller-reported result is an assertion,
not proof that a test ran. An owner decides gates; do not mark a gate passed without supporting evidence.
