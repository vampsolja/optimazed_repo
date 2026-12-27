# Offline self-learning example

This synthetic example runs the CLI in a temporary project and checks a complete
handoff from a local source change to a learning proposal. It needs Python 3.12 or
later, the `sdlc` package or source checkout, and no network, model or credentials.

From the repository root:

```bash
PYTHONPATH=src python3 examples/learning-cycle/demo.py
```

For an installed wheel, omit `PYTHONPATH=src`. The script creates and removes its
own temporary workspace; it does not alter a user's task or project instructions.
It creates a synthetic source and research record, fingerprints the source, checks
the record, creates a proposal, and searches it with `--verify`. It then changes
the source and checks that the linked proposal changes from `consistent` to
`review-needed`, and that the research check fails. The task's gates remain open.

Expected summary:

```text
proposal: proposed
before: consistent
after_source_change: review-needed
human_review: pending
```

The actual output is JSON and also lists open gates. The synthetic `ok` status is
fixture data, not a claim about an external source. `consistent` reports local
structural checks, not authenticity or correctness. No lesson is approved or
activated, no model studies the source, and this example does not measure the
benefit of learning. A person must evaluate a real lesson and approve any change
to instructions or permissions according to the project's policy.

Run the regression test from the repository root:

```bash
python3 -m unittest discover -s tests -p 'test_learning_example.py'
```

See [agent self-learning](../../docs/agent-engineering/self-learning.md) for the
review process and [the SDLC guide](../../docs/sdlc/README.md) for task gates.
