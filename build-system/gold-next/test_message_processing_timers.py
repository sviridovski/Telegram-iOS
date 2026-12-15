"""Compile the actual two managers against deterministic virtual main queue/timers."""
from pathlib import Path
import tempfile
import subprocess
root = Path(__file__).resolve().parents[2]
src = (root / "submodules/TelegramUI/Sources/ChatMessageThrottledProcessingManager.swift").read_text()
src = "\n".join(line for line in src.splitlines() if not line.startswith("import "))
stub = """
import Foundation
typealias EngineMessageAndThreadId = Int
var now: Double = 0
func CFAbsoluteTimeGetCurrent() -> Double { now }
final class Queue {
    static func mainQueue() -> Queue { Queue() }
    func async(_ f: () -> Void) { f() }
}
enum SwiftSignalKit {
    final class Timer {
        static var all: [Timer] = []
        let timeout: Double
        let repeats: Bool
        let completion: (Timer) -> Void
        var valid = false
        init(timeout: Double, repeat: Bool, completion: @escaping () -> Void, queue: Queue) {
            self.timeout = timeout; self.repeats = `repeat`; self.completion = { _ in completion() }
        }
        init(timeout: Double, repeat: Bool, completion: @escaping (Timer) -> Void, queue: Queue) {
            self.timeout = timeout; self.repeats = `repeat`; self.completion = completion
        }
        func start() { valid = true; Self.all.append(self) }
        func invalidate() { valid = false }
        func fire() { if valid { completion(self); if !repeats { invalidate() } } }
        func lateFire() { completion(self) }
    }
}
"""
fixture = """
typealias T = SwiftSignalKit.Timer
var calls: [Set<Int>] = []
let batch = ChatMessageThrottledProcessingManager(submitInterval: 4)
batch.process = { calls.append($0) }
batch.add([])
precondition(T.all.isEmpty)
batch.add([1, 1]); batch.add([2])
precondition(T.all.count == 1)
let old = T.all[0]; old.fire()
precondition(calls == [Set([1,2])])
for _ in 0..<100 { batch.add([1,2]); batch.add([]) }
precondition(T.all.count == 1)
now = 4
batch.add([1])
precondition(T.all.count == 2)
old.lateFire()
precondition(calls.count == 1)
T.all[1].fire()
precondition(calls == [Set([1,2]), Set([1])])
let before = T.all.count
let visible = ChatMessageVisibleThrottledProcessingManager()
var visibleCalls: [Set<Int>] = []
visible.process = { visibleCalls.append($0) }
visible.update([])
precondition(T.all.count == before)
visible.update([3])
precondition(T.all.count == before + 1 && visibleCalls == [Set([3])])
let first = T.all.last!
visible.update([3]); precondition(visibleCalls.count == 1)
visible.update([4]); precondition(T.all.count == before + 1)
first.fire(); precondition(visibleCalls == [Set([3]), Set([4]), Set([4])])
visible.update([]); precondition(!first.valid)
for _ in 0..<100 { first.lateFire(); visible.update([]) }
precondition(visibleCalls.count == 3 && T.all.count == before + 1)
visible.update([5]); let next = T.all.last!
precondition(next !== first && next.valid && visibleCalls.last == Set([5]))
first.lateFire(); precondition(visibleCalls.count == 4)
next.fire(); precondition(visibleCalls.count == 5)
visible.update([]); precondition(!next.valid)
print("EN09a actual managers virtual timer fixture PASS")
let baseCount = T.all.count
let owner = ChatMessageVisibleThrottledProcessingManager()
var ownerCalls: [Set<Int>] = []
owner.process = { ownerCalls.append($0) }
owner.update([10]); let activeTimer = T.all.last!
precondition(T.all.count == baseCount + 1 && ownerCalls == [Set([10])])
owner.setSuspended(true)
precondition(!activeTimer.valid)
for _ in 0..<100 {
    owner.setSuspended(true); owner.update([11]); activeTimer.lateFire()
}
precondition(T.all.count == baseCount + 1 && ownerCalls == [Set([10])])
owner.update([12]); owner.setSuspended(false)
let resumedTimer = T.all.last!
precondition(resumedTimer !== activeTimer && resumedTimer.valid)
precondition(ownerCalls == [Set([10]), Set([12])])
owner.setSuspended(false); owner.update([12]); activeTimer.lateFire()
precondition(ownerCalls.count == 2 && T.all.count == baseCount + 2)
resumedTimer.fire()
precondition(ownerCalls.last == Set([12]) && ownerCalls.count == 3)
owner.setSuspended(true); owner.update([]); owner.setSuspended(false)
precondition(!resumedTimer.valid && ownerCalls.count == 3 && T.all.count == baseCount + 2)
owner.update([13]); let thirdTimer = T.all.last!
precondition(thirdTimer.valid && ownerCalls.last == Set([13]))
owner.setSuspended(true); owner.setSuspended(false)
precondition(!thirdTimer.valid && ownerCalls.count == 5 && ownerCalls.last == Set([13]))
owner.update([])
print("EN09b actual manager pause/catch-up fixture PASS")
"""
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "main.swift"
    path.write_text(stub + "\n" + src + "\n" + fixture)
    exe = Path(tmp) / "timers"
    subprocess.run(["swiftc", "-O", "-swift-version", "5", "-warnings-as-errors", str(path), "-o", str(exe)], check=True)
    subprocess.run([str(exe)], check=True)
node = (root / "submodules/TelegramUI/Sources/ChatHistoryListNode.swift").read_text()
app = (root / "submodules/TelegramUI/Sources/AppDelegate.swift").read_text()
assert "if !messageIdsWithInactiveExtendedMedia.isEmpty" not in node
assert "self.extendedMediaProcessingManager.update(Set(messageIdsWithInactiveExtendedMedia.map" in node
assert "GGEnergyUIProbe.count(.displayedRangeEmpty)\n            self.extendedMediaProcessingManager.update([])" in node
assert "if UIApplication.shared.applicationState == .background {\n                    for (_, context, _) in activeAccounts.accounts {\n                        context.account.postbox.clearCaches()" in app
assert "self.goldgramMinimizedWork.set(nil)" in app
print("EN09a/EN15a integration guards PASS")

# Verify the actual owner admission helper separately, without UIKit.
model = node.split("// BEGIN GOLDGRAM_PREVIEW_ADMISSION_GATE\n", 1)[1].split("// END GOLDGRAM_PREVIEW_ADMISSION_GATE", 1)[0].replace("private struct", "struct", 1)
admission_fixture = """
var gate = GoldgramPreviewAdmissionGate()
precondition(gate.update(attached: false) == nil)
precondition(gate.update(attached: true) == nil)
precondition(gate.update(attached: false) == true)
for _ in 0..<100 { precondition(gate.update(attached: false) == nil) }
precondition(gate.update(attached: false, foreground: false) == nil)
precondition(gate.update(attached: true) == nil)
precondition(gate.update(attached: true, foreground: true) == false)
precondition(gate.update(attached: true, foreground: false) == true)
precondition(gate.update(attached: false) == nil)
precondition(gate.update(attached: false, foreground: true) == nil)
precondition(gate.update(attached: true) == false)
precondition(gate.update(attached: true) == nil)
var preloading = GoldgramPreviewAdmissionGate()
precondition(preloading.update(attached: false, foreground: false) == true)
precondition(preloading.update(attached: false, foreground: true) == false)
print("EN09b preview owner admission fixture PASS")
"""
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "main.swift"
    path.write_text(model + "\n" + admission_fixture)
    exe = Path(tmp) / "preview-gate"
    subprocess.run(["swiftc", "-O", "-swift-version", "5", "-warnings-as-errors", str(path), "-o", str(exe)], check=True)
    subprocess.run([str(exe)], check=True)
assert "guard self.rotated else { return }" in node
assert "self.extendedMediaProcessingManager.setSuspended(suspended)" in node
assert "super.didEnterHierarchy()" in node and "super.didExitHierarchy()" in node
assert "self.goldgramUpdatePreviewAdmission(attached: false)" in node
assert "self.goldgramUpdatePreviewAdmission(attached: attached, foreground: value)" in node
assert "strongSelf.goldgramUpdatePreviewAdmission(attached: attached)" in node
print("EN09b preview lifecycle source guards PASS")
