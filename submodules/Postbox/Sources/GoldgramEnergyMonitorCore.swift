import Foundation

// Portable EN-03 core. Each instance belongs to one serialized owner.
// The coordinator must gate generations before requesting owner snapshots.
// No global mutable state, timer, I/O, network, or locking here.
enum GGEnergyMode: Int, Codable { case off, counters, sampled }
public enum GGEnergyMetric: Int, CaseIterable, Codable {
    case viewsCandidate, viewsRPC, viewsEqual, viewsChanged, reactionsCandidate, reactionsRPC, reactionsEqual, reactionsChanged
    case preprocess, captureAllowed, snapshotNew, snapshotEqual, snapshotChanged, serializedBytes
    case event0, event1, event2, commit, rollback, busy, pending, apply, badgeReset, mediaBytes
    case postboxTransaction, postboxUpdate, postboxSkip, postboxCommitReturned
    case snapshotObjectBytes, snapshotEviction, pendingEviction, writerAttempt, writerAccepted, writerRejected, eventUnknown
    case viewsSuppressed, reactionsSuppressed, viewsRPCMessageIDs, reactionsRPCMessageIDs
    case historyTransition, historyAllUpdated, displayedRange, displayedRangeEmpty
    case coreListTransaction, coreListInsert, coreListUpdate, coreListDelete, coreListNoItemChanges, chatListFilterApply
    case sqliteBeginDeferred, sqliteBeginImmediate, sqliteCommit, sqliteCheckpointPassive
    case sqliteBeginFailed, sqliteCommitFailed, sqliteCheckpointFailed, sqliteLockContention
    case postboxReasonOrdinary, postboxReasonInteractive, postboxReasonSignal, postboxReasonInteractiveSignal
    case postboxReasonViewsPrepare, postboxReasonViewsApply, postboxReasonReactionsPrepare, postboxReasonReactionsApply
    case mediaWriteCalls, mediaWriteRequestedBytes, mediaWriteFailures
    case extendedMediaScans, extendedMediaCandidate, extendedMediaSuppressed
    case inlineReconcileTransactions, inlineReconcileItems
    // Append only: existing metric indices and writer ABI remain unchanged.
    case historyShadowTransitions, historyShadowEligible, historyShadowExamined, historyShadowCandidates
}
struct GGEnergyBucket: Codable, Equatable {
    private(set) var total: UInt64 = 0
    private(set) var sampled: UInt64 = 0
    private(set) var inFlight: UInt64 = 0
    private(set) var dropped: UInt64 = 0
    private(set) var overflow = false
    private(set) var bins = Array(repeating: UInt64(0), count: 12)
    static let limits: [UInt64] = [1, 2, 4, 8, 16, 33, 50, 100, 250, 500, 1000].map { $0 * 1_000_000 }
    private mutating func add(_ a: UInt64, _ b: UInt64) -> UInt64 {
        let (sum, o) = a.addingReportingOverflow(b)
        overflow = overflow || o
        return o ? .max : sum
    }
    mutating func count(_ n: UInt64) { total = add(total, n) }
    mutating func start() { inFlight = add(inFlight, 1) }
    mutating func finish(_ nanos: UInt64?) {
        guard inFlight > 0 else { dropped = add(dropped, 1); return }
        inFlight -= 1
        guard let nanos else { dropped = add(dropped, 1); return }
        sampled = add(sampled, 1)
        let i = Self.limits.firstIndex(where: { nanos <= $0 }) ?? Self.limits.count
        let old = bins[i]
        bins[i] = add(old, 1)
    }
}
struct GGEnergyToken {
    fileprivate let generation: UInt64
    fileprivate let metric: GGEnergyMetric
    fileprivate let started: UInt64
}
struct GGEnergyOwnerSnapshot: Codable {
    let generation: UInt64
    let mode: GGEnergyMode
    let buckets: [GGEnergyBucket]
    let late: UInt64
    let lateOverflow: Bool
}
struct GGEnergyOwner {
    private(set) var generation: UInt64 = 0
    private(set) var mode: GGEnergyMode = .off
    private var buckets: [GGEnergyBucket] = []
    private var phase: [UInt8] = []
    private var late: UInt64 = 0
    private var lateOverflow = false
    // Generation is strictly increasing, never wrap or reuse.
    @discardableResult mutating func begin(generation next: UInt64, mode requested: GGEnergyMode) -> Bool {
        guard mode == .off, next > generation, requested != .off else { return false }
        generation = next; mode = requested
        buckets = Array(repeating: GGEnergyBucket(), count: GGEnergyMetric.allCases.count)
        phase = Array(repeating: 0, count: buckets.count)
        late = 0; lateOverflow = false
        return true
    }
    mutating func count(_ metric: GGEnergyMetric, units: UInt64 = 1) {
        guard mode != .off else { return }
        buckets[metric.rawValue].count(units)
    }
    // Only the chosen sample evaluates the clock. One in 64 per metric.
    mutating func start(_ metric: GGEnergyMetric, clock: () -> UInt64) -> GGEnergyToken? {
        guard mode != .off else { return nil }
        let i = metric.rawValue
        buckets[i].count(1)
        guard mode == .sampled else { return nil }
        phase[i] = (phase[i] + 1) & 63
        guard phase[i] == 0 else { return nil }
        buckets[i].start()
        return GGEnergyToken(generation: generation, metric: metric, started: clock())
    }
    // Consume a token exactly once (caller passes an inout optional).
    mutating func finish(_ token: inout GGEnergyToken?, clock: () -> UInt64) {
        guard let t = token else { return }
        token = nil
        guard mode != .off else { return }
        guard t.generation == generation else {
            let (n, o) = late.addingReportingOverflow(1)
            late = o ? .max : n; lateOverflow = lateOverflow || o
            return
        }
        let now = clock()
        buckets[t.metric.rawValue].finish(now >= t.started ? now - t.started : nil)
    }
    mutating func stop(generation expected: UInt64) -> GGEnergyOwnerSnapshot? {
        guard mode != .off, generation == expected else { return nil }
        let snapshot = GGEnergyOwnerSnapshot(generation: generation, mode: mode, buckets: buckets, late: late, lateOverflow: lateOverflow)
        mode = .off; buckets.removeAll(keepingCapacity: false); phase.removeAll(keepingCapacity: false)
        late = 0; lateOverflow = false
        return snapshot
    }
}
public enum GGEnergySurface: Int, Codable { case list, channel, thread, media, search, ai, other, unknown, conversation }
enum GGEnergyActivity: Int, Codable { case foreground, background, unknown }
enum GGEnergyThermal: Int, Codable { case nominal, fair, serious, critical, unknown }
struct GGEnergySegment: Codable, Equatable {
    let surface: GGEnergySurface
    let activity: GGEnergyActivity
    let thermal: GGEnergyThermal
    let nanos: UInt64
}
struct GGEnergyLedger: Codable {
    private(set) var segments: [GGEnergySegment] = []
    private(set) var omitted: UInt64 = 0
    private(set) var omittedNanos: UInt64 = 0
    private(set) var incomplete = false
    private var open: GGEnergySegment?
    private var since: UInt64 = 0
    // Only closed durations, no absolute clock values, are encoded.
    private enum CodingKeys: String, CodingKey { case segments, omitted, omittedNanos, incomplete }
    init() {}
    mutating func transition(surface: GGEnergySurface, activity: GGEnergyActivity, thermal: GGEnergyThermal, now: UInt64) {
        if let old = open, old.surface == surface, old.activity == activity, old.thermal == thermal, now >= since { return }
        close(now: now)
        open = GGEnergySegment(surface: surface, activity: activity, thermal: thermal, nanos: 0)
        since = now
    }
    mutating func close(now: UInt64) {
        guard let old = open else { return }
        open = nil
        guard now >= since else { incomplete = true; return }
        let elapsed = now - since
        if old.activity == .unknown || old.surface == .unknown || old.thermal == .unknown { incomplete = true }
        if segments.count < 32 {
            segments.append(GGEnergySegment(surface: old.surface, activity: old.activity, thermal: old.thermal, nanos: elapsed))
        } else {
            incomplete = true
            if omitted < .max { omitted += 1 }
            let (n, o) = omittedNanos.addingReportingOverflow(elapsed)
            omittedNanos = o ? .max : n
        }
    }
}
// Deliberately separate CPU boundary measurement from nested wall spans.
func ggEnergyCPUDelta(start: Double?, end: Double?) -> Double? {
    guard let start, let end, start.isFinite, end.isFinite, start >= 0, end >= start else { return nil }
    return end - start
}
