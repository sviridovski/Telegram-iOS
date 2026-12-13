import Foundation

@main struct EnergyUIFixture {
    static func main() {
        let surfaces = GGEnergySurfaceTracker()
        let first = NSObject(), next = NSObject()
        surfaces.appear(first); surfaces.appear(next)
        precondition(!surfaces.disappear(first))
        precondition(surfaces.disappear(next) && !surfaces.disappear(next))
        surfaces.appear(first); surfaces.reset(); precondition(!surfaces.disappear(first))
        weak var gone: NSObject?
        do { let owner = NSObject(); gone = owner; surfaces.appear(owner) }
        precondition(gone == nil)
        if #available(iOS 18.0, macOS 15.0, *) { run() }
    }
    @available(iOS 18.0, macOS 15.0, *) static func run() {
        let coordinator = GGEnergyCoordinator()
        let probe = GGEnergyMainProbe(coordinator)
        probe.count(.historyTransition); probe.listTransaction(inserts: 9, updates: 9, deletes: 9)
        precondition(probe.beginApply() == nil)
        probe.recordHistoryShadow(generation: 1, examined: 12, candidates: 8)
        precondition(coordinator.begin(.sampled) == 1)
        probe.recordHistoryShadow(generation: 1, examined: 12, candidates: 8)
        probe.recordHistoryShadow(generation: 1, examined: 0, candidates: 0)
        probe.recordHistoryShadow(generation: 2, examined: 12, candidates: 8)
        probe.recordHistoryShadow(generation: 1, examined: 129, candidates: 8)
        probe.recordHistoryShadow(generation: 1, examined: 12, candidates: 13)
        probe.count(.historyTransition); probe.count(.historyAllUpdated)
        probe.listTransaction(inserts: 2, updates: 5, deletes: 1)
        probe.listTransaction(inserts: 0, updates: 0, deletes: 0)
        probe.listTransaction(inserts: -1, updates: 0, deletes: 0)
        for _ in 0..<64 { var token = probe.beginApply(); probe.finishApply(&token) }
        coordinator.setPaused(true); probe.count(.historyTransition, units: 999)
        probe.recordHistoryShadow(generation: 1, examined: 12, candidates: 8)
        coordinator.setPaused(false)
        var report: GGEnergyCoordinator.Report?
        precondition(coordinator.stop { report = $0 })
        withExtendedLifetime(probe) {
            let deadline = Date().addingTimeInterval(2)
            while report == nil && Date() < deadline { RunLoop.main.run(until: Date().addingTimeInterval(0.005)) }
        }
        precondition(report?.owners.count == 1 && report?.owners.first?.kind == .main)
        let buckets = report!.owners[0].snapshot.buckets
        precondition(buckets[GGEnergyMetric.historyTransition.rawValue].total == 1)
        precondition(buckets[GGEnergyMetric.coreListTransaction.rawValue].total == 2)
        precondition(buckets[GGEnergyMetric.coreListInsert.rawValue].total == 2)
        precondition(buckets[GGEnergyMetric.coreListUpdate.rawValue].total == 5)
        precondition(buckets[GGEnergyMetric.coreListDelete.rawValue].total == 1)
        precondition(buckets[GGEnergyMetric.coreListNoItemChanges.rawValue].total == 1)
        precondition(buckets[GGEnergyMetric.apply.rawValue].total == 64)
        precondition(buckets[GGEnergyMetric.apply.rawValue].sampled == 1 && buckets[GGEnergyMetric.apply.rawValue].inFlight == 0)
        precondition(buckets[GGEnergyMetric.historyShadowTransitions.rawValue].total == 2)
        precondition(buckets[GGEnergyMetric.historyShadowEligible.rawValue].total == 1)
        precondition(buckets[GGEnergyMetric.historyShadowExamined.rawValue].total == 12)
        precondition(buckets[GGEnergyMetric.historyShadowCandidates.rawValue].total == 8)
        print("EN-04 UI fixture PASS: weak surfaces, off/pause, item units, one-in-64 apply sample, EN11b shadow generation guards")
    }
}
