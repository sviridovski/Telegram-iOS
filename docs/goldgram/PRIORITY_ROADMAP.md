# PRIORITY ROADMAP — universal Goldgram Plugin Engine

**Priority P0 — user-approved 2026-11-25.** Finish and stabilize a powerful, reusable plugin platform BEFORE resuming optional standalone plugin features or unrelated native Goldgram enhancements. AI Command Center 2.1.8 is the first reference/acceptance plugin, not the architecture's special case. Critical bug, security, privacy, compatibility and CI fixes remain permitted during this phase. Do not treat this roadmap as implemented functionality.

## Stage A — engine first
1. Verify #269 on iPhone with the unchanged imported original AI Commander: plugin-declared 57 settings, eight standard and three custom profiles, model selection, prompts, seven menu actions, draggable AI button, account-specific settings and actual DeepSeek request. Copy a news item/comment into the composer, tap AI, use the plugin-selected profile/model/prompt, preview and insert the answer in the original draft. Manual sending only.
2. Build a reusable, versioned GGAPI compatibility layer and GoldAPI; inventory methods, signatures, capabilities and permissions, test real plugins, document supported and unsupported behavior. No fake grants, successful no-op claims, or unconditional promise of full Ghostgram compatibility.
3. Generalize declarative UI, plugin-owned controls/settings, callback lifecycle, scoped chat/comment access, approved network services, account isolation and secure credential handling. Support independent plugins, multiple registered buttons/actions, collision handling and teardown; preserve app stability. Dynamic model selection via provider model discovery where supported, with user approval and current provider verification, not hardcoded latest-model claims.
4. Improve paste/file import, editor, hot reload without IPA for supported APIs, version rollback, safe mode, useful console/errors, limits/timeouts/cancellation, resource monitoring and permission review. No uncontrolled background work or raw Telegram sessions/archive/credentials exposed. Keep Ghost, SQLite, independent Collector and Live Bridge behavior unchanged; preserve access restrictions and explicit external-data approval.
5. Publish SDK/reference, permission and compatibility matrix, sample plugins and repeatable tests. Test at least the original AICC and independent small plugins exercising distinct APIs, simultaneous activation, persistence, reload/rollback, failure/cancellation, account and chat isolation, and regression of existing Goldgram. Check actual iOS device behavior, not just mocked JS or green CI. Optimize warm-cache builds toward 15–20 minutes without disabling checks.
6. Exit gate: agree with user that the reusable engine meets these acceptance criteria, known limitations are documented, and stable baseline is confirmed. No rigid build-number promises.

## Stage B — after engine acceptance
Resume both development tracks, choosing next features with the user:
- Independent plugin development: AI Commander 3.0, Voice AI, Smart Translator, News Analyzer, AntiScam Pro, Chat Analytics, Smart Digest, AI Search; examples, not automatic commitments. Plugin code/config updates should avoid full IPA rebuilds whenever existing native API suffices.
- Native Goldgram feature improvements: archive, media, search, UX and other agreed additions. Public Discussion Reader remains a deferred idea for genuinely public content via official widget, respecting access boundaries.
- Expand native APIs when justified by reusable requirements, with scoped permissions, tests and docs.

Start new project chats with [START_HERE.md](./START_HERE.md), then consult this roadmap and relevant canonical sections when needed. Refresh START_HERE together with affected records after meaningful project changes. The user explicitly approved engine-first priority. Update milestones and decisions after each verified stage; never trigger an IPA build for documentation-only changes.


### #269 device checkpoint / #270 usability step
Original AICC request and generated response confirmed by user on iPhone. #270 candidate adds native engine-level per-plugin request/preview confirmation preferences with explicit scoped opt-out, reset and manual sending preserved. Verify on device before continuing broader GGAPI/multi-plugin work. This is part of Stage A, not engine acceptance.


## Approved detailed execution plan

**Подробный утверждённый технический план:** [PLUGIN_ENGINE_2_ROADMAP.md](./PLUGIN_ENGINE_2_ROADMAP.md). После проверки #270 следующий этап — многоплагинность (ориентир #271), затем сетевой API, SSE, UI, lifecycle, GGAPI/GoldAPI, обновления, диагностика и SDK. Номера ориентировочные; критерии приёмки обязательны.


### #270 checkpoint — confirmed
CI green, user confirms both disabled confirmation dialogs no longer interrupt the workflow. Proceed to multi-plugin stage next; remaining lifecycle/persistence tests stay in regression matrix. No source changes at this checkpoint.


### #271 candidate — multi-plugin stage
Registry, independent controls/actions and bounded isolated execution implemented; A/B mock worker and Swift routing/merge/slots tests passed. CI and on-device acceptance pending, #270 fallback. Grouped layout, one floating button per plugin, global four-execution cap, no persistent queue. Next network stage only after validation.


### #271 accepted / #272 candidate
#271 green and device-confirmed by user; #272 implements scoped DeepSeek GET/POST, catalog cache/freshness, JS API and dynamic opt-in select. Existing AICC 2.1.8 unchanged. [CI #272](https://github.com/sviridovski/Telegram-iOS/actions/runs/45718823181) in_progress. Full device validation pending; next #273 streaming only after acceptance.


### #274 candidate — Streaming Engine
User requested independent on/off controls for new features. Scoped opt-in SSE, optional live panel/indicator/partial result/statistics, legacy final response compatibility, worker progress callbacks and bounded cancellation implemented. Default off, original AICC JS unchanged. [CI #274](https://github.com/sviridovski/Telegram-iOS/actions/runs/45737637443) in_progress. Full iOS/device acceptance pending; #273 fallback. Next extended UI Engine only after validation.


### #275 candidate — configurable UI Engine
Native switches, numeric editors, searchable selections, optional grouped/settings schema and read-only UI, per-plugin action/button visibility/title, enhanced UI switch, explicit schema re-render and bundled UI test. [CI #275](https://github.com/sviridovski/Telegram-iOS/actions/runs/45751521153) in_progress. #274 fallback. Full UIKit/device verification and remaining advanced UI scope pending. Next P0 Event Bus after acceptance.

## #275 accepted — extended UI Engine checkpoint (2026-11-26)

User reports #275 works very well, sliders change the context menu, button editing works, and other tested functions work. This is user-reported device acceptance of the tested UI flows, not a separately instrumented pass of every acceptance-matrix case. CI [#275](https://github.com/sviridovski/Telegram-iOS/actions/runs/45751521153) remains green (all three jobs; 20m06s wall), feature HEAD `1699a18cbf304a3884f8b8a538cc8edfd0915f99`. #275 is now the current green/device-accepted recovery baseline. Remaining individual persistence, isolation, failure and regression tests stay in the matrix. Next P0 stage: Event Bus/lifecycle (target #276), typed scoped events, subscriptions/once/off and command registration, teardown and bounded disposable execution; exact implementation subject to source review. Preserve plugin-owned UI, optional controls, privacy, SQLite, Ghost, Collector, Live Bridge and cache/test configuration. No application code changes or new build for this checkpoint.

### #276 candidate — scoped Event Bus/lifecycle
Opt-in foreground chat.opened/closed, bounded per-execution on/once/off/local.emit, manual context-menu commands and native teardown. [CI #276](https://github.com/sviridovski/Telegram-iOS/actions/runs/45756006091) queued at first verification; #275 fallback. Full lifecycle parity, slash interception and durable background events not implemented. Verify CI and actual device; next P0 extended GGAPI only after acceptance.

## Post-plugin priority — archive ingestion and discussion freshness regression (2026-11-27)

User explicitly requested that after the planned plugin milestones, work return to edited/deleted message reliability. Reported observations: edited list refresh/import appears to start only when user enters the Edited section; opening news discussions beforehand can show "оригинал не получен"; even after edited entries have arrived, a substantial number of comments still show missing originals. User reports iPhone 8 internet and VPN enabled. Device-reported symptoms only; no current collector database, logs, network trace, exact deployed script versions or cursor evidence inspected in this checkpoint. Do not infer a root cause, or claim that enabled VPN proves healthy event delivery. #285 CI was in progress at verification; no change to current plugin roadmap or source.

After completing and accepting the currently planned plugin sequence (including AI Commander 3.0, unless user changes priority), make archive ingestion/freshness the first native stabilization milestone, before optional additional native features. Investigation plan:
- Verify actual installed Collector/Supervisor and Live Bridge versions/config and health, using existing authorized diagnostic interfaces. Distinguish source capture, transport, validated import, committed edit/delete cursors, identity matching and UI invalidation. Check why entering Edited appears necessary; review foreground/start/resume triggers and existing notification path without relying on list-controller lifetime. Verify no read-state changes, unnecessary polling, or background execution guarantees beyond iOS limits.
- Use synthetic ordinary non-expiring unprotected messages in a controlled test dialog/discussion to isolate delivery vs display failures, compare collector and main-phone SQLite records and event order with account/peer/message identity, edit/delete batch cursor and commit outcome. Avoid logging private message text, secrets, session data or personal IDs in public docs. Confirm only legitimate existing archive scope; do not expand capture of secret, protected, disappearing/view-once or otherwise excluded content or bypass access boundaries. Preserve Ghost, independent Collector, Live Bridge and existing SQLite; no reset or second database. No speculative transport switch or modification until evidence.
- Check live update of an already-open discussion after successful authorized import, without opening archive list or restarting. Exercise startup/resume, reconnect, local/remote route if applicable, duplicate replay and interruption, existing originals vs unknown originals. For unavailable originals, distinguish pending synchronization from genuinely absent data; never fabricate original text or promise reconstruction if no valid retained source exists. Preserve already-known real originals and accurate revision ordering, deduplication and cursor-after-commit guarantees. Test deleted list freshness within existing authorized scope as well; user has not separately demonstrated a deleted-list defect.
- Acceptance: ordinary test results update in archive and corresponding open chat/discussion without manually entering Edited; missing-original classifications explained by traceable pipeline state, no false completeness claims; no regressions in privacy, account isolation, storage integrity, battery/network use, or accepted plugin behavior. Keep CI 15–20 min goal. No implementation or device tests performed for this newly reported issue yet.

## Approved AI Search sequence (2026-11-28)

User approved the proposed tiled AI Search plan. Foundation 1.0 (#300 candidate) is the native query-only planner and reviewed filters; Foundation 2.0 adds bounded multi-term search, dedup and results UI; then AI Intelligence scoped context/documents, Archive Reliability 2.0, and Semantic Search only after archive reliability with explicit eligible selected excerpts. Preserve existing ordinary search and privacy; no bulk archive transfer or global JS bridge. Verify each stage before moving on. See AI_COMMANDER_3_PLAN.md and START_HERE.md for status.

## Foundation 2.0 scope addition (2026-11-28)

User-approved yellow in-message match highlighting on opening a search result (ordinary and AI search, channels/groups/private chats; actual text/caption matches only). Preserve native exact jump and return, formatting and privacy. See AI_COMMANDER_3_PLAN.md for acceptance checks. Not implemented yet.

## Foundation 2.0 scope addition — word forms (2026-11-28)

User requests an optional «Учитывать словоформы» switch in ordinary and AI search. Distinguish literal matching, same-lexeme inflections and separate synonyms; prefer local bounded matching, actual spans for highlights, preserve dedup/navigation and privacy. See AI_COMMANDER_3_PLAN.md for proposed design and tests. Not implemented yet.

## Foundation 2.0 implementation checkpoint — #301

Candidate 30d719bbc4e1bfac2fa3b3bb3ac7fc3c661ff667, CI running. Includes approved multi-term OR, limited optional word-form matching, AI alternatives, cards/counts/stop and exact-target yellow highlight. Detailed limits, tests and acceptance in AI_COMMANDER_3_PLAN.md; do not mark accepted before user device checks. Next Intelligence → Archive Reliability 2.0 → Semantic.

## Foundation 2.0 accepted — 2026-11-29

#301 30d719bbc4e1bfac2fa3b3bb3ac7fc3c661ff667, CI green 40m32s; user installed and reports all works (general acceptance only). Next AI Intelligence; Archive Reliability 2.0 and Semantic follow. See START_HERE.md for current checkpoint. No new build for this documentation update.

## AI Intelligence 1.0 candidate — #302

2083e4680380e3c0d1d385db531cb23131f0b8a3, [CI](https://github.com/sviridovski/Telegram-iOS/actions/runs/46196745862) queued. Explicit selected public broadcast posts, six analysis tasks, source references; conservative scope and local tests documented in AI_COMMANDER_3_PLAN.md. #301 remains accepted fallback. Verify device and decide next Intelligence increment before Archive Reliability 2.0 and Semantic Search. No CI for this docs update.

## 2026-11-29 — #302 green CI; Intelligence 1.0–6.0 roadmap approved

- Verified exact working HEAD 2083e4680380e3c0d1d385db531cb23131f0b8a3; [CI #302](https://github.com/sviridovski/Telegram-iOS/actions/runs/46196745862) completed success in 29m52s (2026-11-28 22:27:30–22:57:22 UTC); IPA artifact 15284841443 present/unexpired. Device installation, live DeepSeek analysis and source navigation not yet reported. #301 remains accepted rollback. CI goal 15–20m remains open.
- User explicitly approved proposed expanded Intelligence roadmap: «Бро, мне это нравится, тогда придерживаемся этого плана». Develop sequentially with device acceptance and privacy checks, no fixed CI-number promises. 1.0 (#302): manual selection of eligible public channel posts, six analysis tools, source links. 2.0 Channel Intelligence: topic query, user-selected eligible public channel, period, bounded publication retrieval using existing search/word forms/alternatives, preview and approve selected sample, chronological and thematic report with references and coverage. 3.0 AI Compare: user-selected multiple eligible public channels, same topic and time window, balanced per-channel samples, compare reported claims, differences in coverage/framing, potential contradictions, citations; distinguish absence in retrieved sample from absence of coverage and claims from verified facts. 4.0 Comment Intelligence: explicit selected public post/discussion, bounded pagination over eligible available public comments, aggregate topics, stance/sentiment with uncertainty, repeated opinions and similar phrasing (not proof of bots); remove author identifiers and minimize personal data, no individual political profiling or targeted monitoring, show analyzed/excluded counts and sampling limitations. No private/protected/secret/ephemeral content, bypasses or bulk archive upload. 5.0 Deep Analysis: bounded batches, intermediate synthesis and final report with source mapping; per-stage coverage, token/cost estimates, explicit scoped consent, budget caps, progress/stop, dedup and partial-result handling. Build minimal bounded batching earlier when necessary; 100 posts or thousands of comments are design goals, not confirmed capacities. 6.0 Intelligence Center: integrate workflows into a unified tiled interface, existing AI model/key/finance, source navigation, controlled session-local output. Documents/Commander integration remains deferred separately; after Intelligence sequence, Archive Reliability 2.0 then Semantic Search unless user explicitly reprioritizes. Critical regressions and CI optimizations can be addressed earlier.
- All phases: general public-news analysis and source comparison, not operational targeting or individual political dossiers; public content is still subject to eligibility, minimization, consent and Telegram access boundaries. No automatic sending, silent upload, second SQLite or changes to Ghost/Collector/Live Bridge. Do not claim full coverage or independent fact verification; use source links, uncertainty and distinguish source statements from verified events. Implementation design, source limits, pagination and model capacity require verification at each increment. This is approval/planning only; no code or CI triggered.

## 2026-11-29 — standalone AI Intelligence tile in Goldgram

- User requested moving AI Intelligence into its own tile in the main Goldgram section. Add this entry point with Channel Intelligence 2.0, rather than waiting until 6.0. Keep the existing search-result selection and quick entry from expanded search. Design a standalone tiled landing screen with currently implemented analysis modes, model/finance access via the existing native-search configuration, and clear entry to source selection. Later versions add channel comparison, public comment analysis and large-volume analysis to the same landing screen; unavailable workflows must not appear operational. Preserve existing dashboard tile ordering, visibility/pinning and customization; inspect actual implementation before allocating a stable new tile ID. No migration that resets existing preferences, no second database, credentials or background requests. Verify both entry paths, back navigation, selection isolation, light/dark appearance and dashboard customization on device. This is a plan change only; #302 remains green, device acceptance pending, #301 rollback. No code change or CI run.
