# Goldgram — Energy & Stability Roadmap 1.0
Утверждено пользователем 15.12.2026. База: #419 установлена, CI SUCCESS, 9ea68c4112fba8fac118cdd5a27b32fe0b536d37. Фактическая экономия и отдельная приёмка устройства пока не подтверждены.

| Этап | Пакет | Цель и условия допуска |
| --- | --- | --- |
| 1 | Media & Animation Optimization 1.0 (EN09/10/16) | Проверить жизненный цикл скрытых анимаций/preview, повторный decode и прокрутку; только доказанные безопасные правки. Сохранить ProMotion, ручное воспроизведение, видимые медиа и актуальность. |
| 2 | Smart Rendering 1.0 (EN11/08) | Сократить эквивалентные обновления UI, особенно комментарии/каналы, после shadow-проверки. Сохранить stale poll repair, соседние строки, selection, spoiler, тему, anchor, правки. |
| 3 | SQLite Optimization 3.0 (EN04/05 → EN06/07/12) | Сначала подтвердить реальные Mx writer metrics и repair/skip proof. Только затем безопасные записи/UPSERT и совместимые группы; без потерь, изменения исходной схемы или нарушения FIFO. |
| 4 | Smart Cache & Memory Optimization (EN17/19) | Устранить доказанные повторные preload/restore и устаревшие callbacks после окончательного закрытия. Сохранить TTL, pin, аккаунты, ручную загрузку и позицию поиска. |
| 5 | Background Optimization 3.0 (EN14/15) | Проверить пустые задачи, подписки, lease/expiration и очередь; не ослаблять push, доставку, Ghost, Collector, Live Bridge или durability. |
| 6 | Energy & Stability Final | Сопоставимые контрольные тесты с #408, короткие T9b/T2b и Mx coverage, затем длительная стабильность. Без выдуманных процентов и причинности. |

P0 stability выше очереди. Smart Build 1.0: объединять доказанно совместимые изменения в один пакет и один CI; критические/рискованные изменения изолировать. Не отключать preflight, cache/release/UUID gates. Цель 15–20 минут, не гарантия. Номера CI не резервировать. Не повторять шесть тестов без необходимости. Не менять SQLite/Ghost/privacy/Collector/Live без доказательства и согласованной необходимости. При регрессии остановить продвижение, узкий откат. Новые AI/OU функции, включая OU Image Studio, только после завершения и приёмки оптимизаций.

Статус: этап 1 в работе, EN16a candidate `f13462bac5cd464429e503c582dd441ce01f74cc` опубликован; CI: #420, run 49455067010, in_progress, conclusion pending; https://github.com/sviridovski/Telegram-iOS/actions/runs/49455067010. Исправлен пересчёт playback при удалении animation target; preview/decode и приёмка ещё открыты. Остальные этапы запланированы. Подробные критерии: [ENERGY_OPTIMIZATION_PLAN](./ENERGY_OPTIMIZATION_PLAN.md), [ENERGY_TEST_PLAN](./ENERGY_TEST_PLAN.md), [ENERGY_MONITOR_PROGRESS](./ENERGY_MONITOR_PROGRESS.md). После каждой контрольной точки обновлять START_HERE, статус/решения и эту карту при изменении этапа.
