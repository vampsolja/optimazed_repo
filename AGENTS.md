# Repository rules

- Write in English. Keep standard English API and technical names; Russian is a secondary translation under `docs/ru/` and `*.ru.md`.
- Do not add external URLs or numbered citations in Markdown; date and label facts that depend on external sources according to [QUALITY](docs/QUALITY.md).
- Do not include changing prices, ratings, or model tables without re-verification; if you cannot verify them, remove the data.
- For volatile claims, record the last verification date; older than 14 calendar days is `stale`, no date is `unverified`. A stale claim blocks the release gate.
- Keep internal navigation as relative links.
- Run `python3 scripts/check_docs.py` after documentation changes.
- Do not include user secrets, local paths, or other projects' content.
