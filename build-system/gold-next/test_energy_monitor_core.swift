import Foundation

@main struct EnergyCoreFixture {
    static func main() throws {
        var owner = GGEnergyOwner()
        var clockCalls = 0
        func clock() -> UInt64 { clockCalls += 1; return 100 }
        for _ in 0..<1000 { owner.count(.event0); precondition(owner.start(.preprocess, clock: clock) == nil) }
        precondition(clockCalls == 0 && owner.stop(generation: 0) == nil)
        precondition(owner.begin(generation: 1, mode: .counters))
        precondition(!owner.begin(generation: 2, mode: .sampled))
        owner.count(.event0, units: .max); owner.count(.event0)
        for _ in 0..<128 { precondition(owner.start(.preprocess, clock: clock) == nil) }
        precondition(clockCalls == 0 && owner.stop(generation: 2) == nil)
        let first = owner.stop(generation: 1)!
        precondition(first.buckets[GGEnergyMetric.event0.rawValue].total == .max)
        precondition(first.buckets[GGEnergyMetric.event0.rawValue].overflow)
        precondition(first.buckets[GGEnergyMetric.preprocess.rawValue].total == 128)
        precondition(!owner.begin(generation: 1, mode: .sampled))
        precondition(owner.begin(generation: 2, mode: .sampled))
        var unfinished: GGEnergyToken?
        for i in 1...192 {
            var t = owner.start(.preprocess, clock: clock)
            precondition((t != nil) == (i % 64 == 0))
            if i == 64 { owner.finish(&t, clock: { 1_000_100 }); owner.finish(&t, clock: { fatalError("double clock") }) }
            if i == 128 { owner.finish(&t, clock: { 99 }) }
            if i == 192 { unfinished = t; t = nil }
        }
        precondition(clockCalls == 3)
        let second = owner.stop(generation: 2)!.buckets[GGEnergyMetric.preprocess.rawValue]
        precondition(second.total == 192 && second.sampled == 1 && second.inFlight == 1 && second.dropped == 1 && second.bins[0] == 1)
        precondition(owner.begin(generation: 3, mode: .sampled))
        owner.finish(&unfinished, clock: { fatalError("stale clock") })
        var bucket = GGEnergyBucket()
        for limit in GGEnergyBucket.limits { bucket.start(); bucket.finish(limit) }
        bucket.start(); bucket.finish(1_000_000_001)
        precondition(bucket.bins == Array(repeating: 1, count: 12))
        let third = owner.stop(generation: 3)!
        precondition(third.late == 1 && third.buckets.allSatisfy { $0.total == 0 })
        var ledger = GGEnergyLedger()
        ledger.transition(surface: .list, activity: .foreground, thermal: .nominal, now: 100)
        ledger.transition(surface: .list, activity: .foreground, thermal: .nominal, now: 105)
        ledger.transition(surface: .channel, activity: .foreground, thermal: .fair, now: 110)
        ledger.transition(surface: .unknown, activity: .unknown, thermal: .unknown, now: 120)
        ledger.close(now: 130)
        precondition(ledger.segments.map(\.nanos) == [10, 10, 10] && ledger.incomplete)
        for i in 0..<40 { ledger.transition(surface: .thread, activity: .foreground, thermal: .nominal, now: UInt64(200 + i * 2)); ledger.close(now: UInt64(201 + i * 2)) }
        precondition(ledger.segments.count == 32 && ledger.omitted == 11 && ledger.omittedNanos == 11)
        ledger.transition(surface: .list, activity: .foreground, thermal: .nominal, now: 300)
        ledger.close(now: 299)
        let encoder = JSONEncoder()
        let bytes = try encoder.encode(ledger)
        let dict = try JSONSerialization.jsonObject(with: bytes) as! [String: Any]
        precondition(Set(dict.keys) == Set(["segments", "omitted", "omittedNanos", "incomplete"]))
        precondition(bytes.count < 256 * 1024)
        precondition(ggEnergyCPUDelta(start: 1, end: 3) == 2)
        precondition(ggEnergyCPUDelta(start: 3, end: 1) == nil && ggEnergyCPUDelta(start: nil, end: 1) == nil && ggEnergyCPUDelta(start: 0, end: .infinity) == nil)
        print("EN-03 core fixture PASS: off/counters/sample, generation, saturation, histogram, in-flight/drop/late, bounded redacted segments, CPU delta")
    }
}
