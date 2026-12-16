"""M16c: ensure the effective-policy and final-dismissal wiring stays narrow."""
import pathlib

root = pathlib.Path(__file__).resolve().parents[2]
def read(path):
    return (root / path).read_text()

shared = read("submodules/TelegramUI/Sources/SharedAccountContext.swift")
contract = read("submodules/AccountContext/Sources/AccountContext.swift")
chat = read("submodules/ChatListUI/Sources/ChatListControllerNode.swift")
author = read("submodules/ChatListUI/Sources/GoldgramAuthorSearch.swift")
assert contract.count("var goldgramEffectiveHistoryPreload: Signal<Bool, NoError>") == 2
assert "ValuePromise<Bool>(false, ignoreRepeated: true)" in shared
assert shared.count("self.goldgramEffectiveHistoryPreloadValue.set(self.energyUsageSettings.autodownloadInBackground)") == 2
assert "return self.goldgramEffectiveHistoryPreloadValue.get()" in shared
assert "if automaticEnergyUsageShouldBeOnNow(settings: next)" in shared
assert "automaticEnergyUsageShouldBeOn(settings: next)" in shared
assert "if self.controlsHistoryPreload, case .chatList(groupId: .root) = self.location {" in chat
assert "context.sharedContext.enablePreloads.get(),\n                itemNode.listNode.preloadItems.get(),\n                context.sharedContext.goldgramEffectiveHistoryPreload" in chat
assert "if !enablePreloads || !enablePreload" in chat
assert "return Set(preloadItems)" in chat
part = author[author.index("private final class GoldgramAuthorSearchScreen:"):author.index("// #255: runtime-only")]
assert "if !handingOff && (isMovingFromParent || isBeingDismissed || navigationController?.isBeingDismissed == true) {\n            cancelSearch()" in part
assert "handingOff = true" in part and "requestGeneration += 1" in part
assert "for task in running.values { task.dispose() }" in part
print("M16c preload and final author dismissal source guards PASS")
