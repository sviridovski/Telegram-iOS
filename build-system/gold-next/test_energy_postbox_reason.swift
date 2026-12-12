@main struct EnergyPostboxReasonFixture {
    static func main() {
        let generic: [GGEnergyPostboxReason] = [.ordinary, .interactive, .signal, .interactiveSignal]
        let specific: [GGEnergyPostboxReason] = [.viewsPrepare, .viewsApply, .reactionsPrepare, .reactionsApply]
        precondition(GGEnergyPostboxReason.entry(signal: false, userInteractive: false) == .ordinary)
        precondition(GGEnergyPostboxReason.entry(signal: false, userInteractive: true) == .interactive)
        precondition(GGEnergyPostboxReason.entry(signal: true, userInteractive: false) == .signal)
        precondition(GGEnergyPostboxReason.entry(signal: true, userInteractive: true) == .interactiveSignal)
        var checks = 4
        for initial in GGEnergyPostboxReason.allCases {
            for candidate in GGEnergyPostboxReason.allCases {
                let expected = generic.contains(initial) && specific.contains(candidate) ? candidate : initial
                precondition(initial.resolved(with: candidate) == expected)
                checks += 1
            }
        }
        precondition(GGEnergyPostboxReason.allCases.map { $0.rawValue } == Array(0..<8))
        print("Postbox reason fixture PASS: \(checks) classification checks, stable enum order")
    }
}
