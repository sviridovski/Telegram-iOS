# Goldgram Energy Monitor · M2 · six device scenarios

## M7a · 13.12.2026 · User observation: news-channel scrolling heat and drain

User reports: «Ещё бро проценты падают и телефон нагревается когда я листаю ленту новостей на канале». Treat as separate real-use foreground workload in addition to M3a ChatGPT ↔ Goldgram switching. Last explicit installed build #412, exact 1301b5890e86fb83fd82d1b44bab55441fd65c2f; observation does not explicitly identify build, refresh setting, duration, battery percentage loss, thermal level, channel media mix or monitor state. Do not assign cause or call this a confirmed regression. #413 CI still in_progress at check (49124045301), production head unchanged 2143c1f3ff2c2fb4f107b4a29e9e5f4a425b5d84.

Rechecked ENERGY_MONITOR_RESULTS.md #408 channel baseline: 204.610 active s, 52.285 process CPU s = 15.33 CPU s/min, retained channel surface 187.575s, 3658 SQLite BEGIN and COMMIT each, 5809 CoreList update input units, 9071 inline reconciliation visits/135 batches, 24.688MB logical MediaBox write returns (7.24MB/min, highest of the six old reports), 64/77 equal normalized views, 410/441 equal compared reactions (existing reaction skip). Thermal ledger retained nominal; does not disprove today's subjective heat. No attribution of CPU to individual path, no GPU/display/decoder/physical I/O/network byte evidence. Counts are not unique messages, actual frames, or evidence of needless writes. No recent controlled comparison or measured physical battery improvement.

Prioritize channel-scroll investigations alongside EN15/T9b, not just comments. Add T2b foreground scrolling (extension of T2, not replacement). On next consolidated diagnostic only, compare same channel/post window, identical scroll pace/gestures, matched warm cache, brightness, network, FR switch position, initial thermal state, media autoplay/preload settings, monitor mode, no switching apps; compare 180s scrolling with matched 180s stationary reading when needed. Optional matched text-heavy vs media-heavy channel as descriptive secondary isolation, do not conflate content/cache differences. Prefer existing 60Hz ON setting for consistent comparisons if already selected; do not silently change user's actual setting. Record active CPU s/min, UI transitions/range/updates/apply, inline visits/batches, equal views/reactions, snapshot/event0 and transaction rate, logical media writes, four EN11b shadow counters when available, actual setting and thermal state. Compare baseline/counters overhead separately if necessary; stop on serious heat, avoid mandatory tests now. Do not publish channel identities or content. Distinguish cold/new media from repeat/warm scrolling, and actual user observation from #408 historical mixed baseline.

Source investigation priorities for active scrolling: (1) EN09/10 visible-range processing and hidden preview/extended media manager lifetimes; avoid altering polling/read semantics or skipping all empty transactions; (2) EN11 shadow, then only proven equivalent UI work elimination; (3) EN05 equality of views and EN08 derived archive reconciliation scope, preserve receipts/revisions/deletion semantics; EN04 Mx writer coverage before EN06/07; (4) EN16–18 animation/display-link idle, media node visibility, autoplay/prefetch/effective energy settings and decode/resource lifecycle, verify exact plan mapping before coding. Do not disable media globally, break intended preloading/Collector/Ghost/Live or change system refresh policy. These are hypotheses/inspection targets, not proven defects. Preserve EN15 next narrow step from M7; pair channel work in priority review and consolidated acceptance. No extra build or code changes for this observation; no full six-scenario repeat.
13.12.2026 · control build #408 CFBundleVersion 36926 · full SHA `97eacbf01216cd49f1ed7527f2759e20a80a2c8b` · [CI](https://github.com/sviridovski/Telegram-iOS/actions/runs/49018120851) success. All 6 locally parsed exports match SHA/schema 1/mode 1. User reported tests on iPhone 15 Pro Max. No raw JSON, content, identifiers or secret material retained. This is a descriptive same-build series, not a paired A/B or a stock Telegram comparison; test order, gestures, content/conditions not standardized. All numbers calculated from aggregate buckets; do not extrapolate daily.

## Monitor verification
At exact code SHA, Postbox/Sources/GoldgramEnergySession.swift GGEnergySession.begin/pause/resume/stop uses monotonic activeNanos and getrusage(RUSAGE_SELF) user+system deltas at foreground boundaries; begin/reset, asynchronous join and per-session summary. GoldgramEnergyRuntime.swift GGEnergyCoordinator.begin/stop/setPaused and GGEnergyRuntimeOwner.enter register owner once, gate by atomic generation; GoldgramEnergyMonitorCore.swift GGEnergyOwner.begin/stop initializes new buckets, tokens generation-bound, one in 64 only in sampled mode. Count mode has no timing samples. All expected/received owners equal, all dropped/inFlight/sampled/late/overflow flags zero, all registrationLoss false. Registered owners are not all possible owners. No generation carryover in reset design, but admitted work may cross pause/stop, or work originating earlier may be admitted in new session. Session counts and CPU are not lifetime metrics. Counts not assigned to a specific surface; includes navigation start/stop, CPU for whole host process. CPU excludes background and may not include work counted after boundary. Pause admits no new owner work; previously admitted transaction may still count. Source no periodic diagnostic timer/network/event storage; export only explicit; monitor overhead not quantified (no control). 
GoldgramEnergyWriterBridge.swift ggEnergyResolveWriter L69–77 dlsym both symbols using process handle; Session.begin only retains source if configure succeeds. All six mxWriterStatus=unavailable; distinguish missing export runtime vs configure refusal before concluding cause. CI arm64 export existence not runtime resolution. Archive writer accepts are not durable COMMIT, writer per-event WAL/queue not observed. SqliteValueBox BEGIN/COMMIT boundary attempts and failures only, Postbox counters overlap: never add. Inline archive committedRead uses its own SQLite C API and therefore is not represented by SqliteValueBox counters. No rollback, auto checkpoints, SQLite statement steps, physical writes, RAM/peak, GPU, decoder, energy joules, per-thread QoS/CPU, wire RPC, timers/hidden owner, badge cache or Live metrics. MediaBox bytes are logical returned/requested bytes, not NAND. Snapshot object bytes are serialized object Data length not RAM; serializedBytes is native JSON size, not file I/O. No false zero for missing owners. 
Ledger in Core L113–152 max 32 segments, unknown surface/activity/thermal or omission => incomplete. Scenario selector intent differs from actual surfaces: channel tracked 187.575s of 204.610; chat conversation 119.297s of 152.129; video channel 218.763s of 237.357, no dedicated media surface; search unknown 142.183s of 144.958, no main/tracker/media owners; comments retained thread78.852/channel30.055s plus 61.183s omitted (15 segments), mixed enter/exit; background elapsed568.825 vs active382.712, pause186.113s unmeasured, 41 segments/357.001s omitted; exact count or post-return phase not recoverable. Thermal raw 0 nominal,1 fair,2 serious,3 critical,4 unknown. Channel/chat/search nominal in retained ledger; comments retained nominal105.191/fair18.329s, omitted61.183 unknown; video fair158.856/nominal78.501; background retained nominal118.277/fair22.189/unknown71.358, omitted357.001; cannot infer peak or causal temperature. 
Method: rate/min=total*60/active seconds; rate/sec=rate/min/60; CPU core equivalent=100*CPU/active seconds; owner totals only same metric (SQL 3–4 owners). Each table cell absolute / per active min, NA omitted. Per-message denominator not unique: report counts visits, prepared IDs, batches, not unique messages. No lifetime summation. Postbox reason sum equals transaction count in all six.
|Scenario|Active s|CPU s|CPU s/min|One core %|Owners|
|---|---:|---:|---:|---:|---:|
|Channel|204.610|52.285|15.33|25.55|8|
|Chat|152.129|72.306|28.52|47.53|8|
|Background active|382.712|82.288|12.90|21.50|7|
|Comments mixed|184.703|124.890|40.57|67.62|8|
|Video|237.357|54.356|13.74|22.90|8|
|Search|144.958|40.742|16.86|28.11|4|

## Full comparison
|Metric (absolute / per active min)|Channel|Chat|Background active|Comments mixed|Video|Search|
|---|---:|---:|---:|---:|---:|---:|
|sqliteBeginImmediate|3658 / 1072.67|6108 / 2409.01|5383 / 843.92|6510 / 2114.74|3846 / 972.21|499 / 206.54|
|sqliteCommit|3658 / 1072.67|6108 / 2409.01|5381 / 843.61|6510 / 2114.74|3846 / 972.21|499 / 206.54|
|postboxTransaction|2477 / 726.36|5108 / 2014.61|3451 / 541.03|5421 / 1760.99|2734 / 691.11|410 / 169.70|
|postboxCommitReturned|2477 / 726.36|5108 / 2014.61|3451 / 541.03|5421 / 1760.99|2734 / 691.11|410 / 169.70|
|postboxUpdate|206 / 60.41|526 / 207.46|117 / 18.34|1426 / 463.23|512 / 129.43|6 / 2.48|
|postboxSkip|410 / 120.23|156 / 61.53|0 / 0.00|153 / 49.70|355 / 89.74|0 / 0.00|
|preprocess|632 / 185.33|2612 / 1030.18|173 / 27.12|3370 / 1094.73|1222 / 308.90|9 / 3.73|
|captureAllowed|632 / 185.33|2609 / 1029.00|113 / 17.72|3369 / 1094.40|1222 / 308.90|9 / 3.73|
|snapshotNew|378 / 110.84|2026 / 799.06|59 / 9.25|1075 / 349.21|437 / 110.47|4 / 1.66|
|snapshotEqual|104 / 30.50|209 / 82.43|0 / 0.00|1021 / 331.67|274 / 69.26|0 / 0.00|
|snapshotChanged|152 / 44.57|428 / 168.80|55 / 8.62|1316 / 427.50|511 / 129.17|5 / 2.07|
|snapshotEviction|371 / 108.79|1962 / 773.82|58 / 9.09|1013 / 329.07|434 / 109.71|3 / 1.24|
|snapshotObjectBytes|718831 / 210790.10|2384809 / 940575.59|215799 / 33832.10|4498433 / 1461294.23|2351599 / 594445.93|26002 / 10762.58|
|serializedBytes|429412 / 125920.84|1065570 / 420263.90|60946 / 9554.87|1264154 / 410654.32|722666 / 182678.20|9296 / 3847.74|
|event0|528 / 154.83|2400 / 946.57|113 / 17.72|2348 / 762.74|948 / 239.64|9 / 3.73|
|event1|5 / 1.47|14 / 5.52|1 / 0.16|38 / 12.34|3 / 0.76|2 / 0.83|
|event2|2 / 0.59|62 / 24.45|0 / 0.00|26 / 8.45|0 / 0.00|0 / 0.00|
|writerAttempt|535 / 156.88|2476 / 976.54|114 / 17.87|2412 / 783.53|951 / 240.40|11 / 4.55|
|writerAccepted|535 / 156.88|2476 / 976.54|114 / 17.87|2412 / 783.53|951 / 240.40|11 / 4.55|
|viewsRPC|43 / 12.61|15 / 5.92|0 / 0.00|12 / 3.90|6 / 1.52|0 / 0.00|
|viewsRPCMessageIDs|77 / 22.58|23 / 9.07|0 / 0.00|22 / 7.15|11 / 2.78|0 / 0.00|
|viewsEqual|64 / 18.77|22 / 8.68|0 / 0.00|5 / 1.62|4 / 1.01|0 / 0.00|
|viewsChanged|13 / 3.81|1 / 0.39|0 / 0.00|17 / 5.52|7 / 1.77|0 / 0.00|
|reactionsRPC|10 / 2.93|23 / 9.07|0 / 0.00|41 / 13.32|8 / 2.02|0 / 0.00|
|reactionsRPCMessageIDs|748 / 219.34|1122 / 442.52|0 / 0.00|1492 / 484.67|704 / 177.96|0 / 0.00|
|reactionsEqual|410 / 120.23|153 / 60.34|0 / 0.00|153 / 49.70|355 / 89.74|0 / 0.00|
|reactionsChanged|31 / 9.09|24 / 9.47|0 / 0.00|51 / 16.57|46 / 11.63|0 / 0.00|
|viewsCandidate|77 / 22.58|23 / 9.07|NA|22 / 7.15|11 / 2.78|NA|
|viewsSuppressed|0 / 0.00|0 / 0.00|NA|0 / 0.00|0 / 0.00|NA|
|reactionsCandidate|3256 / 954.79|3125 / 1232.51|NA|4031 / 1309.45|2024 / 511.63|NA|
|reactionsSuppressed|2508 / 735.45|2003 / 789.99|NA|2539 / 824.78|1320 / 333.67|NA|
|historyTransition|107 / 31.38|583 / 229.94|190 / 29.79|2092 / 679.58|421 / 106.42|NA|
|historyAllUpdated|107 / 31.38|583 / 229.94|190 / 29.79|2092 / 679.58|421 / 106.42|NA|
|displayedRange|280 / 82.11|1867 / 736.35|480 / 75.25|3193 / 1037.23|69 / 17.44|NA|
|displayedRangeEmpty|0 / 0.00|1 / 0.39|60 / 9.41|0 / 0.00|0 / 0.00|NA|
|coreListTransaction|121 / 35.48|714 / 281.60|523 / 81.99|3285 / 1067.12|439 / 110.97|NA|
|coreListInsert|84 / 24.63|1102 / 434.63|2003 / 314.02|1379 / 447.96|57 / 14.41|NA|
|coreListUpdate|5809 / 1703.43|49854 / 19662.56|26786 / 4199.40|111619 / 36258.89|23940 / 6051.64|NA|
|coreListDelete|25 / 7.33|590 / 232.70|1874 / 293.80|723 / 234.86|0 / 0.00|NA|
|coreListNoItemChanges|14 / 4.11|131 / 51.67|333 / 52.21|1177 / 382.34|18 / 4.55|NA|
|chatListFilterApply|0 / 0.00|1 / 0.39|0 / 0.00|0 / 0.00|0 / 0.00|NA|
|apply|330 / 96.77|5660 / 2232.32|859 / 134.67|14333 / 4656.01|1030 / 260.37|NA|
|inlineReconcileTransactions|135 / 39.59|241 / 95.05|44 / 6.90|453 / 147.15|113 / 28.56|29 / 12.00|
|inlineReconcileItems|9071 / 2659.98|4293 / 1693.17|1980 / 310.42|29794 / 9678.44|1927 / 487.11|1015 / 420.12|
|mediaWriteCalls|352 / 103.22|296 / 116.74|24 / 3.76|243 / 78.94|152 / 38.42|NA|
|mediaWriteRequestedBytes|24688398 / 7239629.32|12871637 / 5076611.01|323412 / 50703.23|1440814 / 468041.47|11544674 / 2918305.59|NA|
|mediaBytes|24688398 / 7239629.32|12871637 / 5076611.01|323412 / 50703.23|1440814 / 468041.47|11544674 / 2918305.59|NA|
|mediaWriteFailures|0 / 0.00|0 / 0.00|0 / 0.00|0 / 0.00|0 / 0.00|NA|
|postboxReasonOrdinary|2075 / 608.47|3775 / 1488.87|2107 / 330.33|3758 / 1220.77|2289 / 578.62|361 / 149.42|
|postboxReasonInteractive|0 / 0.00|0 / 0.00|0 / 0.00|0 / 0.00|0 / 0.00|0 / 0.00|
|postboxReasonSignal|295 / 86.51|1252 / 493.79|1343 / 210.55|1567 / 509.03|411 / 103.89|41 / 16.97|
|postboxReasonInteractiveSignal|1 / 0.29|7 / 2.76|1 / 0.16|13 / 4.22|1 / 0.25|8 / 3.31|
|postboxReasonViewsPrepare|43 / 12.61|15 / 5.92|0 / 0.00|12 / 3.90|6 / 1.52|0 / 0.00|
|postboxReasonViewsApply|43 / 12.61|15 / 5.92|0 / 0.00|12 / 3.90|6 / 1.52|0 / 0.00|
|postboxReasonReactionsPrepare|10 / 2.93|23 / 9.07|0 / 0.00|41 / 13.32|8 / 2.02|0 / 0.00|
|postboxReasonReactionsApply|10 / 2.93|21 / 8.28|0 / 0.00|18 / 5.85|13 / 3.29|0 / 0.00|
|extendedMediaScans|0 / 0.00|0 / 0.00|NA|0 / 0.00|0 / 0.00|NA|
|extendedMediaCandidate|0 / 0.00|0 / 0.00|NA|0 / 0.00|0 / 0.00|NA|
|extendedMediaSuppressed|0 / 0.00|0 / 0.00|NA|0 / 0.00|0 / 0.00|NA|
|sqliteBeginDeferred|0 / 0.00|0 / 0.00|0 / 0.00|0 / 0.00|0 / 0.00|0 / 0.00|
|sqliteCheckpointPassive|0 / 0.00|0 / 0.00|0 / 0.00|0 / 0.00|0 / 0.00|0 / 0.00|
|sqliteBeginFailed|0 / 0.00|0 / 0.00|0 / 0.00|0 / 0.00|0 / 0.00|0 / 0.00|
|sqliteCommitFailed|0 / 0.00|0 / 0.00|0 / 0.00|0 / 0.00|0 / 0.00|0 / 0.00|
|sqliteCheckpointFailed|0 / 0.00|0 / 0.00|0 / 0.00|0 / 0.00|0 / 0.00|0 / 0.00|
|sqliteLockContention|0 / 0.00|0 / 0.00|0 / 0.00|0 / 0.00|0 / 0.00|0 / 0.00|
|pending|0 / 0.00|0 / 0.00|0 / 0.00|0 / 0.00|0 / 0.00|0 / 0.00|
|pendingEviction|0 / 0.00|0 / 0.00|0 / 0.00|0 / 0.00|0 / 0.00|0 / 0.00|
|writerRejected|0 / 0.00|0 / 0.00|0 / 0.00|0 / 0.00|0 / 0.00|0 / 0.00|
|eventUnknown|0 / 0.00|0 / 0.00|0 / 0.00|0 / 0.00|0 / 0.00|0 / 0.00|

## Findings by scenario
- Channel: 64/77 (83.1%) normalized views equal; 410/441 (93.0%) comparable reactions equal; 2508/3256 candidates suppressed. 528 event0, 378 new/152 changed/104 equal snapshots, 371 evictions. 9071 inline visits (67.19/batch), 5809 input update units. Logical MediaBox 24.688MB highest rate 7.24MB/min, not proof redundant download. Equal views real code .update vs equal reactions already .skip; 64 equal cannot explain all 528 events. No causal join.
- Chat: 2409 BEGIN/min highest, 2400 event0 and 2026 new/1962 evictions; ring churn observed, not unique data loss or proof re-fetch. 526 update and 156 skip. 49854 update units and 5660 UI applies, 4293 inline visits. 22/23 views equal; 153/177 comparable reactions equal. Repeated navigation (conversation119.297s, list15.828s) contributes; read status, cache hits, subscription duplication unmeasured. Cannot conclude event0 all unnecessary.
- Background: CPU12.90 s/min active, no background CPU; 5383 BEGIN/5381 COMMIT, no reported failures; mismatch 2 can be boundary/rollback. 333/523 no-item batches (63.7%), 60 empty ranges, 1343 signal reason; no source-specific attribution to return. Retained foreground/unknown and omitted ledger prevents analysis of return burst vs background. EN15 remains open.
- Comments: CPU40.57 s/min, 2.65x channel, 1.42x chat, 2.95x video; 111619 CoreList input updates (604/s), 14333 bubble apply (77.6/s), 2092 transitions (11.3/s), 3193 range events (17.3/s); 1177 no-item batches may still carry scroll/inset/opaque state. Inline 453 batches, 29794 visits (161.3/s, 65.77/batch), 3.64x channel visits/min and 5.72x chat. 1021 equal snapshots of 3412 total (29.9%); 1316 changed, 1075 new, 1013 evictions; 2348 event0, 38 edit/26 delete attempted. MediaBox only1.441MB; CPU signal points toward UI and archive but no time allocation. 41 reaction requests vs18 apply transactions; async, response shape/errors unknown; 1492 requested IDs vs204 compared, do not call difference missing messages. Source confirms repeated full transitions and broad archive fallback; specific thread/SwiftSignalKit/timer/hidden media not proved. Mixed channel/thread navigation, not stationary thread test.
- Video: CPU13.74 s/min, thermal fair to nominal; 11.545MB logical media, 23940 CoreList update units and 948 event0. 355/401 equal reactions; 511 changed snapshots, 274 equal. No decoder/accelerator, buffering, network, GPU, resource release or video visibility evidence. Channel ledger does not prove only video. Natural media activity not a defect.
- Search: CPU16.86 s/min, 499 SQLite BEGIN, 9 event0, 1015 inline visits/29 batches; low observed archive activity does not account for CPU. Search type unknown; no query/index/search-result UI coverage. Do not assign to global/author/archive search or claim repeated indexing. No main/tracker/media owner. Need targeted search-type & cancellation metrics only if future priority.

## Exact source chains and hypothesis tests
All line numbers refer to #408 (links to source SHA); paths below relative to repo.
1. EN-05: submodules/TelegramCore/Sources/State/AccountViewTracker.swift L735–864 updateViewCountForMessageIds uses network request and applies peer updates; L853–855 normalized metadata equality is diagnostic only; still .update(StoreMessage). L956–958 equal reactions already .skip. submodules/Postbox/Sources/Postbox.swift Transaction.updateMessage L722–733 calls prepareStoreMessage by default on .update; actual table mutation L3316+. GoldgramNativeHistory.swift L1623–1690 goldgramPrepareIncoming handles original/retained/repair and saves snapshot, then event0 if changed/new; GoldgramMessageHistory.swift L125–163 creates serialized GoldgramSnapshot/CodableEntry BEFORE equality (equal branch skips ordinary cache put; archived global slot exception). Equal views and full path confirmed code+counts, but no proof of safe skip for all, no causal event join. Snapshot counts may include other paths (counts >captureAllowed and new+changed not identical event0). Must preserve late original, author, monotonic readMax, pending repair; shadow first.
2. EN-06/07: GoldgramNativeHistory.swift goldgramWrite L1333+ serializes payload, counts event type, invokes writer; build-system/gold-next/GoldgramHistoryStore.swift nativeEvent L3425–3599 applies archive operations, last_seen_at MAX, original/evidence, revision guards, write BEGIN IMMEDIATE/COMMIT; event0 may update derived index through triggers per audit I/F1. event0 >96% accepted in main four workloads, but no actual duplicate projection/commit/WAL count. Repeated equal snapshot encoding confirmed, not equal DB writes. Do not drop event0, change time or global PRAGMA. EN07 requires same-clock SQL equivalence/trigger migration gates. 
3. EN-08: GoldgramNativeHistory.swift L897–909 goldgramReadVerifiedInlineHistory resolves C reader, L912–955 checks live message and verified original/revision order; L1024–1035 reconcile iterates each ID in Postbox. L1052–1130 observer: legacy/unscoped archive change invalidates/rechecks whole tracked set for account; scoped changes reconcile IDs but clear checked for account; watch L1141–1156 may enqueue again. GoldgramHistoryStore.swift nativeEvent.didCommit L3537–3540 posts unscoped event1/2 only (event0 no notification). Imported scope L4800–4805 and L5011–5016; purge special worker. Reader goldgramVerifiedInlineHistoryV1 L4821+ invokes committedRead L522–551: fresh read-only SQLite connection + short lease + explicit BEGIN/ROLLBACK per eligible read, two queries and JSON validation. 29794 visits are NOT 29794 opens (getMessage/kind/enable guards). High repeated-work candidate with explicit code mechanism, no latency/duplicates or source category counts. First candidate EN08a coalesce same-account derived reconciliation IDs in one existing serial queue turn with strict bounded capacity, overflow flush and purge barrier, preserve all original broad/scoped invalidation and checked behavior; do not suppress durable notification, receipts, old senders, SQL or reads across epochs. Do not narrow native scope yet: event0 may satisfy an unrelated late original without notification; broad repair can be necessary. Confirm all IDs eventually visited and no account mixing; no timer, no cache of archive content.
4. EN-11: submodules/TelegramUI/Sources/ChatHistoryListNode.swift L2564/2598 allUpdated=!isSavedMusic||forceUpdateAll; PreparedChatHistoryViewTransition.swift L33–39 passes to mergeListsStableWithUpdates; CoreListChatHistoryBackend.swift chatHistoryTransaction L930–1061 rebuilds entry versions for each update and recomputes neighbors for structural changes, then applies list. This explains why one emission can generate many update units. No evidence all are equal or all render; UI apply not GPU frame. Need shadow diff incl stableId/associatedData/neighbor/layout dependencies, scroll, animation, selection, stale poll. No unconditional allUpdated=false.
5. EN-09/10: ChatHistoryListNode.swift L1166–1172 unconditional 10s forced range timer, L3123–25 displayed range counting; AccountViewTracker.swift updatedExtendedMediaForMessageIds L1055+ existing throttling. Zero observed extended scans with owner present in four reports, missing other two; not evidence of zero all hidden media. 17.3 range events/s comments cannot be assigned to timer. Defer hidden-preview fix until hidden-owner evidence, prioritize EN10 targeted shadow before EN11 behavior change. 
6. EN-15: ordinary/signal entry reason counts not per-thread QoS/CPU; no background coverage; do not change QoS/lifecycle leases. EN16/17 media/rendering/disk unknown; no repeated download or hidden decode proof. EN19 search lacks dedicated counters. No evidence about AOP PANIC.

## EN register (status, changed priority)
|Task|Assessment from six reports|Next action|
|---|---|---|
|01|EN01a implemented; full dSYM coverage still incomplete|P0 safe restricted symbol access|
|02|Implemented #405 CI success, generally accepted, T10 subcases open|Keep separate|
|03|Implemented #408, six real exports; no controlled overhead|Short baseline/counters check, fix coverage|
|04|Implemented native counters; partial, writer unavailable 6/6|Resolve writer diagnostic split, not extra polling|
|05|Confirmed equal views still update; equal reactions already skip|Shadow repair eligibility; no production skip before proof|
|06|Event0 dominant, source chain confirmed; redundant writes not proven|Writer coverage + equivalence before change|
|07|Source audit trigger amplification plausible; new data insufficient|F1 replay after writer data|
|08|Source confirms broad rechecks and per-eligible-ID direct reads; high counts, cost unknown|First narrow EN08a one-turn coalesce; preserve invalidation and durable path|
|09|Not supported by present scan counts; missing other surfaces|Defer|
|10|Code timer confirmed, range high comments; hidden owner unknown|Targeted visibility/range shadow|
|11|Full-update input and UI amplification confirmed; redundancy/cost unknown|High CPU candidate, shadow after EN10 prerequisites|
|12|Low edit share, writer grouping not measured|Defer|
|13|Maintenance cost unmeasured|Defer|
|14|LAB/Live/hidden polling unmeasured|Defer|
|15|Foreground entry counts only, background unmeasured|Defer global QoS/lease changes|
|16|No decode/GPU evidence|Defer|
|17|Logical media writes measured; redundant cache work unknown|Conditional|
|18|Monitor coverage gap confirmed, overhead unknown; legacy Mx cost not measured|Fix coverage first, no legacy feature removal|
|19|Search CPU measured, search pipeline unmeasured|Only targeted actual search if needed|
|20|AI not tested|Paused|
No hypothesis of unnecessary COMMIT, hidden media, global QoS, background polling, GPU or physical I/O is declared proven or refuted by absence.

## Priority and risks
1. EN08a inline batching: high cross-scenario work opportunity; high confidence path/counts, medium/unknown CPU reduction; low-to-medium implementation risk (derived display timing, purge ordering); no DB changes. Focus comments, channel, chat, preserve revision/provenance/account. 
2. EN10/11 UI shadow: highest observed CPU-associated rates; possible substantial CPU/GPU/hitch improvement, high regression risk if full diff disabled. Inspect equivalent entries and visibility, preserve all UI semantics.
3. EN05 normalized equality/repair: proven branch, small observed absolute magnitude in these tests; medium risk, shadow first. 
4. EN04 writer coverage then EN06/07: potentially significant writes/autonomy, no physical-write or durable count proof. High data integrity risk if skip; use fixed-clock equivalence & WAL fixture.
5. EN09/12–20 conditional on evidence. Background, memory, GPU, heat rankings not numerically attributable. Comments largest CPU signal; chat largest SQLite/event0 rate; channel largest observed logical MediaBox bytes; background measurement excludes actual background. No predicted battery percent.
Monitor minimal next changes: split writer unavailable (symbol absent vs configure refused) without private strings; add 3 inline aggregate buckets (requests by scoped/fallback, actual eligible reader calls, applied history vs unchanged/unknown) and use existing 1/64 timing only if necessary; optionally bounded surface totals (no IDs) and exact search/video appearance. Do not combine independent monitor/behavior fixes in candidate; no per-event writes, periodic poll or network. 
Gate: compare #408 and one candidate on same sequence of comment threads (warm 60s, fixed 180s, repeated same open/read/return gestures), short channel control; record CPU s/min, actual reconcile rate and input/UI counts, observed functional equivalence. Counter vs baseline short matched overhead separately when useful. No mandatory full six-repeat, no battery claims until matched control. Stop for serious heat, crash, lost messages/stale UI. Preserve SQLite/Ghost/Collector/Live; no AOD/60Hz/firmware/VPN changes. Code implementation not yet performed at M2.

## M3 · 13.12.2026 · EN08a narrow candidate published, #409 CI in progress

- Previous verified docs HEAD 8e6a9fe9029e3fd4569f450a1ee3efccf87ad548; M1 32baa24cc28c5d0b2916a223d5c7bbed06912185. M2 nine-file compare and read-back headings confirmed; full six-scenario tables in ENERGY_MONITOR_RESULTS.md. #408 control exact SHA 97eacbf01216cd49f1ed7527f2759e20a80a2c8b; last generally accepted #405.
- Code commit `051b289f0758d204e4b72ede907115eb9b1a63bc`, parent #408; production gold-next-243-author-search fast-forward with expected SHA, read-back confirmed. Exactly three files: submodules/TelegramCore/Sources/State/GoldgramNativeHistory.swift (blob 848078a2ce12c5063913de07d439b9f5cd930ac0), build-system/gold-next/test_inline_reconcile_batch.py (8b3a379a8d5d5dde83627f3cc38d0ebf87e01efb), .github/workflows/build.yml (49ac54d23de3e8bfea3b22e514729232ccbdd9b3). Compare 1 ahead/0 behind; reverse source transformation equals original (existing submit transaction body, read and validation, scope/fallback/checked, purge worker preserved). No SQL/schema/PRAGMA, Mx writer, Ghost, Collector, Live, AI, UI pipeline or monitor metric changes.
- EN08a: new private GoldgramInlineReconcileBatcher combines overlapping derived reconcile ID sets only in one existing serial reconcile queue turn, keyed by ObjectIdentifier(Account) not logical ID. Max 8 pending account instances x 512 IDs each; temporary strong owner for bounded queue turn; overflow drains prior pending and forwards oversized original set unchanged. Exactly one scheduled async drain if pending; no timer, artificial wait, network or background task. Original direct path renamed submitReconcile. Flush pending before actual purgePage and journalPurge checked invalidation. All durable notifications, broad repair, scope handling, per-message live/revision/author/provenance guards retained. Only derived reads coalesce; no durable events/receipt coalescing. Risk: timing of derived UI updates and real queue scheduling, not proven on device. No claim that all 29794 visits duplicate or that this eliminates direct DB opens.
- Local Linux Swift 6.2.1 using -O -swift-version 5 -warnings-as-errors: isolated intended helper + actual queue-method text with deterministic mocked serial queue PASS. 50 repeated requests + overlap union, separate instances sharing logical account, owner/ID capacity, oversized path, purge barrier, 1000 mixed requests per-interval union/no loss; scheduler single drain, pending flush with scheduled callback, subsequent work, oversized/overflow PASS. CI fixture extracts actual committed production source and checks integration anchors; local test compiled identical snippets, not full iOS integration or actual repository CI script. GitHub read-back blobs and anchors verified. No local iOS SDK.
- Exact push [#409](https://github.com/sviridovski/Telegram-iOS/actions/runs/49054595161), run 49054595161, observed in_progress. No verified IPA/artifacts/cache hit/time at checkpoint. Next read exact CI once completed, narrow repair on failure; update docs after CI. Do not install unverified artifact. No energy gain claim.
- Targeted acceptance: if possible before replacing #408, one reproducible comments 180s counters scenario after 60s warmup (same threads/sequence, no unrelated apps, same settings/network), then #409 repeat identical; short channel control; CPU s/min, inline batches and items/min, UI counts, event0/1/2, correctness of visible edits/deletions and return/scroll; ensure no lost/stale revisions, no account mixing, existing purge behavior. Do not require six scenarios again. Without matched conditions report descriptive differences only. P0 stability/EN01 unresolved; if serious heat/crash/stale history stop. EN10/11 shadow next if accepted, EN05 equality shadow, EN04 writer coverage before EN06/07; no blind skips or global changes.

## M3a · 13.12.2026 · User observation: rapid cross-app copy/paste

User reports pronounced battery drain and localized warmth to the left of the rear camera block during frequent switching between ChatGPT and Goldgram/Swiftgram to copy and paste messages in both directions. Qualitative observation, not a temperature measurement or proof of Goldgram-only attribution; ChatGPT, networking, display, keyboard, clipboard and system transition work may contribute. Do not equate housing warmth with a particular chip or AOP PANIC. No message contents stored.

Relevant #408 mixed background/return report: 382.712 active s / 568.825 elapsed s, CPU 82.288 s (12.90 s/min active), 186.113 s unmeasured pauses, 41 omitted ledger segments; 523 CoreList transactions (333 no-item), 26786 update units, 859 apply, 480 displayedRange (60 empty), 5383 BEGIN/5381 COMMIT, 44 inline reconciliation batches/1980 visits. This report does not isolate copy/paste, each resume or actual background CPU; session aggregates are not causal evidence. User has not explicitly established that the six-report background test was the identical cross-app workload. Repeated resume work, retained subscriptions, list/keyboard/input layout and archive/Live reopen are hypotheses only. ChatGPT's CPU is outside Goldgram getrusage.

Add T9b as a separate high-priority real-use scenario for EN10/11 and EN15 lifecycle follow-up, after current #409 EN08a targeted acceptance; no extra build or mandatory retest now. When needed, compare matched 180 s wall-time workloads: same chat/draft, same network/settings/brightness, fixed ~6 cross-app round trips with identical non-sensitive copied/pasted text (no send required), versus same switching without clipboard operations; if necessary stationary draft control. Match dwell times, initial thermal state and device conditions; avoid AI response generation in the paired isolation test, then optionally natural-use reproduction. Record active vs elapsed time, number of switches, CPU/active minute, per-cycle counts, thermal state, UI/inline/SQLite counters. Current monitor cannot isolate resume windows or other-process CPU; if needed add bounded lifecycle aggregate counters and a single short per-resume foreground bucket on existing hooks, no polling or background tasks. Whole-device battery/heat attribution needs independent evidence; no predicted battery savings. Keep #409 isolated and EN08a acceptance unchanged.
