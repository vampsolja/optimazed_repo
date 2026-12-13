# Currency and quality of materials

## Verification of data

Before including a fact in a guide, recheck it against current documentation or a reproducible test. For a product setting, clarify the version, platform and scope of applicability. If a claim cannot be verified, exclude it or explicitly mark it as unknown; do not fill the gap with an assumption.

## Labeling conclusions

- **Fact:** rechecked against current official documentation or a reproducible result.
- **Observation:** the result of a single measurement; state the environment, date and method.
- **Estimate:** an approximate calculation; show the assumptions and units.
- **Recommendation:** practical advice with context, limitations and the expected trade-off.
- **Unverified:** do not use as guidance for action until verified.

## Evidence provenance

Mark where a conclusion came from:

- **observed** — read directly in the source, code or tool output;
- **derived** — computed from observed data by an explicit rule;
- **inferred** — produced by a resolver, heuristic or model and requires verification;
- **unknown** — no data; do not replace it with a guess.

Do not mix inferred with observed in a single claim. If a conclusion depends on a resolver or model, state this and verify it on a representative example.

## Source status

The canonical set of statuses: `ok`, `no-results`, `partial`, `rate-limited`, `auth-failed`, `timeout`, `schema-drift`, `unreachable`, `skipped-unconfigured`, `error`.

- `ok` — the request completed and data was retrieved;
- `no-results` — the request completed and there are no matches;
- `partial` — only part of the data was returned;
- the remaining statuses mean the source does not confirm the absence of data.

Do not write "the source has nothing" if it was unavailable, not configured or returned partial. State the status and the limitation. The full collection and citation process is described in the [research pipeline](agent-engineering/research-pipeline.md).

## Verification record

For rapidly changing claims or claims important to a decision, record:

```text
Status: fact | observation | estimate | recommendation | unverified
Verification date:
Version / platform / scope:
Primary source or reproducible test:
Method and conditions:
Limitations / uncertainty:
```

Within the repository, link to relative documentation. Do not present an automatically fetched excerpt as a verified conclusion; reopen the primary source when a claim depends on current behavior or conditions.

## Working with primary sources

The rule applies to all Markdown documents in the repository.

- External addresses and numbered citations are not added to Markdown. Internal links are relative.
- Keep a link to external material outside the repository: in a task tracker or a personal base; in the text, give the verification date and the scope of the claim.
- Do not present a retelling as a verified fact: a claim that depends on external documentation is marked with a status and date.
- If the primary source is unavailable or outdated, state this explicitly; unavailability does not prove the absence of a requirement or capability.
- For your own measurements, provide a reproducible command, environment and date.
- A secondary retelling is acceptable only as supplementary material; when a primary document exists, rely on the primary one.
- The content of third-party materials can change without notice; recheck it when the claim changes.
- Working with sources does not replace a specialist's answer on legal, medical and other regulated questions.

## Volatile information

Prices, model names and versions, plan limits, project popularity, configuration parameters and MCP/skill support change quickly. Do not present a temporary snapshot as a permanent rule. Remove outdated values instead of keeping them next to the current recommendation. A registry of pages with dates and recheck triggers is maintained in [maintaining currency](MAINTENANCE.md).

## Claim freshness

For volatile claims a strict window applies: **no more than 14 calendar days** from the date of independent verification.

- 15 days or more — `stale`; no date — `unverified`; a date in the future — `invalid`.
- Stable definitions and historical facts may be older than 14 days if the text has no tie to a version, provider, price, limit or date.
- The date can be updated only after rereading the primary source or rerunning a reproducible test; copying an old date is not verification.
- An unavailable, partial or ambiguous source yields `stale` or `unverified`, not `current`.
- Verification is performed by the [claim-freshness](../.opencode/skills/claim-freshness/SKILL.md) skill and the read-only [freshness-reviewer](../.opencode/agents/freshness-reviewer.md) subagent; a stale claim in the release gate blocks the release.

## Publishing a change

For a significant change to documentation, a skill, a script or configuration, record:

```text
What changed:
Why / acceptance criterion:
Scope and risk:
Checks (commands and result):
Measurements (or n/a):
Rollback:
```

Attach reproducible measurements if you have them. Report file, character or context size as a proxy, not as saved tokens. If there are no measurements, write `n/a` and do not claim a promised percentage saving. The pull request description template is in `.github/pull_request_template.md`.

## Benchmarks

Compare on one task set, the same harness and model version, equal permissions, context and acceptance criteria. Keep:

- the original task and the pass/fail criterion;
- the model, provider, harness and configuration version;
- input/output tokens and cache read/write, if available;
- the number of steps, tool calls, retries and time;
- the test result and manual verification;
- the full task cost and measurement limitations.

Do not publish private code, prompts, logs or identifiers without permission. Use synthetic data for demonstrations.

## Security

Tools, skills and MCP can expand an agent's access to files, commands and the network. Apply least privilege, verify third-party dependencies and instructions, isolate untrusted tasks, and never commit keys or personal data.
