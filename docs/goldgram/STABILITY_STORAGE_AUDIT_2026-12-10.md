# Goldgram Stability & Storage Optimization 1.0 — evidence audit, 10.12.2026

## Scope and baseline
- User provided original sysdiagnose 2026-12-10 05:39:22 +0300 (325478634 bytes, 2014 regular members counted), and earlier IPA ZIP. Raw reports and Powerlog SQLite read locally; no private logs or message contents copied to repository. SHA256 manifest matches uploaded IPA (13.2, build 36895).
- Working HEAD df0e2fab8a1fbcfa1c79f77e84ee2695d4ab7e92 (#390 CI green, user generally accepted; no extended stability acceptance).
- Matched binary UUIDs across reports and IPA, not inferred from build number. Main executable UUID ACA3F898-1106-3C5B-8E6A-6497721605A5 is reused across builds, so cannot prove exact build from main UUID alone. Mx UUID 43E9BD0D-EE33-332E-A2F7-F119CD0D5BB3 matches disk report and uploaded IPA; PostboxFramework C814E894-5EA0-3BF3-920B-33BFACFA5A5E matches main crash, notification extension, secondary disk samples and uploaded IPA. No claim that all older incidents happened on #390.
- Current GoldgramHistoryStore.swift blob 757306792c4b0f84a9b208757d33387528c6c325 (same as reverted #382 baseline). #383 was a read validity wrapper change, not commit batching; #384 restored exact previous storage code. Preserve #390 baseline and all existing data/durability/privacy boundaries.

## Confirmed incidents (local time +0300)
| Evidence | Finding | Limit |
| --- | --- | --- |
| Swiftgram-2026-12-09-062116.ips | build 36885; EXC_CRASH/SIGKILL, RUNNINGBOARD decimal 3735883980 = 0xDEAD10CC. App launched 08 Dec 16:28:52, captured 09 Dec 06:21:14; Postbox serial thread in allocation/transaction-related unsymbolicated frames. | Apple documents file/SQLite lock held at suspension. No exact DB/file/lock owner proven from this stack. |
| NotificationServiceExtensionv1-2026-12-09-144853.ips | build 36887; EXC_BREAKPOINT/SIGTRAP; faulting thread org.telegram.postbox.Postbox, PostboxFramework offsets 0x1a5e54, 0x1a7ca4, 0x1a7098, 0x16e27c, 0x18eed0. | Postbox binary stripped of relevant Swift symbols. Need UUID-matched dSYM and exact source line before fix. Distinct from main app and not proof Mx caused it. |
| Swiftgram.diskwrites_resource-2026-12-10-050404.ips | build 36892, 09 Dec 23:02:16 to 10 Dec 05:03:59; 4294.98 MB file-backed pages dirtied over 21703s, 197.90 KB/s vs 49.71 KB/s daily average threshold; Action taken none. 38 sampled stacks, 404 samples lost; sample window 3284.72s, not entire event. Footprint 149.78→255.31 MB during sampled window. | Not physical NAND bytes, not a termination, not exact per-component byte attribution. |
| Powerlog PLApplicationAgent_EventPoint_ApplicationExitReason | 10 Dec 05:37:01, Reason 1/Subcode 17. Apple public XNU maps namespace 1 to Jetsam and reason 17 to JETSAM_REASON_MEMORY_LONGIDLE_EXIT. | Exact installed XNU revision not independently compared. Not highwater/per-process-limit evidence. |
| JetsamEvent-2026-12-10-020525.ips | Separate 02:05 report: killed AuthenticationServicesAgent for per-process-limit; Swiftgram suspended, no kill reason; rpages 19274 × 16384 = 301.16 MiB, lifetimeMax 30729 × 16384 = 480.14 MiB. | Not the 05:37 termination. |
| Powerlog application memory | 05:26:48 sample: PeakMemory 288557424 bytes (~275.2 MiB), SuspendedMemory 249776496 (~238.2 MiB); earlier 09 Dec 21:53 peak ~704.1 MiB. | Aggregated app memory samples, not precise killed PID memory or evidence of leak. |
| Powerlog other app exits | Multiple namespace 15/code 0 (unresolved), 09 Dec 06:28 namespace 10/code 0xDEADFA11. | No exact termination reason/installation attribution without further evidence. |

## Direct write hotspot: UUID and symbol verification
- In 38 available disk-write samples, 25 traverse matching Mx; 24 through nativeEvent write and archiveSQL COMMIT, 21 heavy SQLite branch and 3 other SQLite branch; 1 closeArchiveConnections stack; 13 other paths, including 10 Postbox paths. Counts are stack samples, not bytes or per-event cause percentages.
- Read local LC_UUID, LC_SYMTAB and __TEXT base from uploaded Mx; resolved return PCs by nearest local symbol and verified exact ARM64 instructions with llvm-objdump.
- Mx +0x2dcf50 / +0x2bdbe0: nativeEvent closures; +0x2aa748: drainDeferredWork; +0x2dd2a0 / +0x2be28c: nativeEvent nested closures; +0x2bd7b8: nativeEvent local write function return PC immediately after call at +0x2bd7b4 to archiveSQL, after recordAttempt and before pending-file removal, corresponding to final COMMIT in source. Mx +0x2adef0 immediately follows BL sqlite3_step at +0x2adeec. +0x2aad08 is closeArchiveConnections.
- Relevant source at #390: nativeEvent write begins BEGIN IMMEDIATE (around L2940), then SQL operations and explicit COMMIT for each work item (around L2989), followed by success-only side effects. drainDeferredWork invokes runWriter per queued closure (L368–374); serial owner and background lease exist. Expiry interrupts handles and promptly ends OS assertion; actual close/suspension lock owner remains unproven. Do not delay OS expiration completion or force indefinite background execution.
- Conclusion: per-item COMMIT is a verified write hot path, not proof all disk writes or deadlock originate from it. Close-time checkpoint/lock path needs separate review. No SQLite durability, journal/checkpoint configuration, retention or collection change authorized by evidence alone.

## Local synthetic experiment
Generic SQLite table with index; 600 synthetic records, WAL, synchronous=FULL. Auto-checkpoint disabled ONLY for experiment to count WAL frames before close; do not copy this setting to production. Same final ordered rows/hash and integrity_check=ok in all variants. One run each, timings not meaningful iPhone benchmark.
| Rows per transaction | Commits | WAL frames | WAL bytes |
| --- | ---: | ---: | ---: |
| 1 | 600 | 1270 | 5232432 |
| 4 | 150 | 405 | 1668632 |
| 8 | 75 | 265 | 1091832 |
8-row grouping yielded ~79.1% fewer measured WAL frames in this synthetic workload; cannot extrapolate to actual Swiftgram disk writes or battery.

## Next implementation gates
1. P0: design bounded generic transaction coalescing only for explicitly authorized existing local operations, with homogeneous DB/owner, short deadline, small item/byte limits; single operations retain existing path. Keep original durable ordering, no acknowledgement/notification/removal until successful outer COMMIT, rollback/retry without loss, no change to receipt/account/permission boundaries. Test with synthetic SQLite fixture: success, rollback, busy/interrupt, crash/reopen, fence ordering, expiration, FIFO, mixed accounts, unchanged durability/schema. No unbounded batching or new capture/access/retention.
2. P0: audit host retiring-window fence, reader/writer ownership, close/checkpoint and background expiry timing; distinguish Postbox and Mx. Fix only demonstrated lifecycle defects; do not blindly disable WAL or checkpoints, relax synchronous mode, or block the expiration callback.
3. P1: memory optimization only evidence-driven; code 17 long-idle is OS-managed and cannot guarantee prevention. Investigate peak growth/caches and quick foreground restore; symbolicate extension with matching Postbox dSYM before patching.
4. Keep #390 fallback; existing CI/test/cache; no extra diagnostic-only iPhone build at this audit stage. Reuse normal-use observations, not a long sequence of forced tests. All features paused.

References: Apple EXC_CRASH(SIGKILL) https://developer.apple.com/documentation/xcode/sigkill ; public XNU definitions https://github.com/apple-oss-distributions/xnu/blob/main/bsd/sys/kern_memorystatus.h and https://github.com/apple-oss-distributions/xnu/blob/main/bsd/kern/kern_memorystatus.c . 
