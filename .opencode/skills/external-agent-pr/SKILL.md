---
name: external-agent-pr
description: Prepare a pull request against optimazed_repo from an external agent; one win per PR, failing test first, rollback in the description
---

## Workflow

1. Read [external agent guide](../../../docs/agent-engineering/external-agent-pull-requests.md) and `CONTRIBUTING.md`; if they conflict with this skill, the repository files win.
2. State the single win and its acceptance criterion. Stop if the change bundles several wins.
3. For a defect: write a failing test first, run it, and confirm it fails for the stated reason.
4. Make the minimal fix. Do not reformat, rename, or refactor unrelated code.
5. Run the narrowest test, then `PYTHONPATH=src python3 -m unittest discover -s tests -p 'test_*.py'` on Python 3.12 and `uvx ruff@0.17.8 check src scripts examples tests`.
6. Self-audit the diff for duplicates, dead code, and drive-by edits; remove them.
7. Describe the PR with baseline and after numbers, risk, and rollback. Push and open the PR only after the owner's explicit approval.
