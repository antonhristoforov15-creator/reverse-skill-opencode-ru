# reverse-skill · OpenCode RU

Проектный пакет для OpenCode: русскоязычный маршрутизатор `reverse-skill` и read-only проверка цепочки Evidence → Finding → Path. Пакет дополняет [zhaoxuya520/reverse-skill](https://github.com/zhaoxuya520/reverse-skill) и не заменяет его исходники.

**[Скачать пакет](https://github.com/antonhristoforov15-creator/reverse-skill-opencode-ru/raw/refs/heads/main/reverse-skill.zip)** · [Инструкция в архиве](./reverse-skill-update.ru.md) · [Патч](./reverse-skill.patch) · [Исходная ревизия](https://github.com/zhaoxuya520/reverse-skill/tree/b972ad0e90f26d8f044828f004da22a4a585da12) · [Лицензия MIT](./LICENSE)

## Что входит

Репозиторий содержит адаптеры, исходный патч, инструменты сборки и проверки:

| Файл | Назначение |
|---|---|
| `.opencode/skills/reverse-skill-router/SKILL.md` | Выбирает один профиль reverse-skill, когда задача пересекает несколько областей. |
| `.opencode/skills/case-review/SKILL.md` | Проверяет готовый фрагмент или кейс без изменения исходных доказательств. |
| `reverse-skill.patch` | Обновляет закреплённую ревизию исходного проекта. |
| `reverse-skill-update.ru.md` | Пошаговая инструкция для переноса пакета. |
| `scripts/build_package.py` | Детерминированно собирает distribution ZIP и обновляет его SHA-256 в README. |
| `scripts/verify_package.py` | Проверяет метаданные, состав ZIP и совпадение файлов. |
| `tests/test_package.py` | Black-box регрессии для проверяющего скрипта. |

Distribution ZIP содержит два `SKILL.md`, патч, инструкцию и лицензию. README, CI, скрипты и тесты остаются в Git-репозитории, потому что проверка сравнивает ZIP с исходными файлами репозитория.

## Установка

### Только русскоязычные адаптеры

1. Скачайте `reverse-skill.zip` и распакуйте его в корень проекта. Скрытая папка `.opencode/` должна сохраниться.
2. Откройте этот корень в OpenCode. Для разбора готового текста достаточно адаптеров; исходники reverse-skill не требуются.
3. Вызовите нужный профиль, например `@reverse-skill-router` или `@case-review`.

### Адаптеры вместе с исходниками reverse-skill

Команды ниже выполняются из родительского каталога. Патч рассчитан на ревизию `b972ad0e90f26d8f044828f004da22a4a585da12`.

```powershell
git clone https://github.com/zhaoxuya520/reverse-skill.git reverse-skill
git -C reverse-skill checkout --detach b972ad0e90f26d8f044828f004da22a4a585da12
git -C reverse-skill apply --check ..\reverse-skill.patch
git -C reverse-skill apply ..\reverse-skill.patch
```

Применяйте последнюю команду только после успешного `apply --check`. Не накладывайте патч на рабочую копию с незаписанными изменениями.

Подробная инструкция с проверкой версии находится в [reverse-skill-update.ru.md](./reverse-skill-update.ru.md). Правила поиска и приоритета скиллов описаны в [документации OpenCode](https://opencode.ai/docs/skills/).

## Примеры

### Выбор модуля

> `@reverse-skill-router` Какой модуль выбрать, чтобы составить отчёт из готовых заметок IDA об APK? Сам файл не открывай.

Ожидаемый результат — `docs-generator`: исходные заметки уже есть, нужна редактура. Запуск анализатора для этого запроса не нужен.

### Проверка доказательств

> `@case-review` E-002 исправляет E-001. У F-003 указан статус validated и единственная ссылка E-001. Можно считать вывод подтверждённым? Даны только эти строки.

Нет. Основание F-003 устарело; для нового вердикта нужно прочитать E-002. Проверка отрывка должна явно отметить `finding.superseded_evidence`, а не превращать структурный `PASS` в доказательство истинности вывода.

## Что проверяет патч

- Русские формулировки для подготовки документа, построения диаграммы и проверки источников.
- Циклы в истории исправлений, дубли полей, ссылки на отсутствующие записи и выводы, оставшиеся только на заменённых источниках.
- Разницу между исправлением наблюдения (`supersedes: E-001`) и объединением записей в вывод (`superseded by F-001`). Цитаты из логов с отступом не считаются метаданными.

Структурная проверка не доказывает независимость источников и истинность вывода. Для хешей нужны локальные файлы и зафиксированные контрольные суммы.

## Проверка пакета

Команды ниже запускаются из Git-клона этого репозитория, а не из распакованного distribution ZIP:

```powershell
python -B scripts/verify_package.py
```

Команда проверяет frontmatter обоих скиллов, ссылки и хеш архива в README, точный состав ZIP и байтовое совпадение файлов с исходниками. Если рядом есть чистая копия upstream, дополнительно проверьте применимость патча:

```powershell
python -B scripts/verify_package.py --source C:\path\to\reverse-skill
```

После изменения содержимого архива пересоберите его и снова запустите проверку:

```powershell
python -B scripts/build_package.py
python -B scripts/verify_package.py
python -B -m unittest discover -s tests -v
```

SHA-256 текущего `reverse-skill.zip`: `d06ac2829d9ea4fbe8c1ff2e97e8e0116b950bcdae72bd51d5b21411116e02f3`.

## Происхождение и обратная связь

Исходный проект — [reverse-skill](https://github.com/zhaoxuya520/reverse-skill), © 2026 zhaoxuya520, [MIT](./LICENSE). Этот репозиторий распространяет адаптеры и обновление, а не полную копию исходного пакета. Внешние инструменты, образцы и исполняемые файлы в архив не входят.

Для вопросов используйте [Issues](https://github.com/antonhristoforov15-creator/reverse-skill-opencode-ru/issues). [Как сообщить о проблеме](./SECURITY.md).
