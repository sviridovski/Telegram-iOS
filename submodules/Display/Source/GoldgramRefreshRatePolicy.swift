import Foundation
import UIKit

// BEGIN GOLDGRAM_REFRESH_RATE_MODEL
public enum GoldgramRefreshRateDriver {
    case shared, list, coreList, animation, listAnimation

    public func bounds(nominal: Float, phone: Bool, limited: Bool) -> (minimum: Float, maximum: Float, preferred: Float)? {
        guard nominal > 61.0 else { return nil }
        let maximum = phone && limited ? min(60.0, nominal) : nominal
        let minimum: Float
        switch self {
        case .shared, .animation:
            minimum = 30.0
        case .list:
            minimum = phone ? 30.0 : min(60.0, maximum)
        case .coreList, .listAnimation:
            minimum = phone ? 30.0 : maximum
        }
        return (minimum, maximum, maximum)
    }
}
// END GOLDGRAM_REFRESH_RATE_MODEL

// One device-local setting. Only existing app-owned animation clocks are changed.
// UIKit's private scroll drivers, system settings and media cadence are not overridden.
public enum GoldgramRefreshRatePolicy {
    private static let key = "Goldgram.LimitRefreshRate.v1"
    private static let sharedLinks = NSHashTable<CADisplayLink>.weakObjects()
    private static let listLinks = NSHashTable<CADisplayLink>.weakObjects()
    private static let coreLinks = NSHashTable<CADisplayLink>.weakObjects()

    public static var isLimited: Bool {
        let defaults = UserDefaults.standard
        return defaults.object(forKey: key) == nil ? true : defaults.bool(forKey: key)
    }

    public static var effectiveMaximum: Float {
        let nominal = Float(UIScreen.main.maximumFramesPerSecond)
        return UIDevice.current.userInterfaceIdiom == .phone && isLimited ? min(60.0, nominal) : nominal
    }

    @available(iOS 15.0, *)
    public static func range(for driver: GoldgramRefreshRateDriver) -> CAFrameRateRange? {
        guard let bounds = driver.bounds(nominal: Float(UIScreen.main.maximumFramesPerSecond),
                                         phone: UIDevice.current.userInterfaceIdiom == .phone,
                                         limited: isLimited) else { return nil }
        return CAFrameRateRange(minimum: bounds.minimum, maximum: bounds.maximum, preferred: bounds.preferred)
    }

    @available(iOS 15.0, *)
    private static func apply(_ link: CADisplayLink, driver: GoldgramRefreshRateDriver) {
        if let range = range(for: driver), link.preferredFrameRateRange != range {
            link.preferredFrameRateRange = range
        }
    }

    // Main-thread UI lifecycle; weak tables do not keep a paused or invalidated link alive.
    @available(iOS 15.0, *)
    public static func register(_ link: CADisplayLink, driver: GoldgramRefreshRateDriver) {
        guard Thread.isMainThread else { return }
        switch driver {
        case .shared: sharedLinks.add(link)
        case .list: listLinks.add(link)
        case .coreList: coreLinks.add(link)
        case .animation, .listAnimation: return
        }
        apply(link, driver: driver)
    }

    public static func setLimited(_ value: Bool) {
        guard Thread.isMainThread, isLimited != value else { return }
        UserDefaults.standard.set(value, forKey: key)
        if #available(iOS 15.0, *) {
            for link in sharedLinks.allObjects { apply(link, driver: .shared) }
            for link in listLinks.allObjects { apply(link, driver: .list) }
            for link in coreLinks.allObjects { apply(link, driver: .coreList) }
        }
    }
}
