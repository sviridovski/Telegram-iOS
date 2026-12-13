# Goldgram · инженерный план для GPT-6.2 SOL

## M7 · 13.12.2026 · #412 installed, EN11b stable-row safety and history shadow #413

#412 exact 1301b5890e86fb83fd82d1b44bab55441fd65c2f, run 49115799193, CI SUCCESS, nonexpired IPA 16677922978 and symbols 16678395559. User reports installed and asks to continue; no separate functional or energy measurement. #410 last generally checked; #412 latest installed rollback/control. Actual CI EN11a 449 parity cases PASS against unchanged forward/reverse MergeLists, structural fallback and shadow-only comparison PASS, integration guards PASS. Actual log span 13:31:35–13:58:07 UTC (~26m32s), Bazel 920.708s (~15m21s), critical path 703.32s, 10103 processes: 8274 disk hits /1773 internal /51 local /5 worker; exact #411 cache restored, #412 cache saved, exact Mx reused. Profile TelegramUI 577.01s (82.0% of critical path), next ~76s unidentified. No controlled causal speed attribution. Keep current cache and release flags, do not claim new speedup. Target 15–20 min small warm build. #413 changes shared Postbox diagnostic code as needed for runtime counters and may trigger broad dependent rebuild, unlike #412.

EN11b History Update Safety & Shadow 1.0: production HEAD 2143c1f3ff2c2fb4f107b4a29e9e5f4a425b5d84, parent #412, [CI #413](https://github.com/sviridovski/Telegram-iOS/actions/runs/49124045301) in_progress. Eight paths verified: submodules/TelegramUI/Sources/ChatHistoryListNode.swift 4b1b8925c60f0374bf1b8092a79a1f29764272f1; submodules/TelegramUI/Components/Chat/ChatHistoryListViewBackend/Sources/CoreListChatHistoryBackend.swift 27dcd49f81891b224a1fede1aa40199ef8b88a07; submodules/Postbox/Sources/GoldgramEnergyMonitorCore.swift 794412caba48d66c1e5134ed14c429dfeb501fb2; GoldgramEnergyUIProbe.swift c01f9560d936550de64cb3186647f238623d8427; GoldgramEnergySession.swift a4507d06aae7125993ea68ba5156ccdf192a0007; build-system/gold-next/test_energy_ui.swift 56c0c53326f825afd9ff58abecddd4fdbb0863ac; test_history_shadow.py baa55b0282f932151399d22bf621ef2868c37381; .github/workflows/build.yml f3af5e9a1551a1672a5eee688383facfed381b34.

Safety prerequisite adapted from inspected upstream 4dc402c08cb6f6459d434da0866799bb5ead57c1 and 2490ab35dd81380643f2d377d10cf59ef2c0ce18. Both requestMessageUpdate overloads use current list opaque history first, completed history fallback. CoreList uses proposed index only if stable ID matches; otherwise find actual stable ID, skip absent row, preserve new stableVersion and actual resize anchor index for first applied anchored update. Prevents overwriting another row when service insertion and poll update coincide, or deletion precedes stale update. No broad cherry-pick; normal matched path O(1), linear scan only for stale index. Explicit scroll target generated from listed view; real reentrant UIKit behavior/anchors still need device/integration verification. Legacy ListView backend unchanged except caller's view selection, matching upstream. This is a correctness prerequisite, not proven energy saving.

Runtime shadow only: on existing history transition queue, atomic generation gate returns 0 when diagnostics off/paused; no equality scan in normal use. When active, inspect at most 128 entries for interactive full ordinary-history transitions with previous view, equal associatedData/header/selection, no explicit scroll/reset/source switch/forced sync and matching ordered unique stable IDs. Count rows equal by current ChatHistoryEntry.== whose immediate neighbors also equal. Compare only once per row; no second merge or apply; actual allUpdated, animation processing, transitions, mapping and neighbors unchanged. A candidate is NOT a safely skippable row: current equality may omit single-entry location, missing dictionary keys/other mutable context, animations and layout dependencies. Shadow is a bounded upper-direction signal for further review, not a proof or target savings. Counts on existing main handoff and require same nonzero active generation. A pause/resume within same generation between compute and delivery may admit earlier work as in existing report semantics; no exact phase attribution. Four append-only native metric indices, no writer ABI or schema version change: historyShadowTransitions = recorded transition attempts (eligible and ineligible); historyShadowEligible = examined eligible windows; historyShadowExamined = rows in eligible windows; historyShadowCandidates = equal-with-neighbors row candidates. Included only main owner whitelist. Missing metrics in older reports mean unmeasured, not zero. No content/identities/extra timers or persistent data; monitoring itself adds comparisons and its cost not yet quantified. No suppression of ordinary full updates, no blanket allUpdated=false. SQLite transaction/SQL, Ghost, Collector, Live, Mx, FR unchanged.

Local Linux Swift 6.2.1 -O -swift-version 5 -warnings-as-errors: copied exact two helpers + synthetic fixture, 33024 resolver loop checks + 267 shadow checks + 2 poll checks PASS. 17 candidate/HEAD source/readback guards PASS. Actual new CI portable fixture and expanded existing UI probe fixture (off, pause, stale generation, invalid counts, export whitelist via source guard), full iOS compile pending. Real upstream XCTest reentrant poll/service-row and removed-row scenarios inspected but NOT executed; portable fixtures are model tests, not UIKit. All original gates retained. No actual reduction of UI apply count or battery confirmed.

Next verify #413 exact CI/IPA and timing; short ordinary device check, no extra six-test repetition; verify poll/service row, delete, scroll anchor if available. EN15/T9b next narrow lifecycle evidence; collect single consolidated short comments/chat-switch diagnostic later with same FR and active time, use four shadow counters to choose further candidates. Need real layout/opaque/neighbor/stale-poll proof before selective UI skip; EN11 remains partial. EN05 and EN04 before EN06/07. Revert #413 narrow changes to #412 if regression.

## M6 · 13.12.2026 · #411 installed, EN11a full-update merge candidate #412

#411 exact 8bfcf9975e0eb25e0df367fd99344a920ae52064, run 49108060385, CI SUCCESS, nonexpired IPA 16674268273 and symbols 16674716924. User explicitly reports installation and requests further optimization, not specific EN10a acceptance or measured energy benefit. #410 last generally checked, #411 installed rollback/control. EN10a actual CI range gate and source guards PASS. Actual log span 12:12:54–12:40:39 UTC (~27m45s); native Bazel 940.985s, critical path 752.26s, 10103 processes: 8275 disk hits /1773 internal /50 local /5 worker. Exact #410 cache restored, #411 cache saved, exact Mx reused. This is ~63% shorter wall span than #408 and ~52% shorter than #410, not controlled causal attribution. CI-01b real JSON profile summary PASS; longest critical-path component TelegramUI 613.56s (81.6% of 752.26s), SwiftCompile trace 613.59/611.81s likely overlapping; do not sum as exclusive time. ObjcLink trace max87.99s, other critical-path components 87.98s and ~11s. Native 15m41s, rest ~12m. Strong cache performance now 8275/8330 non-internal processes, not time-weighted. No cache flags, release flags, runner change needed on this evidence; keep exact cache. Main work is TelegramUI compile and normal preflight/restore/save overhead. Target 15–20m remains goal, not guaranteed.

EN11a Full History Merge Optimization 1.0: production HEAD 1301b5890e86fb83fd82d1b44bab55441fd65c2f, direct parent #411, [CI #412](https://github.com/sviridovski/Telegram-iOS/actions/runs/49115799193) queued at check. Exactly 3 paths verified: submodules/TelegramUI/Sources/PreparedChatHistoryViewTransition.swift blob 64055d4ee1e5382a595571ecb39a9bfb6dec179b; build-system/gold-next/test_full_history_merge.py blob 09c399c24c6fe48226c24c02c7eb8e864285d10f; .github/workflows/build.yml blob 327843428422346b5e04e60c85b0a915dcefc707. Source #411 prepared transition L33–39 full update + associatedData; MergeLists/Sources/MergeLists.swift forward/reverse both match same stable ID and emit update, then compare new item to itself. For allUpdated only, with existing previous view, equal window count <=512, position-by-position identical unique stable IDs and reflexive current entries, return exactly all (index,new entry,old index) update tuples with no insert/delete. Avoid redundant old/new deep equality and generic merge intermediate structures in this limited case. Original merge both directions remains fallback for all other cases, including allUpdated=false, structural changes, duplicate/non-reflexive or larger lists. No change to allUpdated, rows updated, opaque state, message animation patch, associatedData, selection, scroll, neighbor/layout/apply, event ordering, read state, SQLite/Ghost/Collector/Live/Mx, FR, monitor schema. No device background scheduling changes. Equivalence relies on the existing stable-ID merge semantics and pure Equatable contract; if unexpected mismatch or stale row, revert only this helper. Expected narrower preparation cost; no measured CPU or battery gain and no reduction in number of apply calls.

Plan refinement: EN11a optimizes preparation while preserving full output, rather than reducing actual UI updates or adding new runtime counters to shared Postbox (would expand compile scope). CI-only shadow comparison shows equality-based partial merge may omit rows, explicitly not evidence of render equivalence. Actual EN11 wouldSkip runtime shadow, full layout/opaque/neighbors equivalence and upstream stale-poll integration tests remain OPEN (synthetic changed-poll with insertion/deletion checks fallback only, not real requestMessageUpdate reproduction). Do not blanket allUpdated=false. Local Linux swiftc -O -swift-version 5 -warnings-as-errors compiled copied exact helper with independent same-identity reference: 448 cases + 8 fallback checks PASS. 12 source/HEAD wiring guards PASS. CI new fixture extracts actual helper, compiles alongside unchanged real forward/reverse MergeLists; 449 parity cases planned including changed poll payload, structural fallback and shadow-only comparison, full iOS compile pending. No claim actual MergeLists fixture has already run locally. CI preserved all existing checks, new test + parse, no cache changes or new runner. 

Next verify #412 CI exact SHA/IPA, new fixture and timing/profile; short device acceptance at same FR, edit/reaction/poll/service row, insert/delete, channel/comment/private scroll and app-switch/return. No six-test repeat. Next EN11b actual shadow with no second apply, stale poll and EN15 T9b focused lifecycle evidence; EN05 and EN04 before EN06/07. If user supplies energy exports compare normalized active time; do not compare #408/#410 different refresh without caveats.

## M5 · 13.12.2026 · #410 generally checked, EN10a candidate #411 published

#410 exact code fb8066ec6b336722fdc1e8bd6a37e1516168f174, run 49069668937, CI SUCCESS, IPA 16658904246 and symbols 16658929405 nonexpired. User explicitly reports “Проверил 410 коммит, погнали дальше”; general device acceptance, no separate range/cadence/persistence or energy A/B results. #410 latest generally checked baseline; #409 pre-FR control, EN08a energy result still open. FR model and integration guards passed in CI. #410 job log span ~57m33s, native 2860.210s (47m40s), critical path 2140.55s, 7586 disk hits /1773 internal /63 local /681 worker; exact #409 restored, #410 cache saved, Mx reused. Earlier #409 ~72m53s and 3777.836s native; no controlled speed attribution. Actual CI profile step failed nonfatally: Bazel 9.2 reports Command 'analyze-profile' not found; no target critical-path attribution in #410.

EN10a Range Refresh Optimization 1.0, code 8bfcf9975e0eb25e0df367fd99344a920ae52064 (parent #410), [CI #411](https://github.com/sviridovski/Telegram-iOS/actions/runs/49108060385) in_progress. Exactly four paths verified: submodules/TelegramUI/Sources/ChatHistoryListNode.swift blob d22f628e7e0395901d9fa4df519017b08f69339e; .github/workflows/build.yml 94b4c1372724e9074ca02318419a63efdc795591; build-system/gold-next/test_range_refresh_gate.py 1b5efae148afab4cf3ad0d8a966981229d00f009; build-system/gold-next/summarize_bazel_profile.py 814673077e1fd6dea5edccc7549d3df5641767d2. Main-thread gate only on existing periodic forced updateVisibleItemRange(force:true) for rotated chat/history nodes, both backends. Uses existing applicationInForeground signal with distinct/main delivery; weak self, disposed in deinit. In background suppress forced scan; after an attachment has been observed, suppress forced scan for window-detached owner; preserve never-attached foreground preloading and nonrotated playlist/previews. If one or more ticks missed, actual foreground transition when attached may catch up once; repeated foreground/duplicate signals with no missed tick do nothing. If detached on resume, defer to next eligible tick; existing 10s timer cadence unchanged, no new timer, existing timer may still wake. Does not detect occlusion of window-attached owners or short switches without missed tick. Ordinary displayedItemRangeChanged, processing managers, preload/read logic, allUpdated flag, transaction and UI diff, SQLite, Ghost, Collector, Live, FR and Mx unchanged. No general lifecycle throttling, no EN11 skip. Risk: timely refresh for detached/preloaded and resumed chat; validate scroll/return, reaction/views/translation/revisions, no stale state; measured energy savings not yet known. Plan order adjustment: narrow EN10 periodic guard first (rather than full EN09/EN11 shadow); no unsafe broad changes.

Local Linux Swift 6.2.1 copied exact gate (private removed for fixture) and fixture compiled -swift-version 5 -warnings-as-errors PASS incl 100 quick switch pairs, 20 suppressed ticks, one catch-up, detached/preload, duplicate and initial background. 12 readback source/workflow/HEAD guards PASS. Actual CI fixture and full iOS compile/device pending. CI-01b fixes unavailable analyze-profile using bounded gzip JSON profile parser, 192 MiB uncompressed cap, allowlisted mnemonics/repository labels, 25 category/20 longest events, no raw profile upload; overlapping event duration, not exact critical path or CPU. Local copied Python parser self-test, gz trace and missing-file handling PASS; actual #411 trace coverage unknown. No cache flags, release flags, runner, signing or other test gates removed; no proven acceleration yet.

Next: verify #411 exact CI/IPA and actual profile output, keep #410 as rollback/control. Minimal device acceptance: keep same FR setting (prefer ON), ordinary channel/group/private/comments scrolling, switch ChatGPT ↔ Goldgram several times including >10 s away once, return, check current content/reaction/edit/delete/translation where available. No six-test repeat. Then EN11 shadow-only evidence (no blanket allUpdated=false), EN15/T9b targeted lifecycle and EN05; EN04 writer coverage before EN06/07. If observed stale state revert narrow gate. Do not equate timer tick suppression with whole-device heat reduction.

## M4 · 13.12.2026 · #409 installed, FR-01 candidate #410 published

#409 (051b289f0758d204e4b72ede907115eb9b1a63bc, run 49054595161) CI SUCCESS, nonexpired IPA 16653033869, symbols 16653721567. User explicitly reports installation and requests continuation; no explicit functional acceptance or measured EN08a energy gain. Actual CI EN08a fixture PASS (50 repeats, overlap, account isolation, overflow, purge barrier, 1000 mixed requests). Native log ~72m53s entire job span, Bazel 3777.836s (~62m58s), critical path 3014.80s (~50m15s), 10103 processes: 7677 disk hit /1773 internal /54 local /599 worker. Exact #408 cache restored (~2816 MiB), #409 cache saved, allocated 10515232 KiB before/after GC; exact compiled Mx reused. Runner 3 CPU/7 GiB. #409 remains installed pre-FR control; #405 last generally accepted. Existing paired #408/#409 comments comparison still unmeasured, do not treat #410 as same refresh baseline.

FR-01 Refresh Rate Control 1.0: production HEAD fb8066ec6b336722fdc1e8bd6a37e1516168f174, direct parent #409, CI [#410](https://github.com/sviridovski/Telegram-iOS/actions/runs/49069668937) in_progress. Exactly 11 paths: .github/workflows/build.yml; Telegram/BUILD; build-system/gold-next/test_refresh_rate_policy.py; submodules/ChatListUI/Sources/GoldgramEnergyPanel.swift; submodules/Display/Source/{CAAnimationUtils,DisplayLinkAnimator,GoldgramRefreshRatePolicy,ListView}.swift; submodules/TelegramUI/Components/CoreList/BUILD; submodules/TelegramUI/Components/CoreList/CoreListDemo/{CAAnimation+RefreshRate,PhysicsScrollEngine}.swift. Default ON via UserDefaults key Goldgram.LimitRefreshRate.v1; UI switch in existing Goldgram Energy Monitor (iOS18+, disabled while measuring and on non-phone). Shared driver, ListView, seven explicit ListView animation requests, common CAAnimationUtils, CoreList animation/physics range and nominal frame fallback share policy; weak tables update existing links on main thread, no added clock, background task or poll; actual elapsed time preserved. iPad previous ranges maintained on high-refresh screens, low-refresh model no explicit override. Existing deliberate 60fps animation clients not converted to .max; opacity/video/native UIKit untouched. Host Info.plist CADisableMinimumFrameDurationOnPhone false→true to allow high-frequency requests; ON caps covered app-owned requests, OFF restores adaptive request up to hardware, iOS remains physical arbiter; no absolute guarantee every UIKit/Mx surface <=60 or up to120. Already committed CA animations finish naturally; no global private API. Native UI opt-in and additional CoreList coverage mean #410 differs from #409 even with ON; don't claim baseline-identical energy.

Local Linux Swift 6.2.1 -swift-version 5 -warnings-as-errors compiled manually copied exact range model and fixture: 5 driver types, 90 range evaluations, PASS. Candidate readback 12 structural wiring guards PASS, source changes and direct parent confirmed; full UIKit/Bazel typecheck, actual CI fixture, display cadence and device tests pending. CoreList new dependency Display, standalone source guarded canImport(Display), integration/cycle risk to verify CI. CI-01 first step: bounded Bazel profile/analyze-profile textual summary (100 lines, no raw profile upload), existing preflight retained plus FR fixture/parse guards; no cache/runner/release optimization flags changed, no speed gain asserted. Broad Display rebuild may be expensive; use profile to isolate expensive compilation before changing cache parameters. SQLite/Ghost/Collector/Live/Mx source unchanged.

Next: verify exact #410 CI/artifacts and profile. User requests continuation, not six-test repeat. Short device checklist: open existing Energy Monitor, ON default, switch OFF and scroll channel/group/private/comments/list/search, return after app switch, ON again, restart verify persisted choice, no flicker/hitch/animation speed change or archive regression. Use ON for subsequent energy comparisons, and compare actual display cadence/conditions; test #409 against #408 only if needed for EN08a attribution. Then EN10/11 shadow + EN15 T9b lifecycle follow-up; EN05 and writer coverage before EN06/07 as planned. No full diagnostic rerun or extra build solely for timing.

## FR-01 · 13.12.2026 · User-requested optional 60 FPS limit / ProMotion

User requests a switch for the existing forced 60 Hz app/interface policy covering channels, groups, chats, comment threads, personal messages and general UI. Proposed placement Goldgram → Settings → Energy consumption, persistent global device-local boolean “Ограничение до 60 Гц”, default ON for new/migrated installs (keep existing energy baseline), OFF restores adaptive native/high-refresh policy up to device capability, not a fixed 120 Hz lock. Apply at runtime on main thread to existing and future relevant animation drivers, no restart if feasible; preserve animation elapsed-time correction, pause/invalidation/idle, accessibility, system Low Power and thermal restrictions, 60 Hz hardware and existing iPad policy unless explicitly changed. No system-wide refresh override/private API, no forced video playback FPS, no new timers or polling.

Verified source at production SHA 051b289f0758d204e4b72ede907115eb9b1a63bc: submodules/Display/Source/DisplayLinkAnimator.swift blob 2f9ca929e4028ef18432efc87343b9c9f884338b L166–181 (#56 shared driver iPhone 30–60 preferred60; iPad 30–120 preferred120; comment explicitly not system-wide UIKit scrolling/animations); L214–216 elapsed time handling. submodules/Display/Source/ListView.swift blob 7580d453ac5a618b4722ebb5b627d5eecc0e2268 L617–627 (#59 own driver iPhone 30–60, iPad 60–120). ListView also has separate explicit max-frame animation requests e.g. L3734 onward; full coverage of CoreList/native scroll/other drivers/Info.plist and settings architecture not yet established. Audit before implementation; distinguish requested animation tick caps from actual panel refresh and native UIKit behavior. Do not promise uniform physical 60/120 Hz across every surface. No code change yet.

Schedule FR-01 as separately attributable upcoming code candidate after #409 EN08a acceptance; do not mix with EN08a or EN10/11 performance change in one A/B. User explicitly authorizes optional application refresh setting; this narrowly supersedes prior no-global-FPS-change guard only for FR-01. Keep ON and same setting across all other energy comparisons including T9b. Acceptance: both settings survive restart/upgrade, toggle while existing lists/animations active, check chat list/channel/group/private/comments/search/settings and archive scrolling, background/return, animation speed, no new idle ticks; 60 Hz device/iPad compatibility, system policies respected; compare requested ranges and actual cadence if available without polling; no claimed battery gain. Maintain SQLite/Ghost/Collector/Live unchanged.

## M3 implementation status

EN08a candidate code `051b289f0758d204e4b72ede907115eb9b1a63bc`, #409 CI in_progress. Bounded derived queue-turn coalescing implemented and isolated Swift tests passed; not full EN08, no iPhone gain proven. See ENERGY_MONITOR_PROGRESS.md. Next verify CI and paired device acceptance before EN10/11 shadow. No other optimization changed.


## Обновление M2 · 13.12.2026 — приоритеты по шести #408 отчётам

[Полный сравнительный анализ](ENERGY_MONITOR_RESULTS.md) · [Прогресс](ENERGY_MONITOR_PROGRESS.md). EN-01a/02/03/04 уже реализованы (см. I3s/M2); ниже исторические задачи и критерии, не утверждение что всё не реализовано. EN-01 full symbols и P0 stability открыты. Новая очередность: EN-08a (bounded one-turn derived inline reconciliation batching; не менять durable events, scopes, purge, checked) → EN-10/11 targeted UI shadow / evidence → EN-05 safe equality shadow → EN-04 writer coverage before EN-06/07 SQL equivalence → conditional EN-09/12–20. EN-08a is a narrow supplement to EN-08, not full badge redesign; no cache of archive content. Actual gains unknown; all six are descriptive and Mx writer unavailable. No blanket UI skip or global PRAGMA/QoS. Use targeted comments + channel control, not full six repetitions.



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

Для короткого теста T1–T4 использовать граничные снимки RUSAGE_SELF по протоколу T, отдельно от суточных агрегатов.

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
|R11 PostboxImpl.internalTransaction L3445–3478, R12 SqliteValueBox.commit/checkpoint L684–718|read или mutation по наблюдаемому признаку, длительность и результат. В тестовой БД delta total_changes включая triggers отдельно от прямых changes, не менять код, читающий sqlite3_changes|
|R13 ChatHistoryListNodeImpl.beginChatHistoryTransitions L1435–2588, processDisplayedItemRangeChanged L3122–3591, R16 CoreListChatHistoryBackend.chatHistoryTransaction L930–1061, R17 ChatMessageBubbleItemNode.applyLayout L4406+|источник, visible/covered, timer→candidate→issued, emission, changed IDs count, allUpdated, insert/update/delete, host update, layout/apply, счётчик действий|
|R07 GoldgramChatEditBadge.entry/load L5962–6088 и R08 GoldgramInlineArchiveReconciler.reconcile L1024–1150|reset reason, количество просмотренных узлов, hit/miss, pending, refused, notification, повторное применение|
|R07 GoldgramLiveBridge.poll L5773+, R08 GoldgramDiscussionMonitor.init L2324–2417, R24 MediaBoxFileContextV2Impl.PartialState.processWrite L494–540|попытки, до какого guard дошли, retry, ответы с изменениями, доступные длины без дополнительного кодирования, media B, ошибки|

Размеры только для известных открытых приложением файлов на старте и конце явного теста на очереди владельца через метаданные без обхода каталога, с проверкой требований PrivacyInfo SDK. Не создавать БД ради замера. DB, WAL, SHM, pending и temp раздельно, отсутствие файла помечать. Изменение размера WAL может быть нулевым при перезаписи. Не запускать checkpoint или VACUUM для замера, не подменять внутренний WAL hook. Для воспроизводимой fixture можно фиксировать page size и кадры тестового WAL. Не публиковать рабочие пути.

Успех T0–T5 — воспроизвести известное число источников, проверить accepted + initialPending = committedEvents + finalPending + окончательные отказы с отдельным учётом retry, neutral и rollback. Не смешивать events и transactions. Ненулевой unknown показать явно. При потерях не делать вывод об отсутствии работы. Риск и откат EN-03, удалить соответствующий probe по одному.

## Очередь после первой сводки

Каждый следующий ID — независимый эксперимент с отдельным локальным флагом или откатываемым коммитом. Далее «выключить» означает вернуть путь A и освободить подписки B на их очередях. Тесты, пороги и общие основания отката определены в ENERGY_TEST_PLAN. По умолчанию сначала эксперимент, вмешательство разрешено только при воспроизводимом лишнем действии. Дополнительно к указанным зависимостям все задачи ниже используют EN-04. Пороговые значения — критерии выбора, фактическое улучшение ещё не измерено.

### EN-05 · P1 · устранить равные обновления счётчиков до препроцессора

I, высокая. R10 AccountViewTracker.updateViewCountForMessageIds L717–830, R11 Transaction.updateMessage L657–673, R08 goldgramPrepareIncoming L1605–1672. Сравнить **результат** нормализации views, forwards, replies, recent repliers, commentsPeerId, maxId и монотонного readMax, включая появление и исчезновение optional. Сначала сохранить побочное обновление ViewCountContextState, timestamp и clientId. При полном равенстве определить, требуется ли восстановление локальной истории, автора, отсутствующего snapshot, нового захвата или позднего оригинала. Сначала считать wouldSkip. Если нельзя доказать отсутствие этих обязательств без дорогого lookup, не подавлять .update на этом уровне. Перенести узкую проверку после обязательной части R08. Не менять RPC-интервал, mark read или .skip для реакций.

T0/T2/T3 — 100 одинаковых ответов после наполнения, затем рост только readMax, смена комментаторов при том же count, новый клиент, дырка, удалённое сообщение и late original. Успех — на безопасной fixture 0 повторных дорогих подготовок при 100 равных, все реальные изменения и восстановление идентичны A. Эффект — меньше сериализаций и эмиссий. Риск — потеря repair или stale reply. Откат — безусловный исходный .update.

### EN-06 · P1 · разделить обновление Postbox и обязательства архива

I, F1. Высокая для передачи event 0, неизвестно, сколько повторов полезны. R09 goldgramSaveSnapshot L125–165, R08 goldgramPrepareIncoming L1641–1672 и goldgramWrite L1331–1346, R07 GoldgramHistoryStore.nativeEvent L3330–3501. После EN-05 повторить разложение. Не исключать reactions/views из Postbox. Если у event 0 доминируют metadata-only, построить в тестовой копии два результата транзакции с фиксированными часами. Сравнить исходную запись, revision, receipt, evidence, недостающие sender/sent/thread, deleted, last_seen_at, sort и next read. Сначала оптимизировать UPDATE только там, где **все** правые части уже равны, в том числе MAX(last_seen_at, now). Применять NULL-safe IS NOT для каждой итоговой колонки. При росте времени исходный путь обязателен. Если таких случаев мало, закрыть без патча, перейти к EN-07. Для неканального archived slot R09 L136–138 проверять экономию нового чтения перед put отдельно. Не пропускать запись event 0 только из-за совпадения текста.

T0/T2/T3/T8 — identical, metadata-only, неизвестный original, pending при закрытии, смена аккаунта, старые версии, повтор после commit до ack. Успех — точное равенство всех таблиц при тех же часах, меньше изменений на равных данных, отсутствие дополнительных запросов в обычном пути, сокращение целевого WAL ≥10% в целевой смеси. Риски — порядок, восстановление и аудит. Откат — исходный UPDATE и slot, без изменения схемы.

### EN-07 · P1 · условный UPSERT производной таблицы

F1, эксперимент высокая, переносимость на iPhone неизвестна. R07 GoldgramArchiveReader.fastRefreshStatement L2298–2310, ensureFastIndex L2316–2431. Если в репрезентативной смеси заметна доля равных проекций, добавить предикат к DO UPDATE. Сохранить INSERT новой строки, counters и все исходные WHERE выборки.

~~~sql
WHERE visible IS NOT excluded.visible OR edited IS NOT excluded.edited
   OR deleted IS NOT excluded.deleted OR newest_at IS NOT excluded.newest_at
   OR deleted_at IS NOT excluded.deleted_at OR sort_at IS NOT excluded.sort_at
~~~

Проверять версию именно набора триггеров до раннего выхода. При существующей таблице на writer в изолированной транзакции заменить только известные триггеры refresh. Сверить ожидаемые имена и определение, чужой вариант не изменять. Маркер фиксируется в том же commit. Не пересоздавать исходные таблицы, не менять глобальный user_version и PRAGMA. При старом или несовместимом индексе оставить существующий fallback. Откат — обратная атомарная установка DDL G до выключения патча. Простое выключение Swift-флага не меняет триггеры уже созданной БД.

T0/F1 — чистая БД, upgrade G, повторный запуск, имитация ошибки в каждом DDL, downgrade, смешанные INSERT/UPDATE/DELETE events/revisions, крайние NULL, все фильтры и totals против полной выборки. Ноль расхождений и integrity/foreign_key_check без ошибок, на варианте D ≥30% меньше WAL и отсутствие ухудшения на другой смеси. Риск — stale счётчики или дорогая миграция. Прекратить при низкой доле равенства.

### EN-08 · P1 · адресное обновление отметок правок

C6–7, высокая. R07 nativeEvent.didCommit L3436–3438, Live L4667,4879, GoldgramChatEditBadge.reset/entry/load L5962–6088, R05 patch_chat_badge L55–155, R18 UIHooks.xm L1045–1074,1316–1398, R08 GoldgramInlineArchiveReconciler.installObserver/watch L1051–1150. Объединять только производные UI-уведомления после успешного commit. В RAM копить затронутые scope по аккаунту в одном main turn. При неизвестном scope, purge, переполнении ограниченного набора или смене аккаунта использовать полный исходный reset. Не объединять receipts, курсоры, журнал и события для остальных подписчиков. Поддержать старых отправителей. Повторно проверить binding и generation перед apply. Отказ доступа завершает pending без рекурсивной нотификации, повторить один раз по сигналу reopen/появлению. Не подавлять действительное изменение provenance при дублирующемся тексте.

T0/T2/T3 — 50 повторных событий одного scope и два разных, повторное использование ячейки, rollback, busy, смена аккаунта, overflow и очищенный журнал. Успех — один проход за UI-пакет, отсутствие циклов при отказе и 100% корректные отметки без устаревших ответов. Эффект — меньше SQL reads и проходов узлов. Риск — пропуск правок. Откат — старые неадресные уведомления и полный reset.

### EN-09 · P1 · завершать обработку скрытых preview

D, высокая. R13 ChatHistoryListNodeImpl.processDisplayedItemRangeChanged L3122–3135,3568–3570 и init L625,1108–1112. R14 ChatMessageVisibleThrottledProcessingManager.init/update L82–130 и ChatMessageThrottledProcessingManager.add L30–79. R10 updatedExtendedMediaForMessageIds L1022–1055. Передавать пустой Set также при отсутствии valid range, снятии с экрана и teardown. Обновлять таймер на очереди менеджера и инвалидировать устаревшие callbacks. Таймер одноразового add ставить только при непустом buffer после отсева, не отменять накопленное. Не менять интервалы AccountViewTracker.

~~~text
update(ids, visible, generation):
  ignore stale generation
  next = visible ? ids : empty
  if next.empty: clear current, invalidate timer, return
  if next != current: replace current, process immediately
  ensure single timer at existing interval
~~~

T0 с виртуальным временем 0/5/31/66 s, T4 и T5 — static text, preview→text, nil range, перекрытие, возврат, новый платный preview. Цель — 0 пустых тиков и 0 новых вызовов для скрытого набора после обработки перехода, один необходимый immediate при возврате, без дублирующего RPC. Риск — потеря обновления покупаемого медиа. Откат — обе старые ветви, старый таймер и очистка нового.

### EN-10 · P1 · ограничить лишние проходы по диапазону

D, высокая для таймера, средняя для сканирования скрытого канала. После EN-09. R13 ChatHistoryListNodeImpl init/deinit L1160–1172,1345, processDisplayedItemRangeChanged L3122–3591, readHistory L2612+, R16 CoreListChatHistoryBackend.updateVisibleItemRange L1688, R10 L717–960. Отдельно учесть экземпляры, retained и реально видимые при интерактивном pop, split и overlay. Если covered вызывает полезные операции, выяснить их контракт. Сначала останавливать только forced refresh полностью невидимого владельца, возобновлять одним пересчётом после подтверждения видимости. На активном экране сохранить 10 s до проверки всех дедлайнов. Затем только при преобладании пустой работы переиспользовать набор кандидатов по поколению истории, range, translation, settings и read eligibility с исходным сроком свежести. Не кэшировать результат read state.

T2/T3/T4/T9 — оба backend, новое сообщение, реакции, факты, перевод, переход комментарии→канал, отмена свайпа. Цель — 0 принудительных сканов скрытого владельца после перехода, ≥30% меньше необязательных проходов в целевом тесте, без роста времени актуализации за пределы A. Риск — устаревшие счётчики. Откат — вернуть таймер 10 s и немедленно пересчитать.

### EN-11 · P2 · проверить полные обновления до изменения diff

C3–5 и upstream, высокая для allUpdated, средняя для видимой нагрузки. После EN-10. R13 ChatHistoryListNodeImpl.beginChatHistoryTransitions L1965–1994,2288,2535–2598, requestMessageUpdate L5215,5297. R15 preparedChatHistoryViewTransition L33–39, R16 CoreListChatHistoryBackend.chatHistoryTransaction L930–1061 и CoreListEntryItem.isEqual L1950–1965, R17 ChatMessageBubbleItemNode.asyncLayout/applyLayout L1715–1758,4406. Только в CI и короткой диагностике параллельно вычислить список wouldSkip без второго UI apply. Сначала воспроизвести два теста stale poll из раздела upstream. При необходимости отдельно адаптировать проверку stableId на актуальном opaque state, пропуск удалённого и пересчёт высоты. Затем разрешить только доказанно эквивалентный вход целиком. Не ставить allUpdated=false для всех чатов. Включать в ключ все layout-зависимости и контекст соседей. Любая неизвестная зависимость → A.

T0/T2–T5 — обновить опрос и вставить service row одновременно, удалить до apply, проверить альбом, голосование, selection, spoiler, edited/deleted, перевод, тему, шрифт, accessibility, hole, read markers, закрепление и якорь обоих backend. Цель — ноль визуальных/функциональных расхождений, ≥20% меньше apply при эквивалентных эмиссиях без роста hitch. Риск высокий. Откат — принудительное обновление G и инвалидация подготовленного diff.

### EN-12 · P2 · сгруппировать только доказанные серии writer

A, B4 и #391, высокая для ограничений, неизвестна доля. После EN-06/07. R07 GoldgramHistoryStore.nativeEvent L3471–3501, drainDeferredWork L493–546, GoldgramBoundedTransaction L286–324, committedRead L452+, GoldgramSQLiteFence L3527–3560. По replay журнала типизированных синтетических операций проверить долю совместимых соседей. Если доминирует event 0, остановиться. Для допустимых edit предпочтительно передать уже имеющуюся входную пачку одним блоком очереди, сохранить исходные условия G, лимит 4/128 KiB/50 ms и последовательную обработку несовместимых. Не добавлять задержку сбора. Никакой перестановки через read, purge, fence, expiration, аккаунт, original, evidence или deletion. До доказательства неизменности FIFO оставить G.

T0/T8/T9 — сценарии #391/#392, истечение на каждом шаге, rollback всей группы, повтор без двойного didCommit, 2 readers, одинаковые scope, остановка во время закрытия допуска. Цель — меньше COMMIT на совместимых сериях ≥25%, тот же порядок, нет потерь и деградации p95 одиночных подтверждений. Откат — индивидуальная подача на старый drain, без миграции.

## Условные направления

### EN-13 · P2 · обслуживание возрастной очистки

F2 высокая, нагрузка телефона неизвестна. R07 GoldgramHistoryStore.ageRetentionSelectSQL L1568–1575, purgeAgedJournal L1593+, GoldgramArchiveReader.ensureJournalTimer L1829, runAgeAutoclearIfDue L2019–2089. Отделить пустые вызовы от тяжёлой выборки. Если возрастает время при backlog, в CI сравнить исходный план с выбором групп по имеющемуся индексу и ограниченным продолжением по устойчивому ключу. Не переносить LIMIT внутрь до проверки всех событий и revisions группы. Не вводить новый индекс, пока стоимость обслуживания при вставке не учтена. Кандидат допускается при совпадении последовательности, включая равные даты и позднюю запись, и ≥30% меньше VM steps на 27k без ухудшения пустого случая. Для пустого режима планировать следующий due по известному deadline с пересчётом при изменении настройки, часов и foreground.

T0/T8 — смешанный возраст, удаление только разрешённой категории, interrupted, rollback, private/public, 24-й и 25-й, reinsertion, receipt, повторный запуск. Эффект — короче занят writer. Риск — потеря событий. Откат — исходный SELECT и таймер, не удалять receipts.

### EN-14 · P2 · лишние циклы обсуждений и Live

D, высокая для тиков. R08 GoldgramDiscussionMonitor.init/stop L2324–2417, goldgramSeedDiscussion L1995–2089, R20 keepPollingChannel L125+, R07 GoldgramLiveBridge.start/activated/poll L5621–5645,5699–5709,5773–5794. Измерить число реально пустых срабатываний. Если подтверждены, первое изменение — проверять active до readSecret на той же допустимой очереди и ещё раз перед сетевым запуском. Второе, отдельное — подписывать labClock только при включённом LAB и foreground. Нужен гарантированный сигнал изменения флага и аккаунта, иначе сохранить периодику. Не убирать drainPending при false. Сохранить стандартные polledChannel, pts-gap, timeout, единичный seed на начало подписки, TLS pin, backoff, inFlight и commit cursor после успешной записи.

T0/T2/T8/T9 — выключенный и включённый LAB, быстрое переключение, сеть недоступна, истечение, восстановление и смена master. Цель — ноль лабораторных тиков в off, ноль чтений ключа неактивным poll после guard, одинаковая доставка после возврата. Риск — потеря синхронизации, откат раздельно к G.

### EN-15 · P2 · фон и приоритет работы

B1, D, высокая для общей очереди, низкая для связи QoS с теплом. R01 handleDidEnterBackground L2682–2717, R02 SharedWakeupManager.startWindow/retire/checkTasks/finishRetiringWindows L1050–1199, R07 GoldgramHistoryStore.storageQueue/runWriter L361–364,431–452 и fence L3527–3560. После EN-14 собрать queueDelay и active duration по причинам, владельцу lease и результату expiration. Только если доказана цена необязательной подготовки, вынести чистую агрегацию или подготовку maintenance на utility по неизменяемому снимку. Перед apply проверить generation и deadline. Не использовать sync по кругу, не переносить транзакцию и не снижать весь QoS. При 0xDEAD10CC приостановить выпуск, выяснить владельца по отдельному стеку и журналу, не скрывать ошибку.

T0/T8/T9 — два reader, expiration между accept и apply, отмена task, звонок, push, upload, переключение аккаунтов. Успех — один completion на окно, ноль незавершённых владельцев после закрытия, p95 writer/foreground не хуже T1, не создаётся новая работа ради журнала. Риск — инверсия приоритетов. Откат — подготовка на исходном владельце и отмена старых поколений.

### EN-16 · P2 · первая картинка, повторный decode и animation driver

E/F, предположение о цене. R21 DCTMultiAnimationRendererImpl.updateIsPlaying L860,891–925,1015, R32 get/getFirstFrame L1332–1447, R33 SharedDisplayLinkDriver L132–254, R22 TransformImageNode.setSignal/asyncLayout L73–177, R23 chatMessagePhoto L814–880, R35 ChatMessageInteractiveMediaNode.updateVisibility L518–659. Установить причину активности последнего клиента на статическом экране. Если он невидим, освобождать подписку в существующем lifecycle с защитой от возврата переиспользованного узла. Повторный decode подавлять только при одинаковом поколении ресурса, полноте, ориентации, цвете, blur, scale, transform и геометрии. Сначала использовать уже имеющееся состояние узла, без глобального кэша. Сохранить fallback первого кадра, progressive и ручное воспроизведение.

T4/T5 — контраст пустого текста и emoji, resize, thumbnail→full, уход экрана и возврат. Цель — ноль тиков собственной анимации при нуле клиентов, ≥20% меньше доказанных повторных decode без деградации p95 и памяти. Риск — пустая картинка или фризы. Откат — прежняя подписка/декодер. ProMotion не ограничивать.

### EN-17 · P2 · кэш, удержанные файлы и предзагрузка

F/H/I, механизмы подтверждены, нагрузка неизвестна. R30 ChatListContainerNode.applyItemNodeAsCurrent L152,401–425, R19 SharedAccountContext L1062–1082, R31 automaticEnergyUsageShouldBeOnNow L551–586, R24 MediaBoxFileContextV2Impl.PartialState.processWrite L494–540, R25 TimeBasedCleanupImpl.resetScan/touch L376–611, R08 goldgramBackupMedia/goldgramRestoreRetainedMedia L1809–1845, R17 ChatMessageBubbleItemNode.applyLayout L4492–4517. Сначала сопоставить raw/effective, причину fetch, partial ranges, eviction, link/copy/restore и bytes. При нарушении настройки синхронизировать именно root-preload с effective, сохранив enablePreloads и реактивность порога. При повторном restore объединить только одновременные запросы одного ресурса одного аккаунта и поколения, выполнить все completion, не терять pin. Уже есть Set для touch, не откладывать TTL ещё раз.

T1/T5/T9 — порог ≤4, промежуточный и ≥96 на mock battery, ручное открытие, медленное соединение, частичная загрузка, fallback copy, TTL, повторное появление, eviction и разделение аккаунтов. Цель — ноль запрещённых стартов root-preload и дублирующих одновременных restore, сохранность данных. Риск — задержка доступности медиа. Откат по одному флагу, без очистки.

### EN-18 · P3 · legacy Mx и диагностика

G, низкая уверенность в активности. R28 TLParser.writeEditHistoryLocked/scheduleEditPersistLocked/appendEditedText L327–411, R29 customLog2 L126–150, R05 replace_once L9–49, R07 GoldgramStabilityDiagnostics L36–109 и вызовы L745,1080. При включённом MxAntiEdit считать повторные сериализации и обращения к логгеру без содержимого. Только при подтверждении пропускать запись уже сохранённого неизменённого поколения, сохраняя исходные сроки оригиналов, немедленную фиксацию правок и обработку сбоев. Дорогую классификацию SQL заменить заранее определённой категорией в месте вызова лишь при измеримом выигрыше. Не снимать информацию об ошибках и блокировках.

T0/T2 — выключенный режим, оригинал, редактирование, повтор, restart, превышение лимитов, ошибки сохранения и защита данных. Успех — неизменная выдача истории, нет повторной сериализации clean generation, стабильность логов ошибок. Риск — потеря правок, откат шаблона R05 и исходного классификатора.

### EN-19 · P3 · поиск, автор, медиацентр

G, гипотеза о работе после ухода. R26 GoldgramAuthorSearchScreen.scan L692–697, GoldgramUnifiedSearchScreen.submitSearch/scanGlobal/scanPeer/runDeepPage L3517,3666,3711,3786, GoldgramMediaCenter.restart/loadNext/loadCachedRecent/watchTimedRows L5047–5231. Проверять поколения и подписки после dismiss отдельно от перехода к найденному сообщению с сохранением экрана в стеке. Если устаревшие callbacks реально порождают следующую страницу, отменить на окончательном закрытии текущий disposable, увеличить generation, проверять token до rebuild и до запуска страницы. Сохранить намеренно продолжающиеся операции и pause/resume.

T5/T6 — поиск по автору везде и локально, исключения, архив, пустые страницы, отмена и повторная навигация. Цель — после окончательной отмены ноль новых запросов от старого поколения и тот же порядок/полнота результатов. Риск — потеря позиции. Откат к G без сброса индекса.

### EN-20 · P3 · SSE и страницы AI

G/I, гипотеза о цене активной генерации. R27 GoldgramOUProfiles L1343, GoldgramOUPagedArchive.stagePages/diskBytes/commit L1771–1820, GoldgramSSETransport.urlSession L3105–3125+, GoldgramPluginNetwork.stopStream/finishStream/startStream L3539–3565, R26 GoldgramCommentsScreen.loadComments/analyzeNext L2401–2457. diskBytes обходит файлы при commit, измерять частоту commit на один ответ. Если UI догоняет каждый фрагмент, объединять только отрисовку последнего состояния за один уже запланированный main turn, без потери фрагментов parser. Финал/Stop выгружать немедленно один раз. Не менять атомарный индекс, контроль квоты, consent или изоляцию профилей.

T7 — mock разбитого UTF-8, остановка, частичный ответ, ошибка, поздний callback, смена профиля и фона. Успех — точный финальный текст, один terminal callback, ноль лишних вызовов провайдера при обычном чтении без незавершённых задач. Риск — пропуск последнего фрагмента. Откат — исходный поток прогресса.

## Правило выбора выпуска

После T1–T4 составить таблицу по сценариям с числом случаев, стоимостью единицы и долей общей наблюдаемой работы. Выбрать один независимый путь с максимальной воспроизводимой ценой и приемлемым риском. Не складывать проценты разных задач. Пример ограничения — если серия составляет 20% байтов и её цену удалось уменьшить вдвое при прочих равных, ожидаемый общий выигрыш порядка 10%. Не экстраполировать F1 на весь процесс.

|Стадия|Критерий перехода|
|---|---|
|P0|Стабильная идентификация и наблюдение с ценой в бюджете T1. Экономия не заявляется|
|P1|Первый практический ориентир 10–20% целевой метрики в выбранном сценарии и отсутствие регрессий. Для дешёвого дефекта допустим ноль лишних вызовов без регрессии|
|P2|Проверить суммарно 15–25% CPU s/min и 20–35% ненужных callbacks относительно исходной пары при подтверждённом источнике. Не называть это энергией|
|P3|Открывать только по ненулевой активности или воспроизводимой регрессии целевой функции|

Исходные 50–70% избыточной записи и 30–50% ненужных пробуждений применимы только к выделенной устранимой части. Для interrupt/s нужен системный источник. Цели 25–40% CPU energy и 20–35% общей энергии приложения остаются исследовательскими. Первую проверять по согласованному Δ(P+E) в сравнимых условиях. Для второй требуется независимая оценка энергии всего приложения, которой в B1–B4 нет. При отсутствии сопоставимых данных оставить N/A.
