# reverse-skill для OpenCode

<p align="center">
  <img src="docs/package-architecture.svg" alt="Структура пакета" width="720"/>
</p>

Русскоязычные адаптеры reverse-skill для OpenCode с офлайн-проверкой Evidence-графа и версионированным патчем против `zhaoxuya520/reverse-skill@b972ad0`.

**[Скачать reverse-skill.zip](https://raw.githubusercontent.com/hristoforzxc/reverse-skill-opencode-ru/main/reverse-skill.zip)** · [Инструкция по установке](reverse-skill-update.ru.md) · [Учебный кейс](.opencode/skills/case-review/example/scope.md) · [Сообщить об ошибке](SECURITY.md)

## Что внутри

<p align="center">
  <img src="docs/evidence-graph.svg" alt="Evidence → Finding → Path traceability graph" width="720"/>
</p>

Два навыка и инструменты для офлайн-верификации отчётов:

- **`reverse-skill-router`** — выбирает один модуль reverse-skill по цели запроса. Ответ: модуль + решающий признак. Не запускает анализаторы, не создаёт каталоги.
- **`case-review`** — проверяет Evidence → Finding → Path граф без изменения файлов кейса: исправления записей, циклы supersession, устаревшие ссылки в `validated` выводах, SHA-256 артефактов.
- **`review_case.py`** — CLI-валидатор (`--strict`, `--verify-hashes`, `--format json|markdown`).
- **`build_package.py` / `verify_package.py`** — сборка ZIP без сжатия (ZIP_STORED), верификация ссылок и SKILL.md фронтматтера, rebuilable reproducibility.
- **Патч `reverse-skill.patch`** — русские запросы в `reverse-skill-router` + проверка `finding.superseded_evidence` в `case-review`. Закреплён за ревизией `b972ad0e90f26d8f044828f004da22a4a585da12`.

## Быстрый старт

### 1. Установка навыков

Распакуйте `reverse-skill.zip` в отдельную папку. Скопируйте из неё `.opencode/skills/case-review/` и `.opencode/skills/reverse-skill-router/` в `.opencode/skills/` своего проекта. Откройте корень проекта в OpenCode.

Для работы с текстом этого достаточно. Проверка файлов требует Python 3.9+ без дополнительных пакетов.

### 2. Попробуйте в чате

> @reverse-skill-router Какой модуль выбрать, чтобы оформить отчёт из готовых заметок IDA об APK? Сам файл не открывай.

**`docs-generator`**: нужно оформить уже собранные факты. Упоминания IDA и APK описывают источник заметок.

> @case-review F-003 ссылается только на E-001. В E-002 указано `supersedes: E-001`. Достаточно ли этого для статуса `validated`?

**Нет.** E-002 заменила единственный источник F-003. Нужен текст E-002: исправление могло изменить смысл наблюдения.

## Что показывает учебный кейс

<p align="center">
  <img src="docs/supersession-chain.svg" alt="Цепочка исправлений Evidence" width="720"/>
</p>

В [журнале запуска](.opencode/skills/case-review/example/evidence/startup.txt) есть строка `version=1.4.2`. В [отчёте](.opencode/skills/case-review/example/report/version.md) сказано больше: запущен **официальный** выпуск. В E-001 записан SHA-256 журнала. Он позволяет проверить, изменился ли журнал, но установить происхождение программы по нему нельзя.

## Состав пакета

В ZIP входят оба навыка, скрипт проверки, учебный кейс, инструкция, патч и лицензия MIT. Скрипт взят из [reverse-skill на ревизии b972ad0](https://github.com/zhaoxuya520/reverse-skill/tree/b972ad0e90f26d8f044828f004da22a4a585da12) после применения патча. CI сверяет эти файлы побайтно.

Отдельный клон нужен только для работы с другими модулями или самим патчем. Патч добавляет русские запросы для выбора модуля и проверку исправлений, циклов и устаревших ссылок в отчётах.

SHA-256 текущего `reverse-skill.zip`: `f4a438f6bccd11dfadd5dad4e9289578eae7ceaddfb26019c5dfd4527f735344`.

## Проверка и сборка из Git

Из корня клона `reverse-skill-opencode-ru` выполните команды ниже. Скрипты сборки и тесты есть только в Git.

```sh
python -B scripts/verify_package.py
python -B -m unittest discover -s tests -v
```

После правок выполните `python -B scripts/build_package.py`, затем повторите проверку и тесты. Сборщик сверяет локальные ссылки и заголовки навыков, обновляет ZIP и SHA-256 в README. Файлы хранятся без сжатия, поэтому результат не зависит от версии zlib.

Для проверки патча укажите [корень чистого клона](reverse-skill-update.ru.md#проверка-патча) до применения патча:

```sh
python -B scripts/verify_package.py --source reverse-skill
```

Для интеграционного теста укажите тот же каталог в `REVERSE_SKILL_UPSTREAM`. Без него тест ищет `reverse-skill` или `reverse-skill-upstream` рядом с клоном адаптеров и пропускается, если нужной ревизии нет.

## Что проверяет case-review

| Проверка | Код ошибки | Что значит |
|---|---|---|
| Ссылка на устаревшее Evidence | `finding.superseded_evidence` | Все источники `validated` вывода заменены |
| Цикл исправлений | `evidence.supersession_cycle` | E-A → E-B → E-A |
| Недоступный артефакт | `artifact.missing` | `artifact_path` не найден |
| Хеш не совпал | `artifact.hash_mismatch` | `content_hash` ≠ SHA-256 файла |
| Ссылка вне пакета | `link outside the repository` | Markdown-ссылка ведёт за пределы репо |

## Troubleshooting

| Симптом | Причина | Исправление |
|---|---|---|
| `finding.superseded_evidence` | Все источники вывода заменены | Сверить вывод с текстом исправлений |
| `artifact.hash_mismatch` | LF/CRLF, пробел, BOM | Сохранить исходный файл, записать его хеш |
| `WARN`, код 0 (без `--strict`) | Только предупреждения | Добавить `--strict` для CI |
| `patch does not apply` | HEAD ≠ b972ad0e | `git rev-parse HEAD` → сверьте ревизию |
| Другая версия навыка | Неверный путь `.opencode/skills/` | Проверьт�� `name:` в `SKILL.md` |

## CI

Секреты не нужны. Pipeline запускается на `ubuntu-24.04` (Python 3.9) и `windows-latest` (Python 3.14):

1. `python -B scripts/verify_package.py` — файлы, ссылки, ZIP, SHA-256.
2. `python -B -m unittest discover -s tests -v` — регрессия + интеграция с upstream.
3. `python -B scripts/build_package.py && git diff --exit-code` — reproducible build: пересборка даёт те же байты.

## Лицензия

MIT — см. [LICENSE](LICENSE). Автор патча: [hristoforzxc](https://github.com/hristoforzxc). Исходный reverse-skill: [zhaoxuya520/reverse-skill](https://github.com/zhaoxuya520/reverse-skill).

[Как OpenCode выбирает навыки](https://opencode.ai/docs/skills/) · [Сообщить об ошибке](https://github.com/hristoforzxc/reverse-skill-opencode-ru/issues) · [Что приложить к сообщению](SECURITY.md)
