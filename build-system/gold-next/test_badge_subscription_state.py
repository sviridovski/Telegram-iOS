"""EN15c: compile actual badge state and guard foreground/account wiring."""
from pathlib import Path
import tempfile
import subprocess

root = Path(__file__).resolve().parents[2]
src = (root / "submodules/TelegramUI/Sources/AppDelegate.swift").read_text()
model = src.split("// BEGIN GOLDGRAM_BADGE_SUBSCRIPTION_STATE\n", 1)[1].split("// END GOLDGRAM_BADGE_SUBSCRIPTION_STATE", 1)[0]
fixture = """
private func runFixture() {
    var state = GoldgramBadgeSubscriptionState()
    precondition(state.beginIfNeeded())
    precondition(state.reconciliationCount(actual: 9) == nil)
    let first = state.contextChanged()
    precondition(state.receive(42, generation: first))
    for _ in 0..<100 {
        precondition(!state.beginIfNeeded())
        precondition(state.reconciliationCount(actual: 42) == nil)
        precondition(state.reconciliationCount(actual: 0) == 42)
    }
    let second = state.contextChanged()
    precondition(state.reconciliationCount(actual: 42) == nil)
    precondition(!state.receive(42, generation: first))
    precondition(state.receive(7, generation: second))
    precondition(state.reconciliationCount(actual: 42) == 7)
    let logout = state.contextChanged()
    precondition(!state.receive(7, generation: second))
    precondition(state.receive(0, generation: logout))
    precondition(state.reconciliationCount(actual: 7) == 0)
    state.completed()
    precondition(!state.isRunning && state.reconciliationCount(actual: 7) == nil)
    precondition(state.beginIfNeeded())
    state.completed()
    precondition(state.beginIfNeeded())
    let restarted = state.contextChanged()
    precondition(!state.receive(0, generation: logout))
    precondition(state.receive(3, generation: restarted))
    precondition(state.reconciliationCount(actual: 0) == 3)
    print("EN15c badge subscription state PASS: 100 activations, context change, stale callbacks, logout, external badge mismatch, completion/restart")
}
runFixture()
"""
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "main.swift"
    path.write_text("import Foundation\n" + model + "\n" + fixture)
    exe = Path(tmp) / "badge"
    subprocess.run(["swiftc", "-O", "-swift-version", "5", "-warnings-as-errors", str(path), "-o", str(exe)], check=True)
    subprocess.run([str(exe)], check=True)

badge = src[src.index("private func resetBadge()"):src.index("func handleWillResignActive()")]
assert badge.count("self.badgeDisposable.set(") == 1
assert badge.index("beginIfNeeded()") < badge.index("self.badgeDisposable.set(")
assert "reconciliationCount(actual: UIApplication.shared.applicationIconBadgeNumber)" in badge
assert "context.applicationBadge" in badge and "counts = .single(0)" in badge
assert "contextChanged()" in badge and "generation: value.0" in badge
assert "self?.goldgramBadgeSubscriptionState.completed()" in badge
assert "UIApplication.shared.applicationIconBadgeNumber = Int(value.1)" in badge
assert badge.count("|> deliverOnMainQueue") == 2
assert src.count("self.resetBadge()") == 2
assert "self.context.set(self.sharedContextPromise.get()" in src
assert "self.clearNotificationsManager?.commitNow()" in src
print("EN15c badge integration guards PASS")
