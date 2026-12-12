// A synchronous wrapper for existing SQLite boundary calls. No extra SQL.
enum GGEnergySQLiteOperation: CaseIterable {
    case beginDeferred, beginImmediate, commit, checkpointPassive

    func measure<Token>(start: (Self) -> Token, finish: (Token) -> Void,
                        failed: (Self, Bool) -> Void, execute: () -> Bool,
                        isLockContention: () -> Bool) -> Bool {
        let token = start(self)
        let result = execute()
        // Read the existing connection error before returning to the caller.
        if !result { failed(self, isLockContention()) }
        finish(token)
        return result
    }
}
