import Foundation

@main struct EnergySessionFixture {
    static func main() throws {
        if #available(iOS 18.0, macOS 15.0, *) { try run() }
        else { fatalError("Synchronization unavailable") }
    }
    @available(iOS 18.0, macOS 15.0, *)
    static func run() throws {
        let validSHA = String(repeating: "0123456789abcdef", count: 2) + "01234567"
        precondition(ggEnergyValidatedBuildSHA(validSHA) == validSHA)
        for invalid: Any? in [nil, 42, "", String(repeating: "0", count: 40), validSHA.uppercased(), validSHA + "\n", String(validSHA.dropLast()), "private/path"] {
            precondition(ggEnergyValidatedBuildSHA(invalid) == nil)
        }
        let c = GGEnergyCoordinator()
        var now: UInt64 = 10
        var cpu: Double? = 1
        var clocks = 0
        var cpuCalls = 0
        let s = GGEnergySession(coordinator: c, clock: { clocks += 1; return now }, cpu: { cpuCalls += 1; return cpu })
        var jobs: [() -> Void] = []
        let owner = GGEnergyRuntimeOwner(coordinator: c, kind: .postbox, enqueue: { jobs.append($0) })
        func drain() {
            let q = jobs; jobs = []; q.forEach { $0() }
            var done = false; DispatchQueue.main.async { done = true }
            let deadline = Date().addingTimeInterval(2)
            while !done && Date() < deadline { RunLoop.main.run(until: Date().addingTimeInterval(0.005)) }
            precondition(done)
        }
        func report() throws -> [String: Any] {
            precondition(s.state == .ready)
            return try JSONSerialization.jsonObject(with: s.summary!) as! [String: Any]
        }
        precondition(clocks == 0 && cpuCalls == 0 && !owner.enter())
        precondition(s.begin(scenario: .list, mode: .baseline, thermal: 0))
        precondition(!owner.enter() && c.generation == 0)
        now = 110; cpu = 2; s.pause()
        precondition(s.state == .paused && !owner.enter())
        now = 510; cpu = 9; s.resume(thermal: 1)
        now = 710; cpu = 11
        precondition(s.stop(completion: {}))
        let base = try report()
        precondition(base["cpuSeconds"] as? Double == 3 && base["activeNanos"] as? UInt64 == 300)
        precondition(base["hadUnmeasuredPause"] as? Bool == true && (base["owners"] as? [Any])?.isEmpty == true)
        precondition(cpuCalls == 4 && s.discard() && s.summary == nil)
        precondition(s.begin(scenario: .channel, mode: .counters, thermal: 1))
        precondition(owner.enter()); owner.count(.event0, units: 7)
        s.pause(); precondition(!owner.enter() && c.generation == 0 && jobs.isEmpty)
        s.resume(thermal: 1); precondition(owner.enter()); owner.count(.event0, units: 2)
        owner.count(.postboxReasonViewsApply); owner.count(.postboxCommitReturned)
        var done = false
        precondition(s.stop { done = true }); precondition(s.state == .collecting && !done && !owner.enter())
        withExtendedLifetime(owner) { drain() }
        precondition(done)
        let counters = try report()
        let owners = counters["owners"] as! [[String: Any]]
        let metrics = owners[0]["metrics"] as! [[String: Any]]
        precondition(metrics.count == 39)
        let event = metrics.first { $0["index"] as? Int == GGEnergyMetric.event0.rawValue }!
        precondition((event["bucket"] as? [String: Any])?["total"] as? Int == 9)
        precondition(!metrics.contains { $0["index"] as? Int == GGEnergyMetric.commit.rawValue })
        let reason = metrics.first { $0["index"] as? Int == GGEnergyMetric.postboxReasonViewsApply.rawValue }!
        precondition((reason["bucket"] as? [String: Any])?["total"] as? Int == 1)
        precondition(!(counters["unmeasured"] as! [String]).contains("postboxTransactionReason"))
        precondition((counters["unmeasured"] as! [String]).contains("postboxOtherSemanticReasons"))
        precondition(counters["partialCoverage"] as? Bool == true)
        precondition(Set(counters.keys).isSubset(of: Set(["schema", "scenario", "mode", "build", "buildSHA", "activeNanos", "cpuSeconds", "ledger", "hadUnmeasuredPause", "expectedOwners", "owners", "registrationLoss", "partialCoverage", "boundaryIncludesAdmittedWork", "unmeasured", "mxWriterStatus", "mxWriterFailureStage", "mxWriter", "receivedOwners"])))
        precondition(s.summary!.count <= 256 * 1024)
        let expectedSHA = ggEnergyValidatedBuildSHA(Bundle.main.object(forInfoDictionaryKey: "GoldgramBuildSHA"))
        precondition(counters["buildSHA"] as? String == expectedSHA)
        precondition((counters["unmeasured"] as! [String]).contains("buildSHA") == (expectedSHA == nil))
        // Synchronous empty-owner callback is allowed to start another scenario.
        precondition(s.begin(scenario: .list, mode: .sampled, thermal: 0))
        precondition(s.stop { precondition(s.begin(scenario: .text, mode: .baseline, thermal: 0)) })
        precondition(s.state == .running)
        cpu = nil; precondition(s.stop(completion: {}))
        let invalid = try report(); precondition(invalid["cpuSeconds"] == nil)
        precondition(s.begin(scenario: .list, mode: .counters, thermal: 0))
        precondition(owner.enter()); precondition(s.stop { fatalError("cancelled callback") })
        precondition(s.discard()); precondition(s.state == .idle && s.summary == nil)
        withExtendedLifetime(owner) { drain() }
        precondition(s.state == .idle && s.summary == nil)
        precondition(ggEnergyProcessCPU() != nil)
        print("EN-03 session fixture PASS: baseline off, CPU boundaries, pause/resume, async report, coverage, cancellation, reentry, real getrusage")
    }
}
