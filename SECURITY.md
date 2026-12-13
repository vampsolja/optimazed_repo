# Security policy

## Supported versions

The project is released as `1.0.0`. Security fixes are provided for the current `1.0.x` branch; older versions are not supported.

| Version | Supported |
|---|---|
| 1.0.x | Yes |
| < 1.0 | No |

## Scope

In scope:

- scripts in `scripts/` and tests in `tests/`;
- templates and checks in `docs/sdlc/`;
- configuration and skills in `.opencode/`;
- workflows in `.github/workflows/`;
- instructions that could lead to data or secret leakage.

Out of scope: vulnerabilities in third-party models, providers, harnesses, and packages; incidents in the user's infrastructure. Report those to the relevant vendor.

## How to report

Do not open a public issue with vulnerability details.

1. Use GitHub's private vulnerability report for this repository when available.
2. If the private channel is unavailable, contact the repository owner privately with the minimum necessary detail.

Include:

- the version or commit;
- the affected component;
- reproduction steps and observed impact;
- a minimal proof of concept without real secrets or personal data;
- known limitations and suggested fixes.

## What happens next

- Acknowledgement within 7 calendar days when possible.
- Initial assessment and severity decision after reproduction.
- A fix and disclosure by agreement with the reporter; the target is 90 days from acknowledgement.
- The reporter is credited in the fix description if they want to be.

There are no guaranteed timelines and no bug bounty. This is a best-effort process for a small project.

## Safe harbor

Good-faith research within this policy is not pursued: do not exceed your own data, disrupt services, publish other people's secrets or personal data, or retain findings longer than needed for the report.

## Secrets

- Secrets and tokens are never committed; local values live in `.env`, which is ignored.
- If a secret reaches the repository, revoke and replace it first, then report privately: git history retains the value.
- Do not attach real keys, logs with tokens, or personal data to an issue; replace them with synthetic examples.

## Dependencies

The package has no runtime dependencies. Before adding a dependency, check necessity, license, maintenance, and attack surface; this is a separate owner decision.
