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
