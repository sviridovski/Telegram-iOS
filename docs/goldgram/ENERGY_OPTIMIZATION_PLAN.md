# Goldgram · инженерный план для GPT-6.2 SOL

12.12.2026 · [Доказательства A–I, F1/F2](ENERGY_AUDIT.md) · [Измерения B1–B4](ENERGY_BASELINE.md) · [Протокол T](ENERGY_TEST_PLAN.md)

План не реализован. Единая привязка всех задач и номеров строк **G = 5eb774bdb4dfe329d3d4e6a8bdb292f323932a16**, рабочий HEAD на момент аудита **H = ffb526c6c8108ac76f84e973ee5d6bb6bd952cfa**. Внешний M = m1ronx1412/mxgram@23c980300c3e9c98f39ee2bd073fe83d317e15ba до подготовки. Реализовывать от актуального потомка H. Строки G в двух изменённых файлах перепривязать по символам. Обозначение R в задаче ссылается на точный путь из реестра. Достоверность относится к указанному механизму. Для всех оптимизаций до опыта вклад в нагрев неизвестен.

## Реестр мест изменения и наблюдения

|R|Путь от корня G, кроме M|
|---|---|
|01|submodules/TelegramUI/Sources/AppDelegate.swift|
|02|submodules/TelegramUI/Sources/SharedWakeupManager.swift|
|03|.github/workflows/build.yml|
|04|build-system/gold-next/collect_dsyms.py|
|05|build-system/gold-next/prepare_mx.py|
|06|M/Sources/tgapi/FilePickerFix.xm|
|07|build-system/gold-next/GoldgramHistoryStore.swift|
|08|submodules/TelegramCore/Sources/State/GoldgramNativeHistory.swift|
|09|submodules/TelegramCore/Sources/State/GoldgramMessageHistory.swift|
|10|submodules/TelegramCore/Sources/State/AccountViewTracker.swift|
|11|submodules/Postbox/Sources/Postbox.swift|
|12|submodules/Postbox/Sources/SqliteValueBox.swift|
|13|submodules/TelegramUI/Sources/ChatHistoryListNode.swift|
|14|submodules/TelegramUI/Sources/ChatMessageThrottledProcessingManager.swift|
|15|submodules/TelegramUI/Sources/PreparedChatHistoryViewTransition.swift|
|16|submodules/TelegramUI/Components/Chat/ChatHistoryListViewBackend/Sources/CoreListChatHistoryBackend.swift|
|17|submodules/TelegramUI/Components/Chat/ChatMessageBubbleItemNode/Sources/ChatMessageBubbleItemNode.swift|
|18|M/Sources/tgapi/UI/UIHooks.xm|
|19|submodules/TelegramUI/Sources/SharedAccountContext.swift|
|20|submodules/TelegramCore/Sources/State/Sync/ChannelPolling.swift|
|21|submodules/TelegramUI/Components/DCTMultiAnimationRendererImpl/Sources/DCTMultiAnimationRendererImpl.swift|
|22|submodules/Display/Source/TransformImageNode.swift|
|23|submodules/PhotoResources/Sources/PhotoResources.swift|
|24|submodules/Postbox/Sources/MediaBoxFileContextV2Impl.swift|
|25|submodules/Postbox/Sources/TimeBasedCleanup.swift|
|26|submodules/ChatListUI/Sources/GoldgramAuthorSearch.swift|
|27|submodules/ChatListUI/Sources/GoldgramAI.swift|
|28|M/Sources/tgapi/TLParser.swift|
|29|M/Sources/tgapi/Logger/Logger.m|
|30|submodules/ChatListUI/Sources/ChatListControllerNode.swift|
|31|submodules/TelegramPresentationData/Sources/PresentationData.swift|
|32|submodules/TelegramUI/Components/DCTAnimationCacheImpl/Sources/DCTAnimationCacheImpl.swift|
|33|submodules/Display/Source/DisplayLinkAnimator.swift|
|34|submodules/TelegramCore/Sources/Account/Account.swift|
|35|submodules/TelegramUI/Components/Chat/ChatMessageInteractiveMediaNode/Sources/ChatMessageInteractiveMediaNode.swift|

## Первый релиз измерений

### EN-01 · P0 · закрыть пробел в символах

Аудит «Версии», высокая. R03 L445–448,486,677–719, R04 uuids/collect L12–57. Сейчас финальная проверка охватывает main, Postbox и TelegramCore. Для UI и Mx нет строк. Зависимостей нет. Добавить получение debug info и dSYM до strip отдельно для TelegramUIFramework, Mx и исполняемого файла Notification Service Extension, проверять конечный IPA после упаковки. Если для Mx используется кэш, хранить символы с тем же ключом и проверять на hit и miss. Пакет с SHA, parents, CFBundleVersion и short version каждого bundle, SDK, Xcode, configuration, arch, LC_UUID, dSYM UUID, контрольными суммами файлов, pinned M и версией подготовки. Артефакт в ограниченном доступе CI на максимально разрешённый срок с явным expires_at, без исходников диагностики, ключей, профилей и подписей. Сверить права до публикации дополнительных символов.

Проверка T0 — dwarfdump --uuid для каждого slice, одна пара, atos с известным адресом локальной fixture, негативный тест на подмену одного UUID и пропуск архива при cache hit. До готовности дополнительных образов публиковать явную неполноту без ложного success проверки нового набора. Прежняя тройка обязательна. Риск — рост времени и объёма. Откат — вернуть дополнительную упаковку к прежней тройке, сохранить прежние артефакты и явно маркировать пробел.

### EN-02 · P0 · отдельно устранить опасный обход классов

Сбой G PID 45806, символ подтверждён, причина неверного указателя вероятна. R06 initFileHooks L119–160, R05 replace_once L1–55 как образец шаблона, R03 L445–448,486. Независимо от энергоизмерений, по возможности после EN-01. В подготовке pinned M применять отдельную проверяемую замену в FilePickerFix.xm с единственным совпадением. Использовать публичный objc_copyClassList с его собственным count, guard на NULL, тип владения с учётом ARC, free на всех выходах, сохранять существующий флаг и одноразовую установку. Не расширять область перехвата. Проверить, допускает ли конкретный runtime получение имён всех перечисленных классов, воспроизвести ошибку на fixture прежде чем считать закрытой.

Эффект — убрать несогласованную ёмкость и число обхода. T0 моделирует нулевой список, увеличение между двумя старыми снимками и регистрацию при старте. T10 — холодный запуск с обоими положениями опции, выбор документа, нет повторной установки или нового crash. Риск — пропуск позднего класса. Откат отдельным revert подготовки с возвратом к последней проверенной сборке. Не смешивать с экспериментом нагрузки.

### EN-03 · P0 · Goldgram Energy Monitor

B1–B4 и раздел G, высокая уверенность в пробеле. R01 AppDelegate.application L872–879, handleDidEnterBackground L2682–2717, GoldgramProcessJournal.record L4457–4508, GoldgramExitSubscriber.didReceive L4509–4530. R07 GoldgramStabilityDiagnostics L36–109. Предпосылок для локальной fixture нет, EN-01 для трактовки стеков. Расширить существующий журнал и переиспользовать жизненный цикл. Новые типы ниже проектные. Не создавать ссылку Postbox → TelegramUI или сильный цикл владельцев.

**Управление.** По умолчанию off, старые средства стабильности остаются. В локальной диагностике дать «Начать», тип сценария, «Остановить», «Показать сводку», «Экспортировать», «Удалить». Отдельный opt-in на sampled traces. Один активный сценарий, переходы экрана меняют сегмент, без таймера наблюдения. При выключении отменить новые observers/tasks, завершить открытые интервалы, сбросить RAM. На следующем запуске расширенный режим снова off. Метка незавершённости при потере сегмента, неизвестное значение не заменять нулём.

**Поток.** Локальные счётчики внутри каждого уже сериализованного владельца. Отдельные массивы фиксированного размера у main, Postbox, Mx writer и прочих владельцев. Для многопоточных событий — редкая неблокирующая агрегация с учётом потерь. Снимок запрашивается асинхронно, никогда sync main ↔ SQLite. В Mx предусмотрен необязательный версионированный C-интерфейс установки флага и получения только числового снимка. Разрешить символы один раз при включении, отсутствие библиотеки или старый ABI → unavailable. Не менять существующие payload архива. В расширении независимый контекст, общий файл счётчиков не открывать.

~~~text
begin(kind, variant) → generation++, capture immutable configuration
owner.onOperation:
  if disabled: return
  increment bucket[fixedEnum] with saturation
  sample one in 64 expensive spans, record monotonic duration bin on completion
transition(scene, active, thermal):
  close previous duration at monotonic now, start new segment
stop:
  disable generation, enqueue one snapshot on each owner
  merge matching generation, mark delayed/absent owners and coverage
  render redacted summary on explicit request
~~~

Порог 1/64 — стартовая настройка, редкие операции можно измерять целиком. Хранить sampleCount, totalCount, dropped, overflow, inFlight на границах. Гистограмма ≤1/2/4/8/16/33/50/100/250/500/1000 ms и хвост. Отдельно queueDelay, wall и число единиц. Не складывать вложенные интервалы как CPU. Для операций на стыках использовать поколение начала и отдельный счётчик завершившихся поздно. При background не добавлять времени работы ради снятия статистики. Таймер экспорта не нужен.

**Формат v1.** Сценарий из закрытого списка, вариант, SHA/build, версия схемы, backend, маска доступных источников, raw/effective, активные секунды, секунды состояния BG до паузы и неизвестный промежуток, thermalState и переходы по ProcessInfo.thermalStateDidChangeNotification, фиксированные счётчики и гистограммы. Действия пользователя — только счётчики жестов и переходов. Без дат личных событий, текста, имён, peer/account/message ID, хэшей контента, файловых путей, URL, IP, заголовков, ключей и сырых стеков. Файл только по ручному экспорту в защищённый temporary URL, очистить после закрытия share sheet и при следующем запуске известного export slot. Никакой автоматической отправки. Лимит проекта на оперативную сводку 256 KiB и до 32 сегментов с явной отметкой переполнения.

**Доступность.** По [MetricKit](https://developer.apple.com/documentation/metrickit) на iOS 27+ проверить в SDK сборки MetricManager и асинхронные MetricReport/DiagnosticReport. [StateReporting](https://developer.apple.com/documentation/statereporting) по canImport и availability, один домен поверхности и фиксированные состояния list/channel/thread/media/search/ai/other. Передать enabledStateReportingDomains. [stateEntries](https://developer.apple.com/documentation/metrickit/metricreport/stateentries) покрывают только подмножество метрик. Не обещать разбивку всех bytes и CPU по состояниям. Проверить [интервалы](https://developer.apple.com/documentation/metrickit/signpostintervalmetric/cputime) для доступных cpuTime и logicalWrites. Редкие парные интервалы через поддерживаемый SDK механизм MetricKit отдельно от OSSignposter для Instruments. OSLog только фиксированные категории при явном включении. Убедиться, что конкретные метрики дошли в отчёте. [Доклад Apple](https://developer.apple.com/videos/play/wwdc2026/222/).

На старом SDK и для совместимости использовать существующий MXMetricManagerSubscriber, выбирать один источник для каждой метрики. Обрабатывать CPU, logical writes, peak memory, сетевые итоги, runtime, exits и доступные diagnostics по наличию. Дедупликация по границам отчёта, версии, типу и области. Исключить смешанные версии из A/B. Метрики за предыдущие 24 h приходят не чаще раза в сутки, диагностика может прийти оперативно с iOS 15. Не требовать payload в конце короткого теста. Проверить доступность на подписанном IPA. Нет штатного точного счётчика джоулей каждой функции, выбора ядра, физических NAND, температуры чипа или полного эквивалента interrupt wakeups B1. Внутренние callbacks остаются proxy. Использовать [рекомендации Apple по записям](https://developer.apple.com/documentation/xcode/reducing-disk-writes).

T0 и T1 сравнивают off, counters, sampled. Успех — нет новых периодических задач, сетевых запросов и записи на горячем пути, 0 утечек схемы при тесте с маркером, отсутствие ожидания UI, overhead в бюджете T1. Риски — стоимость связи между модулями и наблюдение собственной нагрузки. Откат — off, затем убрать только новые адаптеры. GoldgramExitSubscriber и обязательный журнал не отключать.

### EN-04 · P0 · разделить стоимость наблюдений и изменений

Зависит от EN-03. B2, B4 и I, высокая для связи кода, доля неизвестна. Встроить точки ниже без изменения решений. На уровне transaction использовать внутренний краткоживущий enum причины add/views/reactions/replies/seed/replay/live/unknown. Сохранять и восстанавливать при вложении. Причину передавать явно в асинхронную часть только если позволяет ABI, иначе показывать соседние распределения, не приписывать конкретный COMMIT по близости времени.

|Точка|Счётчики|
|---|---|
|R10 updateViewCountForMessageIds L717–830, updateReactionsForMessageIds L859–960, R11 Transaction.updateMessage L657–673, R34 setStoreMessagePreprocessor L1541–1543,2105–2107|кандидаты, suppressed, RPC, changed, equal, skip, preprocess|
|R08 goldgramPrepareIncoming L1605–1672, goldgramWrite L1331–1346, R09 GoldgramSnapshot.init L34–58 и goldgramSaveSnapshot L125–165|capture allowed, snapshot equal/new/changed, атрибуты при равном теле на ограниченной fixture, serialized B уже имеющихся буферов, ring eviction, pending fallback|
|R07 GoldgramHistoryStore.nativeEvent L3330–3501, drainDeferredWork L493–546, GoldgramBoundedTransaction L286–324|0/1/2, known, attempts, duplicates, expired, changed, group eligibility и причина отказа, очередь, размер группы, commit/rollback/busy/retry, pending и fence|
|R11 internalTransaction L3445–3478, R12 SqliteValueBox.commit/checkpoint L684–718|read или mutation по наблюдаемому признаку, длительность и результат. В тестовой БД delta total_changes включая triggers отдельно от прямых changes, не менять код, читающий sqlite3_changes|
|R13 beginChatHistoryTransitions L1435–2588, processDisplayedItemRangeChanged L3122–3591, R16 chatHistoryTransaction L930–1061, R17 applyLayout L4406+|источник, visible/covered, timer→candidate→issued, emission, changed IDs count, allUpdated, insert/update/delete, host update, layout/apply, счётчик действий|
|R07 GoldgramChatEditBadge.entry/load L5962–6088 и R08 GoldgramInlineArchiveReconciler.reconcile L1024–1150|reset reason, количество просмотренных узлов, hit/miss, pending, refused, notification, повторное применение|
|R07 GoldgramLiveBridge.poll L5773+, R08 GoldgramDiscussionMonitor.init L2324–2417, R24 processWrite L494–540|попытки, до какого guard дошли, retry, ответы с изменениями, доступные длины без дополнительного кодирования, media B, ошибки|

Размеры только для известных открытых приложением файлов на старте и конце явного теста на очереди владельца через метаданные без обхода каталога, с проверкой требований PrivacyInfo SDK. Не создавать БД ради замера. DB, WAL, SHM, pending и temp раздельно, отсутствие файла помечать. Изменение размера WAL может быть нулевым при перезаписи. Не запускать checkpoint или VACUUM для замера, не подменять внутренний WAL hook. Для воспроизводимой fixture можно фиксировать page size и кадры тестового WAL. Не публиковать рабочие пути.

Успех T0–T5 — воспроизвести известное число источников, проверить accepted + initialPending = committedEvents + finalPending + окончательные отказы с отдельным учётом retry, neutral и rollback. Не смешивать events и transactions. Ненулевой unknown показать явно. При потерях не делать вывод об отсутствии работы. Риск и откат EN-03, удалить соответствующий probe по одному.

## Очередь после первой сводки

Каждый следующий ID — независимый эксперимент с отдельным локальным флагом или откатываемым коммитом. Далее «выключить» означает вернуть путь A и освободить подписки B на их очередях. Тесты, пороги и общие основания отката определены в ENERGY_TEST_PLAN. По умолчанию сначала эксперимент, вмешательство разрешено только при воспроизводимом лишнем действии. Дополнительно к указанным зависимостям все задачи ниже используют EN-04. Пороговые значения — критерии выбора, фактическое улучшение ещё не измерено.

### EN-05 · P1 · устранить равные обновления счётчиков до препроцессора

I, высокая. R10 AccountViewTracker.updateViewCountForMessageIds L717–830, R11 Transaction.updateMessage L657–673, R08 goldgramPrepareIncoming L1605–1672. Сравнить **результат** нормализации views, forwards, replies, recent repliers, commentsPeerId, maxId и монотонного readMax, включая появление и исчезновение optional. Сначала сохранить побочное обновление ViewCountContextState, timestamp и clientId. При полном равенстве определить, требуется ли восстановление локальной истории, автора, отсутствующего snapshot, нового захвата или позднего оригинала. Сначала считать wouldSkip. Если нельзя доказать отсутствие этих обязательств без дорогого lookup, не подавлять .update на этом уровне. Перенести узкую проверку после обязательной части R08. Не менять RPC-интервал, mark read или .skip для реакций.

T0/T2/T3 — 100 одинаковых ответов после наполнения, затем рост только readMax, смена комментаторов при том же count, новый клиент, дырка, удалённое сообщение и late original. Успех — на безопасной fixture 0 повторных дорогих подготовок при 100 равных, все реальные изменения и восстановление идентичны A. Эффект — меньше сериализаций и эмиссий. Риск — потеря repair или stale reply. Откат — безусловный исходный .update.

### EN-06 · P1 · разделить обновление Postbox и обязательства архива

I, F1. Высокая для передачи event 0, неизвестно, сколько повторов полезны. R09 goldgramSaveSnapshot L125–165, R08 goldgramPrepareIncoming L1641–1672 и goldgramWrite L1331–1346, R07 GoldgramHistoryStore.nativeEvent L3330–3501. После EN-05 повторить разложение. Не исключать reactions/views из Postbox. Если у event 0 доминируют metadata-only, построить в тестовой копии два результата транзакции с фиксированными часами. Сравнить исходную запись, revision, receipt, evidence, недостающие sender/sent/thread, deleted, last_seen_at, sort и next read. Сначала оптимизировать UPDATE только там, где **все** правые части уже равны, в том числе MAX(last_seen_at, now). Применять NULL-safe IS NOT для каждой итоговой колонки. При росте времени исходный путь обязателен. Если таких случаев мало, закрыть без патча, перейти к EN-07. Для неканального archived slot R09 L136–138 проверять экономию нового чтения перед put отдельно. Не пропускать запись event 0 только из-за совпадения текста.

T0/T2/T3/T8 — identical, metadata-only, неизвестный original, pending при закрытии, смена аккаунта, старые версии, повтор после commit до ack. Успех — точное равенство всех таблиц при тех же часах, меньше изменений на равных данных, отсутствие дополнительных запросов в обычном пути, сокращение целевого WAL ≥10% в целевой смеси. Риски — порядок, восстановление и аудит. Откат — исходный UPDATE и slot, без изменения схемы.

### EN-07 · P1 · условный UPSERT производной таблицы

F1, эксперимент высокая, переносимость на iPhone неизвестна. R07 GoldgramArchiveReader.fastRefreshStatement L2298–2310, ensureFastIndex L2316–2431. Если в репрезентативной смеси заметна доля равных проекций, добавить предикат к DO UPDATE. Сохранить INSERT новой строки, counters и все исходные WHERE выборки.

~~~sql
WHERE visible IS NOT excluded.visible OR edited IS NOT excluded.edited
   OR deleted IS NOT excluded.deleted OR newest_at IS NOT excluded.newest_at
   OR deleted_at IS NOT excluded.deleted_at OR sort_at IS NOT excluded.sort_at
~~~

Проверять версию именно набора триггеров до раннего выхода. При существующей таблице на writer в изолированной транзакции заменить только известные триггеры refresh. Сверить ожидаемые имена и определение, чужой вариант не изменять. Маркер фиксируется в том же commit. Не пересоздавать исходные таблицы, не менять глобальный user_version и PRAGMA. При старом или несовместимом индексе оставить существующий fallback. Откат — обратная атомарная установка DDL G до выключения патча. Простое выключение Swift-флага не меняет триггеры уже созданной БД.

T0/F1 — чистая БД, upgrade G, повторный запуск, имитация ошибки в каждом DDL, downgrade, смешанные INSERT/UPDATE/DELETE events/revisions, крайние NULL, все фильтры и totals против полной выборки. Ноль расхождений и integrity/foreign_key_check без ошибок, на варианте D ≥30% меньше WAL и отсутствие ухудшения на другой смеси. Риск — stale счётчики или дорогая миграция. Прекратить при низкой доле равенства.

### EN-08 · P1 · адресное обновление отметок правок

C6–7, высокая. R07 nativeEvent.didCommit L3436–3438, Live L4667,4879, GoldgramChatEditBadge.reset/entry/load L5962–6088, R05 patch_chat_badge L55–155, R18 UIHooks.xm L1045–1074,1316–1398, R08 GoldgramInlineArchiveReconciler.installObserver/watch L1051–1150. Объединять только производные UI-уведомления после успешного commit. В RAM копить затронутые scope по аккаунту в одном main turn. При неизвестном scope, purge, переполнении ограниченного набора или смене аккаунта использовать полный исходный reset. Не объединять receipts, курсоры, журнал и события для остальных подписчиков. Поддержать старых отправителей. Повторно проверить binding и generation перед apply. Отказ доступа завершает pending без рекурсивной нотификации, повторить один раз по сигналу reopen/появлению. Не подавлять действительное изменение provenance при дублирующемся тексте.

T0/T2/T3 — 50 повторных событий одного scope и два разных, повторное использование ячейки, rollback, busy, смена аккаунта, overflow и очищенный журнал. Успех — один проход за UI-пакет, отсутствие циклов при отказе и 100% корректные отметки без устаревших ответов. Эффект — меньше SQL reads и проходов узлов. Риск — пропуск правок. Откат — старые неадресные уведомления и полный reset.

### EN-09 · P1 · завершать обработку скрытых preview

D, высокая. R13 ChatHistoryListNodeImpl.processDisplayedItemRangeChanged L3122–3135,3568–3570 и init L625,1108–1112. R14 ChatMessageVisibleThrottledProcessingManager.init/update L82–130 и ChatMessageThrottledProcessingManager.add L30–79. R10 updatedExtendedMediaForMessageIds L1022–1055. Передавать пустой Set также при отсутствии valid range, снятии с экрана и teardown. Обновлять таймер на очереди менеджера и инвалидировать устаревшие callbacks. Таймер одноразового add ставить только при непустом buffer после отсева, не отменять накопленное. Не менять интервалы AccountViewTracker.

~~~text
update(ids, visible, generation):
  ignore stale generation
  next = visible ? ids : empty
  if next.empty: clear current, invalidate timer, return
  if next != current: replace current, process immediately
  ensure single timer at existing interval
~~~

T0 с виртуальным временем 0/5/31/66 s, T4 и T5 — static text, preview→text, nil range, перекрытие, возврат, новый платный preview. Цель — 0 пустых тиков и 0 новых вызовов для скрытого набора после обработки перехода, один необходимый immediate при возврате, без дублирующего RPC. Риск — потеря обновления покупаемого медиа. Откат — обе старые ветви, старый таймер и очистка нового.

### EN-10 · P1 · ограничить лишние проходы по диапазону

D, высокая для таймера, средняя для сканирования скрытого канала. После EN-09. R13 ChatHistoryListNodeImpl init/deinit L1160–1172,1345, processDisplayedItemRangeChanged L3122–3591, readHistory L2612+, R16 updateVisibleItemRange L1688, R10 L717–960. Отдельно учесть экземпляры, retained и реально видимые при интерактивном pop, split и overlay. Если covered вызывает полезные операции, выяснить их контракт. Сначала останавливать только forced refresh полностью невидимого владельца, возобновлять одним пересчётом после подтверждения видимости. На активном экране сохранить 10 s до проверки всех дедлайнов. Затем только при преобладании пустой работы переиспользовать набор кандидатов по поколению истории, range, translation, settings и read eligibility с исходным сроком свежести. Не кэшировать результат read state.

T2/T3/T4/T9 — оба backend, новое сообщение, реакции, факты, перевод, переход комментарии→канал, отмена свайпа. Цель — 0 принудительных сканов скрытого владельца после перехода, ≥30% меньше необязательных проходов в целевом тесте, без роста времени актуализации за пределы A. Риск — устаревшие счётчики. Откат — вернуть таймер 10 s и немедленно пересчитать.

### EN-11 · P2 · проверить полные обновления до изменения diff

C3–5 и upstream, высокая для allUpdated, средняя для видимой нагрузки. После EN-10. R13 beginChatHistoryTransitions L1965–1994,2288,2535–2598, requestMessageUpdate L5215,5297. R15 preparedChatHistoryViewTransition L33–39, R16 chatHistoryTransaction L930–1061 и CoreListEntryItem.isEqual L1950–1965, R17 asyncLayout/applyLayout L1715–1758,4406. Только в CI и короткой диагностике параллельно вычислить список wouldSkip без второго UI apply. Сначала воспроизвести два теста stale poll из раздела upstream. При необходимости отдельно адаптировать проверку stableId на актуальном opaque state, пропуск удалённого и пересчёт высоты. Затем разрешить только доказанно эквивалентный вход целиком. Не ставить allUpdated=false для всех чатов. Включать в ключ все layout-зависимости и контекст соседей. Любая неизвестная зависимость → A.

T0/T2–T5 — обновить опрос и вставить service row одновременно, удалить до apply, проверить альбом, голосование, selection, spoiler, edited/deleted, перевод, тему, шрифт, accessibility, hole, read markers, закрепление и якорь обоих backend. Цель — ноль визуальных/функциональных расхождений, ≥20% меньше apply при эквивалентных эмиссиях без роста hitch. Риск высокий. Откат — принудительное обновление G и инвалидация подготовленного diff.

### EN-12 · P2 · сгруппировать только доказанные серии writer

A, B4 и #391, высокая для ограничений, неизвестна доля. После EN-06/07. R07 GoldgramHistoryStore.nativeEvent L3471–3501, drainDeferredWork L493–546, GoldgramBoundedTransaction L286–324, committedRead L452+, GoldgramSQLiteFence L3527–3560. По replay журнала типизированных синтетических операций проверить долю совместимых соседей. Если доминирует event 0, остановиться. Для допустимых edit предпочтительно передать уже имеющуюся входную пачку одним блоком очереди, сохранить исходные условия G, лимит 4/128 KiB/50 ms и последовательную обработку несовместимых. Не добавлять задержку сбора. Никакой перестановки через read, purge, fence, expiration, аккаунт, original, evidence или deletion. До доказательства неизменности FIFO оставить G.

T0/T8/T9 — сценарии #391/#392, истечение на каждом шаге, rollback всей группы, повтор без двойного didCommit, 2 readers, одинаковые scope, остановка во время закрытия допуска. Цель — меньше COMMIT на совместимых сериях ≥25%, тот же порядок, нет потерь и деградации p95 одиночных подтверждений. Откат — индивидуальная подача на старый drain, без миграции.
