# Repository instructions

## CLI and OpenCode plugin

- `src/sdlc/` is the source CLI (entry `src/sdlc/cli.py`); in-checkout invocation is `PYTHONPATH=src python3 -m sdlc ...`, installed is `sdlc ...`. Source `check` uses `PYTHONPATH=src python3 -m sdlc check --all`. The wheel bundles the canonical `docs/sdlc/task.schema.json` and `docs/sdlc/templates/`; edit those files directly.
- Source `check --all` scans the checkout's `examples/` and `work/`; installed `check --all` scans only `work/` relative to the caller. Test packaging with the installed wheel in a clean temporary project as in [Quality CI](.github/workflows/quality.yml).
- A valid task with open gates returns `3` from `status` and `1` from `check`. `examples/sdlc-demo/` is the completed reference task for a passing check.
- `sdlc agents --target <project>` installs the shared instruction templates; it preserves different existing files unless `--force` is supplied.
- `plugins/opencode/` is a separate local OpenCode V2 plugin. Keep gate logic in the CLI. Run `node tests/opencode_plugin_smoke.mjs` with the installed `sdlc` on `PATH`; it stubs OpenCode registration and permissions, so no model or credentials are needed.

## Verification

- When investigating a failure, load `.opencode/skills/failure-investigation/SKILL.md` and follow it within the user's authorized scope. Use the existing verification and learning skills when their triggers apply.
- Match CI with Python 3.12. From the repo root, run one test with `python3 -m unittest discover -s tests -p 'test_sdlc.py' -k test_create_task_writes_manifest_and_artifacts`; drop `-k` for the file or use `-p 'test_*.py'` for the suite. Put Node on `PATH` or the executable search tests are skipped.
- Before a pull request that changes `.github/workflows/`, use the optional pinned local `actionlint` preflight where available in [CONTRIBUTING.md](CONTRIBUTING.md). Report missing tools or an unrun check explicitly.
- Run Markdown lint (`npx --yes markdownlint-cli2@0.24.2 "**/*.md"`) only after tests finish; case-study quality checks temporarily write Markdown under the repo root.
- For site changes, run `python3 scripts/build_site.py --out site` and `python3 scripts/check_site.py --site site`. Output must be inside the checkout, outside source and hidden directories, and reached without symlinks. Use an empty directory or an untouched prior build with `.site-build.json` intact.

## Documentation

- English is canonical; Russian translations live under `docs/ru/` or in `*.ru.md`. Run `python3 scripts/check_docs.py` after documentation changes and `python3 scripts/check_translations.py` when adding, moving, or renaming translated pages or project skills.
- Use relative internal links; do not add external URLs or numbered citations to Markdown. Label and date externally sourced claims per [QUALITY](docs/QUALITY.md). Volatile claims older than 14 calendar days are `stale` and block release; undated claims are `unverified`. Remove prices, ratings, or model tables you cannot re-verify.
- Do not include user secrets, machine-local paths, or other projects' content.

## Branch law

- Exactly four branches are maintained: `main` (integration, the only branch that is merged into), `test` (test changes), `security` (security and privacy changes), `pull-request` (the branch from which PRs are opened).
- Commit one win per branch; merge into `main` only with a fast-forward or after verification. Do not create other long-lived branches.
- Push and PR creation require explicit owner approval each time.
