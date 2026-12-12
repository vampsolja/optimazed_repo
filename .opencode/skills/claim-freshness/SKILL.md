---
name: claim-freshness
description: Verify factual claims and reject volatile facts whose last independent verification is older than 14 days
---

## When to use

Use for documentation review, release checks, research updates, or any task that asserts a version, price, limit, provider behavior, benchmark, regulation date, or supported feature. Do not use it to re-check stable definitions or the results of a test you just ran.

## Freshness rule

- Take the current date from the environment, not from the document.
- A volatile claim is **current** only when its last independent verification is no more than 14 calendar days old.
- 15 or more days old is **stale**. A missing date is **unverified**. A future date is **invalid**.
- Stable definitions, algorithms, and historical facts may exceed 14 days only when the text contains no version-, provider-, price-, limit-, or date-specific detail.
- Refresh a date only after re-reading the primary source or rerunning the reproducible test. Copying an old date is not verification.
- If the primary source is inaccessible, partial, or ambiguous, return `stale` or `unverified`; do not return `current` by assumption.

## Workflow

1. Fix the scope: files, claim types, and whether the task is an audit or a release gate.
2. Extract atomic claims and label each as stable or volatile.
3. For every volatile claim, find the last verification date and its scope (product, version, platform, region).
4. Re-verify against the current primary source or a reproducible local test. A search summary is not verification.
5. Record `checked: YYYY-MM-DD`, evidence type (`observed`, `measurement`, `documentation`), and limitations.
6. Report one row per claim: `file:line`, claim, status (`current`, `stale`, `unverified`, `invalid`), last checked, and required action.
7. Treat any stale or unverified volatile claim in a release gate as blocking. State the block explicitly.

## Output contract

```text
Claim: <short text>
Location: <file>:<line>
Status: current | stale | unverified | invalid
Last checked: YYYY-MM-DD | none
Scope: <product/version/platform/region>
Evidence: <primary source or command>
Action: keep | re-verify | remove | narrow the claim
```

## Rules

- Never fabricate a verification date, version, quote, or benchmark.
- Do not add external URLs to repository Markdown; report source locations to the user or keep them outside the repository.
- Do not widen a verified narrow claim into a general rule.
- Do not silently update text; this skill reports findings unless the user asks for an implementation.
- Keep the audit proportional: sample stable conceptual pages, and check every volatile claim that affects a decision or release.
