# reverse-skill · OpenCode RU

Два русскоязычных адаптера OpenCode и патч для [zhaoxuya520/reverse-skill](https://github.com/zhaoxuya520/reverse-skill). Это независимое дополнение к проекту. Оно помогает выбрать модуль, проверить выводы по исходным записям и отделить данные одной сборки от другой.

**[Скачать обновление](https://github.com/antonhristoforov15-creator/reverse-skill-opencode-ru/raw/refs/heads/main/reverse-skill.zip)** · [Патч](./reverse-skill.patch) · [Исходная ревизия](https://github.com/zhaoxuya520/reverse-skill/tree/b972ad0e90f26d8f044828f004da22a4a585da12) · [Лицензия MIT](./LICENSE)

## Установка

1. Создайте пустую папку проекта. Распакуйте в неё `reverse-skill.zip`, сохранив скрытую папку `.opencode/`. Архив содержит оба `SKILL.md`, патч, инструкцию и лицензию. Для разбора текстовых фрагментов достаточно адаптеров.
2. Для полной версии с проверкой каталога кейса получите исходники в подкаталог `reverse-skill` и примените патч. Команды выполняются из папки проекта. Нужен Git.

   ```powershell
   git clone https://github.com/zhaoxuya520/reverse-skill.git reverse-skill
   git -C reverse-skill checkout --detach b972ad0e90f26d8f044828f004da22a4a585da12
   git -C reverse-skill apply --check ../reverse-skill.patch
   git -C reverse-skill apply ../reverse-skill.patch
   ```

   Выполняйте последнюю команду только после успешной проверки. Если уже есть изменённая копия исходников, используйте отдельную папку.
3. Откройте в OpenCode папку, где лежат `.opencode/` и `reverse-skill/`. Адаптеры действуют в пределах проекта. [Как OpenCode выбирает версию скилла](https://opencode.ai/docs/skills/).

## Примеры

**Выбор модуля**

> @reverse-skill-router Какой модуль выбрать, чтобы составить отчёт из готовых заметок IDA об APK? Сам файл не открывай.

Ожидаемый модуль — `docs-generator`: исходные заметки уже есть, нужна редактура.

**Проверка доказательств**

> @case-review E-002 исправляет E-001. У F-003 указан статус validated и единственная ссылка E-001. Можно считать вывод подтверждённым? Даны только эти строки.

Основание F-003 устарело. Чтобы оценить вывод заново, нужно прочитать E-002. Обновлённый валидатор отмечает такой случай кодом `finding.superseded_evidence`.

## Что проверяет патч

- Русские запросы на подготовку документа, построение диаграммы и проверку источников.
- Циклы в истории исправлений, дубли полей, ссылки на отсутствующие записи и подтверждённые выводы, у которых остались только заменённые источники.
- Отличие исправления наблюдения (`supersedes: E-001`) от объединения записей в вывод (`superseded by F-001`). Цитаты из логов с отступом не считаются метаданными.

Проверка структуры не доказывает, что источники независимы или что вывод верен. Для проверки хешей нужны локальные файлы и записанные контрольные суммы.

## Воспроизведение проверок

Из подкаталога `reverse-skill/` после применения патча. Требуется Python 3.9+; для второй команды — Windows PowerShell. Тесты создают временные файлы.

```powershell
python -B -m unittest discover -s skills/case-review/tests -v
powershell -NoProfile -ExecutionPolicy Bypass -File skills/scripts/test-routing.ps1
```

На Windows с Python 3.12.7 пройдены **34 теста Python** и **245 сценариев маршрутизации**. Сохранены 221 исходный сценарий, добавлены 24 русскоязычных. Эти результаты относятся к указанной ревизии с патчем.

SHA-256 архива `reverse-skill.zip`:

```text
5f0c555dcc7ce5745ba07763c3db2dab037550a63131569997a47f46f3f98ff0
```

## Происхождение и обратная связь

Исходный проект — [reverse-skill](https://github.com/zhaoxuya520/reverse-skill), © 2026 zhaoxuya520, [MIT](./LICENSE). Здесь распространяется обновление, а не полная копия исходного пакета. Внешние инструменты не входят в архив.

Для вопросов по обновлению используйте [Issues](https://github.com/antonhristoforov15-creator/reverse-skill-opencode-ru/issues). [Как сообщить о проблеме](./SECURITY.md).
