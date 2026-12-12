@main struct EnergyMediaCountsFixture {
    static func main() {
        var checks = 0
        for size in [0, 1, 4096, Int.max] {
            for ok in [false, true] {
                let result = GGEnergyMediaWriteCounts(requested: size, succeeded: ok)!
                precondition(result.requested == UInt64(size))
                precondition(result.accepted == (ok ? UInt64(size) : 0))
                precondition(result.failed == (ok ? 0 : 1))
                checks += 1
            }
        }
        precondition(GGEnergyMediaWriteCounts(requested: -1, succeeded: true) == nil)
        checks += 1
        for candidates in 0...16 {
            for admitted in 0...candidates {
                let result = GGEnergyExtendedMediaCounts(candidates: candidates, admitted: admitted)!
                precondition(result.candidates == UInt64(candidates))
                precondition(result.suppressed == UInt64(candidates - admitted))
                checks += 1
            }
        }
        precondition(GGEnergyExtendedMediaCounts(candidates: 0, admitted: 1) == nil)
        precondition(GGEnergyExtendedMediaCounts(candidates: 2, admitted: -1) == nil)
        precondition(GGEnergyExtendedMediaCounts(candidates: -1, admitted: 0) == nil)
        checks += 3
        print("Media counts fixture PASS: \(checks) cases")
    }
}
