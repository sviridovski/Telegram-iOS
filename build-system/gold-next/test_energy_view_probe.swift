import Foundation

@main struct EnergyViewFixture {
    static func main() throws {
        if #available(iOS 18.0, macOS 15.0, *) { try run() }
        else { fatalError("Synchronization unavailable") }
    }
    @available(iOS 18.0, macOS 15.0, *)
    static func run() throws {
        func fields(_ count: Int32 = 3, _ users: [Int] = [1,2], _ peer: Int? = 10, _ max: Int32? = 20, _ read: Int32? = 12) -> GGEnergyReplyFields<Int> {
            GGEnergyReplyFields(count: count, latestUsers: users, commentsPeerId: peer, maxMessageId: max, maxReadMessageId: read)
        }
        let old = fields()
        for _ in 0..<100 { precondition(old == fields()) }
        precondition(old != fields(4) && old != fields(3,[2,1]) && old != fields(3,[1,3]))
        precondition(old != fields(3,[1,2],nil) && old != fields(3,[1,2],11))
        precondition(old != fields(3,[1,2],10,nil) && old != fields(3,[1,2],10,21))
        precondition(old != fields(3,[1,2],10,20,nil) && old != fields(3,[1,2],10,20,13))
        var storage: AnyObject?
        var jobs: [() -> Void] = []
        func record(_ reactions: Bool, _ c: Int, _ a: Int) {
            GGEnergyViewProbe.record(&storage, reactions: reactions, candidates: c, admitted: a, enqueue: { jobs.append($0) })
        }
        func extended(_ c: Int, _ a: Int) {
            GGEnergyViewProbe.recordExtendedMedia(&storage, candidates: c, admitted: a, enqueue: { jobs.append($0) })
        }
        let c = GGEnergyRuntime.coordinator
        record(false, 10, 4); extended(10, 4); precondition(storage == nil && jobs.isEmpty)
        let session = GGEnergySession(coordinator: c, clock: { 100 }, cpu: { 1 })
        precondition(session.begin(scenario: .channel, mode: .counters, thermal: 0))
        record(false, 10, 4); record(false, 2, 0); record(true, 5, 2); record(true, 1, 2)
        extended(10, 4); extended(0, 0); extended(1, 2)
        session.pause(); record(false, 999, 0); extended(999, 0); session.resume(thermal: 0)
        record(true, 1, 1)
        var done = false; precondition(session.stop { done = true })
        precondition(jobs.count == 1 && !done)
        withExtendedLifetime(storage) {
            jobs.forEach { $0() }; jobs = []
            let deadline = Date().addingTimeInterval(2)
            while !done && Date() < deadline { RunLoop.main.run(until: Date().addingTimeInterval(0.005)) }
        }
        precondition(done)
        let data = try JSONSerialization.jsonObject(with: session.summary!) as! [String: Any]
        let owners = data["owners"] as! [[String: Any]]
        precondition(owners.count == 1 && owners[0]["kind"] as? Int == 4)
        let metrics = owners[0]["metrics"] as! [[String: Any]]
        let values = Dictionary(uniqueKeysWithValues: metrics.map { ($0["name"] as! String, ($0["bucket"] as! [String: Any])["total"] as! Int) })
        precondition(values == ["viewsCandidate":12,"viewsSuppressed":8,"reactionsCandidate":6,"reactionsSuppressed":3,"extendedMediaScans":2,"extendedMediaCandidate":10,"extendedMediaSuppressed":6])
        precondition(session.discard()); record(false, 9, 0); precondition(jobs.isEmpty)
        print("EN-04 view fixture PASS: normalized reply fields, off/pause, candidate/suppression, owner coverage")
    }
}
