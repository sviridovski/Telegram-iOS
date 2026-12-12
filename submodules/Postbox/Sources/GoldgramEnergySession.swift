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
        clock: { DispatchTime.now().uptimeNanoseconds }, cpu: ggEnergyProcessCPU)
    private let coordinator: GGEnergyCoordinator
    private let clock: () -> UInt64
    private let cpu: () -> Double?
    public private(set) var state: GGEnergySessionState = .idle
    public private(set) var summary: Data?
    private var active: Active?
    private var ticket: UInt64 = 0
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
        let activeNanos: UInt64?
        let cpuSeconds: Double?
        let ledger: GGEnergyLedger
        let hadUnmeasuredPause: Bool
        let expectedOwners: Int
        let owners: [Owner]
        let registrationLoss: Bool
        let partialCoverage = true // Until all EN-04 sources and surface probes are wired.
        let boundaryIncludesAdmittedWork = true
        let unmeasured = ["mxWriter", "rpcWire", "uiApply", "metricKit", "physicalEnergy", "buildSHA"]
    }
    init(coordinator: GGEnergyCoordinator, clock: @escaping () -> UInt64, cpu: @escaping () -> Double?) {
        self.coordinator = coordinator; self.clock = clock; self.cpu = cpu
    }
    public func begin(scenario: GGEnergyScenario, mode: GGEnergySessionMode, thermal: Int) -> Bool {
        precondition(Thread.isMainThread)
        guard state == .idle || state == .ready, ticket < .max else { return false }
        if mode != .baseline {
            guard coordinator.begin(mode == .counters ? .counters : .sampled) != nil else { return false }
        }
        ticket += 1; summary = nil
        let now = clock()
        var value = Active(scenario: scenario, mode: mode)
        value.thermal = GGEnergyThermal(rawValue: thermal) ?? .unknown
        value.foregroundStart = now; value.cpuStart = cpu()
        value.ledger.transition(surface: .unknown, activity: .foreground, thermal: value.thermal, now: now)
        active = value; state = .running
        return true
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
        let now = clock(); a.endForeground(now: now, cpu: cpu()); a.hadPause = true
        a.ledger.transition(surface: .unknown, activity: .unknown, thermal: .unknown, now: now)
        active = a; state = .paused
    }
    public func resume(thermal: Int) {
        precondition(Thread.isMainThread)
        guard state == .paused, var a = active else { return }
        let now = clock(); a.foregroundStart = now; a.cpuStart = cpu(); a.surface = .unknown
        a.thermal = GGEnergyThermal(rawValue: thermal) ?? .unknown
        a.ledger.transition(surface: .unknown, activity: .foreground, thermal: a.thermal, now: now)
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
        state = .collecting; active = nil
        if a.mode == .baseline {
            finish(a, report: nil, ticket: t); completion(); return true
        }
        // Coordinator may complete synchronously for zero owners. Do not overwrite that state.
        guard coordinator.stop({ [weak self] report in
            guard let self, self.ticket == t, self.state == .collecting else { return }
            self.finish(a, report: report, ticket: t); completion()
        }) else { state = before; active = original; return false }
        return true
    }
    private func finish(_ a: Active, report: GGEnergyCoordinator.Report?, ticket t: UInt64) {
        guard ticket == t else { return }
        let covered: [GGEnergyMetric] = [.preprocess, .captureAllowed, .snapshotNew, .snapshotEqual, .snapshotChanged,
            .serializedBytes, .event0, .event1, .event2, .pending, .postboxTransaction, .postboxUpdate, .postboxSkip,
            .postboxCommitReturned, .snapshotObjectBytes, .snapshotEviction, .pendingEviction, .writerAttempt,
            .writerAccepted, .writerRejected, .eventUnknown, .viewsRPC, .viewsRPCMessageIDs, .viewsEqual, .viewsChanged,
            .reactionsRPC, .reactionsRPCMessageIDs, .reactionsEqual, .reactionsChanged]
        let trackerCoverage: [GGEnergyMetric] = [.viewsCandidate, .viewsSuppressed, .reactionsCandidate, .reactionsSuppressed]
        let owners = (report?.owners ?? []).map { row in
            let metrics = row.kind == .postbox ? covered : (row.kind == .accountViewTracker ? trackerCoverage : [])
            return Owner(kind: row.kind.rawValue, metrics: metrics.map {
                Metric(index: $0.rawValue, name: String(describing: $0), bucket: row.snapshot.buckets[$0.rawValue])
            }, late: row.snapshot.late, lateOverflow: row.snapshot.lateOverflow)
        }
        let rawBuild = Bundle.main.object(forInfoDictionaryKey: "CFBundleVersion") as? String
        let build = rawBuild.flatMap { value in
            value.utf8.count <= 32 && !value.isEmpty && value.utf8.allSatisfy { (48...57).contains($0) || $0 == 46 } ? value : nil
        }
        let value = Report(scenario: a.scenario, mode: a.mode, build: build,
            activeNanos: a.validClock ? a.activeNanos : nil,
            cpuSeconds: a.validCPU && a.cpuSeconds.isFinite ? a.cpuSeconds : nil,
            ledger: a.ledger, hadUnmeasuredPause: a.hadPause,
            expectedOwners: report?.expectedOwners ?? 0, owners: owners,
            registrationLoss: report?.registrationLoss ?? false)
        let encoder = JSONEncoder(); encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
        if let bytes = try? encoder.encode(value), bytes.count <= 256 * 1024 { summary = bytes }
        else { summary = nil }
        active = nil; state = .ready
    }
    public func discard() -> Bool {
        precondition(Thread.isMainThread)
        if state == .running || state == .paused {
            if active?.mode != .baseline {
                guard coordinator.stop({ _ in }) else { return false }
            }
        }
        coordinator.discardPending()
        active = nil; summary = nil; state = .idle
        return true
    }
}
#endif
