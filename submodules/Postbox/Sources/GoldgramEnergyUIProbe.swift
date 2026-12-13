import Foundation

// Main-owned, weak appearance identity. Never persist or export identity.
final class GGEnergySurfaceTracker {
    private weak var owner: AnyObject?
    func appear(_ owner: AnyObject) { self.owner = owner }
    func disappear(_ owner: AnyObject) -> Bool {
        guard self.owner === owner else { return false }
        self.owner = nil
        return true
    }
    func reset() { owner = nil }
}

#if canImport(Synchronization)
@available(iOS 18.0, macOS 15.0, *)
final class GGEnergyMainProbe {
    private let coordinator: GGEnergyCoordinator
    private var storage: GGEnergyRuntimeOwner?
    init(_ coordinator: GGEnergyCoordinator) { self.coordinator = coordinator }
    private func enabledOwner() -> GGEnergyRuntimeOwner? {
        guard Thread.isMainThread, coordinator.generation != 0 else { return nil }
        if storage == nil {
            storage = GGEnergyRuntimeOwner(coordinator: coordinator, kind: .main, enqueue: { action in
                DispatchQueue.main.async { action() }
            })
        }
        guard let owner = storage, owner.enter() else { return nil }
        return owner
    }
    func count(_ metric: GGEnergyMetric, units: UInt64 = 1) {
        enabledOwner()?.count(metric, units: units)
    }
    func listTransaction(inserts: Int, updates: Int, deletes: Int) {
        guard inserts >= 0, updates >= 0, deletes >= 0, let owner = enabledOwner() else { return }
        owner.count(.coreListTransaction)
        owner.count(.coreListInsert, units: UInt64(inserts))
        owner.count(.coreListUpdate, units: UInt64(updates))
        owner.count(.coreListDelete, units: UInt64(deletes))
        if inserts == 0 && updates == 0 && deletes == 0 { owner.count(.coreListNoItemChanges) }
    }
    func recordHistoryShadow(generation: UInt64, examined: Int, candidates: Int) {
        guard generation != 0, coordinator.generation == generation,
              examined >= 0, examined <= 128, candidates >= 0, candidates <= examined,
              let owner = enabledOwner() else { return }
        owner.count(.historyShadowTransitions)
        if examined > 0 {
            owner.count(.historyShadowEligible)
            owner.count(.historyShadowExamined, units: UInt64(examined))
            owner.count(.historyShadowCandidates, units: UInt64(candidates))
        }
    }
    func beginApply() -> GGEnergyToken? { enabledOwner()?.start(.apply) }
    func finishApply(_ token: inout GGEnergyToken?) {
        guard Thread.isMainThread, token != nil else { return }
        storage?.finish(&token)
    }
}

@available(iOS 18.0, macOS 15.0, *)
private enum GGEnergyMainRuntime {
    static let probe = GGEnergyMainProbe(GGEnergyRuntime.coordinator)
}
#endif

// No dependencies on UIKit, views, message identity or account data.
public enum GGEnergyUIProbe {
    // Read-only atomic gate on the existing history transition queue.
    public static func historyShadowGeneration() -> UInt64 {
        #if canImport(Synchronization)
        if #available(iOS 18.0, macOS 15.0, *) { return GGEnergyRuntime.coordinator.generation }
        #endif
        return 0
    }
    // Called on the existing main-queue handoff; reject stale generations.
    public static func recordHistoryShadow(generation: UInt64, examined: Int, candidates: Int) {
        #if canImport(Synchronization)
        if #available(iOS 18.0, macOS 15.0, *), Thread.isMainThread, generation != 0,
           GGEnergyRuntime.coordinator.generation == generation {
            GGEnergyMainRuntime.probe.recordHistoryShadow(generation: generation, examined: examined, candidates: candidates)
        }
        #endif
    }
    public static func count(_ metric: GGEnergyMetric, units: UInt64 = 1) {
        #if canImport(Synchronization)
        if #available(iOS 18.0, macOS 15.0, *), Thread.isMainThread,
           GGEnergyRuntime.coordinator.generation != 0 {
            GGEnergyMainRuntime.probe.count(metric, units: units)
        }
        #endif
    }
    public static func listTransaction(inserts: Int, updates: Int, deletes: Int) {
        #if canImport(Synchronization)
        if #available(iOS 18.0, macOS 15.0, *), Thread.isMainThread,
           GGEnergyRuntime.coordinator.generation != 0 {
            GGEnergyMainRuntime.probe.listTransaction(inserts: inserts, updates: updates, deletes: deletes)
        }
        #endif
    }
    // Opaque token: only sampled applies read the clock. Never retain a view.
    public struct ApplyToken {
        fileprivate var value: GGEnergyToken?
    }
    public static func beginApply() -> ApplyToken? {
        #if canImport(Synchronization)
        if #available(iOS 18.0, macOS 15.0, *), Thread.isMainThread,
           GGEnergyRuntime.coordinator.generation != 0,
           let token = GGEnergyMainRuntime.probe.beginApply() {
            return ApplyToken(value: token)
        }
        #endif
        return nil
    }
    public static func finishApply(_ token: inout ApplyToken?) {
        guard token != nil else { return }
        #if canImport(Synchronization)
        if #available(iOS 18.0, macOS 15.0, *), Thread.isMainThread, var value = token {
            token = nil
            GGEnergyMainRuntime.probe.finishApply(&value.value)
        }
        #endif
    }
}
