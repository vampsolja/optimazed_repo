# AI weaknesses and controls

The product reduces not "AI risks in general" but specific failure modes. Each weakness needs a preventive or detective control, an artifact and evidence. A single prompt, filter or benchmark does not eliminate any row completely.

| Weakness | Control | Evidence | Where |
|---|---|---|---|
| Hallucinations and false confidence | Separate fact from assumption; verify the primary source; require a test or a quote from an allowed source | Source link, test result, an `unknown` marker | task contract, eval plan |
| Context loss and instruction drift | Short task contract, context pack, decision log, re-reading the constraints before a change | Current contract, list of files read, diff against the criteria | task contract, decision log |
| Inability to prove correctness | Independent verification, tests, negative cases, reproducible commands | Commands, versions, results, failures | eval plan |
| Superficial planning | Splitting into steps with pass/fail, stop conditions, WIP limit | Plan, criteria, owners | task contract |
| Premature completion | A gate is not closed without evidence; the verifier checks criteria one by one | Verifier report, gate statuses | verification, review |
| Unsafe code and dependencies | Threat model, least privilege, sandbox, dependency review, static checks | Findings, fixes, residual risk | design, risk register |
| Secret and data leaks | Data classification, redaction, egress control, secret manager, ban on secrets in prompts | Data flow, log checks, policy | system card, security review |
| Tool misuse and runaway loops | Allowlist, schema validation, approvals, limits, kill switch | Permissions, limits, audit trail | design, release checklist |
| Fragile eval and proxy metrics | Representative eval set, holdout, rubric, judge calibration, regression gate | Eval plan, results by segment | eval plan |
| Hidden cost | Full task cost: retries, cache, human review, infrastructure | Measurement record, budget, `n/a` for unavailable | cost review |
| Non-reproducibility | Versions of the model, harness, data and environment; seeds; artifact retention | Versions, commands, environment notes | eval plan, release checklist |
| Legal and licensing gaps | License inventory, provider terms, legal intake, release gate | Tracker, specialist answer, date and scope | system card, legal tracker |
| Erosion of human oversight | Autonomy levels, review UX, override metrics, independent verification | Review metrics, decisions and reasons | system card, human oversight |
| Vendor lock-in and obsolescence | Boundary abstraction, source sync, review cadence, exit plan | Fingerprints, review log, migration notes | maintenance, reference review |

## How to use the table

1. At intake, mark which weaknesses are relevant to the task.
2. At design, assign a control and an owner for each relevant row.
3. At verification, check that the evidence actually exists.
4. At review, make sure the residual weakness is not hidden.
5. At release, move open items into the release checklist.

## What is not enough

- A single strong prompt.
- A single benchmark or a pretty demo.
- A reference to a model or provider.
- A formal `approved` when the reviewer has not seen the evidence.
- An automatically updated source without content verification.

Related material: [lifecycle](lifecycle.md), [roles and skills](roles.md), [system card](../ai-engineering/system-card-template.md), [human oversight](../ai-engineering/human-oversight.md), [risk management](../ai-engineering/risk-management.md).
