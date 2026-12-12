# Goldgram Energy Optimization · журнал передачи

## I2 accepted · 12.12.2026 · #405

- #404 (`8bab1d2e937a63853e64f196adea753599ff4ac9`, run 48915207898) and #405 (`c3f9cedb0e175c7b96dd4c172f183c8e6b1a1030`, run 48915591335) CI SUCCESS confirmed. #405 preflight, cache restore, Mx validation and final IPA symbol verification success; IPA artifact 16591104706, dSYM 16592376577. User: «405 проверил. Двигаемся дальше». Accepted as general device feedback, individual T10 subcases (both file-fix positions, exact theme and repeat launch) not separately evidenced; no repeat of successful general test. Historical SIGSEGV cause not proven; monitor development can proceed. #405 is new functional baseline. Full EN-01 remains open (public repo, additional symbol access). No energy measurements yet. Next EN-03 portable local fixture, then one combined EN-03/04 Release candidate off by default, T0/T1. No new features or changes to device/system settings. Previous docs HEAD `34951d59825c06dd6b3fefeb93535516bb6e5524`.

## I2 reconciliation · 12.12.2026

Параллельная сессия подготовила изолированный EN-02 64c86eeaa7a6138b2e9ed0d04483d206410557a9 (goldgram-energy-en02-candidate) от EN-01a; синтетическая Python fixture прошла, точные якоря pinned M проверены, тестовый blob 436b6355a6d376ebb45432d73b31d981818581d8. При контрольной сверке найден уже опубликованный основной EN-02 c3f9cedb0e175c7b96dd4c172f183c8e6b1a1030 (#405), с более полной C++/SDK fixture и документацией I2. Изолированный вариант считать superseded, НЕ сливать и не запускать отдельный CI; использовать только рабочую ветку и gates I2. Прежняя попытка обновления docs остановлена при изменении HEAD, существующие записи не перезаписаны.

## I2 · 12.12.2026 · EN-02 — отдельный кандидат исправления запуска

- Предыдущий docs HEAD `c5c640998942a4dc3b969b547d814eeaabbaf7c5`. EN-01a code `8bab1d2e937a63853e64f196adea753599ff4ac9` [CI #404](https://github.com/sviridovski/Telegram-iOS/actions/runs/48915207898) in_progress. Full EN-01 remains incomplete: repo public, no additional dSYM publication.
- Проверен точный Mx pin 23c980300c3e9c98f39ee2bd073fe83d317e15ba, FilePickerFix.xm blob 31905305035e6fef3df50a36dd77cc59995978b4. Единственный исходный anchor совпал. Старый двухфазный count/fill заменён на objc_copyClassList с unsigned count того же snapshot, явным __unsafe_unretained, NULL guard, Nil guard. Сохранены исходный free после прохода, constructor/flag, delay/queue, NSStringFromClass, совпадение имён и область hooks. Поздний класс может не войти в снимок; не добавлять повторные сканы без T10.
- Опубликован отдельный код `c3f9cedb0e175c7b96dd4c172f183c8e6b1a1030` на gold-next-243-author-search с expected HEAD. Изменены prepare_mx.py blob d6f71261951a2a022ce5f6783a1f4b0aad9463af (38 additions), test_file_picker_snapshot.py blob 41db29116f6fa002e379d64c3cc65f1dc45f6e92 (локальный hash совпадает), build.yml blob 609a5c825e342d4b178ca5fd26d393c0fd8738d6. Существующий Mx cache key включает prepare_mx.py, следовательно recipe change invalidates prior key. CI [#405](https://github.com/sviridovski/Telegram-iOS/actions/runs/48915591335) in_progress. Не смешивать с измерительной парой EN-03/04.
- Локально выполнена C++17 fixture фактического replacement loop и Python anchor tests: нулевой/NULL список, nil element, увеличение между старыми снимками (без UB), поздняя регистрация, точное число обходов, единственный free для owned snapshot, отказ при изменённом/двойном anchor. Локально SDK iPhone недоступен; CI preflight проверяет синтаксис фактического фрагмента с ARC и non-ARC. Не заявлять, что причина исходного SIGSEGV доказана или crash устранён на устройстве.
- Следующие gates: сверить #404/#405 по exact SHA, preflight, cache и конечную IPA; T10 на #405 только после SUCCESS, оба положения существующей настройки исправления файлов, холодный запуск, выбор обычного документа, отсутствие повторной установки/crash, проверить тему #403. Не удалять приложение, не перезагружать телефон, не менять AOD/зарядку/прошивку/VPN. EN-03/04 пока не реализованы; следующая разработка — локальная fixture монитора по T0, потом минимальный общий Release-кандидат EN-03/04 (off, исходное поведение) после стабильности, без новых архивов. Полный EN-01 открыть при безопасном доступе, никаких выводов об экономии.

## I1 · 12.12.2026 · EN-01a — обязательная проверка UUID конечной IPA

- Входной docs HEAD `7553ab85e900bc048327db46d3fe841e0fc05af9`; код #403 `ffb526c6c8108ac76f84e973ee5d6bb6bd952cfa` CI #403 success, diff от G ровно 3 файла Theme Engine. Проверка темы на iPhone не подтверждена. Архивы диагностики не открывались повторно.
- Опубликован код `8bab1d2e937a63853e64f196adea753599ff4ac9` на gold-next-243-author-search с проверкой ожидаемого HEAD. Изменены только collect_dsyms.py, test_collect_dsyms.py, .github/workflows/build.yml. Финальная проверка использует общий verify_final: ровно один DWARF-кандидат на обязательный образ, точное множество UUID/arch всех slices, отсутствие повторов в manifest. Старый обязательный набор main/Postbox/TelegramCore сохранён.
- Локальная синтетическая Python fixture (mock dwarfdump/ditto) прошла: 4 UUID/arch пары на 3 образа, неверный UUID, неоднозначность, отсутствующий dSYM, дублирующий manifest, восстановление валидного набора, отсутствие подходящего исходного dSYM. Git blob hashes локально испытанных файлов совпадают с GitHub: collect 463994676325378836afdc3d403e4e1e1cf9d640, test 1a7996fd941ce04c38dd6634157d128d87a3a50a. Workflow blob 17f4ac323537f1ef090f870ee949fb60bf3782df. Реальные Mach-O/dwarfdump/atos, CI, устройство не проверены. При первой проверке push run ещё не отображался; сверить по точному SHA.
- Репозиторий GitHub API visibility=public. EN-01 требует ограниченного доступа к дополнительным символам. Не расширять публикацию: отчёт CI явно отмечает INCOMPLETE (TelegramUIFramework, Mx, Notification Service Extension). Никаких дополнительных dSYM, секретов и диагностических архивов не опубликовано. Полный EN-01 открыт: private artifact access, получение debug info и символов до strip, Mx cache hit/miss, manifest provenance/hash/expiry, atos fixture.
- Следующая точка: проверить CI EN-01a по SHA; EN-02 независимый P0 fix в pinned Mx FilePickerFix.xm через проверяемый шаблон prepare_mx.py, собственный commit и T0/T10, не смешивать с измерительной парой. EN-03/04 только по плану, off по умолчанию. Устройство не изменялось, выигрыш энергии не заявляется. Не повторять E1–E6.

## E1 · 12.12.2026 · диагностика, соответствие сборок и трассировка кода

Входной docs HEAD d5d5be11752b56b497e168f9762e38553d1fd809. Файла прогресса на этом дереве не было. Только документация. Дальнейшие точки добавлять сверху или ниже по порядку, SHA предыдущей записи фиксировать в следующей. Для SHA самой свежей записи использовать историю этого файла.

- Рабочая ветка gold-next-243-author-search. На устройстве #402 5eb774bdb4dfe329d3d4e6a8bdb292f323932a16 (13.2, 36907). Ветка уже на #403 ffb526c6c8108ac76f84e973ee5d6bb6bd952cfa. Оба CI success, #403 установка не подтверждена.
- Проверены sysdiagnose 04.12 09:06, 10.12 05:39, 11.12 23:52 MSK, три Powerlog PLSQL, отдельный stacks 23:40:40, внутренний 23:52:52, taskinfo, jetsam_priority, spindump, оба старых JetsamEvent, diskwrites_resource 10.12 и три crash IPS. Контролируемого чтения с маркерами нет.
- taskinfo Swiftgram PID 45812, 7715 s, CPU 907.561494 s, footprint 345.72 / peak 576.44 MiB, written 3.50 / logical 2.65 GiB, interrupt 269284 включая idle 3628. P 346.895062 s / 972.32 J, E 560.666432 s / 55.45 J. Оба снимка suspended/frozen. Нельзя вывести QoS по доле P.
- PLCoalitionAgent_EventInterval_CoalitionInterval, resource 7463, строки 296578/296599/296616/296636/296664. 22:47:08–23:15:28, 1700.733 s смешанных состояний, 2060599296 B written, 1506566701 deferred + 53178368 metadata, 154522 interrupt, 2010 idle, 423.8 CPU s. UsageDiff WifiIn 12996868 B в близких границах. Полностью вложенные интервалы дат 03/09/11 дают 10121666560 / 17284952064 / 17998974976 B. По дате конца 10223083520 / 17421561856 / 18273947648 B, совпадают с часовыми Aggregate_Metrics. Суммировать ряды между собой нельзя. NAND и прирост хранилища неизвестны.
- Проверены CI IPA + UUID dSYM #402 и #387. Сбой PID 45806 SIGSEGV Mx +0x2ede1c = initFileHooks block +124, NSStringFromClass. Отдельная задача стабильности. #387 36892 Mx +0x2bd7b8 nativeEvent.write → archiveSQL +0x2adef0 в 24 из 38 старых сэмплов. #391 изменил очередь. Отсутствует распределение байтов #402.
- Изучены GoldgramHistoryStore, prepare_mx.py, реально воспроизведён подготовленный Mx (23c980300c3e9c98f39ee2bd073fe83d317e15ba), UIHooks, TLParser, GoldgramNativeHistory, ChatHistoryListNode, CoreList, AppDelegate, настройки, MediaBox, Postbox, GoldgramAI и поиск. Проверено происхождение принудительного refresh 10 s и allUpdated в Telegram 24638bc69bd083981b178dd1e7f921eebbf7fc46 и Swiftgram. Синтетика ageRetentionSelectSQL показала 2511100 шагов VM при 27000 подходящих записях и LIMIT 24.
- Гипотезы для измерения — частота одиночных COMMIT, перестроение UI и обнуление badge cache, активная очистка, legacy defaults. Число пробуждений от конкретного таймера и источник тепла неизвестны.
- Продолжить с E2. Уточнить границы, фон, coverage, контроль SQL и ветвление UI. Оформить ENERGY_BASELINE и ENERGY_AUDIT. Затем E3 — план SOL, испытания, handoff и финальная проверка GitHub. Исходники и CI не менять.

## E2 · 12.12.2026 · база измерений

E1 подтверждена GitHub 50923884bfbad77cff36be6f3269454dd8569d4f. [ENERGY_BASELINE.md](ENERGY_BASELINE.md) содержит первичные поля, формулы, SQL, независимую проверку часов, диапазоны PID, gaps и время состояний. Проверены 284 строки по концу за три даты, дубликатов/наложений нет. Пограничные 274972672 B 11-го объясняют расхождение. В реестре ThermalLevel 0 строк. Ограниченный просмотр 63 tracev3 по распознаваемым LZ4-блокам не дал целых строк GoldgramStabilityV1. Полноценная декодировка unified log не выполнена, отсутствие событий из этого не следует. В коде найден automaticScanEnabled=false. Следом E3 — актуальные причины и проверенные границы группировки, анализ каскада триггеров/обновлений и аудит. E4 — задачи SOL, испытания и передача.

## E3a · 12.12.2026 · символы, стабильность и SQL

E2 подтверждена e502088a0f2d108d80ff5a1f12c912832e557546. В [аудите](ENERGY_AUDIT.md) записаны сопоставление образов, CI #387/#391–396/#402/#403, ограничения #391 и воспроизводимые F1/F2. Сравнение равной проекции дало 1648032 → 988832 B WAL, изменённой 1812832 → 1812832 B. Это не результат на телефоне. На существующей БД ensureFastIndex завершится рано, учесть при проектировании миграции. Продолжить E3b с пути каналов, периодических событий, графики, собственных функций и upstream. Затем E4. Уже прочитанные стеки повторно не обрабатывать.

## E3b · 12.12.2026 · каналы, комментарии, очереди и пробуждения

Предыдущая точка проверена в GitHub 611d7af537f2edfb4337d8a7c102bbc1e2a8dcf5. В ENERGY_AUDIT разделы B–D внесены пути открытия thread, CoreList/ListView, full update, badge invalidation, таймеры и master. Найдено отсутствие передачи пустого набора в extended media, а также возможная повторная работа через 10 s на скрытом канале. Частота, CPU и RPC не измерены. Диагностическая основа E2 без изменений. Далее E3c — графика, настройки, модули, хранилище, сравнение версий. Затем план и передача.

## E3c · 12.12.2026 · настройки, графика, кэш и сравнение деревьев

Предыдущая точка проверена в GitHub 016402d4890a57acc6e0f78ff319fce153ea3a61. Закрыты E–H и происхождение в ENERGY_AUDIT. Для фото ≤4 индивидуальные значения сохраняются. У list preload отдельный raw guard. Сверены DCT, AsyncDisplayKit, MetalEngine, TimeBasedCleanup, поиск, AI и история двух upstream. Оба более поздних среза сохраняют условие непустого набора. Кандидаты по stale update принадлежат истории telegram/head. Новых файлов телефона нет, частота путей неизвестна. Далее E4 — задачи с граничными условиями и мониторинг, затем сценарии и handoff.

## E3d · 12.12.2026 · от обновления счётчиков до архивной записи

Предыдущая точка проверена в GitHub b671e4f2561d5a0bae9f7441a31a5588d3186275. Новый раздел I фиксирует путь views/replies и реакций через Postbox.preprocess, полный GoldgramSnapshot, event 0, C/JSON и отдельный COMMIT вне #391. Проверены fallback, retained media и отдельный AI Comments. Нужен замер доли event 0, запрещено предполагать её по B2. База E2 сохраняется. Продолжить E4 с мониторинга и приоритетов этого пути, затем испытания и handoff.

## E4a · 12.12.2026 · мониторинг и сохранение символов

Предыдущая точка проверена в GitHub 8bd0096fdf7fffecaa886298bc3cc9cead448019. В ENERGY_OPTIMIZATION_PLAN добавлены EN-01…04, общая таблица точных путей, символы, отдельное исправление старта, схема локального Energy Monitor и счётчики. Сверена публичная документация Apple. Нет новых данных устройства, монитор ещё не реализован. Далее EN-05 и последующие вмешательства с условиями допуска, T0–T10 и передача.

## E4b · 12.12.2026 · приоритетные вмешательства для архива и чтения

Предыдущая точка проверена в GitHub 67ad4cce770d90d71959a717b1cdf8b0284e569d. В план добавлены EN-05…12. Проверить сначала равные views и обязательства event 0, затем адресность отметок и управление видимостью. Не пропускать repair и не менять allUpdated глобально. Измерений эффекта на iPhone нет. Следом EN-13+ обслуживание, фон, медиа, AI и критерии отбора, протокол и передача.

## E4c · 12.12.2026 · готовность плана EN-01…20

Предыдущая точка проверена в GitHub 54790d591e2c6564d318d070756436a94518375c. План завершён, EN-01…20 с привязкой к G/M, зависимостями, условиями выбора и отката. Добавлены условные работы по очистке, LAB, Live, QoS, кэшу, поиску, AI. Новых тестов телефона нет. Далее E5 — T0 CI, T1 контроль и T2…T10 на iPhone. E6 — handoff и финальная сверка.

## E5 · 12.12.2026 · контрольные серии на телефоне и CI

Предыдущая точка проверена в GitHub da9457af71544a35a9f77c58447abd289dfe34f3. Добавлен ENERGY_TEST_PLAN, T0–T10, измерение процессорного времени по границам, контроль смешения и stop rules. Тесты остаются будущими, B2 не A. Далее E6 — handoff для SOL, синхронизация входа, проверки путей, SHA и сохранения. Архивы повторно не обрабатывать.

## E6 · 12.12.2026 · передача SOL и синхронизация проекта

Предыдущая точка проверена в GitHub 30cd4f076cdf45aae6fa7756eb32bee236bd05dd. Добавлена [передача SOL](ENERGY_IMPLEMENTATION_HANDOFF.md). Сверены 35 путей в G и M, 20 ID с откатами, ссылки, таблицы и арифметика B2. Подтверждены ветка H и success run #403. Обновлены CURRENT_STATUS и DECISIONS_LOG с сохранением прежних записей. Изменения только в docs/goldgram. Новых тестов iPhone и сборок нет. Незакрытые вопросы — атрибуция B2 конкретным действиям, нагрузка event 0, UI, LAB, ownership 0xDEAD10CC, точная причина сбоя в initFileHooks, эффективность на устройстве. Статический этап завершён. Если сессия прервана на публикации, сверить HEAD и девять Markdown-файлов с этой точкой. Далее только по задаче реализации начать EN-01…04 и T0, затем T1/T4/T2/T3. Исходные архивы для этого не нужны. SHA этой точки доступен в [истории журнала](https://github.com/sviridovski/Telegram-iOS/commits/goldgram-project-docs/docs/goldgram/ENERGY_AUDIT_PROGRESS.md).
