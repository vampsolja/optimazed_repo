# Skills and agents in OpenCode

**Verified:** 30.12.2026 against the project OpenCode V2 configuration and the upstream OpenCode skills and agents documentation; the exact client version was not recorded. Behavior may change — check the installed version before migrating.

## Separation of roles

- **Project instruction** (`AGENTS.md`) contains short rules that apply to almost every task.
- **Skill** is a procedure loaded on demand for a specific scenario. In OpenCode the model sees the ID, name and description of an allowed skill; the full body is added after calling `skill`.
- **Agent** is a separate role with its own system message, mode and permissions. A subagent is appropriate for an independent task or a read-only check, but its separate context and final report also have a cost.

Do not turn every piece of advice into a skill, and do not create a subagent if the current agent can perform the same task more simply. Metadata and lists of skills/agents also create constant overhead; verify usefulness on real tasks.

## Project structure

```text
.opencode/
├── opencode.jsonc
├── agents/
│   ├── fact-checker.md
│   ├── freshness-reviewer.md
│   ├── knowledge-reviewer.md
│   ├── code-reviewer.md
│   └── sdlc-release-reviewer.md
└── skills/
    ├── fact-verification/SKILL.md
    ├── claim-freshness/SKILL.md
    ├── knowledge-curation/SKILL.md
    ├── agent-efficiency/SKILL.md
    ├── mcp-evaluation/SKILL.md
    ├── code-change/SKILL.md
    ├── failure-investigation/SKILL.md
    ├── secure-review/SKILL.md
    ├── legal-intake/SKILL.md
    ├── sdlc-intake/SKILL.md
    ├── sdlc-verify/SKILL.md
    ├── sdlc-release/SKILL.md
    ├── agent-learning/SKILL.md
    ├── subagent-review/SKILL.md
    ├── graphify-context/SKILL.md
    └── headroom-context/SKILL.md
```

A skill ID is set by the directory path, for example `.opencode/skills/fact-verification/SKILL.md` → `fact-verification`. A skill must have a unique ID and a clear description so the agent can select it for a suitable task. Supported frontmatter fields and their interpretation depend on OpenCode; fields of a portable format may not affect the behavior of a specific client.

For an agent in a Markdown file, frontmatter sets `description` and `mode`; the text below becomes the system instruction. For read-only roles, explicitly forbid editing and dangerous actions. A child agent's rules should not be assumed to be an automatic subset of the parent's permissions — describe the necessary restrictions separately.

## Scaffolding another project

**Verified:** 30.12.2026 against the upstream OpenCode 2.6.7 and 2.7.0 skills documentation.

`sdlc agents --target <project>` writes shared instructions and two skills under `skills/`. This is not
a default OpenCode V2 skill root. Merge `"skills": ["./skills"]` into the project's existing
`opencode.json(c)` (or `.opencode/opencode.json(c)`) when OpenCode runs from that project root. The
relative path uses the active working directory. Preserve other settings and avoid duplicate skill IDs.
Alternatively, place reviewed skill directories in `.opencode/skills/` instead of configuring that source.
Do not force-overwrite an existing project's instructions or install these project-specific skills globally.

The descriptions let OpenCode advertise permitted skills; the model still chooses whether to load them.
Explicitly mention `@gate-checking` or `@evidence-recording` when necessary. These skills do not enforce
gate decisions. Use the local CLI or MCP tools and retain owner approval.

## How to verify a skill

1. The `description` wording should explain when to apply the skill, not advertise it.
2. `SKILL.md` should contain a specific workflow, the expected result and rules for escalating uncertainty.
3. Keep reference material that does not need to be read every time separately and load it via a link from the skill.
4. Verify that it triggers on suitable requests and does not trigger on similar but unsuitable ones.
5. Run the same tasks with and without the skill; compare quality, time, tool calls, rework and tokens.
6. If a skill duplicates shared instructions or does not improve the result, shorten or delete it.

### Permanent instructions or a skill on demand

Compare two configurations on one task set:

- **A:** short shared rules in `AGENTS.md`, without a subject-specific skill;
- **B:** the same shared rules plus a relevant skill loaded on demand;
- **control:** if needed, a task-specific procedure included in every session.

For each configuration, account for input context, metadata of all available skills, whether activation was correct, missed/false activation, quality, retries, tool calls and the cost of a completed task. Include tasks where the skill is needed, not needed, and where the request is ambiguous. Do not compare file length alone: constant prompt overhead and activation errors also have a cost. Move a rule from `AGENTS.md` into a skill only if it is genuinely conditional and quality does not drop on tasks without the skill.

## Files in this repository

- `fact-verification` — rechecking data against documentation and reproducible tests.
- `claim-freshness` — verifying reliability and the 14-day freshness window for volatile claims.
- `knowledge-curation` — placing facts without duplication.
- `agent-efficiency` — measuring the full cost of a task.
- `mcp-evaluation` — evaluating the necessity, security and overhead of MCP.
- `code-change` — a bounded workflow for safe code changes.
- `failure-investigation` — evidence-based diagnosis, repair and regression prevention for failures.
- `secure-review` — read-only analysis of a security-sensitive diff.
- `legal-intake` — preparing verifiable questions for a lawyer without legal conclusions.
- `sdlc-intake` — turning a request into a task contract with risk and criteria.
- `sdlc-verify` — independent verification of criteria and evidence collection.
- `sdlc-release` — assessing release readiness by gates and residual risks.
- `agent-learning` — recording a lesson and choosing the minimal durable change.
- `subagent-review` — task brief, review package, fix loop and verification gate.
- `graphify-context` — local navigation through the code graph with verification of inferred edges against sources.
- `headroom-context` — on-demand compression of large tool outputs; not system prompts or code to be edited.
- `fact-checker` — subagent for checking data, without edit and shell permissions.
- `freshness-reviewer` — read-only subagent for auditing claim reliability and freshness; stale blocks the release.
- `knowledge-reviewer` — subagent for checking reliability, currency and duplicates.
- `code-reviewer` — subagent for read-only code review with edit and shell permissions forbidden.
- `sdlc-release-reviewer` — read-only subagent for checking gates and release evidence.

## Currency

The structure and behavior are described for the project OpenCode V2 configuration as of 30.12.2026; the exact client version was not recorded. Before migrating to another version, verify file discovery, permission fields, load order and the list of available skills/agents in the project itself.
