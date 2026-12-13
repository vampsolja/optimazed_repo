# Eval plan: Input length validation

- ID: sdlc-demo
- Owner: demo-owner
- Risk: low
- Date: 2026-11-30

## Criteria

- An empty string and a whitespace-only string are rejected with 400.
- Lengths 1 and 80 are accepted.
- Length 81 is rejected.
- The error code is `invalid_name_length`; internal details are not exposed.
- Existing project checks pass.

## Evidence

Product checks:

- `python3 -m unittest discover -s tests -p 'test_*.py'` — tests for the repository's documentation and scripts.
- `python3 scripts/sdlc.py check examples/sdlc-demo` — the example's artifacts and gates.

Expected evidence for the API (not performed in the example):

- API tests for 0, 1, 80, and 81 characters;
- verification of the error code and that the value does not appear in logs.

## Results

The product's structural check passes. API behavior is not implemented; the example shows the evidence format, not a production result.

## Limitations

- There is no real API endpoint.
- Not all Unicode combinations are tested.
- The evaluation does not replace tests in the target repository.
