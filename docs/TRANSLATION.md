# Translation policy

English is the canonical language of the repository. Russian is a secondary, complete translation.

## Layout

- Canonical English: `README.md`, root policy files, `docs/**`, `examples/**`, `.opencode/**`, `.github/**`.
- Russian: `README.ru.md`, root `*.ru.md`, `docs/ru/**`, `examples/ru/**`.
- Inactive Russian copies of OpenCode skills and agents live in `docs/ru/opencode/`; they are reference material, not loaded by OpenCode.

## Rules

- Preserve meaning, facts, numbers, dates, versions, task IDs and the order of sections.
- Preserve Markdown structure: headings, lists, tables, code fences, frontmatter keys, relative links and anchors.
- Do not translate code, CLI commands, file paths, identifiers, product names, acronyms, or schema keys.
- Do not add external URLs, numbered citations, prices, ratings or model tables.
- Do not add claims or examples that are absent from the source.
- Translate frontmatter `description` values. Keep `name`, `mode`, permissions and other keys unchanged.
- Russian copies stay in Russian; they are not translated again during the English pass.
- If a term is ambiguous, keep the source meaning and report the term instead of guessing.

## Site navigation

The documentation site includes both English and Russian home pages and changelogs. Language switches are shown only when the counterpart is included in the site build. Reference-only pages without a published counterpart have no language switch.

The sidebar title links to the current language's home page using a path relative to the current page. If the Russian home page is not built, it falls back to the English home page.

## Site publication checks

The site publishes root policy pages and explicitly allowlisted skill, agent, and pull-request references as HTML. Downloadable licenses, scripts, schemas, case-study data, and issue forms are limited to `SITE_ASSETS` in `scripts/build_site.py`. Configuration, workflow, environment, unapproved reference files, and symlinked sources are not published by these allowlists. Every page links to a generated SVG favicon with an ICO fallback at the site root, and the build emits `robots.txt`; neither icon is copied from repository sources. When a deployed base URL is supplied, the build also emits `sitemap.xml` with per-page `lastmod` dates from git history (pages without history omit the field) and declares it in `robots.txt`.

Reviewed sources from hidden directories are published under `reference/`, with links rewritten to that public namespace. Raw hidden directories are not copied into the site.

The build automatically checks rendered local links, downloadable targets, script/image/stylesheet references, and HTML anchors. Any failure blocks a successful build. To repeat the offline check independently, run `python3 scripts/check_site.py --site site`; it does not verify external URLs or execute client-side search.

## Search content safety

Search results use DOM elements and `textContent` for titles, snippets, loading, failure, and no-result messages, not HTML string interpolation. Result links must resolve to HTML pages with the site's protocol and origin, inside its root path, without embedded credentials. Malformed index entries are ignored.

The index loads at most once per page, and only one request is in flight at a time. A rejected request, an HTTP error status, invalid JSON, or a non-array index shows a localized failure message with a retry button; typing alone does not retry, so a failing server is not polled. Diagnostics stay out of the page, and a late failure does not repopulate a cleared query.

Run `python3 -m unittest tests.test_search_js -v` for executable search regressions. They use the installed Node.js runtime and built-in modules, with no third-party DOM dependency; they report skips if Node.js is unavailable. Python tooling coverage does not measure JavaScript coverage.

## Safe build output

`python3 scripts/build_site.py --out site` accepts repository-local output paths only. Repository roots and ancestors, source/workspace paths, hidden paths, and symlinked paths are refused. An absent or empty output directory is allowed; a nonempty one requires a valid `.site-build.json` ownership manifest with matching generated-file hashes and no unknown entries. Pass the deployed origin with `--base-url` (or `SITE_BASE_URL`) to emit an absolute `sitemap.xml` and declare it in `robots.txt`; without it the build skips the sitemap instead of writing relative locations.

The builder renders and checks links in a temporary staging directory before publishing. The audit rejects broken local links, missing assets, missing anchors, and duplicate HTML IDs within a page; repeated headings receive `-2`, `-3`, and later suffixes. It rechecks ownership before publication, replaces generated files individually, and removes only verified stale files and their empty directories. It never recursively deletes an existing output directory. Failed rendering or link validation leaves previous output untouched.

Legacy builds without a manifest, edited output, and directories containing user files are not automatically adopted or cleared. Preserve them and choose a fresh output, for example `python3 scripts/build_site.py --out site/preview`. Interrupted publication is refused on the next run rather than automatically repaired. Avoid concurrent builds or edits; these checks are not a sandbox against hostile filesystem mutation.

## Creating missing drafts

Run `python3 scripts/create_ru_copies.py` to scaffold missing Russian pages from tracked canonical Markdown. It preserves existing files and symlinks, excludes Russian paths, and rewrites relative links outside code fences. Run it from any working directory.

New drafts contain English source text: translate and review them before publication. The generator does not update existing translations; synchronize those manually. Run `python3 scripts/check_translations.py` and `python3 scripts/check_docs.py` afterward. The parity check verifies counterpart presence, not translation quality.

## Glossary

| Russian | English |
|---|---|
| задача | task |
| контур | control plane |
| артефакт | artifact |
| доказательство / evidence | evidence |
| проверка | check / verification (by context) |
| шлюз / gate | gate |
| критерий готовности | acceptance criterion |
| рабочее пространство | workspace |
| журнал решений | decision log |
| оценка | evaluation |
| измерение | measurement |
| наблюдение | observation |
| ограничение | limitation |
| риск | risk |
| воспроизводимый | reproducible |
| первоисточник | primary source |
| свежесть | freshness |
| достоверность | reliability |
| утверждение | claim |
| руководство | guide |
| навык / skill | skill |
| агент | agent |
| подсказка / prompt | prompt |
| контекст | context |
| повтор / retry | retry |
| стоимость | cost |
| задержка | latency |
| развёртывание | deployment |
| наблюдаемость | observability |
| защитные ограничения / guardrails | guardrails |
| красная команда | red team |
| обучение | training |
| дообучение | fine-tuning |
| выравнивание | alignment |
| рассуждение | reasoning |
