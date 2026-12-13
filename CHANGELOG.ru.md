# Changelog

Все заметные изменения проекта. Формат основан на Keep a Changelog; версии следуют SemVer.

## [Unreleased]

### Added

- Порог coverage поднят до 85% (факт 89.8%): тесты для `check_docs.py`, `secret_scan.py`, `prompt_inventory.py`, `repo_map.py`, `case_study_quality.py`, `build_site.py` и RAG-примеров.
- Английский summary в `docs/sdlc/README.md`: назначение, CLI-контракт, коды выхода и ссылки на артефакты.
- Skill `claim-freshness` и read-only subagent `freshness-reviewer`: проверка достоверности и 14-дневного окна свежести волатильных утверждений; stale блокирует release gate.
- Инструменты качества: ruff 0.17.7, pyright 1.1.410, stdlib-coverage `scripts/coverage_report.py` с настраиваемым порогом; шаги в CI.
- Статический docs site: `scripts/build_site.py` (99 страниц, nav, client-side search), workflow `docs-site.yml` с деплоем в GitHub Pages.
- Позиционирование продукта: `docs/POSITIONING.md` (методология + CLI, не SaaS).
- Self-review `v1.0.0` вместо внешнего reviewer: `docs/plans/self-review-1.0.0.md`, labels и good-first-issue issues #2 и #3.
- Все P0/P1/P2 задачи реестра закрыты; `v1.0.0` фиксирует контракт CLI и формат `task.json` schema v2.
- Переход на английский как канонический язык: вся каноническая Markdown-документация, примеры, skills и агенты на английском; полные русские переводы находятся в `docs/ru/`, `*.ru.md` и `examples/ru/`.
- Политика перевода в `docs/TRANSLATION.md`, проверка паритета `scripts/check_translations.py`, тесты и шаг CI.
- Docs site собирает английские и русские страницы с переключателем языка.

### Changed

- Сборка сайта больше не удаляет каталог результата рекурсивно. Пути исходников, внешние пути, символические ссылки, неприсвоенные генератору и изменённые результаты отклоняются; промежуточная сборка использует манифест владения с проверкой хешей и пофайловое обновление.
- Добавлены отсутствовавшие политики сайта, проверенные справочные страницы и разрешённые загрузки; исправлены пути ресурсов поиска на вложенных страницах. Сборка теперь завершается ошибкой при неработающих локальных ссылках, ресурсах и якорях; `scripts/check_site.py` также выполняет независимый аудит.
- Исправлены ссылки на главную страницу в боковой панели вложенной документации и примеров; русские страницы сохраняют язык при возврате на главную, а при неполной сборке используют английскую.
- Исправлена двуязычная навигация сайта: восстановлены пути из русской документации в английскую, включены русские корневые страницы, а переключатели без опубликованной пары скрыты.
- Генератор черновиков переводов теперь сохраняет существующие файлы и символические ссылки, пропускает русские исходные пути и не зависит от рабочего каталога запуска.
- `docs/QUALITY.md`: правила работы с первоисточниками без реестра; `docs/ecosystem/repository-patterns.md` анонимизирован без потери выводов.
- Корпус, вопросы, вывод и тесты RAG-примера переведены на английский; лексер сохраняет опциональную нормализацию русских окончаний.

### Removed

- Удалён реестр внешних источников, fingerprints, синхронизирующие скрипты и workflow; упоминания сторонних репозиториев убраны из документации, выводы сохранены.

## [1.0.0] - 2026-12-11

### Added

- Реестр ремедиации и журнал выполнения в `docs/plans/`.
- Supply chain: actions закреплены по SHA, добавлены Dependabot и CodeQL, локальный `scripts/secret_scan.py`.
- `markdownlint-cli2` с правилами в `.markdownlint-cli2.yaml`; проверка запускается локально и в CI.
- Case study покрытия quality gates с воспроизводимым скриптом и артефактом метрик.
- Офлайн RAG-пример: hybrid retrieval, rerank, access filtering, graph expansion, eval-набор и тесты без runtime-зависимостей.
- Офлайн agent/eval-пример: fake read-only tools, allowlist, трассировка, отказ и eval harness на синтетических сценариях.
- Cost harness: разбор JSONL-трасс с токенами, временем и retries без цен и валют.
- Углублено руководство по обучению: PEFT/LoRA, preference optimization и RLHF, synthetic data, distillation и speculative decoding; добавлены источники `huggingface-peft` и `huggingface-trl`.
- Углублены мультимодальные материалы: понимание и генерация, последовательности кадров, голос и real-time, privacy и происхождение.
- Добавлены материалы по A2A и computer use; источники `a2a-protocol` и `google-computer-use`.
- Добавлены материалы по небольшим моделям на устройстве и по long context/памяти; источники `ollama` и `onnxruntime` проверены.
- Добавлены материалы по наблюдаемости AI-систем и по guardrails/red team; источники `opentelemetry-genai` и `owasp-genai`.
- Добавлены материалы по spec-driven разработке и AI product UX; источники `spec-kit` и `microsoft-hax`.
- Добавлена JSON Schema `task.json` и структурная валидация в `scripts/sdlc.py`; миграция v1 проверяется тестами.
- CLI получил `init` (алиас `new`), `--json` для `init`, `status`, `learn` и `migrate`, единые коды выхода и документированный контракт.
- Добавлен RAG-пример на реальном корпусе: on-device embeddings, SQLite-векторы, BM25, entity graph и eval на документации.

### Fixed

- Packaging smoke в CI проверяет документированный код выхода `3` для открытых gates и код `1` для `check`.

## [0.1.0] - 2026-12-09

### Added

- Лицензия MIT для кода и документации.
- Инвентаризация сторонних материалов в `docs/reference/third-party.md`.
- Упаковка `pyproject.toml` и console entry point `sdlc`.
- Флаг `sdlc --version`.
- Раздел установки CLI в README.

### Changed

- Baseline reference review обновлён после проверки четырёх изменившихся источников.
