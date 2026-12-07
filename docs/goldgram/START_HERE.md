# START_HERE — Goldgram: точка входа в новый чат

**Актуализировано: 08.12.2026.** Это короткий оперативный паспорт. Язык общения — русский, прямо и по делу.

08.12.2026 — user reports #376 build ready; verified CI #376 SUCCESS and exact pre-change HEAD `03b8645b9018a69f1ba365db5d638ffe8ebc8e64`; no separate device acceptance of Archive Reliability 2.0a claimed. User authorized separate Goldgram Bridge Routing 2.0 candidate #377 and requested same warmed build cache; code `0d784f30a4cd7cdd69c7255ab6520f9d6bc814f7`, direct parent #376, exact working HEAD and sole three changed paths verified (GoldgramHistoryStore.swift, GoldgramArchiveScreen.swift, test_sqlite_reader.py). [CI #377](https://github.com/sviridovski/Telegram-iOS/actions/runs/47946245751) queued at checkpoint. #376 Bazel cache restore/save stages succeeded; workflow and cache key definitions unchanged, #377 actual hit and duration not verified. Per-account four numeric IPv4:port routes LAN / new primary F3 / existing secondary F3 / optional RUVDS; LAN and primary required, optional secondary/reserve can be cleared, canonical defaults and legacy host normalized, explicit confirmation before saving editable route list. Invalid persisted route list fails closed, no silent revival of retired RUVDS. New manual key separate, legacy host mirrored only for older compatible endpoint; older binary cannot use new relay and should not be used after retirement without checking old route config. Manual choice disables automatic fallback; removing current manual endpoint explicitly selects LAN as UI explains. Auto LAN on Wi-Fi, primary then secondary/reserve on qualifying network failures with per-endpoint cooldown and existing backoff; remote pin mismatch stops, existing local pin failure fallback independently requires same pin; HTTP errors/rate limit preserved, redirects rejected. Account scope and existing Keychain secret, PIN, SQLite schema, capture permissions, committed cursors, single timer/in-flight gate and #376 lifecycle wiring retained. No server, collector, bridge daemon, VPN, OU, DeepSeek or workflow changes. 25 local Swift pure route-policy checks passed (exact copied source body length 3629/hash31 2976125711), 23 static source checks passed; new CI fixture added to existing reader script; full Python suite/iOS compilation and device tests not yet verified. Next: verify #377 CI/IPA, test settings persistence, manual LAN, new primary and existing secondary on Wi-Fi/LTE using authorized ordinary synthetic test messages without fallback, check TLS/auth/cursors, relaunch without opening archive (#376), then disable RUVDS field and confirm no requests to retired route. New SSH tunnel/HAProxy permanent startup and >=24h observation must be confirmed before RUVDS closure; user intends to close only if tests pass. No automatic server shutdown. P0 SQLite absolute; return to Archive Reliability controlled tests after migration.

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
| Последняя рабочая/принятая в проверенных сценариях | #375 CI SUCCESS, user reports installed and continues; general acceptance. P0 open. |
| Резервный коммит | `f21f770bb312e005806b62f99b553266b6773414` (#310 accepted); #305 прежний общий резерв. |
| HEAD кода | `0d784f30a4cd7cdd69c7255ab6520f9d6bc814f7` (#377 Bridge Routing 2.0) |
| Последний CI | [CI #377](https://github.com/sviridovski/Telegram-iOS/actions/runs/47946245751) queued; #376 SUCCESS (device acceptance pending); #375 SUCCESS, generally accepted. |
| Изолированный кандидат | [#316](https://github.com/sviridovski/Telegram-iOS/actions/runs/46309260722), `goldgram-stability-diagnostics`, `94ef6b7e2a0c7484b04019b30b0233d2045d0a6e`; success; [IPA](https://github.com/sviridovski/Telegram-iOS/actions/runs/46309260722/artifacts/15332709571). Установлена и принята по общему отзыву пользователя 30.11; длительная проверка открыта. |
| Блокер | P0 открыт. Первичная функциональная проверка #315 успешна по трём названным сценариям, 0xDEAD10CC требует длительной проверки на iPhone. Один из подтверждённых эпизодов произошёл до 72ч с загрузки. |
| GoldAPI | 1.4.0 unchanged; GGAPI 5 unchanged externally; #322 profile-engine scoped local quota/result envelope, 521 V8 mock JS assertions +33 Swift fixture checks. |
| Следующее действие | Verify #377 CI/IPA → manual route tests (LAN/new F3/existing F3) and auto failover, settings persistence, #376 foreground regression → permanent tunnel + HAProxy and >=24h soak before RUVDS retirement → resume controlled Archive Reliability tests. SQLite P0 absolute. |
| Открытые проверки | #301 отдельные OR/словоформы, подсветка/спойлеры, архив, отмена, переход/возврат, DeepSeek; #299 CRUD, сохранение после перезапуска, команды/меню, отмена, лимиты, доступность; #296 реальные оценки новых запросов, перезапуск, лимит/пороги, очистка/отмена/изоляция/периоды отдельно не подтверждены; #295 индивидуальные команды; #293 SSE/Stop/partial и граничные случаи; #292 шаблоны; #291 граничные проверки; #290 ручной импорт/вставка/отмена/негативные случаи; #286 пункт 1, поиск по датам, расширенные разрешения. |
| CI | Цель 15–20 мин с действующими проверками. #377 — queued; #376 — SUCCESS. #375 — SUCCESS, generally accepted. #374 — SUCCESS, generally device accepted. #373 — SUCCESS, generally device accepted. #372 — SUCCESS, generally device accepted. #371 — SUCCESS, generally device accepted. #370 — SUCCESS, generally device accepted. #369 and #368 — SUCCESS, user generally accepted. #367 — SUCCESS, user reported two OU issues. #366 — FAILURE AI preflight. #365 — SUCCESS, user generally checked. #364 — SUCCESS. #363 — SUCCESS, user checked. #362 — FAILURE AI preflight. #358 — SUCCESS. #357 — FAILURE preflight. #356 — SUCCESS. #355 — SUCCESS 21м24с. #354 — SUCCESS 29м29с. #353 — SUCCESS 32м31с. #352 — SUCCESS 33м29с. #351 — SUCCESS 26м53с. #350 — FAILURE 4м28с (AI preflight). #349 — SUCCESS 33м39с. #348 — SUCCESS 33м02с. #347 — SUCCESS 33м30с. #346 — SUCCESS 32м19с. #345 — SUCCESS 29м19с (cache hit rate not inspected). #340 — SUCCESS 37м25с. #315 — 18м35с. #312 — failure 12м13с. #311 — failure 8м38с. #310 — 32м05с. |

## 3. Очерёдность
0. **P0 SQLite Stability Fix 1.0 — выше всех остальных этапов; обязательная проверка на iPhone.**
1. Search & Documents 2.0 — принят в 15 проверенных сценариях #286.
2. Plugin Update Engine — #290 принят в проверенных сценариях. Diagnostics Engine — #291 принят по общему отчёту пользователя. SDK 1.0 — #292 принят по общему отчёту, отдельные проверки открыты. AI Commander 3.0 — Core AI Engine 2.0 #293 принят по общему отчёту, Alpha #294 принят в проверенных сценариях; compact dashboard #295 принят по общему отчёту (плитки настроек по запросу пользователя); Usage & Balance 2.0 — #296 принят по общему отчёту; Workspace 3.1 — #297 UI feedback; #298 Workspace UI 2.0 частично проверен; #299 Workspace UI 3.0 принят по общему отчёту; #300 AI Search Foundation 1.0 CI green, UI принят; движок и SDK продолжать развивать при разработке новых плагинов. Номера следующих CI не резервировать: фиксы могут сдвигать их.
3. **OU 2.x feature/stability iteration paused after #375 general acceptance; exhaustive gates remain open.** Follow [OU_INTEGRATION_ROADMAP.md](./OU_INTEGRATION_ROADMAP.md); #356 user accepted, #357 failed, #358 CI SUCCESS installed, #360 installed, #361 installed with regression, #362 failed; #363 accepted; #368 and #369 generally accepted; #370 Memory Center CI SUCCESS, generally device accepted. P0 absolute. Other Personal AI 5.3/5.4 and AI Intelligence 5/6 remain paused.
4. **Archive Reliability 2.0 — after the user-approved #377 routing/migration checkpoint, except critical P0 incidents.** Investigate immediate foreground sync without opening archive, existing Collector/Live import and inline update; bounded OS-granted background opportunities only.
5. Исторический утверждённый план AI Search (5/6 сейчас на паузе): Foundation 1.0 (#300) → Foundation 2.0 (#301 принят по общему отзыву: альтернативные термины/дедуп, словоформы, жёлтая подсветка внутри открытого сообщения) → AI Intelligence 1.0–6.0 (утверждено: #302 green, #303 выбор/анализ принят, #304 частично проверен, #305 принят по общему отзыву, #306 CI green, #307 эталонный UI и автоматическая выборка в CI, затем сравнение каналов, комментарии, многоэтапный анализ, единый центр) → Archive Reliability 2.0 → Semantic Search (только явно выбранные допустимые данные). Не добавлять произвольные новые функции раньше этих этапов без согласования. Критические ошибки и CI исправлять своевременно.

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
