# AI SDLC Control Plane

Локальная [интеграция MCP](mcp.md) предоставляет узкие инструменты поверх общего ядра.
[Проверки совместимости](conformance.md) описывают проверенное поведение и оставшиеся различия.

Операционный контур для управления полным циклом разработки с помощью ИИ. Это не курс и не каталог ссылок: продукт задаёт артефакты, роли, gates и проверки, которые делают обход verification, security, privacy, legal и human oversight видимым и требуют evidence.

## English summary

AI SDLC Control Plane is an operating model and a local CLI for keeping AI-assisted software delivery auditable. It defines task artifacts, roles, gates and the evidence each gate requires, so skipped verification, security, privacy, legal and human-oversight checks stay visible.

- Start with `sdlc init <task-id>` (`new` is an alias); it creates `work/<task-id>/` from templates.
- `check` validates artifacts and gates, `status` shows one task, `evidence` records test/review records, `gate` records an explicit owner decision, `learn` records a lesson, `migrate` upgrades schema v1 to v2.
- Exit codes: `0` success, `1` validation or operational error, `2` usage error, `3` open gates for `status`.
- Read the [lifecycle](lifecycle.md), [AI weaknesses and controls](weaknesses.md), [roles](roles.md), [templates](templates/README.md) and [`task.schema.json`](../../sdlc/task.schema.json).
- Validation is structural: it does not authenticate approvers, prove evidence or sandbox execution, and it does not replace legal, security or domain review.

## Зачем это нужно

ИИ ускоряет генерацию, но систематически ошибается в планировании, проверке, безопасности и оценке собственного результата. Продукт снижает риски этих слабостей не обещаниями, а обязательными артефактами и evidence. Карта контролей находится в [слабостях ИИ](weaknesses.md), полный процесс — в [жизненном цикле](lifecycle.md).

## Быстрый старт

Создайте рабочее пространство задачи:

```bash
sdlc init demo-task --title "Проверка входного значения" --owner "team-or-person"
```

Команда создаёт `work/demo-task/` с `task.json` и шаблонами артефактов. `new` остаётся совместимым псевдонимом. Каталог `work/` не коммитится. Для отдельного примера в репозитории можно указать `--output examples/demo-task`; существующий `examples/sdlc-demo` уже заполнен и не пересоздаётся.

Проверьте состояние:

```bash
sdlc status work/demo-task
```

`status` показывает gates и возвращает `0`, если всё закрыто, `3` при открытых gates и `1` при структурной ошибке. После заполнения артефактов и закрытия gates запустите:

```bash
sdlc check work/demo-task
```

`check` проверяет обязательные поля `task.json`, наличие артефактов, обязательные разделы и закрытие gates; открытые gates дают exit 1. `check --all` в исходном режиме проверяет `examples` и `work`, в установленном режиме — только `work` (каталоги из `--root` заменяют их). Проверка структурная: содержательность evidence оценивает человек или отдельный reviewer.

## CLI-контракт

| Команда | Назначение | JSON |
|---|---|---|
| `init <id>` (`new`) | Создать workspace из шаблонов | `--json`: `path`, `schema_version`, `files`, `next` |
| `check [path\|--all]` | Проверить артефакты и gates | `--json`: массив отчётов |
| `status <path>` | Показать gates одной задачи | `--json`: объект с теми же полями, что элемент `check` |
| `evidence test` / `evidence review` | Сохранить результат тестов или отчёт независимого review | Одна JSON-запись на вызов |
| `gate <path> <gate>` | Записать явное решение владельца по одному gate; `--by-quorum` отказывает, пока кворум ревьюеров не прошёл для HEAD (кворум — `autonomy.quorum` в `task.json`, по умолчанию 3) | `--json`: `path`, `gate`, `status`, `updated_at` |
| `learn <path>` | Создать learning record | `--json`: `path`, `task`, `created` |
| `migrate <path>` | Перевести schema v1 в v2 | `--json`: `path`, `schema_version`, `migrated`, `autonomy_created`, `release_blocked` |

Коды выхода: `0` — успех; `1` — ошибка валидации или выполнения; `2` — ошибка использования (например, не передан путь); `3` — открытые gates у `status`. При `--json` в stdout выводится только JSON-документ, диагностика остаётся в stderr. Поля `path` и `files` содержат путь в том виде, в котором он передан или построен, и пригодны для автоматизации.

Создание задачи использует исключительное создание файлов и отклоняет коллизии, включая символические ссылки. При ошибке удаляются только полностью записанные файлы, идентичность и байты которых всё ещё соответствуют текущему вызову; новый каталог задачи удаляется только пустым. Ранее существовавшие каталоги, `.DS_Store`, посторонние добавления, изменённые или заменённые файлы и неопределённые частичные записи сохраняются. Перед повтором проверьте оставшееся частичное рабочее пространство; это не защита от враждебного одновременного изменения файловой системы.

`sdlc agents --target <project>` публикует каждый новый файл инструкций без замены существующего пути.
Для этого файловая система проекта должна поддерживать жёсткие ссылки (в том числе на Windows и macOS);
если они недоступны, установка завершается ошибкой, а не небезопасной перезаписью. Принудительная замена
атомарна для каждого файла, но не является транзакцией для всех инструкций. Перед повтором проверьте
частичную установку. Это не песочница от враждебной параллельной подмены родительских каталогов.

## Что входит

- [Жизненный цикл](lifecycle.md) — этапы, entry/exit criteria, артефакты и gates.
- [Слабости ИИ и контроли](weaknesses.md) — какие риски снижает продукт и какое evidence требует.
- [Роли и skills](roles.md) — кто принимает решение и какие процедуры использует.
- [Адаптеры harness и стартовые профили](adapters.md) — два уровня адаптеров, протокол управляемых адаптеров, схема профиля `command` и стартовые одно-shot профили для headless harness.
- [Измерение gates](gate-measurement.md) — воспроизводимый протокол до/после по времени, дефектам и стоимости ресурсов на реальной задаче.
- [Шаблоны](templates/README.md) — task contract, context pack, design, system card, autonomy plan, risk register, eval plan, release checklist, decision log и optional task/review/learning/incident records.
- [`task.schema.json`](../../sdlc/task.schema.json) — JSON Schema для `task.json`; структурная проверка выполняется CLI `sdlc`.
- [Пример](../../../examples/ru/sdlc-demo/README.md) — синтетическая задача с pass и waived gates, показывающая границу evidence.
- `sdlc` — создание workspace, status, проверка gates, запись evidence и решений по gates, миграция schema и learning record.
- `scripts/gate_measurement.py` — офлайн-проверка и агрегация парных записей baseline/gated для [измерения gates](gate-measurement.md).

## Модель задачи

Каждая задача — отдельный каталог:

```text
work/<task-id>/
├── task.json
├── task-contract.md
├── context-pack.md
├── design.md
├── system-card.md
├── autonomy-plan.md
├── risk-register.md
├── eval-plan.md
├── release-checklist.md
└── decision-log.md
```

`task.json` хранит идентификатор, владельца, риск, уровень автономности, budgets и статусы gates. Его структура описана в [`task.schema.json`](../../sdlc/task.schema.json) (JSON Schema 2020-12): `sdlc check` проверяет типы, обязательные поля, enum-значения, диапазоны и запрет лишних свойств, а затем применяет семантические правила, которые схема не выражает (подсказки evidence, порядок release gates, approval для high risk). `autonomy-plan.md` задаёт разрешённые действия, scope, approvals, stop conditions и kill switch. CLI проверяет структуру policy и наличие approver/evidence перед high-risk release, но не аутентифицирует approver, не проверяет достоверность evidence, не создаёт sandbox и не enforce-ит runtime tools/budgets. Reviewer должен проверить approval через доверенный канал, а runtime — исполнять policy. Для schema v1 доступна команда `sdlc migrate <task-dir>`; default — `approve` (для high risk — `suggest`). `learning-record.md` создаётся командой `learn`; `incident-report.md` добавляется при инциденте.

Миграция сохраняет существующий `autonomy-plan.md`. Если план появился после того, как миграция решила
создать отсутствующий файл, его публикация завершается ошибкой до замены legacy manifest; проверьте план и повторите миграцию. Публикация отсутствующего плана
требует поддержки жёстких ссылок файловой системой. Миграция не является атомарной транзакцией для двух файлов.

## Автоматизация

Сводный отчёт по документации, gates, источникам, тестам и repo map собирается командой `python3 scripts/automate.py --write reports/status.md`; CI делает это еженедельно. Человек разбирает `Human review queue` и принимает решения. Подробности: [автоматизация проекта](../automation.md).

### Запись evidence

Используйте один идентификатор ревизии для протестированного и проверенного кода. В примере используется чистый checkout: `HEAD` не идентифицирует незакоммиченные изменения. Если проверяется рабочий diff, используйте идентификатор точного снимка. Запустите тестовую команду из каталога проекта, затем передайте отчёт независимого reviewer в задачу:

```bash
revision=$(git rev-parse HEAD)
sdlc evidence test --label unit --revision "$revision" work/demo-task -- python3 -m unittest discover -s tests
sdlc evidence review work/demo-task --reviewer independent-reviewer --revision "$revision" < review.md
```

Тестовая команда запускается напрямую с переданными аргументами и сохраняет обычные потоки вывода. SDLC записывает код выхода и возвращает его после сохранения записи. Аргументы сохраняются, вывод теста не сохраняется. Отчёт review поступает со стандартного ввода (до 65 536 символов); reviewer и ревизию указывает вызывающая сторона.

Каждый вызов создаёт отдельный файл `test-evidence-*.json` или `review-evidence-*.json` в каталоге задачи.
Запись теста сохраняет аргументы команды; не передавайте в них секреты. Ссылайтесь на записи в `eval-plan.md` или `risk-register.md`. Владелец задачи оценивает evidence и обновляет решения по gates в `task.json`. Запись evidence не аутентифицирует reviewer и не меняет статусы gates.

### Запись решения по gate

Владелец записывает каждое решение явно; CLI не выводит и не одобряет gate сам. Например:

```bash
sdlc gate work/demo-task intake --status pass --owner demo-owner --evidence "task-contract.md: criteria"
sdlc gate work/demo-task implementation --status waived --owner demo-owner \
  --evidence "decision-log.md: diff/commit" --reason "Demonstration task"
```

`--status` принимает `pending`, `pass`, `fail` или `waived`. Для `pass` и `waived` нужны непустые `--owner` и `--evidence`; для `waived` также нужен `--reason`. Команда проверяет получившуюся задачу по schema и правилам gates перед атомарной заменой `task.json`, обновляет `updated_at` и отказывается менять задачи с существующими ошибками валидации. Конкурентные вызовы `gate` сериализуются кратковременным каталогом `.gate.lock` и ждут до пяти секунд; если предыдущий процесс завершился аварийно, удалите этот каталог вручную. Команда не аутентифицирует владельца, не изменяет `decision-log.md` и другие артефакты и не запускает тесты. Для машиночитаемого вывода используйте `--json`. Для release gate по-прежнему нужны предыдущие gates, а для high risk — записанное evidence об одобрении человеком.

### Лимит вызовов инструментов OpenCode

Плагин OpenCode читает `autonomy.max_tool_calls` перед запуском `sdlc_status` или `sdlc_check`. Оба инструмента делят лимит для одной задачи и сессии OpenCode в работающем экземпляре плагина. Сначала проверяются разрешения. Вызов резервирует слот до запуска CLI, включая вызовы, в которых CLI затем завершится ошибкой. Для задач schema v1 без раздела autonomy используется совместимый лимит 40 вызовов.

Счётчик хранится в памяти и начинается заново в новой сессии или после перезагрузки плагина. Создание новых задач, прямой запуск CLI и другие инструменты OpenCode в этот счётчик не входят. Решения по gates через `sdlc gate` доступны только из CLI и не предоставляются плагином. Лимит не заменяет права файловой системы OpenCode и не проверяет остальные настройки автономности.

## Самообучение

Если сработал триггер из [самообучения агентов](../agent-engineering/self-learning.md), создайте запись обучения:

```bash
sdlc learn work/demo-task
```

Для поиска записей по теме используйте `sdlc learning-search work "retrieval" --verify`.
Команда возвращает пути и указанные в записях статус и срок пересмотра; это не
подтверждение достоверности или одобрения. Ошибки чтения возвращают код 1.

Для исследования технологии создайте запись командой
`sdlc technology init work/demo-task "retrieval"` и проверьте её через
`sdlc technology check work/demo-task`. Успешная проверка не подтверждает факты
и не заменяет ревью. После неё `sdlc technology propose work/demo-task` создаёт
черновик записи обучения, не заменяя существующую. Порядок и ограничения описаны в
[руководстве по самообучению](../agent-engineering/self-learning.md#исследование-технологии).

Явный вызов `sdlc technology probe` сравнивает разрешённый HTTPS-источник с
базовым отпечатком. Он не сохраняет и не проверяет содержание источника;
сетевые ограничения описаны в том же руководстве.
Явный `sdlc technology inspect` возвращает ограниченный недоверенный текстовый
фрагмент для исследования, не проверяя источник и не изменяя инструкции проекта.

Заполните trigger, evidence, lesson, target, scope/expiry и verification. Правило становится частью проекта только после human review, особенно для `AGENTS.md` и skills; эффект измеряется после активации. Одна запись на задачу; `--force` заменяет её, поэтому сохраните предыдущую версию.

## Сценарий с агентом

1. Агент применяет [sdlc-intake](../opencode/skills/sdlc-intake/SKILL.md) и заполняет task contract.
2. Вы создаёте workspace через `new` или вручную и подтверждаете границы и риск.
3. Агент вносит минимальный diff и обновляет decision log.
4. Агент применяет [sdlc-verify](../opencode/skills/sdlc-verify/SKILL.md) и заполняет eval plan только реальным evidence.
5. Перед release агент или человек применяет [sdlc-release](../opencode/skills/sdlc-release/SKILL.md).
6. Для независимой проверки используйте read-only [sdlc-release-reviewer](../opencode/agents/sdlc-release-reviewer.md).

Агент не получает право отмечать gate `pass` без evidence. Если evidence нет, правильный результат — `pending` или `fail`.

## Gates

| Gate | Когда pass | Минимум evidence |
|---|---|---|
| intake | Задача, пользователи, критерии и non-goals зафиксированы | task-contract |
| design | Решение, альтернативы, риски и rollback описаны | design, system card |
| plan | План, stop conditions и владельцы определены | task-contract |
| implementation | Изменение ограничено и воспроизводимо | decision-log.md с diff/commit |
| verification | Критерии проверены тестами или eval | eval-plan |
| review | Риски, security и privacy проверены независимо | risk-register, review notes |
| release | Rollback, мониторинг и владелец готовы | release-checklist |

Gate со статусом `pass` требует непустые `owner` и `evidence`, а evidence должен ссылаться на ожидаемый артефакт; для implementation evidence — `decision-log.md` с diff/commit внутри. `waived` дополнительно требует причину. Release не может быть `pass`, пока предыдущие gates не `pass` или `waived`. Соответствие evidence таблице проверяется структурно; его достаточность оценивает человек.

## Правила

- Не отмечайте gate `pass`, если evidence не воспроизводится.
- Не заменяйте eval, security review и legal review ссылкой на этот документ.
- Не используйте автоматическое обновление источников как подтверждение содержания.
- Не публикуйте секреты, персональные данные и локальные пути в артефактах.
- Высокорисковые решения требуют human approval и профильного review.

## Ограничения

Продукт помогает организовать работу и сделать пробелы видимыми. Он не гарантирует корректность модели, не заменяет юридическое заключение, аудит безопасности и предметную экспертизу. Проверки не исполняют код из workspace и отклоняют symlink-артефакты; они не подтверждают безопасность содержимого. Запись evidence или решения по gate не аутентифицирует reviewer или владельца. Если evidence отсутствует, правильный статус — `pending` или `fail`, а не `pass`.
