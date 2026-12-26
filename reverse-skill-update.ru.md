# Установка reverse-skill в OpenCode

<p align="center">
  <img src="../docs/package-architecture.svg" alt="Структура пакета" width="720"/>
</p>

Русскоязычные адаптеры reverse-skill: `reverse-skill-router` (выбор модуля) и `case-review` (проверка Evidence → Finding → Path графа). Оба работают офлайн, без анализаторов и создания каталогов.

## Установка в проект

Распакуйте архив в отдельную папку. Для первого запуска можно открыть её в OpenCode. Чтобы установить навыки в существующий проект, перенесите обе папки из `.opencode/skills/` в такой же каталог проекта. Копируйте их целиком, включая скрытые файлы. Должна получиться такая структура:

```text
.opencode/skills/
├── case-review/
│   ├── .gitattributes
│   ├── SKILL.md
│   ├── example/
│   └── scripts/review_case.py
└── reverse-skill-router/
    └── SKILL.md
```

## Проверка установки

```powershell
# Офлайн-проверка кейса (требует Python 3.9+)
python -I -B -X utf8 .opencode/skills/case-review/scripts/review_case.py ".opencode/skills/case-review/example" --strict --verify-hashes --format json
```

Ожидайте `PASS`, код 0. В [наблюдении E-001](.opencode/skills/case-review/example/evidence/E-001.md) записана сумма журнала. Она не подтверждает происхождение сборки, поэтому [F-001](.opencode/skills/case-review/example/report/version.md) остаётся `candidate`.

## Примеры запросов

**Выбор модуля:**

> @reverse-skill-router Нужна только схема вызовов по готовым заметкам из Ghidra. Какой модуль выбрать?

Ожидается `diagram-generator`: нужен рисунок, факты уже собраны.

**Проверка выводов:**

> @case-review Есть журнал запуска и скриншот того же журнала. Это два независимых источника?

Оба материала показывают одно наблюдение. Для такого разбора не нужны скрипты и отдельный клон.

> @case-review Проверь каталог `.opencode/skills/case-review/example` в строгом режиме, сверь хеши и объясни, достаточно ли оснований для F-001.

Скрипт проверит Evidence → Finding → Path граф, хеши артефактов и выдаст вердикт.

## Если OpenCode подхватил другую версию

Проверьте расположение `SKILL.md` и имя его папки. В OpenCode 2 идентификатор задаёт путь. Проектные навыки имеют приоритет над глобальными, но явная настройка `skills` может переопределить их. Подробнее в [документации OpenCode](https://opencode.ai/docs/skills/).

## Проверка каталога без сети

Нужен Python 3.9+ со стандартной библиотекой. В Linux и macOS команда может называться `python3`. Из каталога с `.opencode/` выполните:

```sh
python -I -B -X utf8 .opencode/skills/case-review/scripts/review_case.py "<путь/к/case>" --strict --verify-hashes --format json
```

Для своего отчёта замените `<путь/к/case>` на каталог, в котором лежат `scope.md`, `workitems.md`, `timeline.md`, `evidence/` и `report/`.

Без `--format json` скрипт выводит Markdown. Без `--verify-hashes` он проверяет структуру и формат контрольных сумм, но не сверяет байты файлов. При `content_hash: n/a` он пропустит файл даже с флагом.

### Если результат другой

| Что произошло | Что проверить |
|---|---|
| `WARN`, код 0 | Посмотрите `issues`. Без `--strict` предупреждения не меняют код выхода. С `--strict` они дают `FAIL` и код 1. |
| `artifact.hash_mismatch` | Сравните исходный файл с копией. Даже замена LF на CRLF меняет SHA-256. Сохраните исходную запись с эталонной суммой. |
| `finding.superseded_evidence` | Все ссылки подтверждённого вывода ведут к устаревшим записям. Сверьте вывод с содержимым исправлений. |

## Проверка патча

Этот шаг нужен только для сверки с исходным [reverse-skill](https://github.com/zhaoxuya520/reverse-skill). Скрипт в архиве уже содержит исправления.

```sh
git clone --filter=blob:none --no-checkout https://github.com/zhaoxuya520/reverse-skill.git reverse-skill
git -C reverse-skill sparse-checkout set --cone skills/case-review skills/config skills/ops skills/tests
git -C reverse-skill checkout --detach b972ad0e90f26d8f044828f004da22a4a585da12
git -C reverse-skill status --short
git -C reverse-skill apply --check ../reverse-skill.patch
```

Если `status --short` ничего не вывел и `apply --check` вернул код 0, патч можно применить один раз:

```sh
git -C reverse-skill apply ../reverse-skill.patch
```

При `patch does not apply` сверьте `git -C reverse-skill rev-parse HEAD` с ревизией выше. Команда `git -C reverse-skill apply --reverse --check ../reverse-skill.patch` проверит без записи, можно ли снять уже наложенный патч.
