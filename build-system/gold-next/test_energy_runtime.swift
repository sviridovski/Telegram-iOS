import Foundation

@main struct EnergyRuntimeFixture {
    static func main() {
        if #available(macOS 15.0, iOS 18.0, *) { run() }
        else { fatalError("fixture requires Synchronization") }
    }
    @available(macOS 15.0, iOS 18.0, *)
    static func run() {
        let c = GGEnergyCoordinator()
        var jobs: [() -> Void] = []
        let a = GGEnergyRuntimeOwner(coordinator: c, kind: .postbox, enqueue: { jobs.append($0) })
        let b = GGEnergyRuntimeOwner(coordinator: c, kind: .main, enqueue: { jobs.append($0) })
        func drain() {
            let q = jobs; jobs = []; q.forEach { $0() }
            // FIFO sentinel, not a timing assumption. The fixture never spins indefinitely.
            var done = false
            DispatchQueue.main.async { done = true }
            let deadline = Date().addingTimeInterval(2)
            while !done && Date() < deadline { RunLoop.main.run(until: Date().addingTimeInterval(0.005)) }
            precondition(done)
        }
        precondition(!a.enter() && jobs.isEmpty && c.generation == 0)
        let g = c.begin(.counters)!
        precondition(g == 1 && c.begin(.sampled) == nil)
        for _ in 0..<100 { precondition(a.enter()); a.count(.event0) }
        precondition(b.enter()); b.count(.apply)
        var report: GGEnergyCoordinator.Report?
        precondition(c.stop { report = $0 })
        precondition(c.generation == 0 && !a.enter() && jobs.count == 2 && report == nil)
        precondition(c.begin(.counters) == nil)
        withExtendedLifetime((a, b)) { drain() }
        precondition(report?.incomplete == false && report?.expectedOwners == 2)
        precondition(report?.owners.first(where: { $0.kind == .postbox })?.snapshot.buckets[GGEnergyMetric.event0.rawValue].total == 100)
        precondition(report?.owners.first(where: { $0.kind == .main })?.snapshot.buckets[GGEnergyMetric.apply.rawValue].total == 1)
        precondition(c.begin(.counters) == 2)
        precondition(a.enter())
        precondition(c.stop { _ in fatalError("deleted report delivered") })
        c.discardPending()
        precondition(c.begin(.sampled) == 3 && a.enter())
        drain() // stale generation must not stop or publish generation 3
        precondition(a.enter()); a.count(.event0, units: 7)
        var absent: GGEnergyRuntimeOwner? = GGEnergyRuntimeOwner(coordinator: c, kind: .other, enqueue: { jobs.append($0) })
        precondition(absent!.enter()); absent = nil
        precondition(c.stop { report = $0 }); withExtendedLifetime(a) { drain() }
        precondition(report?.generation == 3 && report?.incomplete == true && report?.owners.count == 1 && report?.expectedOwners == 2)
        precondition(report?.owners.first?.snapshot.buckets[GGEnergyMetric.event0.rawValue].total == 7)
        precondition(c.begin(.counters) == 4)
        let many = (0..<17).map { _ in GGEnergyRuntimeOwner(coordinator: c, kind: .other, enqueue: { jobs.append($0) }) }
        precondition(many.prefix(16).allSatisfy { $0.enter() }); precondition(!many[16].enter())
        precondition(c.stop { report = $0 }); withExtendedLifetime(many) { drain() }
        precondition(report?.registrationLoss == true && report?.expectedOwners == 16 && report?.owners.count == 16)
        precondition(c.begin(.counters) == 5)
        precondition(c.stop { report = $0 })
        precondition(report?.expectedOwners == 0 && report?.incomplete == true)
        print("EN-03 runtime fixture PASS: gate, 2 owners, async stop, stale reply, vanished owner, bounded registry, empty coverage")
    }
}
