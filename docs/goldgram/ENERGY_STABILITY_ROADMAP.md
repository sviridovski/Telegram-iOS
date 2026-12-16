# Goldgram — Energy & Stability Roadmap 1.2

## Актуальный утверждённый порядок — M17 (16.12.2026)

| Порядок | Пакет | Условия |
| --- | --- | --- |
| 1 | Energy Optimization 4.0 | EN04/05→06/07/12, EN08/11, EN16, EN17/19, memory: только проверенные совместимые изменения, один кандидат. |
| 2 | Background & Energy Final 5.0 | EN14/15, необязательная фоновая работа; push/receive/durability неизменны. |
| 3 | Energy Final Test | Короткое сопоставимое измерение и функциональная приёмка; без выдуманной экономии. |
| 4 | OU Image Studio 1.0 | Сразу после приёмки; существующий утверждённый scope. |

16.12.2026 — M17 / user approved accelerated two-package energy closeout and explicitly requested start of package 1. Baseline #425 installed, CI SUCCESS, code 7ed42a756360489544dbae12ffdc3c3d5d2ead4e; no newer production HEAD at check. Package 1 Energy Optimization 4.0: EN04/05→06/07/12 SQLite only with actual Mx device coverage and repair/equivalence proof; EN08/11 rendering, EN16 decode, EN17/19 cache/memory only with source evidence and parity tests. Begin review of independent non-suppressive candidates now; defer unproven optional changes rather than hold entire package. Package 2 Background & Energy Final 5.0: EN14/15 optional background work with lifecycle proof; then matched short device validation and explicit user acceptance, followed immediately by OU Image Studio 1.0 per existing approved scope. Target two release candidates, not fixed CI numbers or guarantee; P0 or regressions may require isolated fixes. Preserve immediate incoming messages, push, archive durability/FIFO, Ghost/privacy, SQLite schema, Collector and Live Bridge. One short #425 counters JSON remains missing; no six-test repeat, no SQL skip or actual render skip without proof. EN18/20 conditional. No production modification or CI in this planning checkpoint. Next source review and local tests, one bundled release only for proven changes.

**M17a:** initial exact-source review and local algorithm proof: EN11e 4,829,832 arrival eligibility cases PASS; EN19e 320 search sort cases PASS, synthetic timestamp evaluations 175588→5000. Integration/allocation/actual Mx/repair/decode proof open; no production code/CI. [Прогресс](./ENERGY_MONITOR_PROGRESS.md).

**M17b:** Energy Optimization 4.0 published, `9ee78e87e0785f7afc866289caf22c66ca7203ac`; EN11e + EN19e local Swift parity PASS, actual CI run not yet returned. Optional unproven SQL/decode/row skips deferred; #425 installed. After CI and short acceptance, package 2. [Прогресс](./ENERGY_MONITOR_PROGRESS.md).

**M17c / M18:** #426 SUCCESS и установлена; финальный пакет Background & Energy Final 5.0 опубликован, код `9164f94f9e39c4a550ac699e67792c578c21cc10`. CI #427, run 49837120144, status queued, conclusion pending, https://github.com/sviridovski/Telegram-iOS/actions/runs/49837120144 Безопасная отмена фонового обслуживания кэша и защита completion; не изменены доставка/архив/BG refresh. После успешного CI — итоговая короткая проверка и приёмка, затем OU Image Studio. Не ждать недоказанных SQL/row/decode skips. [Прогресс](./ENERGY_MONITOR_PROGRESS.md).

## Историческая детализация этапов 1–6
Утверждено пользователем 15.12.2026; объединение этапов 3+4 согласовано 16.12.2026. База: #419 установлена, CI SUCCESS, 9ea68c4112fba8fac118cdd5a27b32fe0b536d37. Фактическая экономия и отдельная приёмка устройства пока не подтверждены.

| Этап | Пакет | Цель и условия допуска |
| --- | --- | --- |
| 1 | Media & Animation Optimization 1.0 (EN09/10/16) | Проверить жизненный цикл скрытых анимаций/preview, повторный decode и прокрутку; только доказанные безопасные правки. Сохранить ProMotion, ручное воспроизведение, видимые медиа и актуальность. |
| 2 | Smart Rendering 1.0 (EN11/08) | Сократить эквивалентные обновления UI, особенно комментарии/каналы, после shadow-проверки. Сохранить stale poll repair, соседние строки, selection, spoiler, тему, anchor, правки. |
| 3 (пакет 3+4) | SQLite Optimization 3.0 (EN04/05 → EN06/07/12) | Сначала подтвердить реальные Mx writer metrics и repair/skip proof. Только затем безопасные записи/UPSERT и совместимые группы; без потерь, изменения исходной схемы или нарушения FIFO. |
| 4 (пакет 3+4) | Smart Cache & Memory Optimization (EN17/19) | Устранить доказанные повторные preload/restore и устаревшие callbacks после окончательного закрытия. Сохранить TTL, pin, аккаунты, ручную загрузку и позицию поиска. |
| 5 | Background Optimization 3.0 (EN14/15) | Проверить пустые задачи, подписки, lease/expiration и очередь; не ослаблять push, доставку, Ghost, Collector, Live Bridge или durability. |
| 6 | Energy & Stability Final | Сопоставимые контрольные тесты с #408, короткие T9b/T2b и Mx coverage, затем длительная стабильность. Без выдуманных процентов и причинности. |

P0 stability выше очереди. Smart Build 1.0: объединять доказанно совместимые изменения в один пакет и один CI; критические/рискованные изменения изолировать. Не отключать preflight, cache/release/UUID gates. Цель 15–20 минут, не гарантия. Номера CI не резервировать. Не повторять шесть тестов без необходимости. Не менять SQLite/Ghost/privacy/Collector/Live без доказательства и согласованной необходимости. При регрессии остановить продвижение, узкий откат. Новые AI/OU функции, включая OU Image Studio, только после завершения и приёмки оптимизаций.

Статус: этап 1 — bounded candidates integrated, device/energy pending; этап 2 — #423 SUCCESS/installed, actual EN11c fixtures PASS; remaining EN08/11 equivalence proof open, no row skip. Этапы 3+4 — подготовка объединённого пакета начата 16.12, M16a: EN17 raw/effective mismatch verified in source, EN19 dismissal review, M16b counters received: Mx invalid, actual writer coverage still missing; EN11 97.09% shadow candidates (not safe skips). SQL proof pending. M16d: #424 SUCCESS/installed, writer fixtures and preload/author guards PASS; actual Mx device coverage and EN04/05 repair proof still missing. Next bounded UI preparation/cache lifecycle, one CI for compatible fixes. Incoming-message reliability has absolute priority; no changes to delivery/push/durability. M16f: #425 SUCCESS/installed, actual resolver and media fixtures PASS; 7ed42a756360489544dbae12ffdc3c3d5d2ead4e. Actual SQL optimization and EN08/11 equivalence remain gated. Remaining work: one short Mx device report, safe SQL/UI/cache candidates, final background and matched energy/stability validation. EN18/20 conditional, no arbitrary completion percentage. No new build on roadmap review.

**Объединённый пакет 3+4:** SQLite и Cache/Memory разрабатывать и тестировать отдельно локально, совместимые изменения включить в один релизный кандидат и один CI. EN04/05 и Mx proof обязательны до SQL-изменений; при отсутствии доказательств отложить рискованный участок, P0 изолировать. Лимит 5 сборок в сутки — гипотеза пользователя, не подтверждён. Этапы 5 и 6 следуют далее. Новые сборки пока не запущены.
