import Foundation
#if canImport(Darwin)
import Darwin
#elseif canImport(Glibc)
import Glibc
#endif
#if canImport(Synchronization)

// A fixed v1 whitelist; identical ordering to GoldgramEnergyWriterMetric.
struct GGEnergyWriterSnapshot: Encodable {
    struct Metric: Encodable { let name: String; let total: UInt64 }
    let metrics: [Metric]
    let overflow: Bool
    static let names = ["beginOK", "beginFailed", "commitOK", "commitFailed", "rollbackOK", "rollbackFailed", "busy", "locked", "interrupted",
        "event0Attempt", "event1Attempt", "event2Attempt", "knownAttempt", "expiredAttempt", "duplicateEditAttempt", "revisionInsertedAttempt",
        "committed0", "committed1", "committed2", "groupAttempt", "groupItems", "groupCommitted", "groupRetry", "groupDeferred", "groupUncertain",
        "singleAttempt", "nativeRetry", "fenceOK", "fenceFailed", "pendingQueued", "eligibleQueued", "unresolvedAttempt"]
    init?(values: [UInt64], overflow: Int32) {
        guard values.count == Self.names.count, overflow == 0 || overflow == 1 else { return nil }
        metrics = zip(Self.names, values).map { Metric(name: $0.0, total: $0.1) }
        self.overflow = overflow == 1
    }
}
protocol GGEnergyWriterSource: AnyObject {
    func configure(_ generation: UInt64, active: Bool) -> Bool
    func snapshot(_ generation: UInt64, reply: @escaping (GGEnergyWriterSnapshot?) -> Void) -> Bool
    func cancel(_ generation: UInt64)
}
private typealias WriterReply = @convention(c) (UInt64, UnsafePointer<UInt64>?, Int32, Int32) -> Void
private typealias WriterConfigure = @convention(c) (UInt64, Int32) -> Int32
private typealias WriterSnapshot = @convention(c) (UInt64, WriterReply?) -> Int32

// Only the main thread touches pending. C callback copies the borrowed buffer
// before returning to Mx, then dispatches one bounded numeric result to main.
private final class GGEnergyWriterBridge: GGEnergyWriterSource {
    private static var pending: (UInt64, (GGEnergyWriterSnapshot?) -> Void)?
    private let configureFn: WriterConfigure
    private let snapshotFn: WriterSnapshot
    init(configure: WriterConfigure, snapshot: WriterSnapshot) {
        configureFn = configure; snapshotFn = snapshot
    }
    func configure(_ generation: UInt64, active: Bool) -> Bool {
        precondition(Thread.isMainThread)
        return configureFn(generation, active ? 1 : 0) == 1
    }
    func snapshot(_ generation: UInt64, reply: @escaping (GGEnergyWriterSnapshot?) -> Void) -> Bool {
        precondition(Thread.isMainThread)
        guard Self.pending == nil else { return false }
        Self.pending = (generation, reply)
        let accepted = snapshotFn(generation, { g, raw, count, overflow in
            let result: GGEnergyWriterSnapshot?
            if let raw, count == 32, overflow == 0 || overflow == 1 {
                result = GGEnergyWriterSnapshot(values: Array(UnsafeBufferPointer(start: raw, count: 32)), overflow: overflow)
            } else { result = nil }
            DispatchQueue.main.async { GGEnergyWriterBridge.deliver(g, result) }
        }) == 1
        if !accepted { cancel(generation) }
        return accepted
    }
    private static func deliver(_ generation: UInt64, _ value: GGEnergyWriterSnapshot?) {
        guard let (g, callback) = pending, g == generation else { return }
        pending = nil; callback(value)
    }
    func cancel(_ generation: UInt64) {
        precondition(Thread.isMainThread)
        if Self.pending?.0 == generation { Self.pending = nil }
    }
}
#if canImport(Darwin) || canImport(Glibc)
// Resolve both symbols from one handle; never load a missing library.
private func ggEnergyWriterFromHandle(_ handle: UnsafeMutableRawPointer) -> GGEnergyWriterSource? {
    defer { dlclose(handle) }
    guard let configure = dlsym(handle, "goldgram_energy_writer_configure_v1"),
          let snapshot = dlsym(handle, "goldgram_energy_writer_snapshot_v1") else { return nil }
    return GGEnergyWriterBridge(configure: unsafeBitCast(configure, to: WriterConfigure.self),
                                snapshot: unsafeBitCast(snapshot, to: WriterSnapshot.self))
}
func ggEnergyResolveResidentWriter(_ path: String?) -> GGEnergyWriterSource? {
    precondition(Thread.isMainThread)
    if let handle = dlopen(nil, RTLD_NOW), let source = ggEnergyWriterFromHandle(handle) { return source }
    // The host's packaged Mx is a permanent load-command dependency. NOLOAD
    // only looks up a resident image, even if its symbols are not global.
    if let path, let handle = dlopen(path, RTLD_NOW | RTLD_NOLOAD | RTLD_LOCAL) {
        return ggEnergyWriterFromHandle(handle)
    }
    return nil
}
#endif

func ggEnergyResolveWriter() -> GGEnergyWriterSource? {
    precondition(Thread.isMainThread)
    #if canImport(Darwin) || canImport(Glibc)
    return ggEnergyResolveResidentWriter(Bundle.main.privateFrameworksURL?.appendingPathComponent("Mx.dylib").path)
    #else
    return nil
    #endif
}
#endif
