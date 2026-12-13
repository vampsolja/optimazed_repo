# Design: Input length validation

- ID: sdlc-demo
- Owner: demo-owner
- Risk: low
- Date: 2026-11-30

## Context

The API accepts a name and stores it without a length check. Client-side validation can be bypassed. A server-side check with a predictable error is needed.

## Decision

Validate length on the server after `strip()`: from 1 to 80 Unicode code points. Return 400 with the code `invalid_name_length`. Do not log the value.

## Alternatives

- Client-side validation only: bypassed with a direct request.
- A database constraint: the error occurs later and is harder to explain to the client.
- Length in bytes: does not match the user's view and breaks multibyte names.

## Risks

- The change may affect clients that sent overly long names.
- Unicode boundaries require explicit tests.
- The error may accidentally fall into a generic handler with a different code.

## Rollback

Remove the server-side check and restore the previous behavior. No data is migrated, so rollback does not require restoring storage.
