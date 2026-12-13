## What and why

Describe the change and the criterion by which it can be accepted. Link the task or roadmap when applicable.

## Scope and risk

- affected documents, skills, scripts, or configuration;
- security, privacy, licensing, and backward compatibility;
- what is explicitly out of scope.

## Checks

- [ ] `python3 scripts/check_docs.py`
- [ ] `python3 -m unittest discover -s tests -p 'test_*.py'`

List the actual commands, results, and skipped checks with a reason.

## Measurements

Provide reproducible before/after metrics or `n/a`. Treat file and character counts as a proxy, not as saved tokens. Do not publish private data, keys, or local paths.

## Rollback

How to revert the change and what data or state must be restored.
