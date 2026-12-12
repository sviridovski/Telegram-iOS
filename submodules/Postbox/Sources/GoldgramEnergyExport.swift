import Foundation
#if os(iOS)
// Only the explicitly requested report occupies this one temporary slot.
public enum GGEnergyExport {
    private static var slot: URL {
        FileManager.default.temporaryDirectory.appendingPathComponent("GoldgramEnergySummary-v1.json", isDirectory: false)
    }
    public static func clear() { try? FileManager.default.removeItem(at: slot) }
    public static func write(_ data: Data) -> URL? {
        precondition(Thread.isMainThread)
        guard data.count <= 256 * 1024 else { return nil }
        clear()
        do {
            try data.write(to: slot, options: [.atomic, .completeFileProtection])
            let attributes = try FileManager.default.attributesOfItem(atPath: slot.path)
            guard attributes[.protectionKey] as? FileProtectionType == .complete else { clear(); return nil }
            return slot
        } catch { clear(); return nil }
    }
}
#endif
