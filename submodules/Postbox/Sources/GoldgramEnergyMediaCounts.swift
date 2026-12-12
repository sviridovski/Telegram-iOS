// Pure count normalization; no media content, path, offset or identifier crosses it.
struct GGEnergyMediaWriteCounts {
    let requested: UInt64
    let accepted: UInt64
    let failed: UInt64
    init?(requested: Int, succeeded: Bool) {
        guard requested >= 0 else { return nil }
        self.requested = UInt64(requested)
        self.accepted = succeeded ? UInt64(requested) : 0
        self.failed = succeeded ? 0 : 1
    }
}

struct GGEnergyExtendedMediaCounts {
    let candidates: UInt64
    let suppressed: UInt64
    init?(candidates: Int, admitted: Int) {
        guard admitted >= 0, candidates >= admitted else { return nil }
        self.candidates = UInt64(candidates)
        self.suppressed = UInt64(candidates - admitted)
    }
}
