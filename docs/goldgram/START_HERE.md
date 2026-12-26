# START_HERE — Goldgram

## 26.12.2026 · #460 · Gold Developer 3.0 · исправление компиляции

[Код 1c6e9d2c15c041838d38b24e6cc812a979ef3bbe](https://github.com/sviridovski/Telegram-iOS/commit/1c6e9d2c15c041838d38b24e6cc812a979ef3bbe) поверх #459. [#460 SUCCESS](https://github.com/sviridovski/Telegram-iOS/actions/runs/51921585925) · [IPA #460](https://github.com/sviridovski/Telegram-iOS/actions/runs/51921585925/artifacts/17903158575), задание 160529834337. CI завершился за 38 мин 53 с по журналу. Bazel 1661,413 с, 8223 disk cache hits, восстановление и сохранение кэша, Mx-кэш восстановлен. Установка #460 не подтверждена. Пользователь поручил объединить Gold Developer 4.0–4.2 в одном коммите кода. В GoldgramAuthorSearch.swift:1412 добавлен явный [self] во внешний блок readRuns по подсказке Swift. Вложенный таймер по-прежнему использует [weak self]. Одна строка в одном файле, интерфейс и функции #459 сохранены. Проверены diff, HEAD, содержимое файла, синтаксис метода через tree-sitter и условия повторной проверки SHA. Проверка на iPhone ожидается. После успешного CI установить #460 поверх #458 и проверить в режиме разработчика «На чём остановились?» и «Покажи статус сборки».

## 26.12.2026 · #459 · Gold Developer 3.0

[Код cc7bc749cc25dd59aa6abd82c1362bfcc50e3b63](https://github.com/sviridovski/Telegram-iOS/commit/cc7bc749cc25dd59aa6abd82c1362bfcc50e3b63) поверх установленной #458. [#459 FAILURE](https://github.com/sviridovski/Telegram-iOS/actions/runs/51910164080). Через 9 мин 39 с по журналу шаг Build clean Swiftgram остановился на компиляции ChatListUI. Кэш Bazel #458 восстановлен. В GoldgramAuthorSearch.swift:1420 компилятор сообщил ImplicitStrongCapture. В followBuild блок readRuns неявно удерживает self, внутри asyncAfter используется weak self. На строке 1412 компилятор предлагает явный захват self. IPA нет. Исправление отправлено в #460. SHA и оба файла проверены чтением на GitHub. Локально прошли синтаксический разбор Swift через tree-sitter, Python AST и проверки интеграции #457. Девять новых Swift-проверок добавлены в CI. Локально Swift/Xcode нет.

В Gold Mind → обычный чат → ⋯ → Режим разработчика спросить «На чём остановились?» (START_HERE.md и фактический статус Gold Next CI для HEAD), проверить предпросмотр перед отправкой, ответ и историю после возврата. «Покажи статус сборки» открывает наблюдение за текущим запуском или поиск IPA. В ручном Gold Developer проверить быстрые кнопки «Код Goldgram» и «Документация». Через OU и прямой DeepSeek проверить «Добавь к заголовку GOLD_DEVELOPER_QUICKSTART.md слово TEST» до просмотра diff и отменить. Проверить отмену платного запроса и отсутствие изменений. Многофайловые правки, повторное уточнение, мониторинг активного CI и ремонт реальной ошибки на устройстве ещё не подтверждены.

На #458 пользователь подтвердил установку, поиск и сохранение ZIP, создание GOLD_DEVELOPER_QUICKSTART.md с iPhone (881ed6fea93e61b1317e214c135b55112ff3feb5). Ранее подтверждены чтение, анализ и редактирование через OU, diff, сброс, переключение ветки и статус CI. Распаковку ZIP, прямой DeepSeek, текст и медиа #456+ отдельно не подтвердили.

## 1. Где работаем
- Проект Swiftgram Gold / Goldgram, Telegram iOS 13.2.
- Репозиторий: [sviridovski/Telegram-iOS](https://github.com/sviridovski/Telegram-iOS).
- Рабочая ветка: `gold-next-243-author-search`. Не переключаться на устаревшую gold-next.
- Постоянная документация: `goldgram-project-docs`, `docs/goldgram/`. Эта ветка не запускает сборки.
- Перед изменениями сверить HEAD обеих веток, последний CI по точному SHA и релевантные результаты проверки на iPhone. Живой GitHub и подтверждённый тест устройства важнее устаревшего снимка ниже.

## 2. Текущая контрольная точка (заменять, не дописывать историю)
| Что | Состояние |
| --- | --- |
| Последняя установленная | #458, экспорт ZIP и коммит с iPhone проверены. #433 originals/T9b подтверждены, без рецидива не повторять. |
| Резервный коммит | `f21f770bb312e005806b62f99b553266b6773414` (#310 accepted); #305 прежний общий резерв. |
| HEAD кода | `1c6e9d2c15c041838d38b24e6cc812a979ef3bbe` (#460 поверх #459) |
| Последний CI | [#460 SUCCESS](https://github.com/sviridovski/Telegram-iOS/actions/runs/51921585925) · [IPA #460](https://github.com/sviridovski/Telegram-iOS/actions/runs/51921585925/artifacts/17903158575) · [#459 FAILURE](https://github.com/sviridovski/Telegram-iOS/actions/runs/51910164080) · [#458 SUCCESS](https://github.com/sviridovski/Telegram-iOS/actions/runs/51858117624) · [IPA #458](https://github.com/sviridovski/Telegram-iOS/actions/runs/51858117624/artifacts/17887685933) |
| Изолированный кандидат | [#316](https://github.com/sviridovski/Telegram-iOS/actions/runs/46309260722), `goldgram-stability-diagnostics`, `94ef6b7e2a0c7484b04019b30b0233d2045d0a6e`; success; [IPA](https://github.com/sviridovski/Telegram-iOS/actions/runs/46309260722/artifacts/15332709571). Установлена и принята по общему отзыву пользователя 30.11; длительная проверка открыта. |
| Блокер | #423 SUCCESS; earlier allocation failures cause unconfirmed. Mx observed #429, EN04/05 repair proof open. EN-01 additional dSYM access: repo public, coverage INCOMPLETE; P0 #402 SIGSEGV в initFileHooks (EN-02 candidate #405, CI success, общий device feedback positive; exact T10 subcases not evidenced), historical 0xDEAD10CC lock owner unproven; группировка #391 частичная, объём event 0 неизвестен; Jetsam 17 likely long-idle; extension Postbox SIGTRAP symbolicated, #396 narrow fix CI green, device pending. |
| GoldAPI | 1.4.0, GGAPI 5, SDK 1.3.0, automation.scan, external.api и GGAPI.tools.  #322 profile-engine scoped local quota/result envelope, 521 V8 mock JS assertions +33 Swift fixture checks. |
| Следующее действие | Объединить 4.0–4.2. |
| Открытые проверки | #301 отдельные OR/словоформы, подсветка/спойлеры, архив, отмена, переход/возврат, DeepSeek; #299 CRUD, сохранение после перезапуска, команды/меню, отмена, лимиты, доступность; #296 реальные оценки новых запросов, перезапуск, лимит/пороги, очистка/отмена/изоляция/периоды отдельно не подтверждены; #295 индивидуальные команды; #293 SSE/Stop/partial и граничные случаи; #292 шаблоны; #291 граничные проверки; #290 ручной импорт/вставка/отмена/негативные случаи; #286 пункт 1, поиск по датам, расширенные разрешения. |
| Цель CI | 15–20 минут с действующими проверками. История замеров в DECISIONS_LOG.md. |

## 3. Очерёдность
Текущий этап — Gold Developer 3.0 #460.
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
