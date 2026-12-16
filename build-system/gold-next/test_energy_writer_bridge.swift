import Foundation

@available(iOS 18.0, macOS 15.0, *)
private final class FakeWriter: GGEnergyWriterSource {
    var configurations: [(UInt64, Bool)] = []
    var replies: [(UInt64, (GGEnergyWriterSnapshot?) -> Void)] = []
    var cancelled: [UInt64] = []
    var accept = true
    var acceptConfigure = true
    var rejectCall: Int?
    func configure(_ generation: UInt64, active: Bool) -> Bool {
        configurations.append((generation, active)); return configurations.count != rejectCall && (!active || acceptConfigure)
    }
    func snapshot(_ generation: UInt64, reply: @escaping (GGEnergyWriterSnapshot?) -> Void) -> Bool {
        if !accept { return false }
        replies.append((generation, reply)); return true
    }
    func cancel(_ generation: UInt64) { cancelled.append(generation) }
}
@main struct WriterBridgeFixture {
    static func main() throws {
        if #available(iOS 18.0, macOS 15.0, *) { try run() }
    }
    @available(iOS 18.0, macOS 15.0, *) static func run() throws {
        let c = GGEnergyCoordinator(), w = FakeWriter()
        var resolutions = 0
        let s = GGEnergySession(coordinator: c, clock: { 100 }, cpu: { 1 }, writerFactory: { resolutions += 1; return w })
        func report() throws -> [String: Any] {
            precondition(s.state == .ready)
            return try JSONSerialization.jsonObject(with: s.summary!) as! [String: Any]
        }
        func value(_ n: UInt64) -> GGEnergyWriterSnapshot {
            var a = Array(repeating: UInt64(0), count: 32); a[2] = n
            return GGEnergyWriterSnapshot(values: a, overflow: 0)!
        }
        precondition(GGEnergyWriterSnapshot(values: [1], overflow: 0) == nil)
        precondition(GGEnergyWriterSnapshot(values: Array(repeating: 0, count: 32), overflow: 2) == nil)
        precondition(s.begin(scenario: .list, mode: .baseline, thermal: 0)); precondition(s.stop(completion: {}))
        let base = try report(); precondition(base["mxWriterStatus"] as? String == "baseline" && resolutions == 0)
        precondition(s.begin(scenario: .channel, mode: .counters, thermal: 0)); s.pause(); s.resume(thermal: 0)
        var completed = 0
        precondition(s.stop { completed += 1 }); precondition(s.state == .collecting && completed == 0)
        precondition(w.configurations.map { $0.1 } == [true,false,true,false] && resolutions == 1)
        w.replies[0].1(value(8)); precondition(completed == 1)
        let first = try report(); precondition(first["mxWriterStatus"] as? String == "observed")
        let writer = first["mxWriter"] as! [String: Any]
        let metrics = writer["metrics"] as! [[String: Any]]
        precondition(metrics.count == 32 && metrics[2]["name"] as? String == "commitOK" && metrics[2]["total"] as? Int == 8)
        precondition(!(first["unmeasured"] as! [String]).contains("mxWriter"))
        precondition(s.begin(scenario: .channel, mode: .sampled, thermal: 0)); precondition(s.stop { completed += 1 })
        precondition(s.finishPartial()); let partial = try report(); precondition(partial["mxWriterStatus"] as? String == "delayed" && partial["mxWriter"] == nil)
        w.replies[1].1(value(999)); precondition(completed == 2)
        precondition(s.begin(scenario: .list, mode: .counters, thermal: 0)); precondition(s.stop { fatalError("discarded callback") })
        precondition(s.discard()); w.replies[2].1(value(999)); precondition(s.state == .idle && s.summary == nil)
        w.accept = false
        precondition(s.begin(scenario: .list, mode: .counters, thermal: 0)); precondition(s.stop(completion: {}))
        let invalid = try report(); precondition(invalid["mxWriterStatus"] as? String == "invalid" && invalid["mxWriterFailureStage"] as? String == "snapshotRequest")
        w.accept = true
        var jobs: [() -> Void] = []
        let owner = GGEnergyRuntimeOwner(coordinator: c, kind: .postbox, enqueue: { jobs.append($0) })
        precondition(s.begin(scenario: .channel, mode: .counters, thermal: 0)); precondition(owner.enter()); owner.count(.event0)
        precondition(s.stop(completion: {})); w.replies[3].1(value(2))
        precondition(s.state == .collecting); precondition(s.finishPartial())
        let missing = try report(); precondition(missing["expectedOwners"] as? Int == 1 && missing["receivedOwners"] as? Int == 0 && missing["mxWriterStatus"] as? String == "observed")
        withExtendedLifetime(owner) { jobs.forEach { $0() }; jobs = [] }
        let until = Date().addingTimeInterval(0.03); RunLoop.main.run(until: until)
        precondition(s.state == .ready)
        precondition(s.begin(scenario: .list, mode: .counters, thermal: 0)); precondition(s.discard()); precondition(w.configurations.last?.1 == false)
        let rejectedWriter = FakeWriter()
        rejectedWriter.acceptConfigure = false
        let rejected = GGEnergySession(coordinator: GGEnergyCoordinator(), clock: { 100 }, cpu: { 1 }, writerFactory: { rejectedWriter })
        precondition(rejected.begin(scenario: .list, mode: .counters, thermal: 0))
        precondition(rejected.stop(completion: {}))
        let rejectedReport = try JSONSerialization.jsonObject(with: rejected.summary!) as! [String: Any]
        precondition(rejectedReport["mxWriterStatus"] as? String == "invalid" && rejectedReport["mxWriter"] == nil && rejectedReport["mxWriterFailureStage"] as? String == "configureStart")
        precondition(rejectedWriter.replies.isEmpty && rejectedWriter.configurations.map { $0.1 } == [true,false])
        let absent = GGEnergySession(coordinator: GGEnergyCoordinator(), clock: { 100 }, cpu: { 1 })
        precondition(absent.begin(scenario: .list, mode: .counters, thermal: 0))
        precondition(absent.stop(completion: {}))
        let absentReport = try JSONSerialization.jsonObject(with: absent.summary!) as! [String: Any]
        precondition(absentReport["mxWriterStatus"] as? String == "unavailable" && absentReport["mxWriter"] == nil)
        for (stage, rejectedCall, switchApp) in [("configurePause", 2, true), ("configureResume", 3, true), ("configureStop", 2, false)] {
            let failingWriter = FakeWriter()
            failingWriter.rejectCall = rejectedCall
            let session = GGEnergySession(coordinator: GGEnergyCoordinator(), clock: { 100 }, cpu: { 1 }, writerFactory: { failingWriter })
            precondition(session.begin(scenario: .list, mode: .counters, thermal: 0))
            if switchApp { session.pause(); session.resume(thermal: 0) }
            precondition(session.stop(completion: {}))
            let result = try JSONSerialization.jsonObject(with: session.summary!) as! [String: Any]
            precondition(result["mxWriterStatus"] as? String == "invalid" && result["mxWriterFailureStage"] as? String == stage)
        }
        let malformedWriter = FakeWriter()
        let malformed = GGEnergySession(coordinator: GGEnergyCoordinator(), clock: { 100 }, cpu: { 1 }, writerFactory: { malformedWriter })
        precondition(malformed.begin(scenario: .list, mode: .counters, thermal: 0))
        precondition(malformed.stop(completion: {})); malformedWriter.replies[0].1(nil)
        let badPayload = try JSONSerialization.jsonObject(with: malformed.summary!) as! [String: Any]
        precondition(badPayload["mxWriterStatus"] as? String == "invalid" && badPayload["mxWriterFailureStage"] as? String == "snapshotPayload")
        precondition(first["mxWriterFailureStage"] == nil && base["mxWriterFailureStage"] == nil && partial["mxWriterFailureStage"] == nil)
        print("EN-04 writer join PASS: exact schema, baseline no resolve, pause/resume, both sources, missing/late/cancel/partial, invalid, configure rejection distinguished")
    }
}
