import Foundation

// Exact comparison of the normalized, existing reply fields, not of message
// identity, snapshot contents or archive obligations. Used only when enabled.
public struct GGEnergyReplyFields<Peer: Equatable>: Equatable {
    public let count: Int32
    public let latestUsers: [Peer]
    public let commentsPeerId: Peer?
    public let maxMessageId: Int32?
    public let maxReadMessageId: Int32?
    public init(count: Int32, latestUsers: [Peer], commentsPeerId: Peer?, maxMessageId: Int32?, maxReadMessageId: Int32?) {
        self.count = count; self.latestUsers = latestUsers; self.commentsPeerId = commentsPeerId
        self.maxMessageId = maxMessageId; self.maxReadMessageId = maxReadMessageId
    }
}

// Storage belongs to the existing AccountViewTracker serial queue. No per-event
// dispatch, registry lock after registration, or dependency on TelegramCore.
public enum GGEnergyViewProbe {
    public static func recordExtendedMedia(_ storage: inout AnyObject?, candidates: Int, admitted: Int,
                                           enqueue: @escaping (@escaping () -> Void) -> Void) {
        #if canImport(Synchronization)
        if #available(iOS 18.0, macOS 15.0, *) {
            let coordinator = GGEnergyRuntime.coordinator
            guard coordinator.generation != 0,
                  let counts = GGEnergyExtendedMediaCounts(candidates: candidates, admitted: admitted) else { return }
            let owner: GGEnergyRuntimeOwner
            if let existing = storage as? GGEnergyRuntimeOwner { owner = existing }
            else {
                owner = GGEnergyRuntimeOwner(coordinator: coordinator, kind: .accountViewTracker, enqueue: enqueue)
                storage = owner
            }
            guard owner.enter() else { return }
            owner.count(.extendedMediaScans)
            owner.count(.extendedMediaCandidate, units: counts.candidates)
            owner.count(.extendedMediaSuppressed, units: counts.suppressed)
        }
        #endif
    }

    public static func record(_ storage: inout AnyObject?, reactions: Bool, candidates: Int, admitted: Int,
                              enqueue: @escaping (@escaping () -> Void) -> Void) {
        #if canImport(Synchronization)
        if #available(iOS 18.0, macOS 15.0, *) {
            let coordinator = GGEnergyRuntime.coordinator
            guard coordinator.generation != 0, candidates >= admitted, admitted >= 0 else { return }
            let owner: GGEnergyRuntimeOwner
            if let existing = storage as? GGEnergyRuntimeOwner { owner = existing }
            else {
                owner = GGEnergyRuntimeOwner(coordinator: coordinator, kind: .accountViewTracker, enqueue: enqueue)
                storage = owner
            }
            guard owner.enter() else { return }
            owner.count(reactions ? .reactionsCandidate : .viewsCandidate, units: UInt64(candidates))
            owner.count(reactions ? .reactionsSuppressed : .viewsSuppressed, units: UInt64(candidates - admitted))
        }
        #endif
    }
}
