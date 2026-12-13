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
