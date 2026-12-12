import Foundation
import Postbox

// Keep UI components on their existing TelegramCore dependency, not a new
// direct Postbox dependency. Only fixed numerical observations cross modules.
public func goldgramEnergyCoreListTransaction(inserts: Int, updates: Int, deletes: Int) {
    GGEnergyUIProbe.listTransaction(inserts: inserts, updates: updates, deletes: deletes)
}

public func goldgramEnergyChatListFilterApply() {
    GGEnergyUIProbe.count(.chatListFilterApply)
}

// The settings UI only needs local diagnostics commands and a bounded report.
// Keep Postbox types and direct imports inside TelegramCore.
#if os(iOS) && canImport(Synchronization)
@available(iOS 18.0, *)
public enum GoldgramEnergyMonitor {
    public enum Scenario: Int { case list, channel, thread, text, media, search, background }
    public enum Mode: Int { case baseline, counters, sampled }
    public enum State { case idle, running, paused, collecting, ready }

    public static var state: State {
        switch GGEnergySession.shared.state {
        case .idle: return .idle
        case .running: return .running
        case .paused: return .paused
        case .collecting: return .collecting
        case .ready: return .ready
        }
    }
    public static var summary: Data? { GGEnergySession.shared.summary }
    public static func begin(scenario: Scenario, mode: Mode, thermal: Int) -> Bool {
        guard let nativeScenario = GGEnergyScenario(rawValue: scenario.rawValue),
              let nativeMode = GGEnergySessionMode(rawValue: mode.rawValue) else { return false }
        return GGEnergySession.shared.begin(scenario: nativeScenario, mode: nativeMode, thermal: thermal)
    }
    public static func pause() { GGEnergySession.shared.pause() }
    public static func resume(thermal: Int) { GGEnergySession.shared.resume(thermal: thermal) }
    public static func thermalChanged(_ thermal: Int) { GGEnergySession.shared.thermalChanged(thermal) }
    public static func stop(completion: @escaping () -> Void) -> Bool { GGEnergySession.shared.stop(completion: completion) }
    public static func finishPartial() -> Bool { GGEnergySession.shared.finishPartial() }
    public static func discard() -> Bool { GGEnergySession.shared.discard() }
    public static func panelAppeared(_ owner: AnyObject) { GGEnergyUIProbe.appeared(owner, surface: .other) }
    public static func panelDisappeared(_ owner: AnyObject) { GGEnergyUIProbe.disappeared(owner) }
    public static func export(_ data: Data) -> URL? { GGEnergyExport.write(data) }
    public static func clearExport() { GGEnergyExport.clear() }
}
#endif
