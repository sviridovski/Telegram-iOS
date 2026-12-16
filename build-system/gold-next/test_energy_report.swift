import Foundation

@main struct EnergyReportFixture {
    static func main() throws {
        if #available(iOS 18.0, macOS 15.0, *) { try run() }
        else { fatalError("Synchronization unavailable") }
    }

    @available(iOS 18.0, macOS 15.0, *)
    static func run() throws {
        let c = GGEnergyCoordinator()
        var now: UInt64 = 123456789012345
        let s = GGEnergySession(coordinator: c, clock: { now += 1; return now }, cpu: { 0 })
        var jobs: [() -> Void] = []
        func owner(_ kind: GGEnergyCoordinator.Kind) -> GGEnergyRuntimeOwner {
            GGEnergyRuntimeOwner(coordinator: c, kind: kind, enqueue: { jobs.append($0) })
        }
        let sqlite = owner(.sqliteValueBox)
        let media = owner(.mediaFileManager)
        func drain() {
            let q = jobs; jobs = []; q.forEach { $0() }
            var done = false; DispatchQueue.main.async { done = true }
            let deadline = Date().addingTimeInterval(2)
            while !done && Date() < deadline { RunLoop.main.run(until: Date().addingTimeInterval(0.005)) }
            precondition(done)
        }
        func report() throws -> [String: Any] {
            precondition(s.state == .ready)
            let data = s.summary!
            precondition(data.count <= 256 * 1024)
            let result = try JSONSerialization.jsonObject(with: data) as! [String: Any]
            precondition(Set(result.keys).isSubset(of: ["schema", "scenario", "mode", "build", "buildSHA", "activeNanos", "cpuSeconds", "ledger", "hadUnmeasuredPause", "expectedOwners", "owners", "registrationLoss", "partialCoverage", "boundaryIncludesAdmittedWork", "unmeasured", "mxWriterStatus", "mxWriterFailureStage", "mxWriter", "receivedOwners"]))
            let ledger = result["ledger"] as! [String: Any]
            precondition(Set(ledger.keys) == ["segments", "omitted", "omittedNanos", "incomplete"])
            for segment in ledger["segments"] as! [[String: Any]] {
                precondition(Set(segment.keys) == ["surface", "activity", "thermal", "nanos"])
            }
            for row in result["owners"] as! [[String: Any]] {
                precondition(Set(row.keys) == ["kind", "metrics", "late", "lateOverflow"])
                for metric in row["metrics"] as! [[String: Any]] {
                    precondition(Set(metric.keys) == ["index", "name", "bucket"])
                    let index = metric["index"] as! Int
                    precondition(metric["name"] as? String == GGEnergyMetric(rawValue: index).map { String(describing: $0) })
                    let bucket = metric["bucket"] as! [String: Any]
                    precondition(Set(bucket.keys) == ["total", "sampled", "inFlight", "dropped", "overflow", "bins"])
                    precondition((bucket["bins"] as! [Any]).count == 12)
                }
            }
            precondition(!String(decoding: data, as: UTF8.self).contains("123456789012345"))
            return result
        }
        func unknown(_ value: [String: Any], _ field: String) -> Bool {
            (value["unmeasured"] as! [String]).contains(field)
        }
        precondition(!sqlite.enter())
        precondition(s.begin(scenario: .list, mode: .baseline, thermal: 0) && !sqlite.enter())
        precondition(s.stop(completion: {}))
        let base = try report()
        precondition(unknown(base, "sqliteTransactionBoundaries") && unknown(base, "nativeOwnerSnapshots"))
        precondition(s.begin(scenario: .list, mode: .sampled, thermal: 0))
        for _ in 0..<64 {
            precondition(sqlite.enter())
            var token = sqlite.start(.sqliteCommit); sqlite.finish(&token)
        }
        sqlite.count(.sqliteCommitFailed); sqlite.count(.sqliteLockContention)
        sqlite.count(.mediaBytes, units: 987654321) // deliberately excluded by this owner's whitelist
        s.pause(); precondition(!sqlite.enter()); s.resume(thermal: 0)
        precondition(s.stop(completion: {})); withExtendedLifetime(sqlite) { drain() }
        let sampled = try report()
        let row = (sampled["owners"] as! [[String: Any]])[0]
        let metrics = row["metrics"] as! [[String: Any]]
        precondition(row["kind"] as? Int == GGEnergyCoordinator.Kind.sqliteValueBox.rawValue && metrics.count == 8)
        let commit = metrics.first { $0["index"] as? Int == GGEnergyMetric.sqliteCommit.rawValue }!["bucket"] as! [String: Any]
        precondition(commit["total"] as? Int == 64 && commit["sampled"] as? Int == 1 && commit["inFlight"] as? Int == 0)
        precondition(!unknown(sampled, "sqliteTransactionBoundaries") && !unknown(sampled, "sqliteTransactionBoundariesPartial"))
        precondition(!metrics.contains { $0["index"] as? Int == GGEnergyMetric.mediaBytes.rawValue })
        precondition(!String(decoding: s.summary!, as: UTF8.self).contains("987654321"))

        precondition(s.begin(scenario: .media, mode: .counters, thermal: 0) && media.enter())
        media.count(.mediaWriteCalls, units: 2); media.count(.mediaWriteRequestedBytes, units: 4096)
        media.count(.mediaBytes, units: 2048); media.count(.mediaWriteFailures)
        precondition(s.stop(completion: {})); withExtendedLifetime(media) { drain() }
        let mediaReport = try report()
        let mediaRow = (mediaReport["owners"] as! [[String: Any]])[0]
        let mediaMetrics = mediaRow["metrics"] as! [[String: Any]]
        let mediaValues = Dictionary(uniqueKeysWithValues: mediaMetrics.map { ($0["name"] as! String, ($0["bucket"] as! [String: Any])["total"] as! Int) })
        precondition(mediaValues == ["mediaWriteCalls":2,"mediaWriteRequestedBytes":4096,"mediaBytes":2048,"mediaWriteFailures":1])
        precondition(!unknown(mediaReport, "mediaWriteReturns") && unknown(mediaReport, "mediaOtherIO"))

        // Max registration count, overflow counters, bounded 32-segment ledger.
        precondition(s.begin(scenario: .list, mode: .counters, thermal: 0))
        let many = (0..<17).map { _ in owner(.postbox) }
        for item in many.prefix(16) {
            precondition(item.enter())
            for metric in GGEnergyMetric.allCases { item.count(metric, units: .max); item.count(metric) }
        }
        precondition(!many[16].enter())
        for i in 0..<80 { s.transition(surface: i % 2, thermal: 0) }
        precondition(s.stop(completion: {})); withExtendedLifetime(many) { drain() }
        let full = try report()
        precondition(full["registrationLoss"] as? Bool == true && full["receivedOwners"] as? Int == 16)
        precondition(unknown(full, "nativeOwnerSnapshots") && unknown(full, "sqliteTransactionBoundaries"))
        let fullOwners = full["owners"] as! [[String: Any]]
        precondition(fullOwners.allSatisfy { ($0["metrics"] as! [[String: Any]]).count == 39 })
        for field in ["badgeReset", "badgeCacheHitMiss", "liveBridge", "metricKit", "stateReporting", "physicalEnergy"] {
            precondition(unknown(full, field))
        }
        precondition(((full["ledger"] as! [String: Any])["segments"] as! [Any]).count == 32)
        precondition(((full["ledger"] as! [String: Any])["omitted"] as! NSNumber).intValue > 0)

        // One SQLite owner returned, one disappeared. Do not equate partial coverage with zero.
        precondition(s.begin(scenario: .list, mode: .counters, thermal: 0) && sqlite.enter())
        var missing: GGEnergyRuntimeOwner? = owner(.sqliteValueBox)
        precondition(missing!.enter()); missing = nil
        precondition(s.stop(completion: {})); withExtendedLifetime(sqlite) { drain() }
        let partial = try report()
        precondition(partial["expectedOwners"] as? Int == 2 && partial["receivedOwners"] as? Int == 1)
        precondition(unknown(partial, "nativeOwnerSnapshots") && unknown(partial, "sqliteTransactionBoundariesPartial"))
        precondition(!unknown(partial, "sqliteTransactionBoundaries"))
        precondition(ggEnergyEncodeSummary(String(repeating: "x", count: 256 * 1024 - 2))?.count == 256 * 1024)
        precondition(ggEnergyEncodeSummary(String(repeating: "x", count: 256 * 1024 - 1)) == nil)
        print("EN-03 report fixture PASS: SQLite samples, off/pause, missing owners, owner cap, schema, privacy markers, bounds")
    }
}
