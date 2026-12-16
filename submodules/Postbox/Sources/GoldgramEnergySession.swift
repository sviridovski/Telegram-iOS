import Foundation
#if canImport(Darwin)
import Darwin
#elseif canImport(Glibc)
import Glibc
#endif
#if canImport(Synchronization)

public enum GGEnergyScenario: Int, CaseIterable, Codable { case list, channel, thread, text, media, search, background }
public enum GGEnergySessionMode: Int, CaseIterable, Codable { case baseline, counters, sampled }
public enum GGEnergySessionState: Int { case idle, running, paused, collecting, ready }

// Only a CI-stamped full lowercase source SHA is reportable; local placeholder is unknown.
func ggEnergyValidatedBuildSHA(_ raw: Any?) -> String? {
    guard let value = raw as? String, value.utf8.count == 40,
          value.utf8.allSatisfy({ (48...57).contains($0) || (97...102).contains($0) }),
          value.utf8.contains(where: { $0 != 48 }) else { return nil }
    return value
}

// Only process CPU at explicit foreground boundaries; no per-event system call.
func ggEnergyProcessCPU() -> Double? {
    var usage = rusage()
    #if canImport(Darwin)
    let rc = getrusage(RUSAGE_SELF, &usage)
    #elseif canImport(Glibc)
    let rc = getrusage(__rusage_who_t(RUSAGE_SELF.rawValue), &usage)
    #else
    return nil
    #endif
    guard rc == 0 else { return nil }
    return Double(usage.ru_utime.tv_sec) + Double(usage.ru_utime.tv_usec) / 1e6
        + Double(usage.ru_stime.tv_sec) + Double(usage.ru_stime.tv_usec) / 1e6
}

@available(iOS 18.0, macOS 15.0, *)
public final class GGEnergySession {
    public static let shared = GGEnergySession(coordinator: GGEnergyRuntime.coordinator,
        clock: { DispatchTime.now().uptimeNanoseconds }, cpu: ggEnergyProcessCPU, writerFactory: ggEnergyResolveWriter)
    private let coordinator: GGEnergyCoordinator
    private let clock: () -> UInt64
    private let cpu: () -> Double?
    private let writerFactory: () -> GGEnergyWriterSource?
    public private(set) var state: GGEnergySessionState = .idle
    public private(set) var summary: Data?
    private var active: Active?
    private var ticket: UInt64 = 0
    private let surfaceTracker = GGEnergySurfaceTracker()
    private enum WriterStatus: String, Encodable { case baseline, unavailable, pending, observed, invalid, delayed }
    private enum WriterFailureStage: String, Encodable { case configureStart, configurePause, configureResume, configureStop, snapshotRequest, snapshotPayload }
    private final class Collection {
        let active: Active
        let ticket: UInt64
        let completion: () -> Void
        var native: GGEnergyCoordinator.Report?
        var nativeReady = false
        var writerStatus: WriterStatus
        var writerFailureStage: WriterFailureStage?
        var writerSnapshot: GGEnergyWriterSnapshot?
        init(_ active: Active, ticket: UInt64, completion: @escaping () -> Void) {
            self.active = active; self.ticket = ticket; self.completion = completion
            writerFailureStage = active.writerFailureStage
            writerStatus = active.mode == .baseline ? .baseline : (!active.writerHealthy ? .invalid : (active.writer == nil ? .unavailable : .pending))
        }
    }
    private var collection: Collection?
    private struct Active {
        let scenario: GGEnergyScenario
        let mode: GGEnergySessionMode
        var ledger = GGEnergyLedger()
        var surface: GGEnergySurface = .unknown
        var thermal: GGEnergyThermal = .unknown
        var foregroundStart: UInt64?
        var cpuStart: Double?
        var activeNanos: UInt64 = 0
        var cpuSeconds: Double = 0
        var validCPU = true
        var validClock = true
        var hadPause = false
        var writer: GGEnergyWriterSource?
        var generation: UInt64 = 0
        var writerHealthy = true
        var writerFailureStage: WriterFailureStage?
        mutating func endForeground(now: UInt64, cpu: Double?) {
            guard let start = foregroundStart else { return }
            foregroundStart = nil
            if now >= start {
                let (n, overflow) = activeNanos.addingReportingOverflow(now - start)
                activeNanos = overflow ? .max : n; validClock = validClock && !overflow
            } else { validClock = false }
            if let d = ggEnergyCPUDelta(start: cpuStart, end: cpu) { cpuSeconds += d }
            else { validCPU = false }
            cpuStart = nil
        }
    }
    // Fixed schema. Uninstrumented metric buckets are omitted, not encoded as zero.
    private struct Metric: Codable { let index: Int; let name: String; let bucket: GGEnergyBucket }
    private struct Owner: Codable {
        let kind: Int; let metrics: [Metric]; let late: UInt64; let lateOverflow: Bool
    }
    private struct Report: Encodable {
        let schema = 1
        let scenario: GGEnergyScenario
        let mode: GGEnergySessionMode
        let build: String?
        let buildSHA: String?
        let activeNanos: UInt64?
        let cpuSeconds: Double?
        let ledger: GGEnergyLedger
        let hadUnmeasuredPause: Bool
        let expectedOwners: Int
        let owners: [Owner]
        let registrationLoss: Bool
        let partialCoverage = true // Until all EN-04 sources and surface probes are wired.
        let boundaryIncludesAdmittedWork = true
        let unmeasured: [String]
        let mxWriterStatus: WriterStatus
        let mxWriterFailureStage: WriterFailureStage?
        let mxWriter: GGEnergyWriterSnapshot?
        let receivedOwners: Int
    }
    init(coordinator: GGEnergyCoordinator, clock: @escaping () -> UInt64, cpu: @escaping () -> Double?, writerFactory: @escaping () -> GGEnergyWriterSource? = { nil }) {
        self.coordinator = coordinator; self.clock = clock; self.cpu = cpu; self.writerFactory = writerFactory
    }
    public func begin(scenario: GGEnergyScenario, mode: GGEnergySessionMode, thermal: Int) -> Bool {
        precondition(Thread.isMainThread)
        guard state == .idle || state == .ready, ticket < .max else { return false }
        var g: UInt64 = 0
        if mode != .baseline {
            guard let next = coordinator.begin(mode == .counters ? .counters : .sampled) else { return false }
            g = next
        }
        ticket += 1; summary = nil; surfaceTracker.reset()
        var value = Active(scenario: scenario, mode: mode)
        value.generation = g
        if g != 0, let source = writerFactory() {
            if source.configure(g, active: true) { value.writer = source }
            else { value.writerHealthy = false; value.writerFailureStage = .configureStart; _ = source.configure(0, active: false) }
        }
        let now = clock()
        value.thermal = GGEnergyThermal(rawValue: thermal) ?? .unknown
        value.foregroundStart = now; value.cpuStart = cpu()
        value.ledger.transition(surface: .unknown, activity: .foreground, thermal: value.thermal, now: now)
        active = value; state = .running
        return true
    }
    public func surfaceAppeared(_ owner: AnyObject, surface: GGEnergySurface) {
        precondition(Thread.isMainThread)
        guard state == .running, let a = active else { return }
        surfaceTracker.appear(owner)
        transition(surface: surface.rawValue, thermal: a.thermal.rawValue)
    }
    public func surfaceDisappeared(_ owner: AnyObject) {
        precondition(Thread.isMainThread)
        guard state == .running, let a = active, surfaceTracker.disappear(owner) else { return }
        transition(surface: GGEnergySurface.unknown.rawValue, thermal: a.thermal.rawValue)
    }
    public func thermalChanged(_ thermal: Int) {
        precondition(Thread.isMainThread)
        guard state == .running, let a = active else { return }
        transition(surface: a.surface.rawValue, thermal: thermal)
    }
    public func transition(surface: Int, thermal: Int) {
        precondition(Thread.isMainThread)
        guard state == .running, var a = active else { return }
        a.surface = GGEnergySurface(rawValue: surface) ?? .unknown
        a.thermal = GGEnergyThermal(rawValue: thermal) ?? .unknown
        a.ledger.transition(surface: a.surface, activity: .foreground, thermal: a.thermal, now: clock())
        active = a
    }
    public func pause() {
        precondition(Thread.isMainThread)
        guard state == .running, var a = active else { return }
        if a.mode != .baseline { coordinator.setPaused(true) }
        if let source = a.writer, !source.configure(a.generation, active: false) {
            if a.writerFailureStage == nil { a.writerFailureStage = .configurePause }
            a.writerHealthy = false; _ = source.configure(0, active: false)
        }
        let now = clock(); a.endForeground(now: now, cpu: cpu()); a.hadPause = true
        a.ledger.transition(surface: .unknown, activity: .unknown, thermal: .unknown, now: now)
        surfaceTracker.reset()
        active = a; state = .paused
    }
    public func resume(thermal: Int) {
        precondition(Thread.isMainThread)
        guard state == .paused, var a = active else { return }
        let now = clock(); a.foregroundStart = now; a.cpuStart = cpu(); a.surface = .unknown
        a.thermal = GGEnergyThermal(rawValue: thermal) ?? .unknown
        a.ledger.transition(surface: .unknown, activity: .foreground, thermal: a.thermal, now: now)
        if let source = a.writer, a.writerHealthy, !source.configure(a.generation, active: true) {
            if a.writerFailureStage == nil { a.writerFailureStage = .configureResume }
            a.writerHealthy = false; _ = source.configure(0, active: false)
        }
        active = a; state = .running
        if a.mode != .baseline { coordinator.setPaused(false) }
    }
    // Invoke only on explicit foreground stop. No deadline timer or background task.
    public func stop(completion: @escaping () -> Void) -> Bool {
        precondition(Thread.isMainThread)
        guard (state == .running || state == .paused), var a = active else { return false }
        let before = state; let original = a; let now = clock()
        if before == .running { a.endForeground(now: now, cpu: cpu()) }
        a.ledger.close(now: now)
        let t = ticket
        let pending = Collection(a, ticket: t, completion: completion)
        collection = pending; state = .collecting; active = nil
        if a.mode == .baseline {
            pending.nativeReady = true; finishIfReady(t); return true
        }
        // Synchronous empty-owner replies are legal. Wait for BOTH sources.
        guard coordinator.stop({ [weak self] report in
            guard let self, let p = self.collection, p.ticket == t else { return }
            p.native = report; p.nativeReady = true; self.finishIfReady(t)
        }) else { collection = nil; state = before; active = original; return false }
        guard let p = collection, p.ticket == t else { return true }
        if let source = a.writer {
            if !source.configure(a.generation, active: false) || !a.writerHealthy {
                _ = source.configure(0, active: false)
                p.writerStatus = .invalid
                if p.writerFailureStage == nil { p.writerFailureStage = .configureStop }
            } else if !source.snapshot(a.generation, reply: { [weak self] value in
                guard let self, let p = self.collection, p.ticket == t, p.writerStatus == .pending else { return }
                p.writerSnapshot = value; p.writerStatus = value == nil ? .invalid : .observed
                if value == nil { p.writerFailureStage = .snapshotPayload }
                self.finishIfReady(t)
            }) { p.writerStatus = .invalid; p.writerFailureStage = .snapshotRequest; source.cancel(a.generation) }
        }
        finishIfReady(t)
        return true
    }
    public func finishPartial() -> Bool {
        precondition(Thread.isMainThread)
        guard let p = collection, state == .collecting else { return false }
        if p.writerStatus == .pending {
            p.writerStatus = .delayed; p.active.writer?.cancel(p.active.generation)
        }
        coordinator.finishPartial()
        finishIfReady(p.ticket)
        return true
    }
    private func finishIfReady(_ t: UInt64) {
        guard let p = collection, p.ticket == t, p.nativeReady, p.writerStatus != .pending else { return }
        collection = nil; surfaceTracker.reset()
        finish(p.active, report: p.native, writerStatus: p.writerStatus, writerFailureStage: p.writerFailureStage, writerSnapshot: p.writerSnapshot, ticket: t)
        p.completion()
    }
    private func finish(_ a: Active, report: GGEnergyCoordinator.Report?, writerStatus: WriterStatus, writerFailureStage: WriterFailureStage?, writerSnapshot: GGEnergyWriterSnapshot?, ticket t: UInt64) {
        guard ticket == t else { return }
        let covered: [GGEnergyMetric] = [.preprocess, .captureAllowed, .snapshotNew, .snapshotEqual, .snapshotChanged,
            .serializedBytes, .event0, .event1, .event2, .pending, .postboxTransaction, .postboxUpdate, .postboxSkip,
            .postboxCommitReturned, .snapshotObjectBytes, .snapshotEviction, .pendingEviction, .writerAttempt,
            .writerAccepted, .writerRejected, .eventUnknown, .viewsRPC, .viewsRPCMessageIDs, .viewsEqual, .viewsChanged,
            .reactionsRPC, .reactionsRPCMessageIDs, .reactionsEqual, .reactionsChanged,
            .postboxReasonOrdinary, .postboxReasonInteractive, .postboxReasonSignal, .postboxReasonInteractiveSignal,
            .postboxReasonViewsPrepare, .postboxReasonViewsApply, .postboxReasonReactionsPrepare, .postboxReasonReactionsApply,
            .inlineReconcileTransactions, .inlineReconcileItems]
        let uiCoverage: [GGEnergyMetric] = [.historyTransition, .historyAllUpdated, .displayedRange, .displayedRangeEmpty,
            .coreListTransaction, .coreListInsert, .coreListUpdate, .coreListDelete, .coreListNoItemChanges, .chatListFilterApply, .apply,
            .historyShadowTransitions, .historyShadowEligible, .historyShadowExamined, .historyShadowCandidates]
        let trackerCoverage: [GGEnergyMetric] = [.viewsCandidate, .viewsSuppressed, .reactionsCandidate, .reactionsSuppressed,
            .extendedMediaScans, .extendedMediaCandidate, .extendedMediaSuppressed]
        let mediaCoverage: [GGEnergyMetric] = [.mediaWriteCalls, .mediaWriteRequestedBytes, .mediaBytes, .mediaWriteFailures]
        let sqliteCoverage: [GGEnergyMetric] = [.sqliteBeginDeferred, .sqliteBeginImmediate, .sqliteCommit, .sqliteCheckpointPassive,
            .sqliteBeginFailed, .sqliteCommitFailed, .sqliteCheckpointFailed, .sqliteLockContention]
        let observedKinds = Set(report?.owners.map { $0.kind } ?? [])
        let sqliteObserved = observedKinds.contains(.sqliteValueBox)
        let nativeIncomplete = report?.incomplete ?? true
        var missing = ["rpcWire", "uiFramesAndCoverage", "mediaAndOtherSurfaces", "mediaOtherIO", "extendedMediaRPC", "badgeReset", "badgeCacheHitMiss", "liveBridge", "metricKit", "stateReporting", "physicalEnergy", "sqliteStatementSteps", "sqliteRollback", "sqliteCheckpointPages", "sqliteAutoCheckpoint", "postboxOtherSemanticReasons"]
        if nativeIncomplete { missing.append("nativeOwnerSnapshots") }
        if !observedKinds.contains(.postbox) { missing.append("postboxCounters"); missing.append("postboxTransactionReason") }
        else if nativeIncomplete { missing.append("postboxTransactionReasonPartial") }
        if !observedKinds.contains(.main) { missing.append("mainUICounters") }
        if !observedKinds.contains(.accountViewTracker) { missing.append("viewTrackerCounters"); missing.append("extendedMediaScans") }
        else if nativeIncomplete { missing.append("extendedMediaScansPartial") }
        if !observedKinds.contains(.mediaFileManager) { missing.append("mediaWriteReturns") }
        else if nativeIncomplete { missing.append("mediaWriteReturnsPartial") }
        if !observedKinds.contains(.postbox) { missing.append("inlineReconcile") }
        else if nativeIncomplete { missing.append("inlineReconcilePartial") }
        if !sqliteObserved { missing.append("sqliteTransactionBoundaries") }
        else if nativeIncomplete { missing.append("sqliteTransactionBoundariesPartial") }
        let owners = (report?.owners ?? []).map { row in
            let metrics = row.kind == .postbox ? covered : (row.kind == .accountViewTracker ? trackerCoverage : (row.kind == .main ? uiCoverage : (row.kind == .sqliteValueBox ? sqliteCoverage : (row.kind == .mediaFileManager ? mediaCoverage : []))))
            return Owner(kind: row.kind.rawValue, metrics: metrics.map {
                Metric(index: $0.rawValue, name: String(describing: $0), bucket: row.snapshot.buckets[$0.rawValue])
            }, late: row.snapshot.late, lateOverflow: row.snapshot.lateOverflow)
        }
        let rawBuild = Bundle.main.object(forInfoDictionaryKey: "CFBundleVersion") as? String
        let build = rawBuild.flatMap { value in
            value.utf8.count <= 32 && !value.isEmpty && value.utf8.allSatisfy { (48...57).contains($0) || $0 == 46 } ? value : nil
        }
        let buildSHA = ggEnergyValidatedBuildSHA(Bundle.main.object(forInfoDictionaryKey: "GoldgramBuildSHA"))
        let value = Report(scenario: a.scenario, mode: a.mode, build: build, buildSHA: buildSHA,
            activeNanos: a.validClock ? a.activeNanos : nil,
            cpuSeconds: a.validCPU && a.cpuSeconds.isFinite ? a.cpuSeconds : nil,
            ledger: a.ledger, hadUnmeasuredPause: a.hadPause,
            expectedOwners: report?.expectedOwners ?? 0, owners: owners,
            registrationLoss: report?.registrationLoss ?? false,
            unmeasured: (writerStatus == .observed ? [] : ["mxWriter"]) + missing + (buildSHA == nil ? ["buildSHA"] : []),
            mxWriterStatus: writerStatus, mxWriterFailureStage: writerFailureStage, mxWriter: writerSnapshot, receivedOwners: owners.count)
        summary = ggEnergyEncodeSummary(value)
        active = nil; state = .ready
    }
    public func discard() -> Bool {
        precondition(Thread.isMainThread)
        if state == .running || state == .paused {
            if active?.mode != .baseline {
                guard coordinator.stop({ _ in }) else { return false }
                if let a = active, let source = a.writer {
                    if source.configure(a.generation, active: false) {
                        _ = source.snapshot(a.generation, reply: { _ in })
                        source.cancel(a.generation)
                    } else { _ = source.configure(0, active: false) }
                }
            }
        }
        if let p = collection { p.active.writer?.cancel(p.active.generation) }
        collection = nil
        coordinator.discardPending()
        surfaceTracker.reset()
        active = nil; summary = nil; state = .idle
        return true
    }
}
#endif

public extension GGEnergyUIProbe {
    static func appeared(_ owner: AnyObject, surface: GGEnergySurface) {
        #if canImport(Synchronization)
        if #available(iOS 18.0, macOS 15.0, *), Thread.isMainThread {
            GGEnergySession.shared.surfaceAppeared(owner, surface: surface)
        }
        #endif
    }
    static func disappeared(_ owner: AnyObject) {
        #if canImport(Synchronization)
        if #available(iOS 18.0, macOS 15.0, *), Thread.isMainThread {
            GGEnergySession.shared.surfaceDisappeared(owner)
        }
        #endif
    }
}
