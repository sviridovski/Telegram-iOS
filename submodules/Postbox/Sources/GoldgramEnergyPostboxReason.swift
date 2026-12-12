// Fixed, content-free transaction classification. Entry labels describe the API
// and requested QoS, not the actual foreground/background state of the app.
public enum GGEnergyPostboxReason: Int, CaseIterable {
    case ordinary, interactive, signal, interactiveSignal
    case viewsPrepare, viewsApply, reactionsPrepare, reactionsApply

    static func entry(signal: Bool, userInteractive: Bool) -> Self {
        switch (signal, userInteractive) {
        case (false, false): return .ordinary
        case (false, true): return .interactive
        case (true, false): return .signal
        case (true, true): return .interactiveSignal
        }
    }

    private var isSpecific: Bool {
        switch self {
        case .ordinary, .interactive, .signal, .interactiveSignal: return false
        case .viewsPrepare, .viewsApply, .reactionsPrepare, .reactionsApply: return true
        }
    }

    // First explicit known purpose wins. Generic or duplicate labels cannot
    // overwrite a known purpose; each transaction contributes exactly one reason.
    func resolved(with candidate: Self) -> Self {
        return !self.isSpecific && candidate.isSpecific ? candidate : self
    }
}
