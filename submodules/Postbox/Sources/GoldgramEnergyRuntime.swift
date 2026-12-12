import Foundation
#if canImport(Synchronization)
import Synchronization

// One registration per serialized owner and generation, no per-event shared lock.
// Lifecycle methods are main-thread only; registration is nonblocking on owners.
@available(iOS 18.0, macOS 15.0, *)
final class GGEnergyCoordinator: @unchecked Sendable {
    enum Kind: Int, Codable { case postbox, main, mxWriter, other, accountViewTracker, sqliteValueBox, mediaFileManager }
    struct Result: Codable {
        let kind: Kind
        let snapshot: GGEnergyOwnerSnapshot
    }
    struct Report: Codable {
        let generation: UInt64
        let expectedOwners: Int
        let owners: [Result]
        let registrationLoss: Bool
        var incomplete: Bool { registrationLoss || owners.count != expectedOwners || expectedOwners == 0 }
    }
    typealias Reply = (Result?) -> Void
    typealias Request = (ReplyBox) -> Void
    // The box is sent exactly once from a serial owner to the main queue.
    final class ReplyBox: @unchecked Sendable {
        let deliver: Reply
        init(_ deliver: @escaping Reply) { self.deliver = deliver }
    }
    private let gate = Synchronization.Atomic<UInt64>(0)
    private let paused = Synchronization.Atomic<Bool>(false)
    private let registryLock = NSLock()
    private var epoch: UInt64 = 0
    private var mode: GGEnergyMode = .off
    private var requests: [Request] = []
    // Main-only pending state; no owner waits for main.
    private var pending: UInt64?
    private var results: [Result] = []
    private var remaining = 0
    private var expected = 0
    private var loss = false
    private var completion: ((Report) -> Void)?
    var generation: UInt64 {
        let g = gate.load(ordering: .acquiring) >> 1
        return g != 0 && !paused.load(ordering: .acquiring) ? g : 0
    }
    // No dispatch or snapshot on a lifecycle pause. The registry remains intact.
    func setPaused(_ value: Bool) {
        precondition(Thread.isMainThread)
        paused.store(value, ordering: .releasing)
    }

    func begin(_ requested: GGEnergyMode) -> UInt64? {
        precondition(Thread.isMainThread)
        guard requested != .off, pending == nil, registryLock.try() else { return nil }
        defer { registryLock.unlock() }
        guard gate.load(ordering: .acquiring) == 0, epoch < UInt64.max >> 1 else { return nil }
        paused.store(false, ordering: .releasing)
        epoch += 1; mode = requested; requests.removeAll(keepingCapacity: false)
        gate.store(epoch << 1, ordering: .releasing)
        return epoch
    }
    private func markLoss(_ g: UInt64) {
        let state = gate.load(ordering: .acquiring)
        guard state >> 1 == g, state & 1 == 0 else { return }
        _ = gate.compareExchange(expected: state, desired: state | 1, ordering: .acquiringAndReleasing)
    }
    func register(_ g: UInt64, request: @escaping Request) -> GGEnergyMode? {
        guard g != 0 else { return nil }
        guard registryLock.try() else { markLoss(g); return nil }
        defer { registryLock.unlock() }
        guard generation == g else { return nil }
        guard requests.count < 16 else { markLoss(g); return nil }
        requests.append(request)
        return mode
    }
    // False means no stop occurred (including brief registry contention).
    // Do not block or spin on the main thread. UI can retry explicitly.
    @discardableResult func stop(_ callback: @escaping (Report) -> Void) -> Bool {
        precondition(Thread.isMainThread)
        guard pending == nil, registryLock.try() else { return false }
        let state = gate.exchange(0, ordering: .acquiringAndReleasing)
        let slots = requests
        requests.removeAll(keepingCapacity: false); mode = .off
        registryLock.unlock()
        let g = state >> 1
        guard g != 0 else { return false }
        pending = g; results = []; expected = slots.count; remaining = expected
        loss = state & 1 != 0; completion = callback
        if slots.isEmpty { complete(g); return true }
        for request in slots {
            request(ReplyBox { [weak self] result in
                DispatchQueue.main.async { [weak self] in self?.receive(g, result) }
            })
        }
        return true
    }
    private func receive(_ g: UInt64, _ result: Result?) {
        guard pending == g, remaining > 0 else { return }
        if let result, result.snapshot.generation == g { results.append(result) }
        remaining -= 1
        if remaining == 0 { complete(g) }
    }
    private func complete(_ g: UInt64) {
        let report = Report(generation: g, expectedOwners: expected, owners: results, registrationLoss: loss)
        let callback = completion
        discardPending()
        callback?(report)
    }
    // Explicit partial collection: preserve received owners and mark missing via counts.
    func finishPartial() {
        precondition(Thread.isMainThread)
        if let g = pending { complete(g) }
    }

    // Explicit deletion/cancellation; later replies cannot mutate a new report.
    func discardPending() {
        precondition(Thread.isMainThread)
        pending = nil; results.removeAll(keepingCapacity: false); remaining = 0; expected = 0
        loss = false; completion = nil
    }
}

@available(iOS 18.0, macOS 15.0, *)
final class GGEnergyRuntimeOwner: @unchecked Sendable {
    private let coordinator: GGEnergyCoordinator
    private let kind: GGEnergyCoordinator.Kind
    private let enqueue: (@escaping () -> Void) -> Void
    private var owner = GGEnergyOwner()
    init(coordinator: GGEnergyCoordinator, kind: GGEnergyCoordinator.Kind, enqueue: @escaping (@escaping () -> Void) -> Void) {
        self.coordinator = coordinator; self.kind = kind; self.enqueue = enqueue
    }
    // Called at the existing owner boundary, e.g. before a Postbox transaction.
    // All methods below, including snapshot, must run on that same serial queue.
    func enter() -> Bool {
        let g = coordinator.generation
        guard g != 0 else { return false }
        if owner.generation == g { return owner.mode != .off }
        if owner.mode != .off { _ = owner.stop(generation: owner.generation) }
        let enqueue = self.enqueue
        guard let mode = coordinator.register(g, request: { [weak self] reply in
            enqueue { [weak self] in
                let result = self?.snapshot(g)
                reply.deliver(result)
            }
        }) else { return false }
        return owner.begin(generation: g, mode: mode)
    }
    func count(_ metric: GGEnergyMetric, units: UInt64 = 1) { owner.count(metric, units: units) }
    func start(_ metric: GGEnergyMetric) -> GGEnergyToken? {
        owner.start(metric, clock: { DispatchTime.now().uptimeNanoseconds })
    }
    func finish(_ token: inout GGEnergyToken?) {
        owner.finish(&token, clock: { DispatchTime.now().uptimeNanoseconds })
    }
    private func snapshot(_ g: UInt64) -> GGEnergyCoordinator.Result? {
        guard let value = owner.stop(generation: g) else { return nil }
        return GGEnergyCoordinator.Result(kind: kind, snapshot: value)
    }
}

// No controller, observer, persisted setting or periodic task owns the gate.
// The production UI adapter will explicitly start/stop it in the next stage.
@available(iOS 18.0, macOS 15.0, *)
enum GGEnergyRuntime {
    static let coordinator = GGEnergyCoordinator()
}
#endif
