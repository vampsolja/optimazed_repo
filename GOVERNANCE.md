# Governance

This document records who makes decisions in the project, how decisions are recorded, and how the rules change. It describes current practice, not an ideal model.

## Roles

| Role | Responsibility | Authority |
|---|---|---|
| Owner | project direction, releases, security, final decision in a conflict | merge, tags, repository settings, appointing maintainers |
| Maintainer | review, section maintenance, issue triage | merge in agreement with the owner |
| Reviewer | independent review of a change against the acceptance criterion | approve or request changes |
| Contributor | issues, pull requests, documentation, tests | proposals and discussion |

There is currently one owner, who is also the maintainer. An external reviewer will be added as load grows; until then, independent review is limited.

## Decision-making

- Small changes (a fact correction, a typo, a test) are accepted after maintainer review.
- Significant changes (section structure, gates, artifact format, dependencies, CI) require an explicit owner decision in an issue or pull request.
- Lazy consensus applies by default: if there is no reasoned objection with evidence within 5 business days, the proposal is accepted.
- In a conflict, the owner decides and records the reason and residual risk in the pull request description or the task register.
- Changes affecting security, licensing, or disclosure are not accepted without explicit owner consent.

## Becoming a maintainer or reviewer

The basis is sustained contribution, not seniority:

- 5 or more accepted pull requests across different parts of the project;
- substantive reviews and issue triage;
- compliance with documentation and check rules;
- understanding of the project's gates and limitations.

The owner proposes the role explicitly; after acceptance, the participant receives the permissions and an entry in this document. The role can be resigned at any time.

## Releases

- Versions follow SemVer; changes are recorded in `CHANGELOG.md`.
- The owner creates tags and publishes after green checks and review.
- Before a release, gates, rollback, and known limitations are checked.
- An agent does not push, tag, release, or publish without explicit owner permission.
- For `v1.0.0` (owner decision 2026-12-11), there is no external reviewer: the role is performed by a documented self-review against the release checklist; external review remains a recommendation for future major releases and is described in the [self-review](docs/plans/self-review-1.0.0.md).

## Bus factor

The project depends on one owner. Risk reduction:

- reproducible checks in CI instead of local knowledge;
- scripts and templates instead of manual steps;
- decisions and their reasons are recorded in the repository;
- an external reviewer and a second maintainer are planned.

Until the risk is removed, critical changes should be confirmed by a second person.

## Changing governance

Changes to this document are made through a pull request and require explicit owner consent. A change that expands one role's authority describes the reason, alternatives, and review date.

## License and contribution

Code and documentation are distributed under MIT. Contributions are accepted on the same terms; there is no separate CLA. Third-party material requires an entry in the [inventory](docs/reference/third-party.md).
