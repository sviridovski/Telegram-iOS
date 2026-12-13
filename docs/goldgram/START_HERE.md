# START_HERE — Goldgram: точка входа в новый чат

**Актуализировано: 13.12.2026.** Это короткий оперативный паспорт. Язык общения — русский, прямо и по делу.

## Energy Optimization · M7 · 13.12.2026

[Шесть отчётов и анализ](./ENERGY_MONITOR_RESULTS.md) · [Точка продолжения](./ENERGY_MONITOR_PROGRESS.md) · [Аудит Astra](./ENERGY_AUDIT.md) · [План](./ENERGY_OPTIMIZATION_PLAN.md) · [Передача](./ENERGY_IMPLEMENTATION_HANDOFF.md) · [База](./ENERGY_BASELINE.md) · [Тесты](./ENERGY_TEST_PLAN.md).

**#408 installed, six reports received, CI SUCCESS, code 97eacbf01216cd49f1ed7527f2759e20a80a2c8b. #405 last generally accepted.** CPU s/min comments40.57/chat28.52/search16.86/channel15.33/video13.74/background active12.90. Comments 111619 CoreList update units, 14333 apply, 29794 inline visits/453 batches; chat highest BEGIN/event0 rate. Mx writer unavailable 6/6; mixed surfaces, no background CPU or physical energy, no causal or savings claim. EN01 full symbols open.

**M3 EN08a #409** `051b289f0758d204e4b72ede907115eb9b1a63bc` [CI SUCCESS](https://github.com/sviridovski/Telegram-iOS/actions/runs/49054595161), IPA 16653033869, user installed and requests continuation. CI fixture PASS; energy A/B/functional acceptance not separately reported. #409 pre-FR control, #405 last generally accepted.

**M3a — новое наблюдение пользователя:** сильный разряд и нагрев слева от камер при частом переключении ChatGPT ↔ Goldgram для копирования/вставки. [Прогресс](./ENERGY_MONITOR_PROGRESS.md), T9b в [протоколе](./ENERGY_TEST_PLAN.md). Приоритетная проверка EN10/11 и EN15 после приёмки #409; не приписывать весь расход Goldgram, не считать фон измеренным. Пока дополнительных тестов и сборок не требуется.

**M4 FR-01 — #410** `fb8066ec6b336722fdc1e8bd6a37e1516168f174` [CI SUCCESS](https://github.com/sviridovski/Telegram-iOS/actions/runs/49069668937), IPA 16658904246, user generally checked. Specific FR cadence/persistence and energy benefit unmeasured. #410 latest generally checked; ON differs from #409 pre-FR baseline.

**M5 EN10a — #411** `8bfcf9975e0eb25e0df367fd99344a920ae52064` [CI SUCCESS](https://github.com/sviridovski/Telegram-iOS/actions/runs/49108060385), IPA 16674268273, user installed; actual gate fixture PASS, specific functional/energy result pending. #410 last generally checked.

**M6 EN11a — #412** `1301b5890e86fb83fd82d1b44bab55441fd65c2f` [CI SUCCESS](https://github.com/sviridovski/Telegram-iOS/actions/runs/49115799193), IPA 16677922978, user installed; real forward/reverse fixture 449 parity cases PASS. Specific device/energy result pending; latest installed rollback/control.

**M7 EN11b — #413** `2143c1f3ff2c2fb4f107b4a29e9e5f4a425b5d84` [CI in_progress](https://github.com/sviridovski/Telegram-iOS/actions/runs/49124045301). Stable-ID row/resize-anchor correction (upstream stale poll) + opt-in bounded history shadow (4 append-only counters; no UI skip). Local model 33024 resolver +267 shadow +2 poll checks, 17 readback PASS. Real iOS/CI/device pending. [M7](./ENERGY_MONITOR_PROGRESS.md).

**CI-01 — скорость сборок:** #412 SUCCESS ~26m32s, Bazel 15m21s, 8274 hits/5 worker, #411 restored, #412 saved, Mx reused. TelegramUI 577.01s of 703.32s critical path. #413 touches shared monitor module, broader rebuild possible. No causal acceleration claim; target 15–20m small warm commit; gates retained. [План](./CI_SPEED_RECOVERY.md).

**История прежней точки входа:** [START_HERE_HISTORY_2026-12-07.md](./START_HERE_HISTORY_2026-12-07.md). Не читать автоматически.

## 1. Где работаем
- Проект Swiftgram Gold / Goldgram, Telegram iOS 13.2.
- Репозиторий: [sviridovski/Telegram-iOS](https://github.com/sviridovski/Telegram-iOS).
- Рабочая ветка: `gold-next-243-author-search`. Не переключаться на устаревшую gold-next.
- Постоянная документация: `goldgram-project-docs`, `docs/goldgram/`. Эта ветка не запускает сборки.
- Перед изменениями сверить HEAD обеих веток, последний CI по точному SHA и релевантные результаты проверки на iPhone. Живой GitHub и подтверждённый тест устройства важнее устаревшего снимка ниже.

## 2. Текущая контрольная точка (заменять, не дописывать историю)
| Что | Состояние |
| --- | --- |
| Последняя рабочая/принятая в проверенных сценариях | #410 CI SUCCESS, пользователь сообщил «Проверил 410 коммит»; общий отзыв, отдельные FR/energy cases не перечислены. #405 previous accepted. |
| Резервный коммит | `f21f770bb312e005806b62f99b553266b6773414` (#310 accepted); #305 прежний общий резерв. |
| HEAD кода | `2143c1f3ff2c2fb4f107b4a29e9e5f4a425b5d84` (EN11b stable row safety + diagnostic shadow; parent #412) |
| Последний CI | [#413](https://github.com/sviridovski/Telegram-iOS/actions/runs/49124045301) in_progress, artifacts pending; [#412](https://github.com/sviridovski/Telegram-iOS/actions/runs/49115799193) SUCCESS installed, IPA 16677922978, symbols 16678395559; #410 last generally checked. |
| Изолированный кандидат | [#316](https://github.com/sviridovski/Telegram-iOS/actions/runs/46309260722), `goldgram-stability-diagnostics`, `94ef6b7e2a0c7484b04019b30b0233d2045d0a6e`; success; [IPA](https://github.com/sviridovski/Telegram-iOS/actions/runs/46309260722/artifacts/15332709571). Установлена и принята по общему отзыву пользователя 30.11; длительная проверка открыта. |
| Блокер | EN-01 additional dSYM access: repo public, coverage INCOMPLETE; P0 #402 SIGSEGV в initFileHooks (EN-02 candidate #405, CI success, общий device feedback positive; exact T10 subcases not evidenced), historical 0xDEAD10CC lock owner unproven; группировка #391 частичная, объём event 0 неизвестен; Jetsam 17 likely long-idle; extension Postbox SIGTRAP symbolicated, #396 narrow fix CI green, device pending. |
| GoldAPI | 1.4.0 unchanged; GGAPI 5 unchanged externally; #322 profile-engine scoped local quota/result envelope, 521 V8 mock JS assertions +33 Swift fixture checks. |
| Следующее действие | Verify #413 exact CI/IPA, shadow/generation fixtures, timing/profile. Brief normal use incl poll/service row, deletion/scroll if possible. EN15 T9b next; one consolidated later diagnostic, no six-test repeats. EN11 candidate counts are not safe-to-skip proof. EN05 and EN04 before EN06/07. |
| Открытые проверки | #301 отдельные OR/словоформы, подсветка/спойлеры, архив, отмена, переход/возврат, DeepSeek; #299 CRUD, сохранение после перезапуска, команды/меню, отмена, лимиты, доступность; #296 реальные оценки новых запросов, перезапуск, лимит/пороги, очистка/отмена/изоляция/периоды отдельно не подтверждены; #295 индивидуальные команды; #293 SSE/Stop/partial и граничные случаи; #292 шаблоны; #291 граничные проверки; #290 ручной импорт/вставка/отмена/негативные случаи; #286 пункт 1, поиск по датам, расширенные разрешения. |
| CI | #413 in_progress EN11b; #412 SUCCESS ~26m32s, native 920.708s, 8274 hits, exact restore/save, Mx reused, TelegramUI 577.01s critical path; #411 SUCCESS ~27m45s, native 940.985s, 8275 hits, exact restore/save, Mx reused, profile TelegramUI 613.56s critical path; #410 SUCCESS ~57m33s native 2860.210s, cache restored/saved, Mx reused, analyze-profile unsupported; #409 SUCCESS ~72m53s log span, Bazel 3777.836s, exact #408 cache restored/saved, Mx reused; user installed. Цель 15–20 мин с действующими проверками. #406 EN-03/04 FAILURE preflight (Bazel/Mx skipped); I3p #407 FAILURE import guard (preflight PASS, #405 cache restored ~3136 MiB); I3q #408 SUCCESS (~74m45s log span, #405 cache restored, native ~58m34s, Mx rebuilt); installed, first mixed background/return report received I3s; controlled T2 pending. #403 Theme Engine foundation success; #402 SUCCESS 52m24s accepted (Bazel 24m36s, #401 restore, Mx rebuilt); #401 SUCCESS 25m57s installed (slow cleanup reported); #400 journal-only Age Retention 1.0 SUCCESS 22m29s (Bazel 2m28s, restored #399, Mx rebuilt), installed; #399 SUCCESS 25m23s (Bazel 2m41s, restored #398, Mx rebuilt), installed; #398 SUCCESS 40m13s (Bazel 20m35s, restored #397, new cache saved); #397 SUCCESS 51m11s (Bazel 29m29s, Mx rebuilt); Notification Extension Fix 1.0: #396 SUCCESS 1h28m22s, UUID-matched symbolication completed, device pending. Background Lifecycle Optimization 1.0a: #395 SUCCESS 29m58s attempt 3, installed; #394 FAILURE 15m51s (window fixture compile, new 11 checks passed). Memory Optimization 1.0a: #393 SUCCESS 30m00s; native fixture passed, Bazel restored #392 and Mx rebuilt, installed. SQLite Lifecycle Fix 2.0a: #392 SUCCESS 29m19s, installed, direct reader fixture passed. SQLite Transaction Optimization 1.0a: #391 SUCCESS 34m04s, installed, native fixture passed; OU UI 3.0c: #390 SUCCESS 32m08s, user checked; OU UI 3.0b: #389 SUCCESS 47m17s, device unverified; OU UI 3.0a: #388 SUCCESS 40m53s, installed and visual scenarios observed; IC 6.0: #387 SUCCESS 33m40s, generally accepted; AI Intelligence 5.0: #386 SUCCESS 40m46s, generally accepted; #385 failed AI preflight 10m22s; Build Optimization 2.0: #384 SUCCESS 12m41s; #383 — SUCCESS 2h11m24s (restore timeout); #382 — SUCCESS, generally device accepted; #381 — SUCCESS, generally device accepted; #380 — SUCCESS, automatic LAN/primary F3/LAN round-trip verified; #379 — SUCCESS, generally device accepted; #378 — SUCCESS; #377 — FAILURE native preflight; #376 — SUCCESS. #375 — SUCCESS, generally accepted. #374 — SUCCESS, generally device accepted. #373 — SUCCESS, generally device accepted. #372 — SUCCESS, generally device accepted. #371 — SUCCESS, generally device accepted. #370 — SUCCESS, generally device accepted. #369 and #368 — SUCCESS, user generally accepted. #367 — SUCCESS, user reported two OU issues. #366 — FAILURE AI preflight. #365 — SUCCESS, user generally checked. #364 — SUCCESS. #363 — SUCCESS, user checked. #362 — FAILURE AI preflight. #358 — SUCCESS. #357 — FAILURE preflight. #356 — SUCCESS. #355 — SUCCESS 21м24с. #354 — SUCCESS 29м29с. #353 — SUCCESS 32м31с. #352 — SUCCESS 33м29с. #351 — SUCCESS 26м53с. #350 — FAILURE 4м28с (AI preflight). #349 — SUCCESS 33м39с. #348 — SUCCESS 33м02с. #347 — SUCCESS 33м30с. #346 — SUCCESS 32м19с. #345 — SUCCESS 29м19с (cache hit rate not inspected). #340 — SUCCESS 37м25с. #315 — 18м35с. #312 — failure 12м13с. #311 — failure 8м38с. #310 — 32м05с. |

## 3. Очерёдность
0. **P0 SQLite Stability Fix 1.0 — выше всех остальных этапов; обязательная проверка на iPhone.**
1. Search & Documents 2.0 — принят в 15 проверенных сценариях #286.
2. Plugin Update Engine — #290 принят в проверенных сценариях. Diagnostics Engine — #291 принят по общему отчёту пользователя. SDK 1.0 — #292 принят по общему отчёту, отдельные проверки открыты. AI Commander 3.0 — Core AI Engine 2.0 #293 принят по общему отчёту, Alpha #294 принят в проверенных сценариях; compact dashboard #295 принят по общему отчёту (плитки настроек по запросу пользователя); Usage & Balance 2.0 — #296 принят по общему отчёту; Workspace 3.1 — #297 UI feedback; #298 Workspace UI 2.0 частично проверен; #299 Workspace UI 3.0 принят по общему отчёту; #300 AI Search Foundation 1.0 CI green, UI принят; движок и SDK продолжать развивать при разработке новых плагинов. Номера следующих CI не резервировать: фиксы могут сдвигать их.
3. **OU 2.x: Dialogue Engine 2.0 #379 generally device accepted; other iterations paused and exhaustive gates remain open.** Follow [OU_INTEGRATION_ROADMAP.md](./OU_INTEGRATION_ROADMAP.md); #356 user accepted, #357 failed, #358 CI SUCCESS installed, #360 installed, #361 installed with regression, #362 failed; #363 accepted; #368 and #369 generally accepted; #370 Memory Center CI SUCCESS, generally device accepted. P0 absolute. Other Personal AI 5.3/5.4 and AI Intelligence 5/6 remain paused.
4. **Current approved development order: LOCAL non-AI cleanup features per 11.12.2026 user request. #397 navigation → #398 Own Messages → #399 dedicated cleanup screen → #400 journal-only age retention → #401 exact replay protection → #402 adaptive public/private retention and 5000 own search accepted → #403 Theme Engine foundation (explicit user approval); native snapshot fence still open. P2 Stability Monitor explicitly DEFERRED.** User explicitly paused OU polish, Semantic Search and all new feature work on 10.12.2026. #390 accepted functional baseline. Only the explicitly requested local cleanup features resume; AI/OU/Semantic Search stay paused. No speculative SQLite stability changes; existing privacy and durability boundaries unchanged.
5. Исторический утверждённый план AI Search (5.0 возобновлён, 6.0 следующий после приёмки): Foundation 1.0 (#300) → Foundation 2.0 (#301 принят по общему отзыву: альтернативные термины/дедуп, словоформы, жёлтая подсветка внутри открытого сообщения) → AI Intelligence 1.0–6.0 (утверждено: #302 green, #303 выбор/анализ принят, #304 частично проверен, #305 принят по общему отзыву, #306 CI green, #307 эталонный UI и автоматическая выборка в CI, затем сравнение каналов, комментарии, многоэтапный анализ, единый центр) → Archive Reliability 2.0 → Semantic Search (только явно выбранные допустимые данные). Не добавлять произвольные новые функции раньше этих этапов без согласования. Критические ошибки и CI исправлять своевременно.

## 4. Какие документы читать
В новом чате сначала этот файл, затем сверка GitHub. **Не читать всю историю автоматически.** Открывать только релевантные заголовки/диапазоны строк; старые разделы не пересматривать, если они не нужны.
| Задача | Источник |
| --- | --- |
| Уточнить текущий статус, SHA, CI, условия приёмки | [CURRENT_STATUS.md](./CURRENT_STATUS.md), верхняя таблица и запись нужного этапа |
| Архитектура, SQLite, Collector, Live Bridge, Ghost | [PROJECT_CONTEXT.md](./PROJECT_CONTEXT.md), тематический раздел |
| Ошибка, аналогичный фикс, восстановление | [DECISIONS_LOG.md](./DECISIONS_LOG.md), поиск по симптому/номеру CI |
| Порядок развития | [PRIORITY_ROADMAP.md](./PRIORITY_ROADMAP.md), актуальные приоритеты; [OU_INTEGRATION_ROADMAP.md](./OU_INTEGRATION_ROADMAP.md), матрица OU 2.x |
| Работа над движком | [PLUGIN_ENGINE_2_ROADMAP.md](./PLUGIN_ENGINE_2_ROADMAP.md), нужный этап и критерии |
| Методы и ограничения GoldAPI | [GOLDAPI_1_REFERENCE.md](./GOLDAPI_1_REFERENCE.md), нужная версия/метод |
| Разработка и проверка плагинов | [SDK_DEVELOPER_GUIDE.md](./SDK_DEVELOPER_GUIDE.md), актуальные шаблоны и контракт |
| AI Commander 3.0 | [AI_COMMANDER_3_PLAN.md](./AI_COMMANDER_3_PLAN.md), предложенный план и критерии |
При расхождении сверить первичный код, CI, подтверждение пользователя и последние решения. Не считать планы реализованными.

## 5. Неизменные правила
- Сохранить существующую SQLite (без сброса/второй БД), Ghost и приватность, независимый Collector на iPhone 8 и Live Bridge; версии развёрнутых скриптов проверять перед изменением. Не публиковать ключи, сессии, приватные сообщения, персональные ID и сетевые секреты.
- Не расширять доступ к секретным, защищённым, одноразовым и исключённым данным. Раздельные разрешения плагинов, явное согласие на внешнюю передачу, ручная отправка сообщений.
- Точечные правки, тесты, проверка HEAD перед записью, подтверждение результата GitHub. Отдельно различать локальные тесты, успешный CI, проверку на iPhone.
- Не запускать сборки ради документации. Не обещать фоновые действия или успешный результат до проверки.

## 6. Обязательное постоянное обновление
**После каждого коммита кода, результата CI, подтверждённого теста пользователя, обнаруженной существенной ошибки или изменения плана обновляй START_HERE.md в ветке goldgram-project-docs.** Это постоянная запись между чатами, а не разовый промпт.
- Перезаписывать актуальную таблицу, следующий шаг, блокеры и очередь; удалять устаревшие строки, сохранять постоянные правила. Не превращать START_HERE в длинный журнал: ориентир до 100 строк.
- В том же документационном коммите обновлять CURRENT_STATUS (статус), DECISIONS_LOG (добавлять историю/доказательства), PROJECT_CONTEXT (только архитектурные изменения), roadmap и справочник API (только если затронуты).
- Проверять сохранение по HEAD ветки и содержимому/списку изменённых файлов; сообщать пользователю точный SHA документационного коммита. Если запись не удалась, явно сообщить об этом, не утверждать, что сохранено.
- При входе из нового чата не записывать фиктивный прогресс. Если GitHub изменился — синхронизировать факты. Если пользователь просит только консультацию, не создавать коммит без изменения состояния проекта.

## 7. Обязательный отчёт по каждой сборке для пользователя
После КАЖДОЙ сборки (при публикации кандидата и при получении результата CI, включая исправления и неудачные сборки) обязательно дать на русском понятный отчёт, не ограничиваясь SHA, ссылкой и техническими деталями. Сравнивать с последней успешно установленной/проверенной сборкой, отдельно пояснять изменения относительно непосредственного предыдущего коммита, если он упал или не был установлен.
- Номер, название, назначение, статус CI, фактическое время и ссылка на сборку/IPA (когда доступны), результат кэширования и причина задержки, если установлена.
- Что именно нового, какие ошибки исправлены, практическая польза, какие компоненты не менялись; для технического коммита прямо сказать, если новых пользовательских функций нет.
- Где искать функцию: точный путь по меню, названия кнопок и пошаговый пример на допустимых данных; если UI не изменён, не выдумывать новый путь.
- Короткий конкретный чек-лист проверки на iPhone с ожидаемым результатом каждого пункта, важные регрессии, ограничения, установка/откат при необходимости. При падении CI объяснить причину и не предлагать несуществующую IPA.
- Разделять подтверждённые тесты, CI, факт установки и реальную проверку функции пользователем; не считать их взаимозаменяемыми. Не перегружать повторными проверками уже принятых функций. Сохранять текущий чек-лист в CURRENT_STATUS.md, итог и замечания — в DECISIONS_LOG.md. Правило действует во всех новых чатах проекта без напоминаний.
