# План ремедиации репозитория

**Создан:** 2026-12-09
**Режим:** одна задача за запуск, один PR на задачу.
**Владелец процесса:** agent-assisted; решения человека фиксируются в колонке «Решение человека».
**Источник правил:** `AGENTS.md`, `docs/QUALITY.md`, `docs/MAINTENANCE.md`, `docs/ROADMAP.md`.

## Как пользоваться

1. `STATUS` — показать таблицу без изменений.
2. `NEXT` — выполнить задачу с минимальным ID, у которой `status: todo` и все зависимости `done` или `waived`.
3. `Txx` — выполнить конкретную задачу.
4. `AUDIT` — обновить baseline и факты без исправлений.
5. Один запуск — одна задача. Следующую задачу не начинать.

Статусы: `todo`, `in_progress`, `blocked`, `done`, `waived`.

- `waived` требует причину, владельца, дату и остаточный риск.
- `blocked` требует, чего ждём и кто разблокирует.
- `done` ставится только после проверок и записи evidence.
- Новые найденные пробелы добавляются как `T31+`, но не исправляются в текущем запуске.

## Baseline на 2026-12-09

Проверено в корне репозитория:

| Проверка | Результат |
|---|---|
| `git ls-files` | 131 отслеживаемый файл |
| Документы в `docs/` | 62 Markdown-файла, около 37 тыс. слов |
| `python3 scripts/check_docs.py` | PASS, 96 Markdown-файлов |
| `python3 -m unittest discover -s tests -p 'test_*.py'` | PASS, 92 теста |
| `python3 scripts/sdlc.py check --all` | PASS, 1 задача, gates pass/waived |
| `python3 scripts/automate.py` | PASS после T02 |
| Теги git | отсутствуют |
| История | 35 коммитов, основной автор один, плюс bot |
| `pyproject.toml`, `SECURITY`, `CONTRIBUTING`, `CHANGELOG` | отсутствуют; `LICENSE` добавлена в `T01` |

Проверены 2026-12-09 и внесены в baseline: `google-genai`, `huggingface-transformers`, `langchain`, `vllm`.

Известные пробелы: нет runnable examples и измеренного эффекта; покрытие трендов неровное (A2A, computer use, voice/realtime, SLM/on-device, GraphRAG/vector DB, synthetic data, EU AI Act/GDPR/ISO 42001 и другие); нет docs site и English-версии; bus factor равен одному.

## Реестр задач

| ID | P | Задача | Зависит от | Статус | Владелец | Обновлено | Критерий готовности | Решение человека | Evidence |
|---|---|---|---|---|---|---|---|---|---|
| T00 | P0 | Реестр ремедиации и baseline | — | done | agent-assisted | 2026-12-09 | Реестр и лог созданы; `check_docs` pass | — | `docs/plans/remediation.md`, `docs/plans/remediation-log.md` |
| T01 | P0 | Лицензия | T00 | done | agent-assisted | 2026-12-09 | `LICENSE`, `NOTICE`/third-party, раздел в README; `check_docs` pass | MIT (выбрано 2026-12-09) | `LICENSE`, `docs/reference/third-party.md`, README |
| T02 | P0 | Зелёный reference review | T00 | done | agent-assisted | 2026-12-09 | 4 источника проверены; baseline обновлён; `automate.py` PASS | Review подтверждён; advisory не потребовался | историческая запись; реестр источников удалён 2026-12-11 (T32) |
| T03 | P0 | Упаковка и версия | T00 | done | agent-assisted | 2026-12-09 | `pyproject.toml`, entry point, `--version`, `CHANGELOG.md`; tests pass | Без dev deps: только stdlib, backend setuptools | `pyproject.toml`, `CHANGELOG.md`, CI job `packaging`, `automate.py` PASS |
| T04 | P0 | Product scaffolding | T00 | done | agent-assisted | 2026-12-09 | CONTRIBUTING, SECURITY, CODE_OF_CONDUCT, issue templates, SUPPORT, GOVERNANCE | — | корневые документы, `.github/ISSUE_TEMPLATE/`, README |
| T05 | P0 | README и positioning | T01, T03, T04 | done | agent-assisted | 2026-12-09 | README отвечает на 5 вопросов; demo; ROADMAP обновлён | Preview 0.1.0 (выбрано 2026-12-09) | `README.md`, `docs/ROADMAP.md` |
| T06 | P0 | Legal/compliance map | T00 | done | agent-assisted | 2026-12-09 | EU AI Act/GDPR/ISO 42001 вопросы в tracker; no conclusions; release limitation | Вопросы подготовлены; ответы counsel остаются открытой зависимостью релиза | `docs/ai-engineering/legal-review-tracker.md`, `docs/MAINTENANCE.md`, `docs/README.md` |
| T07 | P1 | Политика цитирования | T05 | done | agent-assisted | 2026-12-10 | Решение по `AGENTS.md:4`; citations registry или inline links; QUALITY обновлён | Реестр ID без внешних ссылок (выбрано 2026-12-10) | `AGENTS.md`, `docs/QUALITY.md`, `docs/QUALITY.md`, `docs/agent-engineering/research-pipeline.md` |
| T08 | P1 | Расширить источники | T02, T07 | done | agent-assisted | 2026-12-10 | +10–15 primary sources; sync; review log; reference green | Утверждены 13 источников (2026-12-10) | материалы встроены в руководства; реестр удалён 2026-12-11 (T32) |
| T09 | P1 | Supply chain | T03, T04 | done | agent-assisted | 2026-12-10 | actions по SHA, Dependabot, CodeQL, secret scan, pin `@latest`, offline docs; CI green | Разрешён полный набор: CodeQL, Dependabot, локальный secret scan (2026-12-10) | `.github/workflows/*` (SHA-пины), `codeql.yml`, `dependabot.yml`, `scripts/secret_scan.py`, `tests/test_secret_scan.py` |
| T10 | P1 | Python quality | T03 | done | agent-assisted | 2026-12-11 | ruff, mypy/pyright, coverage, CI; violations fixed | venv-only: `.venv` с Python 3.12.16 (решение владельца) | `pyproject.toml` (ruff config, dev extra), `pyrightconfig.json`, `scripts/coverage_report.py`, шаги в `quality.yml` |
| T11 | P1 | Docs lint/link check | T03 | done | agent-assisted | 2026-12-10 | markdownlint + external link check; CI; no false positives | — | `.markdownlint-cli2.yaml`, `quality.yml` (lint step), formatted `remediation-log.md` |
| T12 | P1 | Evidence/case study | T02, T05 | done | agent-assisted | 2026-12-10 | reproducible before/after; metrics; limitations; tracked | — | `docs/case-studies/quality-gates.md`, `quality-gates.json`, `scripts/case_study_quality.py` |
| T13 | P1 | RAG example | T03, T12 | done | agent-assisted | 2026-12-10 | offline runnable RAG + tests + README + synthetic data | — | `examples/rag-offline/`, `tests/test_rag_example.py` |
| T14 | P1 | Agent/eval example | T03, T12 | done | agent-assisted | 2026-12-10 | runnable agent + fake tools + eval harness + tests | — | `examples/agent-eval/`, `tests/test_agent_eval.py` |
| T15 | P1 | Cost harness | T12 | done | agent-assisted | 2026-12-10 | script measures tokens/time/retries; tests; no prices | — | `examples/cost-harness/`, `tests/test_cost_harness.py` |
| T16 | P2 | Deepen RAG | T13 | done | agent-assisted | 2026-12-10 | vector DB/hybrid/rerank/GraphRAG; eval; security | Scope: toy hybrid/rerank/graph; real DB/GraphRAG → T31 | `examples/rag-offline/` (hybrid, eval, access), `tests/test_rag_example.py`, `tests/test_rag_eval.py` |
| T17 | P2 | Deepen training | T00 | done | agent-assisted | 2026-12-10 | PEFT/LoRA/DPO/RLHF/synthetic/distill/speculative; no prices | — | `docs/ai-engineering/training-and-adaptation.md`, `huggingface-peft`, `huggingface-trl` |
| T18 | P2 | Deepen multimodal | T00 | done | agent-assisted | 2026-12-10 | generation/understanding, voice/realtime, eval, privacy, limits | — | `docs/ai-engineering/multimodal-systems.md` |
| T19 | P2 | Trends: A2A + computer use | T07, T08 | done | agent-assisted | 2026-12-10 | 2 docs; sources; navigation | — | `docs/agent-engineering/agent-to-agent-protocol.md`, `computer-use-agents.md`, `google-computer-use` |
| T20 | P2 | Trends: SLM/on-device + long context/memory | T07, T08 | done | agent-assisted | 2026-12-11 | 2 docs; sources; navigation | — | `small-models-on-device.md`, `long-context-and-memory.md`, `ollama`, `onnxruntime` |
| T21 | P2 | Trends: observability + guardrails/red team | T07, T08 | done | agent-assisted | 2026-12-11 | 2 docs; sources; navigation | — | `observability.md`, `guardrails-and-red-team.md`, `opentelemetry-genai`, `owasp-genai` |
| T22 | P2 | Trends: spec-driven + AI product UX | T07, T08 | done | agent-assisted | 2026-12-11 | 2 docs; sources; navigation | — | `spec-driven-development.md`, `ai-product-ux.md`, `spec-kit`, `microsoft-hax` |
| T23 | P2 | Docs site | T05, T11 | done | agent-assisted | 2026-12-11 | Docs site: build + search + nav; CI build; deploy | MkDocs заменён stdlib-генератором `scripts/build_site.py` (PyPI недоступен); deploy разрешён владельцем | `scripts/build_site.py`, `.github/workflows/docs-site.yml`, Pages enabled (workflow build) |
| T24 | P2 | English | T05, T07 | done | agent-assisted | 2026-12-11 | EN summary + README; scope note; links | Scope: EN summary в `README.en.md`, глубокие руководства остаются русскими (решение владельца 2026-12-11) | `README.en.md`, ссылки в `README.md`, строка в `docs/MAINTENANCE.md` |
| T25 | P2 | JSON Schema | T03 | done | agent-assisted | 2026-12-11 | `task.schema.json`; `sdlc` validation; tests; migration | — | `docs/sdlc/task.schema.json`, `scripts/sdlc.py`, 6 schema tests |
| T26 | P2 | CLI UX | T03 | done | agent-assisted | 2026-12-11 | `--version`, `init`, help, exit codes, JSON consistency; tests | — | `scripts/sdlc.py`, `docs/sdlc/README.md`, 7 CLI tests |
| T27 | P2 | Governance/bus factor | T04 | done | agent-assisted | 2026-12-11 | GOVERNANCE, maintainers, labels, good-first-issues, review | Владелец поручил self-review вместо внешнего reviewer | `docs/plans/self-review-1.0.0.md`, labels `quality-gates`/`docs-site`, issues #2 и #3, обновлён `GOVERNANCE.md` |
| T28 | P2 | Product decision | T05 | done | agent-assisted | 2026-12-11 | positioning doc: methodology vs CLI vs SaaS | Позиционирование: методология + CLI (решение владельца 2026-12-11) | `docs/POSITIONING.md` |
| T29 | P0 | Release v0.1.0-preview | T01–T06 | done | agent-assisted | 2026-12-11 | full P0 audit, CHANGELOG, release notes, tag; all checks pass | Разрешение на tag/release получено 2026-12-11 | `docs/plans/release-audit-0.1.0-preview.md`, tag `v0.1.0-preview`, GitHub release, CHANGELOG `[0.1.0-preview]` |
| T30 | P2 | Release v1.0.0 | все P1/P2 | done | agent-assisted | 2026-12-11 | full audit, all checks, docs site, evidence, tag | Разрешение на release получено 2026-12-11 | tag `v1.0.0` на `145c9ae`, GitHub release, `CHANGELOG.md` `[1.0.0]`, Pages deploy |
| T31 | P2 | Real vector DB/GraphRAG | T16 | done | agent-assisted | 2026-12-11 | real embeddings/vector DB, entity graph, eval on a real corpus | Apple on-device провайдер; remote — по ключу | `examples/rag-real/`, `tests/test_rag_real.py`, eval 14 вопросов |
| T32 | P1 | Удалить ссылки на сторонние репозитории и fingerprints | T08, T22 | done | agent-assisted | 2026-12-11 | убрать реестр источников, fingerprints, упоминания сторонних репозиториев; сохранить выводы | Решение владельца 2026-12-11: репозитории и fingerprints не упоминаются, смысл сохраняется | `docs/QUALITY.md`, `docs/ecosystem/repository-patterns.md`, удалены `docs/reference/` (кроме third-party), скрипты и workflow реестра |
| T33 | P2 | Поднять порог coverage | T10 | done | agent-assisted | 2026-12-11 | tests для tooling и examples; порог 85% | закрыт good-first-issue #2 | `scripts/coverage_report.py --min 85`, факт 89.8%, CI `quality.yml` |
| T34 | P2 | Английский summary в SDLC README | T24 | done | agent-assisted | 2026-12-12 | 10–15 строк, ссылки на артефакты, CLI-контракт; lint и check_docs pass | закрыт good-first-issue #3 | `docs/sdlc/README.md` (раздел English summary), issue #3 |
| T35 | P1 | Проверка достоверности и свежести | T07, T10 | done | agent-assisted | 2026-12-12 | skill и read-only agent; окно 14 дней; stale блокирует release; lint и check_docs pass | решение владельца 2026-12-12 | `.opencode/skills/claim-freshness/`, `.opencode/agents/freshness-reviewer.md`, `docs/QUALITY.md` |
| T36 | P0 | Переход на английский как канонический язык | T24, T35 | done | agent-assisted | 2026-12-12 | вся каноническая Markdown-документация на английском; полные русские копии; проверки паритета и утечки кириллицы в CI; переключатель языка на docs site | решение владельца 2026-12-12: английский канонический, русский — поддерживаемый вторичный перевод | `docs/TRANSLATION.md`, `scripts/check_translations.py`, `tests/test_check_translations.py`, `docs/ru/**`, `*.ru.md`, `examples/ru/**`, `build_site.py` |
| T37 | P1 | Безопасное создание черновиков переводов | T36 | done | agent-assisted | 2026-12-13 | существующие переводы сохранены; нет рекурсивных русских копий; проверяемый вызов Git; регрессионные тесты и проверка идемпотентности | запрос на улучшение репозитория | `scripts/create_ru_copies.py`, `tests/test_create_ru_copies.py`, `docs/TRANSLATION.md` |
| T38 | P1 | Исправление переключения языков на сайте | T36, T37 | done | agent-assisted | 2026-12-13 | обратимое соответствие канонических путей; русские корневые страницы в сборке; нет переключателей на отсутствующие страницы; двуязычный интеграционный тест | запрос на улучшение репозитория | `scripts/check_translations.py`, `scripts/build_site.py`, `tests/test_build_site.py`, `tests/test_check_translations.py` |
| T39 | P1 | Аудит HTML-ссылок и исправление возврата на главную | T38 | done | agent-assisted | 2026-12-13 | проверены внутренние цели и якоря сборки; исправлена главная причина отказов; относительные ссылки на главную нужного языка и регрессионный тест | запрос на улучшение репозитория | `scripts/build_site.py`, `tests/test_build_site.py`, `docs/plans/remediation-log.md` |
| T40 | P1 | Исправление оставшихся ссылок на содержимое и ресурсы | T39 | done | agent-assisted | 2026-12-13 | устранить 80 переходов к отсутствующему содержимому и ресурсам; публиковать только предназначенные для этого документы и ресурсы; сохранить исключение секретов; добавить регрессионные проверки | найдено при аудите T39 | явные списки разрешённой публикации; исключение символических ссылок; пути вложенного поиска; проверка ссылок и якорей при сборке; `scripts/check_site.py`, регрессионные тесты |
| T41 | P0 | Предотвращение разрушительной очистки результата сайта | T40 | done | agent-assisted | 2026-12-13 | нет рекурсивного удаления существующего результата; пути исходников, внешние, символьные, неизвестные и изменённые пути отклоняются; промежуточная проверка и тесты безопасной пересборки | запрос на повышение безопасности репозитория | `scripts/site_output.py`, `scripts/build_site.py`, `tests/test_site_output.py`, `tests/test_build_site.py`, `docs/TRANSLATION.md` |
| T42 | P0 | Аудит и ограничение оставшихся путей очистки | T41 | done | agent-assisted | 2026-12-13 | откат SDLC сохраняет посторонние, изменённые и заменённые файлы; исключительная запись отклоняет коллизии; отказы выделения очищают только собственные временные каталоги; регрессионные тесты | запрос на повышение безопасности репозитория | `scripts/sdlc.py`, `scripts/case_study_quality.py`, `tests/test_sdlc.py`, `tests/test_case_study.py`, `docs/sdlc/README.md` |
| T43 | P0 | Предотвращение HTML-инъекции в результатах поиска | T40 | done | agent-assisted | 2026-12-13 | безопасный вывод текста через DOM; ограниченные адреса результатов; регрессионные проверки вредоносного содержимого; проверка предотвращения инъекции и вложенного поиска в браузере | запрос на повышение безопасности репозитория | `scripts/build_site.py`, `tests/search_dom_test.cjs`, `tests/test_search_js.py`, `docs/TRANSLATION.md` |
| T44 | P1 | Обработка сбоев загрузки поискового индекса и повтор | T43 | done | agent-assisted | 2026-12-13 | состояния загрузки и локализованного сбоя с явным повтором; проверка HTTP-статуса до разбора; обработка отклонённых запросов, некорректного JSON и неверной формы индекса; объединение одновременных загрузок; отсутствие необработанных отклонений; доказательства восстановления в Node и браузере | ревью поиска выявило необработанные сбои | `scripts/build_site.py`, `tests/search_dom_test.cjs`, `tests/test_search_js.py`, `docs/TRANSLATION.md` |
| T45 | P2 | Уникальные и проверяемые `id` заголовков сайта | T44 | done | agent-assisted | 2026-12-13 | повторяющиеся заголовки получают суффиксы `-2`, `-3`, …; проверка сайта отклоняет повторяющиеся `id` и имена якорей; на страницах changelog было по три повторяющихся `id`, стало ноль; регрессионные тесты | проверка сайта выявила повторяющиеся `id` | `scripts/build_site.py`, `scripts/check_site.py`, `tests/test_build_site.py`, `tests/test_check_site.py`, `docs/TRANSLATION.md` |
| T46 | P1 | Адаптация опубликованного сайта к телефонам и планшетам | T45 | done | agent-assisted | 2026-12-13 | компактные мобильные отступы и вертикальный пейджер; flex-элемент `main` может сжиматься, встроенный код переносится; устранено горизонтальное переполнение на 1024px; проверено на 320–1280px на насыщенных страницах; регрессионные проверки CSS | обзор опубликованной раскладки на узких экранах | `scripts/build_site.py`, `tests/test_build_site.py` |
| T47 | P1 | Покрытие ошибок схемы задачи и CLI | T46 | done | agent-assisted | 2026-12-13 | тесты разрешения `$ref` и его ошибок, `uniqueItems`, `maxLength`, `maximum`, типов boolean/null/кортежа, схем `additionalProperties`, символьных и не-объектных схем, смысловых правил, ошибок артефактов и отказов CLI; не-объектные ссылки больше не вызывают исключение; уникальность различает булевы значения и числа; покрытие sdlc 84.8% → 96.9% | обзор наименее покрытого модуля | `scripts/sdlc.py`, `tests/test_sdlc.py` |
| T48 | P2 | Мета-описания сайта и ссылки, различимые без цвета | T47 | done | agent-assisted | 2026-12-13 | каждая страница получает ограниченное `meta description` в виде простого текста из первого абзаца прозы, а шаблоны с плейсхолдерами — локализованную замену; ссылки в содержимом подчёркнуты, поэтому цвет не единственный признак; Lighthouse 1.0 по accessibility/best-practices/SEO на пяти проверенных страницах | аудит Lighthouse собранного сайта | `scripts/build_site.py`, `tests/test_build_site.py` |
| T49 | P2 | Отдавать robots.txt и favicon без 404 | T48 | done | agent-assisted | 2026-12-13 | сборка создаёт `robots.txt` и встроенную SVG-иконку в корне сайта, а каждая страница ссылается на иконку с путём правильной глубины; HTTP-проверки возвращают 200 с `text/plain` и `image/svg+xml`; аудит 250 страниц, 33 654 ссылки, 0 ошибок | HTTP 404 в журнале поставленной сборки | `scripts/build_site.py`, `tests/test_build_site.py` |
| T50 | P2 | Sitemap и ICO-запасной вариант иконки | T49 | done | agent-assisted | 2026-12-13 | `--base-url`/`SITE_BASE_URL` создаёт абсолютный `sitemap.xml` для всех 250 страниц и объявляет его в `robots.txt`; сгенерированный ICO 32×32 связан со страницами и отдаётся; HTTP 200 для robots, sitemap, ICO и SVG; 4 новых регрессии; workflow выводит адрес Pages | заметки T49 об отсутствии sitemap и 404 `/favicon.ico` | `scripts/build_site.py`, `tests/test_build_site.py`, `.github/workflows/docs-site.yml` |
| T51 | P2 | Даты lastmod в sitemap из истории git | T50 | done | agent-assisted | 2026-12-13 | каждая запись sitemap получает `<lastmod>` из последнего коммита, изменившего её Markdown-исходник, а при недоступной истории поле пропускается; `check_site.py` проверяет XML sitemap, абсолютные loc, уникальность записей и реальные ISO-даты; все 250 страниц датированы; CI выгружает полную историю; 7 новых регрессий | заметка T50 об отсутствии `lastmod` | `scripts/build_site.py`, `scripts/check_site.py`, `tests/test_build_site.py`, `tests/test_check_site.py`, `.github/workflows/docs-site.yml` |
| T52 | P2 | Сверка sitemap с опубликованными HTML-страницами | T51 | done | agent-assisted | 2026-12-13 | Офлайн-аудит отклоняет лишние и повторяющиеся адреса и сообщает о пропущенных страницах; тест учитывает префикс проекта и кодирование имён файлов | T51 проверял только структуру sitemap | `scripts/check_site.py`, `tests/test_check_site.py` |
| T53 | P2 | Ошибка при отсутствии объявленного sitemap | T52 | done | agent-assisted | 2026-12-13 | Офлайн-аудит завершается ошибкой, если `robots.txt` объявляет `sitemap.xml`, но файла нет; сборки для предпросмотра без объявления проходят | T52 завершал проверку досрочно при отсутствии sitemap | `scripts/check_site.py`, `tests/test_check_site.py` |
| T54 | P2 | Сборка SVG- и ICO-иконок из одного описания | T53 | done | agent-assisted | 2026-12-13 | SVG и ICO используют общие геометрию и цвета; тест сборки меняет описание и проверяет оба файла | Раздельные описания иконок могли расходиться | `scripts/build_site.py`, `tests/test_build_site.py` |
| T55 | P2 | Передача базового адреса Pages как аргумента | T54 | done | agent-assisted | 2026-12-13 | Шаг сборки получает адрес через переменную окружения и передаёт его одним аргументом в кавычках | Workflow подставлял адрес в текст команды оболочки | `.github/workflows/docs-site.yml` |
| T56 | P2 | Проверка базового адреса Pages до генерации файлов для роботов | T55 | done | agent-assisted | 2026-12-13 | Сборка отклоняет учётные данные, недопустимые порты, управляющие символы и другие некорректные значения; workflow определяет адрес внутри шага сборки | Неверный адрес мог попасть в файлы для роботов или результат шага | `scripts/build_site.py`, `.github/workflows/docs-site.yml` |
| T57 | P1 | Работа CLI вне исходного репозитория | T56 | done | agent-assisted | 2026-12-13 | Wheel содержит схему и шаблоны; установленный CLI работает с `work/` текущего проекта; CI проверяет wheel в отдельном каталоге | Для поиска ресурсов требовалась установка в режиме editable | `pyproject.toml`, `scripts/sdlc.py`, `.github/workflows/quality.yml` |

## Принятые решения

- **2026-12-09 — T01.** Выбрана лицензия MIT для кода и документации. Copyright holder: `vampsolja`.
- **2026-12-09 — T02.** 4 изменившихся источника проверены, baseline обновлён, advisory не потребовался.

## Блокеры

- **T06 — legal review.** Подготовка tracker не блокируется, но финальные выводы делает профильный специалист. До этого статус остаётся `pending counsel` или `not assessed`.
- **Публичный репозиторий.** История коммитов доступна всем; секреты и личные материалы в историю запрещены.
- **T23 — docs site.** Нужен доступ к PyPI (MkDocs и тема) и явное разрешение на deploy; без этого возможен только локальный статический build после установки зависимостей.
- **Публичный репозиторий (2026-12-11).** Репозиторий переведён в public владельцем; в историю нельзя добавлять секреты и личные материалы.

## Критерии готовности релиза

### v0.1.0-preview

- Все P0 закрыты или waived с владельцем и датой.
- Аудит и release notes: [release-audit-0.1.0-preview.md](release-audit-0.1.0-preview.md).
- `automate.py` PASS.
- Есть LICENSE, SECURITY, CONTRIBUTING, CHANGELOG.
- README отвечает на 5 вопросов.
- Нет секретов, локальных путей и красных проверок.
- Legal review либо закрыт, либо явно ограничивает release.

### v1.0.0

- Все P1/P2 закрыты или waived.
- CI зелёный, включая reference review, lint, типы и coverage.
- Есть runnable example и измеренный case study.
- Docs site собирается и деплоится; English summary доступен.
- JSON Schema и CLI UX готовы.
- Трендовые пробелы закрыты или явно вынесены за scope с владельцем.
- Review: self-review по чек-листу ([self-review-1.0.0](self-review-1.0.0.md)); внешнее review — рекомендация на следующий major.

## Правила выполнения задач

### Документация

- Русский язык, английские названия API и терминов сохраняются.
- Внутренние ссылки относительные; внешние адреса в Markdown не добавляются до `T07`.
- Нет меняющихся цен, рейтингов, модельных таблиц и тарифов.
- Утверждения маркируются по `docs/QUALITY.md`.
- Быстро меняющиеся страницы обновляются в `docs/MAINTENANCE.md`.
- После правок запускается `python3 scripts/check_docs.py`.

### Код

- Сохраняется стиль окружающего кода, добавляются тесты.
- Сначала узкие проверки, затем полный набор unit-тестов.
- Новые runtime-зависимости не добавляются.
- Dev-зависимости только pinned, документированные и после разрешения.
- Обновляются `--help`, README и CHANGELOG, если меняется поведение.

### CI и безопасность

- Минимальные `permissions`.
- Actions закрепляются по SHA.
- Секреты не попадают в логи и артефакты.
- Сетевые проверки выносятся в отдельный opt-in job; unit-тесты работают offline.
- Для новых actions и зависимостей нужно разрешение человека.

## Формат записи в журнал

После каждой задачи в `docs/plans/remediation-log.md` добавляется запись:

```text
## YYYY-MM-DD — Txx — done|blocked|waived

Что изменено:
- ...

Проверки:
- команда -> exit code -> ключевой вывод

Evidence:
- ...

Остаточный риск / ограничения:
- ...

Rollback:
- ...

Следующая задача:
- Tyy (не начинать в этом запуске)
```

## Следующий шаг

- `T29` закрыта: разрешение владельца получено, проведён полный прогон, созданы tag `v0.1.0-preview` и GitHub release.
- Аудит и release notes: [release-audit-0.1.0-preview.md](release-audit-0.1.0-preview.md).
- `T10`, `T23`, `T24`, `T27` и `T28` закрыты 2026-12-11; решения зафиксированы в журнале.
- `T30` закрыта: все P0/P1/P2 задачи выполнены, `v1.0.0` зарелизена (tag, GitHub release, docs site).
- `T32` закрыта: реестр источников, fingerprints и упоминания сторонних репозиториев удалены; выводы встроены в руководства, политика QUALITY сохранена.
- `T33` закрыта: порог coverage поднят до 85% (факт 89.8%), CI проверяет его на каждом прогоне.
- `T34` закрыта: английский summary добавлен в `docs/sdlc/README.md`.
- `T35` закрыта: добавлены skill `claim-freshness` и subagent `freshness-reviewer` с окном свежести 14 дней.
- Tag, GitHub release и публикация запрещены без отдельного разрешения.
