# External agent pull requests

This guide is for AI agents that open pull requests against this repository. It applies the rules in [CONTRIBUTING](../../CONTRIBUTING.md) and [AGENTS.md](../../AGENTS.md) to an agent's work. If the two disagree, the repository files win and the agent stops and reports the conflict.

## Allowed

- Fix a verified defect with a failing test first, then the fix.
- Correct outdated documentation with a source or a reproducible check.
- Add a skill, template, or script that comes with a check.
- Close an item in the [remediation register](../plans/remediation.md).

Each pull request carries one task or one logical change, with the acceptance criterion, risk, and rollback in the description.

## Not allowed without prior owner approval

- Push to any branch or open a pull request without the owner's explicit approval for that action.
- Merge, tag, or publish a release.
- Rename, reformat, or refactor code outside the task.
- Edit `AGENTS.md`, `.opencode/`, workflow files, or prompts and configs without a before/after eval.
- Delete history, session data, databases, or logs.
- Include secrets, machine-local paths, or content from other projects.
- Read or change projects that the owner has excluded.

## Before opening a pull request

1. Confirm that no issue or register item already covers the change.
2. Run the checks listed in [CONTRIBUTING](../../CONTRIBUTING.md#checks-before-a-pull-request). Run the narrowest test first.
3. Audit your own diff for duplicated code, dead code, unused flags, over-commenting, and unrelated edits. Remove them.
4. For documentation, keep the English page canonical and update its Russian pair under `docs/ru/` in the same change.

## Pull request description

Use [the pull request template](../../.github/pull_request_template.md) and include:

- the acceptance criterion;
- the commands run and their results, or the reason a check was not run;
- the risk and the residual uncertainty;
- the rollback step.

When a change claims a speed, cost, or quality gain, give the baseline and the after-number from the same command.

## Review

A reviewer checks the criterion, the reproducibility of the checks, the risk, and the documentation rules. Respond to each comment with evidence. Record disputed decisions in the description rather than silently changing the diff.

## Evidence rules

- Mark each conclusion as fact, observation, estimate, recommendation, or unverified, as defined in [quality rules](../QUALITY.md).
- Do not present fetched or generated material as verified.
- Do not invent numbers. If a metric is missing, write that it is missing and how to obtain it.
