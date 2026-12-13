# System card: Input length validation

- ID: sdlc-demo
- Owner: demo-owner
- Risk: low
- Date: 2026-11-30

## Identification

Demo task `sdlc-demo`, owner `demo-owner`, risk `low`. The example is not a production system.

## Purpose and boundaries

Server-side validation of the user name length. The system does not evaluate name quality, use ML, or make decisions about a person.

## Data

Input: the name string. The value is not stored or logged. No personal data is used in the example.

## Model and tools

No model is used. The check is deterministic; no external tools or network are needed.

## Evaluation

A real task would test the boundaries at 0, 1, 80, and 81 characters, whitespace-only strings, and the error code. In the synthetic example, verification is marked `waived`; the expected evidence is described in `eval-plan.md`.

## Human oversight

In a real task, the change goes through code review and a release check. In the synthetic example, the `implementation`, `verification`, `review`, and `release` gates are marked `waived`; an automatic `pass` does not replace human review.

## Security and privacy

Validation runs on the server and does not trust the client. No secrets, personal data, or external calls are used.

## Operations

Monitor the share of 400 responses with the code `invalid_name_length`. Rollback is a revert of the change; no data is migrated.
