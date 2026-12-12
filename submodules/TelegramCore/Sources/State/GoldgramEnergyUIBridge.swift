import Postbox

// Keep UI components on their existing TelegramCore dependency, not a new
// direct Postbox dependency. Only fixed numerical observations cross modules.
public func goldgramEnergyCoreListTransaction(inserts: Int, updates: Int, deletes: Int) {
    GGEnergyUIProbe.listTransaction(inserts: inserts, updates: updates, deletes: deletes)
}

public func goldgramEnergyChatListFilterApply() {
    GGEnergyUIProbe.count(.chatListFilterApply)
}
