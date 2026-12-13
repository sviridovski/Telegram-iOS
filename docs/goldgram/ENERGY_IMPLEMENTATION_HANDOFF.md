# GPT-6.2 SOL · Goldgram Energy Optimization

## CI-01 · 13.12.2026 · Build speed recovery

User requests faster future builds. [Verified #408 timing and actionable plan](./CI_SPEED_RECOVERY.md). Actual native 3507.703s, 5906 disk hits, cache restored/saved, Mx rebuilt, runner 3 CPU/7 GiB. #409 still running. No production changes/new run here. Verify #409, implement evidence-led cache/critical-path improvement in next approved code candidate, preserve all gates and optimized binary. Target 15–20 min small warm-cache build, not a guarantee.


## FR-01 · 13.12.2026 · User-requested optional 60 FPS limit / ProMotion

User requests a switch for the existing forced 60 Hz app/interface policy covering channels, groups, chats, comment threads, personal messages and general UI. Proposed placement Goldgram → Settings → Energy consumption, persistent global device-local boolean “Ограничение до 60 Гц”, default ON for new/migrated installs (keep existing energy baseline), OFF restores adaptive native/high-refresh policy up to device capability, not a fixed 120 Hz lock. Apply at runtime on main thread to existing and future relevant animation drivers, no restart if feasible; preserve animation elapsed-time correction, pause/invalidation/idle, accessibility, system Low Power and thermal restrictions, 60 Hz hardware and existing iPad policy unless explicitly changed. No system-wide refresh override/private API, no forced video playback FPS, no new timers or polling.

Verified source at production SHA 051b289f0758d204e4b72ede907115eb9b1a63bc: submodules/Display/Source/DisplayLinkAnimator.swift blob 2f9ca929e4028ef18432efc87343b9c9f884338b L166–181 (#56 shared driver iPhone 30–60 preferred60; iPad 30–120 preferred120; comment explicitly not system-wide UIKit scrolling/animations); L214–216 elapsed time handling. submodules/Display/Source/ListView.swift blob 7580d453ac5a618b4722ebb5b627d5eecc0e2268 L617–627 (#59 own driver iPhone 30–60, iPad 60–120). ListView also has separate explicit max-frame animation requests e.g. L3734 onward; full coverage of CoreList/native scroll/other drivers/Info.plist and settings architecture not yet established. Audit before implementation; distinguish requested animation tick caps from actual panel refresh and native UIKit behavior. Do not promise uniform physical 60/120 Hz across every surface. No code change yet.

Schedule FR-01 as separately attributable upcoming code candidate after #409 EN08a acceptance; do not mix with EN08a or EN10/11 performance change in one A/B. User explicitly authorizes optional application refresh setting; this narrowly supersedes prior no-global-FPS-change guard only for FR-01. Keep ON and same setting across all other energy comparisons including T9b. Acceptance: both settings survive restart/upgrade, toggle while existing lists/animations active, check chat list/channel/group/private/comments/search/settings and archive scrolling, background/return, animation speed, no new idle ticks; 60 Hz device/iPad compatibility, system policies respected; compare requested ranges and actual cadence if available without polling; no claimed battery gain. Maintain SQLite/Ghost/Collector/Live unchanged.

## M3a — cross-app switching priority

See T9b in ENERGY_TEST_PLAN.md and M3a in ENERGY_MONITOR_PROGRESS.md. User reports strong drain/warmth during frequent ChatGPT ↔ Goldgram copy/paste. Keep #409 acceptance unchanged; after it, prioritize targeted lifecycle/UI follow-up EN10/11 and EN15 with matched switch-only vs switch+clipboard, no extra build now. No attribution to a specific chip or app without evidence.


## M3 handoff — 13.12.2026

EN08a candidate published, exact code `051b289f0758d204e4b72ede907115eb9b1a63bc`, [#409](https://github.com/sviridovski/Telegram-iOS/actions/runs/49054595161) in_progress. Verify exact CI/artifacts; isolated batcher and queue fixture PASS only; then targeted paired comments + short channel control per ENERGY_MONITOR_PROGRESS.md. Preserve broad/scoped invalidation and purge barriers, no durable change. No gain claim, no full acceptance. Do not launch another build solely for docs. Continue EN10/11 shadow after acceptance.


## M2 handoff — 13.12.2026

[Results](ENERGY_MONITOR_RESULTS.md) · [Progress](ENERGY_MONITOR_PROGRESS.md). #408 exact control 97eacbf01216cd49f1ed7527f2759e20a80a2c8b, 6 counters exports. Start with EN08a narrow one-queue-turn derived reconcile batching, retain scope/broad repair and purge barriers, then EN10/11 shadow, EN05 shadow, writer coverage before EN06/07. See M2 for source and gates. Do not re-read entire E6 audit; no raw reports in repo. No code change at M2.



Контрольная точка E6, 12.12.2026 MSK. Аудит по доступным данным закончен. Изменены только документы. Пользователь отделил реализацию от исследования. Не запускать сборки или менять код, пока задача остаётся аудитом.

## С чего продолжить при поручении реализации

1. Сверить HEAD проекта sviridovski/Telegram-iOS и push CI именно этого SHA. Рабочая ветка gold-next-243-author-search. На момент анализа #403 ffb526c6c8108ac76f84e973ee5d6bb6bd952cfa, [run 48867656069](https://github.com/sviridovski/Telegram-iOS/actions/runs/48867656069) success. Тему ещё предстоит проверить на iPhone. Не возвращать код к #402. Ветка goldgram-project-docs только для документов.
2. Зафиксировать diff от G = #402 5eb774bdb4dfe329d3d4e6a8bdb292f323932a16 (Swiftgram 13.2, 36907). В H менялись только GoldgramAuthorSearch.swift, prepare_mx.py, test_personal_metadata.py. Внешний Mx 23c980300c3e9c98f39ee2bd073fe83d317e15ba подготавливается скриптом, править воспроизводимый шаблон с проверкой якорей. Список R01–35, строки и критерии в [плане](ENERGY_OPTIMIZATION_PLAN.md). Не трогать чужие последующие изменения.
3. Открыть разделы C, D и особенно **I** [аудита](ENERGY_AUDIT.md). Не перечитывать старую переписку и архивы. [База](ENERGY_BASELINE.md) содержит SQL, источники и семантику. [Журнал](ENERGY_AUDIT_PROGRESS.md) хранит историю. [Протокол](ENERGY_TEST_PLAN.md) задаёт T0–T10.
4. Сначала EN-01 с negative UUID test. EN-02 отдельным изменением стабильности. Не включать ремонт запуска в измеряемую пару. Для энергоэтапа собрать один минимальный Release-кандидат EN-03/04 с исходным поведением, расширенный сбор выключен. Проверить overhead T0/T1. Профилировать на одной версии приложения. Не сравнивать обычный день #402 с тестовой установкой.
5. Первый результат на телефоне — короткая сводка T1/T4/T2/T3. Показать по отдельности секунды, CPU, число экранов и обработок, пропуски, views/reactions equal/changed, snapshots changed, event 0/1/2, вызовы COMMIT и группы, apply, badge resets, extended media, thermal. Не писать события на диск. Согласовать один кандидат по условиям ниже. Тестировать парно. Не включать все флаги одновременно.

## Почему именно этот порядок

Системные данные G — 7715 s жизни процесса, 907.561494 CPU s, written 3.50 GiB, logical 2.65 GiB, 269284 interrupt, в том числе 3628 from platform idle. В пяти отдельных интервалах коалиции B2 за 1700.733 s получилось 2060599296 B written, 1559745069 B выбранных logical-компонент и 154522 interrupt. Это смешанное окно, не чистое чтение. Не складывать его с lifetime и не объявлять NAND. Суточная оценка 11-го зависит от 274972672 B пограничной строки. На P пришлось около 94.6% энергии P+E при 38.22% CPU-времени. Выбор ядра контролирует iOS.

Стеки чтения горячего кода G отсутствуют. Два stackshot зафиксировали suspended/frozen. В старом #387 подтверждён путь nativeEvent → archiveSQL в 24 из 38 доступных сэмплов, потеряно 404. #391 группирует только узкий класс edit. В G при разрешённом захвате просмотры и реакции могут изменить атрибуты полного снимка. Transaction.updateMessage по умолчанию вызывает goldgramPrepareIncoming, затем goldgramSaveSnapshot, goldgramWrite и nativeEvent(event 0). Эта запись проходит отдельно даже при неизменном тексте. Event 0 сам не сбрасывает badges. Иная цепочка идёт от edit/delete к уведомлениям, кэшу и повторному обходу живых узлов. Не смешивать эти два опыта.

|Сигнал в первой сводке|Следующий шаг|Запрет до проверки|
|---|---|---|
|Много равных ответов views, дорогой preprocess|EN-05, проверка wouldSkip и repair|Не пропускать client state, автора, original и readMax|
|Изменившиеся snapshots, преобладает event 0|EN-06 и F1 → EN-07 при равной проекции|Не отбрасывать обновление last_seen_at или метаданных|
|Промахи badge и повторные обходы после edit|EN-08, адресное UI-обновление после commit|Не объединять durable events и receipts|
|Оставшийся набор preview после ухода, пустые timers|EN-09 → EN-10, тест на скрытом канале|Не отключать read history, MTProto и видимые реакции|
|Избыточные apply при малом числе изменений|EN-11, сначала shadow diff и тесты stale update|Не убирать allUpdated повсеместно|
|Серии совместимых edits, низкая доля групп|EN-12 только после оценки потенциального выигрыша|Не добавлять окно потери данных|
|Цена обслуживания, Live, QoS или media подтверждена отдельно|Выбрать один из EN-13…17|Не менять глобальные приоритеты, PRAGMA, FPS или политику кэша|
|Реальная активность Mx legacy, поиска или AI|Соответствующая EN-18…20|Не отключать функции и не отправлять содержимое|
|Нет различимого источника|Сохранить отрицательный результат, проверить coverage и один недостающий счётчик|Не объявлять причиной AOP, батарею или QoS|

## Отдельные блокеры и передача результата

- В G есть отдельный SIGSEGV PID 45806, Mx +0x2ede1c initFileHooks block +124 → NSStringFromClass. Привязан к UUID, причина указателя не установлена. Исключить несогласованный размер массива. PID 45812 — следующий экземпляр. Установки поверх, заморозка и jetsam различаются. Для исторического 0xDEAD10CC владелец не установлен. Не отменять admission, fences и обязательную проверку suspend. Исправление extension #396 проверено CI, остаётся device gate.
- Не отправлять телеметрию, не публиковать дампы, ключи, сетевые реквизиты, содержимое, идентификаторы диалогов или журналы. Только публичные API и диагностические агрегаты. Не менять AOD, лимит зарядки, прошивку или VPN. Не просить перезагрузку. У пользователя нет компьютера. Сборка и проверки в существующем CI, телефон только для необходимого сравнения. Не расширять область доступа к данным.
- Тесты T0 и целевая пара обязательны перед выводом об эффекте. Потери, stale UI, пропущенная доставка и зависания останавливают выпуск. Один отчёт должен содержать run, SHA, build, UUID-покрытие, сценарий, контроль, эффект и шум, непроверенные функции, откат. Если данных о джоулях нет, сообщить CPU s и фактические операции отдельно.
- По завершении каждого значимого этапа одним документационным коммитом обновлять [START_HERE](START_HERE.md), [прогресс](ENERGY_AUDIT_PROGRESS.md) и связанные документы проекта. Проверить сохранённое дерево и содержимое. SHA текущего коммита берётся из GitHub после записи, предшествующий указывать в следующей записи. Не повторять успешные исследования без изменения входов.
