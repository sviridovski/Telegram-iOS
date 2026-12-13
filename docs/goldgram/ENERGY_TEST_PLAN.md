# Goldgram · протокол измерений для iPhone и CI

12.12.2026 · [План EN](ENERGY_OPTIMIZATION_PLAN.md) · [Наблюдения без контроля](ENERGY_BASELINE.md). Это будущая методика. Тесты T на телефоне пока не проводились. B2 не служит вариантом A.

## Что реально сделать без компьютера

Сейчас доступны сравнение поведения, скриншоты iOS, ручные границы сценариев и системные отчёты при их наличии. После EN-03/04 добавить выбор сценария и «Начать / Остановить» прямо в приложении. Выбор экрана не должен удерживать список видимым. Начинать отсчёт по фактическому появлению нужного экрана, заканчивать при выходе, не включать чтение итогов и экспорт. Для T8/T9 нужны явные маркеры lifecycle. Показывать только сводку после теста. Не добавлять диагностический HUD, запись экрана или частый polling.

**Короткая первая серия** — T1 список 120 s, T4 текст 180 s, T2 канал 180 s, T3 комментарии 180 s. Один проход занимает около 11 минут чистого наблюдения. Выполнить один раз на A, выбрать один механизм по сводке. Затем на A и B повторять лишь целевой сценарий и короткую контрольную пару. T5–T10 по изменённому механизму. Никакой обязательной серии суточных прогонов или новых sysdiagnose для каждого экрана.

### Контроль

- iPhone16,2, A17 Pro, iOS 27.2.1 (24B156), тот же аккумулятор, одинаковый чехол, место, освещение, положение, громкость и источник сети. В сравнении без внешнего питания, близкий заряд (разница на старте ≤5 п.п.), одинаковый системный Low Power, фиксированная сопоставимая яркость. AOD, лимит зарядки, прошивку и VPN не менять. Не перезагружать. Не связывать опыт с AOP PANIC.
- Сохранить исходные настройки из F и режимы захвата, LAB, Live, число аккаунтов, одинаковое состояние фоновой SSH-сессии и других приложений. Не пользоваться другими приложениями внутри измерения, кроме T8/T9. Смена Wi-Fi/сотовой сети, маршрута VPN, звонок, загрузка файла или установка в середине → пометить вмешательство. Не сравнивать с чистой парой. Проверка звонка идёт отдельно.
- Одинаковый тип подписи, оптимизация Release, сборка и конфигурация. Предпочтителен один IPA с переключением A/B до создания исследуемого владельца, без смешения очередей и кэшей. Для разных IPA указать обе пары build/SHA, проверить diff. Установка поверх, первый запуск, миграция и прогрев — отдельный T10. Не переустанавливать между обычными повторами. Для изменения DDL два варианта в одной рабочей БД не переключать. Сначала изолированные одинаковые копии синтетической базы в CI.
- Открыть одинаковый контент, один раз прогреть прокруткой, вернуться к одному якорю, дождаться данных и выдержать 60 s до старта. Кэш «тёплый» подтверждать по hit/fetch. Отдельная пара для ранее не открытых сопоставимых данных. Не очищать общий кэш. Вариант «холодный» без проверки обозначить unknown. Не публиковать название канала, ссылку, материал или идентификаторы.
- Начинать из одинакового thermalState, предпочтительно nominal, без остаточного нагрева. Дать устройству остыть естественно. Записать переходы состояния и субъективную оценку 0–3 до и после. При serious/critical, предупреждении, дискомфорте либо сбое прекратить серию, сохранить как нежелательный результат. Не исключать нагрев, возникший во время корректного опыта, из итогового анализа.

## T0 · Проверки разработки и CI

Ветка кода, только при реализации. В .github/workflows/build.yml G L74–138 уже есть три параллельных preflight, компиляция Swift fixture, проверка SDK и тесты. Не запускать отдельные сборки ради документации. Сохранить существующие ограничения памяти, статусы всех процессов и прежние проверки. Короткие команды из корня проекта в окружении CI, в дополнение к полному штатному workflow.

~~~bash
set -euo pipefail
d=build-system/gold-next
for test in test_sqlite_schema test_sqlite_edits test_sqlite_reader test_sqlite_clear_history test_native_writer_sql test_native_write_boundary test_collect_dsyms run_retention_guard run_postbox_snapshot_codec run_window_drain run_notification_handoff run_background_completion run_background_residency run_deletion_scan_lifecycle run_fast_resume
do
  python3 "$d/$test.py"
done
swiftc "$d/GoldgramHistoryStore.swift" "$d/test_native_capture.swift" -o "$RUNNER_TEMP/gg-native"
"$RUNNER_TEMP/gg-native"
~~~

**Новые fixture, пока отсутствуют.** Включить в существующие проверки при реализации конкретного ID.

1. Виртуальная очередь, controllable clock, 0/1/2 владельца, hide/show, nil range и stale callback, 100 повторов deinit. Отсутствие удержания controller и таймера. Сравнить state machine по журналу только синтетических enum.
2. StoreMessage — одинаковый текст и меняющиеся только views, replies, reaction, затем 100 равных ответов, late original, edit, duplicate, delete, повтор после ack, потерянный snapshot, выключенный capture с уже retained. Сравнить поля, отказоустойчивость и количество операций каждого звена I. Принудительно проверить отсутствие Mx и pending fallback, истечение, disk full, две учётные записи, timeouts и purge. Не раскрывать реальные данные.
3. SQLite — создать временную БД по текущей схеме, два прогона на одинаковой последовательности и фиксированном времени. Записать sqlite_version, compile options, page size, journal mode, начальное состояние, число транзакций, WAL, total_changes, время и VM steps. Воспроизвести F1/F2 по разделу A, затем нагрузки с разной долей дубликатов, 1k/10k/27k, uniform и burst. Сверить канонически отсортированные все строки обеих БД с эталоном, totals, версии, receipt, последовательность, видимость при restart, integrity_check = ok и пустой foreign_key_check. Прерывать только fixture между стадиями. Не копировать БД пользователя.
4. UI — CoreList и ListView, nested update опроса с удалением, переносом и resize, stable IDs и соседями, RTL, Dynamic Type, смена темы, альбом, спойлер, edited/deleted, закреплённое, непрочитанное, перевод, повторное использование. Сравнить конечную модель, якорь, видимость меток и последовательность read states. Отдельная проверка движения и кадров на реальном iPhone. Результат runner не переносить на A17.
5. Monitor — одинаковая последовательность при off/счётчиках/выборке. Mock duplicate и mixed-build payload, отсутствие API, поздний callback, смена generation, saturation, отмена, ноль длительности. Проверить whitelist экспортируемых полей с тестовыми маркерами в тексте, имени, URL и ошибках. Метрики выдаются только после ручной команды. Проверить границы privacy manifest. Две сборочные конфигурации с fallback, UUID каждого slice и отказ от неверного dSYM по EN-01.
6. Тестировать отдельно оптимизированный Release, debug и средства проверки гонок при наличии runner. Подтверждать итоговым IPA, полным SHA, run/attempt, результатом каждого preflight и скачиваемостью артефактов. Логи только агрегированные. Отсутствующий runner/SDK → явно skipped. Повторять после сбоя лишь при установленной причине.

## Матрица устройства

|ID|Действие и длительность|Основные показатели и контроль результата|
|---|---|---|
|T1|Список чатов 120 s без жестов. Та же вкладка, фильтр и позиция. Сперва A/A. Для EN-03 три режима измерений с одним минимальным начальным и конечным замером|CPU s/min, эмиссии, root preload, фоновые владельцы, thermal. При raw off нет корневых кандидатов, список актуален|
|T2|Канал с одинаковым набором текстовых постов, счётчиками и реакциями. 180 s без жестов. Отдельно 6 одинаковых свайпов через 10 s на том же участке|views/reactions issued, equal, snapshots, event 0/1/2, commits, apply, CPU, время до готовности. Не смешивать покой и движение. Проверить счётчики и переход к обсуждению|
|T3|Открыть одну ветку. 30 s ожидания, 12 коротких свайпов по одному каждые 5 s, затем 90 s покоя. Вернуться к посту|Появление и teardown двух владельцев, prefetch, updates/apply, медиа, read state, p95 layout, позиция возврата. Зафиксировать число загруженных строк и новых ответов|
|T4|Статичный тёплый текст без медиа 180 s. Второй короткий вариант — показать preview, увести полностью за экран, ждать 70 s, вернуть. Если preview недоступен, второй вариант только T0|Таймеры на видимом и скрытом, кандидаты, callbacks и фактические RPC, простои, CPU, активные анимации. Ноль callback ушедшего набора с учётом уже отправленных|
|T5|120 s одинаковых миниатюр, открыть фото, вручную запустить 15 s видео, закрыть. Отдельно открыть и закрыть медиацентр и вернуться к тексту на 60 s|hit/miss, fetch B, decode, DCT, link/copy, touch, фоновые загрузки с причиной. Нет автозапуска, повторного звука, артефактов или потери ручного воспроизведения|
|T6|120 s на заранее выбранных доступных сообщениях. Одинаковый запрос, исключение, поиск автора в чате и везде, переход и назад. Отдельно отменить на второй странице и ждать 30 s|Страницы, дубли, задержка, generation и остаточные запросы, правильный автор, фильтры, позиция и изоляция. Поиск по 5000 — синтетически T0|
|T7|Mock SSE 60 s и 30 s после Stop. Отдельно пассивное открытие профилей и выход. Для разных провайдеров одинаковый mock. Реальный платный запрос не нужен|parser events, UI apply, pages/index commit, фаза completion. После отмены нет новых запросов от старого stream. Сохраняются частичный ответ, профиль, квота и согласие|
|T8|Из канала уйти на экран «Домой» на 180 s без принудительного закрытия. Отдельно — с обычным входящим уведомлением или активной передачей при наличии|Причины background, admission, drain pending, таймаут, expiration, завершение, данные после возврата. Не считать все 180 s CPU-работой. Не отключать push или связь|
|T9|Вернуться после T8, отметить первый интерактивный кадр, держать 60 s. Три коротких перехода туда и обратно как отдельный стресс-тест|Один foreground recovery, нет накопления timers, readers или повторной выдачи cursor. Ответы секций, звонки, вторичный аккаунт, состояние VPN и Live не нарушены|
|T10|Отдельная установка поверх принятой сборки при необходимости выпуска, затем обычный холодный запуск, проба выбора документа. Для repeat launch использовать следующие естественные запуски|build и конфигурация, открытие БД, восстановление, темы, время готовности, Mx crash, журнал выходов. Обновление не классифицировать аварией. Не удалять приложение|

### Метрики и принятие

Для короткой пары SOL добавить в диагностический стенд два граничных вызова публичного [getrusage(RUSAGE_SELF)](https://developer.apple.com/library/archive/documentation/System/Conceptual/ManPages_iPhoneOS/man2/getrusage.2.html) из SDK Darwin. Проверить на runner и в конкретном IPA. CPU s = Δ(ru_utime + ru_stime) с учётом tv_usec / 1e6. Не применять ru_oublock как байты, context switches как wakeups или wall как CPU. Только один непрерывный экземпляр процесса. Код ошибки, рестарт, обратный ход или отсутствие API → N/A. Для T1 off два граничных вызова делает одинаковый минимальный стенд вне отключённого monitor. Сравнить также с чистым release в CI. На разных процессах сводки не склеивать.

- Первичный показатель объявить до теста. T2/T4 CPU s/min активного времени, T3 CPU s на 100 показанных строк и p95 применения, архив commits на 100 принятых событий и WAL на 100 эквивалентных входов в fixture. Показать абсолютные числа, длительность и число отказов. Проверять равенство объёма выполненной полезной работы. Результат «быстрее» при пропущенных сообщениях недействителен.
- Для внешнего Powerlog применять B2 только при покрытии границ, одной сборке и отсутствии соседнего сценария. Не распределять смешанную пятиминутную строку пропорционально по коротким тестам. Отдельно системные interrupt/s, idle/s, logical, byteswritten, P/E J/min при наличии сравнимых снимков. Без них N/A. Для системной проверки допускается один длинный контроль после отбора кандидата, при наличии разрешённых данных. Не создавать серию архивов. MetricKit с суточным окном — вторичная проверка, Settings — контекст.
- Сначала A/A на неизменном варианте для шума. Наиболее важный эксперимент последовательно AB затем BA с охлаждением и тем же прогревом. При разнонаправленном эффекте или превышении разброса сделать одну дополнительную пару, затем остановиться с выводом «неопределённо». При несопоставимой активности пометить, не подбирать удобные интервалы. Два совпавших направления дают предварительный сигнал, не статистическую гарантию.
- Для каждой валидной пары rate = count × 60 / activeSeconds, улучшение = 100 × (A − B) / A. При A=0 только абсолютная разница. Публиковать медиану парных изменений, диапазон и все размеры выборки. Для нулевых значений и небольших чисел важнее точное число лишних действий. Для p95 нужен достаточный набор (ориентир ≥100 событий, иначе указать максимум и n). Для гистограммы указывать верхнюю границу корзины.
- Стартовый бюджет monitor — ≤2% дополнительного CPU в детерминированном нагруженном прогоне, ≤256 KiB сводки, 0 периодических таймеров, 0 сетевых отправок и 0 записей на событие. Если A/A шумнее бюджета, отдельно измерить длинную синтетическую последовательность в CI и отметить неопределённость iPhone. Не объявлять overhead нулевым.
- Ворота выпуска — эффект больше разброса A/A и целевого порога выбранного EN, p95 latency/layout не ухудшается более чем на 5% за пределами шума, нет видимой потери плавности, роста числа зависаний, thermal severity или систематического увеличения памяти. При сигнале регрессии остановить продвижение. Любая потеря данных, лишняя отправка, lock при suspend, неверное чтение, новый crash, нарушение звонка, пуша, нескольких аккаунтов или VPN → отключение кандидата независимо от экономии. Если сценарий не проверен, статус pending.

## Карточка одного результата

~~~text
EN / T / вариант / порядковый номер / полные SHA / run / build / Release
сценарий / backend / состояние кэша / маски настроек / thermal до и после
длительность и coverage / жесты / новые строки / вмешательства / generation valid
CPU s / commits и events / WAL fixture B / measured logical B и источник
таймеры, RPC, update, apply / p95 и n / interrupt и idle только системные
ошибки, пропуски и unknown / функциональные проверки / статус / причина отката
~~~

Публиковать только обезличенную сводку с разрешёнными полями. Сохранить все исключённые пары с категорией причины. Не прикладывать исходные архивы, экспорт личных журналов или снимки экрана с перепиской.

## M3a · 13.12.2026 · User observation: rapid cross-app copy/paste

User reports pronounced battery drain and localized warmth to the left of the rear camera block during frequent switching between ChatGPT and Goldgram/Swiftgram to copy and paste messages in both directions. Qualitative observation, not a temperature measurement or proof of Goldgram-only attribution; ChatGPT, networking, display, keyboard, clipboard and system transition work may contribute. Do not equate housing warmth with a particular chip or AOP PANIC. No message contents stored.

Relevant #408 mixed background/return report: 382.712 active s / 568.825 elapsed s, CPU 82.288 s (12.90 s/min active), 186.113 s unmeasured pauses, 41 omitted ledger segments; 523 CoreList transactions (333 no-item), 26786 update units, 859 apply, 480 displayedRange (60 empty), 5383 BEGIN/5381 COMMIT, 44 inline reconciliation batches/1980 visits. This report does not isolate copy/paste, each resume or actual background CPU; session aggregates are not causal evidence. User has not explicitly established that the six-report background test was the identical cross-app workload. Repeated resume work, retained subscriptions, list/keyboard/input layout and archive/Live reopen are hypotheses only. ChatGPT's CPU is outside Goldgram getrusage.

Add T9b as a separate high-priority real-use scenario for EN10/11 and EN15 lifecycle follow-up, after current #409 EN08a targeted acceptance; no extra build or mandatory retest now. When needed, compare matched 180 s wall-time workloads: same chat/draft, same network/settings/brightness, fixed ~6 cross-app round trips with identical non-sensitive copied/pasted text (no send required), versus same switching without clipboard operations; if necessary stationary draft control. Match dwell times, initial thermal state and device conditions; avoid AI response generation in the paired isolation test, then optionally natural-use reproduction. Record active vs elapsed time, number of switches, CPU/active minute, per-cycle counts, thermal state, UI/inline/SQLite counters. Current monitor cannot isolate resume windows or other-process CPU; if needed add bounded lifecycle aggregate counters and a single short per-resume foreground bucket on existing hooks, no polling or background tasks. Whole-device battery/heat attribution needs independent evidence; no predicted battery savings. Keep #409 isolated and EN08a acceptance unchanged.
