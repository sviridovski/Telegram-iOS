import Foundation

// Encode only the caller's fixed report schema. Compact JSON keeps the maximum
// owner/metric payload within the explicit export limit without dropping rows.
func ggEnergyEncodeSummary<T: Encodable>(_ value: T) -> Data? {
    let encoder = JSONEncoder()
    encoder.outputFormatting = [.sortedKeys]
    guard let bytes = try? encoder.encode(value), bytes.count <= 256 * 1024 else { return nil }
    return bytes
}
