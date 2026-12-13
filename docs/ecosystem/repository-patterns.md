# Overview of practices in coding agent repositories

**Snapshot:** the main overview — 24.11.2026; the sections on the local proxy — 08.12.2026 and on the prompt package — 09.12.2026; anonymized on 2026-12-11 (owner's decision: names and links of third-party repositories removed, conclusions preserved). This is a comparative overview of structure and described mechanisms, not an independent code audit, a security review of a project, or a reproduction of its benchmark. Popularity numbers and savings promises are not used as a quality criterion.

## Skills and workflows

| Observed pattern | What can be adopted | Limitation |
|---|---|---|
| A separate `SKILL.md` per procedure; heavy details in `references/`. A rigid loop of discussion → plan → implementation → verification. | A short entry point, an explicit sequence, intermediate readiness criteria. | A strong opinion about a mandatory workflow does not suit every task and type of change. |
| A catalog of skills by task; `scripts/`, `references/`, `assets/` may sit next to them. A separate skill describes how to create and evaluate skills. | Do not load all details at once; keep supporting materials separate and add them as needed. | A large skill easily turns into a long instruction instead of a convenient entry point. |
| Skills, agents, references and separate eval cases/fixtures; shared skills can be adapted to hosts. | Check not only the result but also whether the skill activates correctly on a suitable and on a similar unsuitable request. | Multiple adapters require watching that the copies do not diverge. |
| A large set of skills, agents, hooks, commands, rules and installation scenarios for several hosts. | Idempotent installation, dry-run, repair/uninstall, explicit compatibility checks. | Volume and parallel projections increase overhead and the risk of desynchronization. |

### Conclusions for skills

- Keep one canonical version of each skill; add an adapter only for a real incompatibility.
- In the entry point, describe the trigger, the steps, the expected check and the stop conditions.
- Load detailed references only for the cases that need them.
- Test the skill on positive and negative examples; evaluate separately whether it helps the task after activation.
- Do not impose TDD, delegation or a multi-stage process on documentation tasks and simple edits.

## Tokens, tool output and observability

| Layer and mechanism | Useful idea | Risk/limitation |
|---|---|---|
| CLI usage accounting from local data of coding-agent tools. | Establish a baseline first; distinguish observability from a real reduction in spend. | An estimate from local logs does not necessarily match the provider's bill; the accounting itself compresses nothing. |
| Hooks and tools around output; the full information is stored locally and is available through search/continuation. | Retrieving the original output is safer than silently losing data during truncation. | Hooks change the working path, and local execution does not guarantee a sandbox or a lower total task cost. |
| Transformations of text, code and structured output; different integration options, including proxy and MCP. | Choose the transformation by content type and keep a path to the original. | A proxy becomes part of the critical path; compatibility, latency, privacy and possible losses must be assessed. |
| CLI and hooks; a structured representation of code and command results, limits and a passthrough mode. | Explicitly mark incomplete/transformed output and return the original when in doubt. | An AST representation is not equivalent to the source; a filter can hide important diagnostics. |
| A local engine with compression, retrieval and restoration of the original. | Store the source text first; skip the transformation when reliable return is impossible or the gain is doubtful. | Different modes and README numbers cannot be treated as a single guarantee; check telemetry and network routes separately. |

### Conclusions for context optimization

1. Separate measurement, transformation, filtering and retrieval: these are different mechanisms with different risks.
2. Do not present smaller output as a lower total cost; verify quality and the number of repeat requests before the task is complete.
3. Do not lose the original silently: store it locally or skip the transformation.
4. For compression, set limits, fallback/passthrough and a label that the output is incomplete.
5. In reports, separate your own measurements, calculated estimates and the claims of the project authors.

## MCP catalogs and evaluation harnesses

| Observed pattern | What can be adopted | Limitation |
|---|---|---|
| A catalog with categories, addition rules and automated checks of entries. | For each entry, store the owner, maintenance status, access scope, date of manual review and known limitations. | Checking the structure of a list is not a security review of each integration; the catalog update date is not the review date of each entry. |
| Reference implementations and examples; outdated entries are marked as archived, sometimes with a named successor. | Explicitly change the support status and remove outdated instructions from the active path. | A set of reference servers is not a complete catalog of integrations. |
| Isolated task execution and patch checking through a test harness; results and logs are stored separately. | Pin the version of the suite, of the runtimes and of the tests; cache only when the input data and configuration match. | Containerization improves reproducibility but requires control of images, resources and network. Tests do not measure every aspect of patch quality. |
| Eval cases consist of tests over the workspace state, the transcript and behavior; open criteria may use judge scoring. | Separate deterministic checks from subjective assessments; verify the specific post-effect of the task. | An LLM judge is non-deterministic and must complement, not replace, an exact pass/fail. |

### Conclusions for MCP catalogs and eval

- An entry in a catalog means discovery only; it is not a security or quality recommendation.
- The update date of the whole catalog does not replace the date and scope of the review of a specific entry.
- Eval verification must separate an infrastructure failure from a task failure and keep artifacts for a rerun.
- Do not reuse a cache result after the task, patch, image, model or tests have changed.
- Test results, agent behavior and judge scores are different signals; do not reduce them to a single metric without labeling.

## Detailed review of selected projects

**Snapshot:** 02.12.2026; third-party projects were reviewed by snapshot versions, selected sources, tests and security docs. This is not a complete audit of other products and not a code port. Project names and snapshot versions are not published by the owner's decision; the conclusions are preserved.

| Mechanisms reviewed | Decision for our project |
|---|---|
| Tool design starts with the analyst question, authority, result contract and recovery; it distinguishes the observed from the inferred. The cleanup owner survives a failure, process identity is not reduced to a PID, and cancellation is verified at finalization. The security policy separates untrusted target content from the authority of the host process. | Applied provenance/status contracts in [QUALITY](../QUALITY.md), bounded lifecycle and cleanup in [MCP tool design](../mcp/tool-design.md). We do not port reverse-engineering of the runtime/tools: that is a different product scope. |
| The compression decision is centralized with an explicit passthrough reason; separate tests distinguish a timeout/oversize refusal from a safe passthrough. The compressor stores originals locally for retrieval and uses TTL/limits. The learning mode is dry-run by default, yet an explicit apply changes instructions. Telemetry is opt-out and sends content-free session summaries; local telemetry is a separate opt-in. Security docs warn about plaintext cache, persisted env keys and logs. | Applied decision/evidence, bounded storage, reversible transformation and measurement on a holdout. We do not port the proxy, plaintext cache, telemetry defaults, auto-learning writes or vendor-specific fail-open exceptions as a universal rule. For any compressor, we first check the data lifecycle and the refusal matrix. |
| Relations in the knowledge graph are marked `EXTRACTED`/`INFERRED`/`AMBIGUOUS`; graph load and cache have version/provenance; the learning overlay is stored separately from the structural graph and becomes stale when the code changes. One useful save does not grant preferred status: corroboration from distinct docs is required; the score accounts for recency. URL fetch, graph path, size and metadata pass separate boundaries. | We use the cheap filename-only [repo map](../agent-engineering/repo-map.md) as the first step, without calling it a code graph. The learning record pins independent task IDs and freshness goals; we apply the separation of facts and inferred evidence. A full AST graph requires a measured need and a separate dependency. |
| A brief and a ledger are created for each task; one implementer works on one task, the reviewer receives diff+criteria, and important findings go through a bounded fix loop. A skill is evaluated RED without guidance → GREEN with guidance, including negative, ambiguity and pressure scenarios; wording microtests require a no-guidance control and manual review of each flagged reaction. A completion claim requires a fresh command and the actual exit/output. | Applied [subagent workflow](../agent-engineering/subagent-workflow.md), [task/review templates](../sdlc/templates/README.md), [skill evaluation](../agent-engineering/skill-evaluation.md) and the verification gate. We do not import rigid `no exceptions` rules as universal; repeated model runs are optional, limited by allowance, and results are not simulated. |
| Strict intent/preflight gates; schema version and fail-closed for the top level with lenient handling of individual rows; result statuses separate `no-results` from partial/failure; bounded fanout accounts for rate limits, partial refusal and deterministic order. For relevance, entity grounding and low-signal words are taken into account. | Applied a single source-status enum and the [research pipeline](../agent-engineering/research-pipeline.md). We do not copy external provider integrations, cookies, browser access, paid backends or the domain heuristics of a specific product. |
| Transport, producer, turn runner and session resolver are separated; tenant principal/actor are tied to the storage scope; tests check forbidden imports, cross-tenant reads, concurrency and the fact that only the host layer calls the agent. Capacity and accounting have separate boundaries. | Applied the principles in [agent gateway operations](../ai-engineering/agent-gateway-operations.md) and [MCP tool design](../mcp/tool-design.md). Specific limits, hosted billing and integrations are not ported. |

### Local proxy router for coding harnesses

**Snapshot:** 08.12.2026. Reviewed selected sources, installation scripts, configuration and tests; this is not a complete audit and not a verification of cost claims. The project is a local proxy that brings several provider formats to a single router and runs several coding harnesses. For our project it is valuable not as a dependency but as an example of separating transport, providers and accounting.

| What to study | Observed mechanism | Decision for our project |
|---|---|---|
| Protocols | Conversion of several API formats, streaming, tool use and reasoning; separate provider adapters. | Take the idea of a narrow transport layer and explicit contracts, not a copy of dozens of integrations. |
| Model tiers | Tier aliases are mapped to provider models; the fallback model has its own reasoning effort. | Use the same principle in the harness: the tier is chosen at a phase, not on every message. See [model routing](../agent-engineering/model-routing.md). |
| Accounting | Normalization of input/output and cache read/write into a single usage. | Count the cost of an accepted task and the cache separately; do not add up incomparable categories. |
| Diagnostics | Masking of `Authorization`, API keys and tokens before writing to the log. | Treat redaction as a mandatory property of any proxy that sees credentials. |
| Storage | The settings directory gets `0700` permissions, SQLite and OAuth token files get `0600`. | File permissions are necessary but not sufficient: long-term key storage needs a keychain or explicit encryption. |
| Admin UI | Access only from loopback with Host and Origin checks. | Repeat the loopback boundary for administrative surfaces. |
| Installation | The external binary is verified by SHA-256; the main installer, however, is offered to run unsigned, piping the downloaded script into a shell. | Verify checksum and signature; do not make such an installation the only path. |
| Network and auth | At the snapshot, `HOST` defaults to `0.0.0.0`, proxy auth is disabled, and the default token is fixed. The Admin UI, however, is loopback-only. | Do not port these defaults. Any local proxy must listen on loopback by default and require a generated token; LAN is explicit opt-in only. |
| Subscription access | Some providers connect via OAuth and go through the proxy; the project claims compliance with provider terms. | Do not treat this as proven. For production use, only official API keys and explicitly permitted integrations. |
| Data | Session history is stored in SQLite; no retention policies were found in the reviewed layer. | Define retention, purge and encryption before storing history. |
| License | A copyleft license without the right to embed in closed products. | Check license obligations before embedding; a fork requires maintenance. |

**Conclusion.** The project is useful as a reference architecture for the transport layer, tiers and accounting, but not as a ready safe foundation: its network defaults, subscription OAuth and secret storage contradict our rules. If we build our own local router, we should take the ideas of routing, redaction, file permissions and loopback boundaries, not the default configuration. Claims about reduced spend and "free tokens" are not used as evidence.

### Prompt package: minimal-change discipline

**Snapshot:** 09.12.2026. Reviewed the prompt, hooks, skills/commands, tests, benchmark harness and CI; there was no independent reproduction of the benchmark. The project is a package of prompts and lifecycle plumbing that instills in a coding agent the discipline of "the smallest complete change". The core is a single `SKILL.md` and its compact `AGENTS.md` copy; the rest are adapters for different harnesses and one-shot commands (review, audit, debt, gain, help).

| Mechanism | Observed | What to take | Limitation |
|---|---|---|---|
| Change ladder | Read the task and the affected code first, enumerate callers, tests, fixtures and possible damage. Then stop at the first working option: do not create anything extra → use what exists → stdlib or platform feature → installed dependency → one line → minimum. Separately, it is forbidden to cut validation at a trust boundary, error handling, security and accessibility. | A compact rule for bounded changes: it reduces over-build but does not replace tests and review. | A prompt is an advisory instruction, not a permission or safety boundary. |
| Verification and debt | Non-trivial logic (branch, loop, parser, money, security) leaves one small test or assert; a known trade-off is marked `shortcut: <limit>, <when to upgrade>`; the debt command collects such markers into a ledger. | Make deferred trade-offs visible and checkable instead of dissolved in the code. | It works only with comment discipline; a marker does not guarantee that the debt is closed. |
| Report | The answer ends with one or two lines: what was skipped or not verified and what risk remains. | A cheap way not to pass off confidence as verification. | The model can describe risk formally; external verification is needed. |
| Review and audit | They read not only the diff but also the affected code with callers; each finding requires a concrete failure scenario; must/should/nice groups; verdict and `Not checked`; report only, no edits. | A review format that requires evidence and separates verification from change. | Quality depends on the model; there is no enforcement. |
| Portability | One canonical prompt and copies for many harnesses; CI checks that copies and versions match; hooks inject the ruleset on every turn. | A single source of truth plus automated drift checking between adapters. | Hosts differ: in some, hooks do not work or levels are not preserved; the copies still have to be maintained. |
| Benchmark | Paired interleaved runs, real headless sessions, deterministic hidden checks, blind judges, bootstrap intervals and selftest; limitations are published. | A methodology that can be reproduced and challenged, not just headline numbers. | The main run is one harness and one model, an author-run; executable checks exist only for part of the tasks, the rest are assessed by size and completeness; shell is disabled. |
| Evidence | The gain is largest where there is over-build and a native platform feature replaces a custom build; on already minimal code it is a wash; safety parity, not improvement. An independent run in another harness found increased process cost on large forced-completion tasks. | Measure your own workload and do not transfer percentages from a README. | Reducing code is not equal to reducing session cost. |
| Data | The ledger and board are stored locally; there is no telemetry; the webhook is enabled explicitly and requires protected transport. | Local-first metrics and explicit opt-in for export. | Task and project names, transcripts and cost are sensitive; a webhook is egress. |
| License and delivery | Permissive license; package publication with verifiable provenance; CI actions pinned by commit. | Verifiable delivery provenance. | Hooks run a third-party runtime on every prompt; install only after reviewing the plumbing. |

**Product maturity.** As an open-source tool the project is already packaged: a package manager, installation through marketplaces, a separate uninstall, a site with legal/privacy, translated READMEs, CI and provenance. For a commercial or enterprise product, something else is missing: there is no `SECURITY.md` and no disclosure process, although hooks execute a local third-party runtime on every prompt; there is no support policy/SLA and no single feature-parity matrix; ruleset changes go through a single maintainer, and new skills are added only by the author; CI checks one OS and one runtime but does not do lint, typecheck, coverage or an OS/host matrix. Uninstall cleans mode/config/statusline but does not delete the ledger with task names, projects and cost; there is no retention/purge policy for this data. This does not make the project bad, but it means that its honest category is a strong OSS tool for an individual developer, not a ready platform with guarantees.

**Conclusion.** The package is a strong example of prompt discipline and honest benchmark design, but not a model routing system. It reduces code and output where there is over-build; the ruleset injected every turn adds input and may increase the number of tool calls and the cost on large tasks. What is worth taking is the change ladder, the review format, the debt ledger and the measurement methodology; what is not worth doing is treating "less code" as automatic savings or as proof of safety. For the goal of "minimizing tokens and distributing models across actions", the package is useful as a complement to [phase routing](../agent-engineering/model-routing.md), not as a replacement for it. As the "ultimate" AI development tool it does not fit: it covers one layer — the discipline of the coding agent — but not requirements, architecture, data, product eval, sandbox, deployment, observability and governance.

## What we apply in this repository

- We keep short project skills and roles instead of copying large catalogs.
- We do not plug in an output compressor without a baseline, a quality check and a path to the original result.
- We do not use savings percentages from a third-party project's README as an expected result.
- For each future integration test, we fix the exact conditions and acceptance criteria.
- We treat evidence provenance and source status as part of the result, not as decoration.
- We do not run parallel implementer subagents on overlapping files.
