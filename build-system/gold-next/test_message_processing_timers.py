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
