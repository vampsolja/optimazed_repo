# Task contract: Input length validation

- ID: sdlc-demo
- Owner: demo-owner
- Risk: low
- Created: 2026-11-30

Synthetic example: the criteria show the format but do not confirm the behavior of a real API.

## Goal

Reject API user names shorter than 1 or longer than 80 characters and return a clear error.

## Users

API clients and the support team.

## Acceptance criteria

- [ ] An empty string and a whitespace-only string are rejected with 400.
- [ ] Strings of 1 and 80 characters pass the length check.
- [ ] A string of 81 characters is rejected with 400.
- [ ] The error contains the code `invalid_name_length` and does not expose internal details.
- [ ] Existing project tests pass.

## Non-goals

- Do not change the stored name format.
- Do not add an ML check for name quality.
- Do not change the Unicode policy beyond length.

## Risks

- Client-side validation can be bypassed with a direct request.
- Different definitions of length: bytes, code units, or code points.
- A new rejection breaks existing clients.

## Plan

1. Find the current validation and related tests.
2. Add server-side length validation and the error code.
3. Add tests for boundaries and whitespace-only strings.
4. Check backward compatibility and API documentation.
5. Run review and release check.

## Stop conditions

- If length semantics are undefined, stop and agree on them.
- If the change affects more than one API, stop.
- If the tests cannot be reproduced, do not close verification.
