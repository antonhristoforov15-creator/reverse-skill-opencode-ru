# Какую сборку запустили?

### F-001

- title: Запущен официальный выпуск плеера 1.4.2
- category: other
- severity: info
- status: candidate
- confidence: low
- location: evidence/startup.txt:1
- evidence_ids: [E-001]
- impact: Происхождение файла пока неизвестно.
- repro_steps: |
    Сверить поле version в первой строке журнала с заявленной версией.
- remediation: Для проверки происхождения нужен сам файл и опубликованная поставщиком контрольная сумма.

### P-001

- title: Сверка версии
- path_type: solve
- start: [Журнал запуска](../evidence/startup.txt)
- goal: Оценить основание F-001
- steps: |
    1. В [E-001](../evidence/E-001.md) указано version=1.4.2.
    2. E-001 фиксирует содержимое журнала. Идентификатора самого файла в нём нет.
- residual_risks: Другая сборка может вывести ту же строку.
