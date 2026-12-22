# reverse-skill для OpenCode

Два русскоязычных навыка для работы с техническими заметками и отчётами. [reverse-skill-router](.opencode/skills/reverse-skill-router/SKILL.md) выбирает модуль по задаче. [case-review](.opencode/skills/case-review/SKILL.md) сверяет выводы с источниками, находит устаревшие ссылки и проверяет контрольные суммы файлов.

**[Скачать reverse-skill.zip](https://raw.githubusercontent.com/hristoforzxc/reverse-skill-opencode-ru/main/reverse-skill.zip)** · [Инструкция](reverse-skill-update.ru.md) · [Учебный кейс](.opencode/skills/case-review/example/scope.md)

## Быстрый старт

Распакуйте ZIP в отдельную папку. Скопируйте из неё `.opencode/skills/case-review/` и `.opencode/skills/reverse-skill-router/` в `.opencode/skills/` своего проекта. Откройте корень проекта в OpenCode. Для работы с текстом этого достаточно. Проверка файлов требует Python 3.9+ без дополнительных пакетов.

Попробуйте в чате:

> @reverse-skill-router Какой модуль выбрать, чтобы оформить отчёт из готовых заметок IDA об APK? Сам файл не открывай.

**`docs-generator`**: нужно оформить уже собранные факты. Упоминания IDA и APK описывают источник заметок.

> @case-review F-003 ссылается только на E-001. В E-002 указано `supersedes: E-001`. Достаточно ли этого для статуса `validated`?

**Нет.** E-002 заменила единственный источник F-003. Нужен текст E-002: исправление могло изменить смысл наблюдения.

## Что показывает учебный кейс

В [журнале запуска](.opencode/skills/case-review/example/evidence/startup.txt) есть строка `version=1.4.2`. В [отчёте](.opencode/skills/case-review/example/report/version.md) сказано больше: запущен **официальный** выпуск. В E-001 записан SHA-256 журнала. Он позволяет проверить, изменился ли журнал, но установить происхождение программы по нему нельзя.

Из корня проекта или распакованного архива выполните:

```sh
python -I -B -X utf8 .opencode/skills/case-review/scripts/review_case.py ".opencode/skills/case-review/example" --strict --verify-hashes --format json
```

Скрипт вернёт `PASS` и код 0: ссылки верны, хеш совпал. Вывод F-001 останется `candidate`. Чтобы подтвердить его, нужен сам файл программы и контрольная сумма от поставщика.

## Состав пакета

В ZIP входят оба навыка, [скрипт проверки](.opencode/skills/case-review/scripts/review_case.py), учебный кейс, [инструкция](reverse-skill-update.ru.md), [патч](reverse-skill.patch) и [лицензия MIT](LICENSE). Скрипт взят из [reverse-skill на ревизии b972ad0](https://github.com/zhaoxuya520/reverse-skill/tree/b972ad0e90f26d8f044828f004da22a4a585da12) после применения патча. CI сверяет эти файлы побайтно.

Отдельный клон нужен только для работы с другими модулями или самим патчем. Патч добавляет русские запросы для выбора модуля и проверку исправлений, циклов и устаревших ссылок в отчётах.

SHA-256 текущего `reverse-skill.zip`: `c8ea7d4ca79a0152d11e3a7016c0da0f99aa7c6197be891aed9f15ba29571718`.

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

[Как OpenCode выбирает навыки](https://opencode.ai/docs/skills/) · [Сообщить об ошибке](https://github.com/hristoforzxc/reverse-skill-opencode-ru/issues) · [Что приложить к сообщению](SECURITY.md)
