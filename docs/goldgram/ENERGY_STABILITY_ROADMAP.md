# Goldgram — Energy & Stability Roadmap 1.1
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

Статус: этап 1 — bounded candidates integrated, device/energy pending; этап 2 — #423 SUCCESS/installed, actual EN11c fixtures PASS; remaining EN08/11 equivalence proof open, no row skip. Этапы 3+4 — подготовка объединённого пакета начата 16.12, M16a: EN17 raw/effective mismatch verified in source, EN19 dismissal review, M16b counters received: Mx invalid, actual writer coverage still missing; EN11 97.09% shadow candidates (not safe skips). SQL proof pending. M16d: #424 SUCCESS/installed, writer fixtures and preload/author guards PASS; actual Mx device coverage and EN04/05 repair proof still missing. Next bounded UI preparation/cache lifecycle, one CI for compatible fixes. Incoming-message reliability has absolute priority; no changes to delivery/push/durability.

**Объединённый пакет 3+4:** SQLite и Cache/Memory разрабатывать и тестировать отдельно локально, совместимые изменения включить в один релизный кандидат и один CI. EN04/05 и Mx proof обязательны до SQL-изменений; при отсутствии доказательств отложить рискованный участок, P0 изолировать. Лимит 5 сборок в сутки — гипотеза пользователя, не подтверждён. Этапы 5 и 6 следуют далее. Новые сборки пока не запущены.
