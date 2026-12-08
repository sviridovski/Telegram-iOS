# START_HERE — Goldgram: точка входа в новый чат

**Актуализировано: 08.12.2026.** Это короткий оперативный паспорт. Язык общения — русский, прямо и по делу.

08.12.2026 — #379 OU Dialogue Engine 2.0 candidate, user explicitly authorized on top of successful #378. Code `7c1a6504ed3e8a786e88d16b2480700b1c30f403`, [CI #379](https://github.com/sviridovski/Telegram-iOS/actions/runs/47971482914) queued; exact HEAD/three changed paths verified. Personal OU restores saved model and matching profile revision automatically, explicitly changes model/profile within same dialogue with new paid-send confirmation, preserves history/UUID/memory and rename via navigation title/history. Defaults/native Telegram separate; missing model or changed/deleted profile requires explicit selection, no invented old prompt. Original page ownership unchanged, optional continuationScope uses record format 3; old #378 cannot read it after scope change (do not downgrade; forward fix). Rename preserves draft; switch between dialogues blocks unsaved text. First-question empty-prefix fork requires matching defaults when saved scope differs. 280 static literal terms passed; 6 mock Swift scope cases passed before final helper extraction; full CI/device unverified. See CURRENT_STATUS/OU_INTEGRATION_ROADMAP. #378 [CI](https://github.com/sviridovski/Telegram-iOS/actions/runs/47952431757) SUCCESS, IPA 16125735389; route delivery/device acceptance pending. #377 native preflight failure fixed by #378; workflow/cache unchanged, actual #379 cache hit unknown. Next verify #379 CI and iPhone OU and route regression, then permanent tunnel/HAProxy and >=24h soak before RUVDS retirement. P0 SQLite absolute; resume controlled Archive Reliability tests afterward. No server changes.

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
| HEAD кода | `7c1a6504ed3e8a786e88d16b2480700b1c30f403` (#379 OU Dialogue Engine 2.0) |
| Последний CI | [#379](https://github.com/sviridovski/Telegram-iOS/actions/runs/47971482914) queued; #378 SUCCESS, IPA 16125735389; device checks pending; #377 FAILURE native preflight. |
| Изолированный кандидат | [#316](https://github.com/sviridovski/Telegram-iOS/actions/runs/46309260722), `goldgram-stability-diagnostics`, `94ef6b7e2a0c7484b04019b30b0233d2045d0a6e`; success; [IPA](https://github.com/sviridovski/Telegram-iOS/actions/runs/46309260722/artifacts/15332709571). Установлена и принята по общему отзыву пользователя 30.11; длительная проверка открыта. |
| Блокер | P0 открыт. Первичная функциональная проверка #315 успешна по трём названным сценариям, 0xDEAD10CC требует длительной проверки на iPhone. Один из подтверждённых эпизодов произошёл до 72ч с загрузки. |
| GoldAPI | 1.4.0 unchanged; GGAPI 5 unchanged externally; #322 profile-engine scoped local quota/result envelope, 521 V8 mock JS assertions +33 Swift fixture checks. |
| Следующее действие | Verify #379 CI/IPA → OU resume/switch/rename/consent/relaunch and Telegram/DeepSeek regression on iPhone; #378 routing tests remain open (LAN/new F3/existing F3, auto failover, persistence, #376 foreground regression) → permanent tunnel + HAProxy and >=24h soak before RUVDS retirement → resume controlled Archive Reliability tests. SQLite P0 absolute. |
| Открытые проверки | #301 отдельные OR/словоформы, подсветка/спойлеры, архив, отмена, переход/возврат, DeepSeek; #299 CRUD, сохранение после перезапуска, команды/меню, отмена, лимиты, доступность; #296 реальные оценки новых запросов, перезапуск, лимит/пороги, очистка/отмена/изоляция/периоды отдельно не подтверждены; #295 индивидуальные команды; #293 SSE/Stop/partial и граничные случаи; #292 шаблоны; #291 граничные проверки; #290 ручной импорт/вставка/отмена/негативные случаи; #286 пункт 1, поиск по датам, расширенные разрешения. |
| CI | Цель 15–20 мин с действующими проверками. #379 — queued; #378 — SUCCESS; #377 — FAILURE native preflight; #376 — SUCCESS. #375 — SUCCESS, generally accepted. #374 — SUCCESS, generally device accepted. #373 — SUCCESS, generally device accepted. #372 — SUCCESS, generally device accepted. #371 — SUCCESS, generally device accepted. #370 — SUCCESS, generally device accepted. #369 and #368 — SUCCESS, user generally accepted. #367 — SUCCESS, user reported two OU issues. #366 — FAILURE AI preflight. #365 — SUCCESS, user generally checked. #364 — SUCCESS. #363 — SUCCESS, user checked. #362 — FAILURE AI preflight. #358 — SUCCESS. #357 — FAILURE preflight. #356 — SUCCESS. #355 — SUCCESS 21м24с. #354 — SUCCESS 29м29с. #353 — SUCCESS 32м31с. #352 — SUCCESS 33м29с. #351 — SUCCESS 26м53с. #350 — FAILURE 4м28с (AI preflight). #349 — SUCCESS 33м39с. #348 — SUCCESS 33м02с. #347 — SUCCESS 33м30с. #346 — SUCCESS 32м19с. #345 — SUCCESS 29м19с (cache hit rate not inspected). #340 — SUCCESS 37м25с. #315 — 18м35с. #312 — failure 12м13с. #311 — failure 8м38с. #310 — 32м05с. |

## 3. Очерёдность
0. **P0 SQLite Stability Fix 1.0 — выше всех остальных этапов; обязательная проверка на iPhone.**
1. Search & Documents 2.0 — принят в 15 проверенных сценариях #286.
2. Plugin Update Engine — #290 принят в проверенных сценариях. Diagnostics Engine — #291 принят по общему отчёту пользователя. SDK 1.0 — #292 принят по общему отчёту, отдельные проверки открыты. AI Commander 3.0 — Core AI Engine 2.0 #293 принят по общему отчёту, Alpha #294 принят в проверенных сценариях; compact dashboard #295 принят по общему отчёту (плитки настроек по запросу пользователя); Usage & Balance 2.0 — #296 принят по общему отчёту; Workspace 3.1 — #297 UI feedback; #298 Workspace UI 2.0 частично проверен; #299 Workspace UI 3.0 принят по общему отчёту; #300 AI Search Foundation 1.0 CI green, UI принят; движок и SDK продолжать развивать при разработке новых плагинов. Номера следующих CI не резервировать: фиксы могут сдвигать их.
3. **OU 2.x: specific user-approved Dialogue Engine 2.0 #379 candidate after #378; other iterations paused and exhaustive gates remain open.** Follow [OU_INTEGRATION_ROADMAP.md](./OU_INTEGRATION_ROADMAP.md); #356 user accepted, #357 failed, #358 CI SUCCESS installed, #360 installed, #361 installed with regression, #362 failed; #363 accepted; #368 and #369 generally accepted; #370 Memory Center CI SUCCESS, generally device accepted. P0 absolute. Other Personal AI 5.3/5.4 and AI Intelligence 5/6 remain paused.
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
