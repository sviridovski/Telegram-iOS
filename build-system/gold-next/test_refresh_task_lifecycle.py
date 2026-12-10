#!/usr/bin/env python3
"""Execute AppDelegate's actual refresh completion closure with Swift test doubles."""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile


root = Path(__file__).resolve().parents[2]
source = (root / "submodules/TelegramUI/Sources/AppDelegate.swift").read_text()
refresh = source.split("private func goldgramRunRefresh(", 1)[1]
completion = refresh.split("        let complete: (String, Bool) -> Void", 1)[1].split(
    "        self.goldgramRefreshFinish = complete", 1
)[0]
completion = "        let complete: (String, Bool) -> Void" + completion

assert "[weak self, task] reason, success in" in completion
assert "task?.setTaskCompleted" not in completion
system_finish = completion.split("let finishSystemTask =", 1)[1].split(
    'if finished && reason == "ios_expiration"', 1
)[0]
assert system_finish.index("task.expirationHandler = nil") < system_finish.index(
    "task.setTaskCompleted(success: success)"
)
assert "self.goldgramRefreshActiveToken == token" in system_finish
assert completion.count("self.goldgramRefreshActive = false") == 1
assert "guard !finished, self.goldgramRefreshActiveToken == token" in refresh
assert "if !finished && self.goldgramRefreshActiveToken == token" in refresh

fixtures = r'''
import Foundation

final class Task {
    var expirationHandler: (() -> Void)?
    var results: [Bool] = []
    func setTaskCompleted(success: Bool) { results.append(success) }
}
final class Work {
    func set(_ value: Any?) {}
}
final class Lease {
    private var release: (() -> Void)?
    init(_ release: @escaping () -> Void) { self.release = release }
    func dispose() {
        let release = self.release
        self.release = nil
        release?()
    }
}
final class SharedWakeupManager {
    var synchronous = false
    var pending: [() -> Void] = []
    func onRefreshLeaseRelease(token: String, completion: @escaping () -> Void) -> Bool {
        pending.append(completion)
        return true
    }
    func release() { if synchronous { drain() } }
    func drain() {
        let callbacks = pending
        pending.removeAll()
        for callback in callbacks { callback() }
    }
}
enum GoldgramProcessJournal { static func record(_ text: String) {} }
enum GoldgramBackgroundRefreshTrace {
    static func finish(_ token: String, reason: String) {}
    static func leaseReleased(_ token: String) {}
}
final class UserDefaults {
    static let standard = UserDefaults()
    func set(_ value: Double, forKey: String) {}
}
final class Owner {
    var goldgramRefreshActive = true
    var goldgramRefreshActiveToken: String? = "old"
    var goldgramRefreshActiveSince: Date? = Date()
    var goldgramRefreshFinish: ((String, Bool) -> Void)?
    let goldgramRefreshWork = Work()
    var goldgramRefreshLease: Lease?
    let manager = SharedWakeupManager()

    func install(_ task: Task, hasLease: Bool = true) {
        let token = "old"
        weak var leaseManager: SharedWakeupManager? = self.manager
        var finished = false
        var systemTaskCompleted = false
        if hasLease { goldgramRefreshLease = Lease { [manager] in manager.release() } }
        /* ACTUAL_COMPLETION */
        self.goldgramRefreshFinish = complete
        task.expirationHandler = { complete("ios_expiration", false) }
    }
}
func expect(_ condition: @autoclosure () -> Bool, _ message: String) {
    precondition(condition(), message)
}

// The task stays active while Postbox/archive drain. A repeated completion is harmless.
do {
    let owner = Owner(), task = Task()
    owner.install(task)
    owner.goldgramRefreshFinish?("completed", true)
    expect(owner.goldgramRefreshActive, "Drain lost refresh ownership")
    expect(task.results.isEmpty, "Task completed before drain")
    owner.goldgramRefreshFinish?("goldgram_deadline", false)
    owner.manager.drain()
    expect(task.results == [true], "Deferred completion must run exactly once")
    expect(!owner.goldgramRefreshActive, "Drained task still active")
    expect(task.expirationHandler == nil, "Expiration cycle retained")
}
// Another execution window can finish the handoff synchronously from lease.dispose().
do {
    let owner = Owner(), task = Task()
    owner.manager.synchronous = true
    owner.install(task)
    owner.goldgramRefreshFinish?("completed", true)
    expect(task.results == [true], "Inline completion lost")
    expect(owner.goldgramRefreshFinish == nil, "Inline completion retained")
}
// Expiration wins over a pending successful drain and late callbacks cannot affect a new token.
do {
    let owner = Owner(), task = Task()
    owner.install(task)
    let oldCompletion = owner.goldgramRefreshFinish!
    oldCompletion("completed", true)
    task.expirationHandler?()
    expect(task.results == [false], "Expiration failed to complete task")
    owner.goldgramRefreshActive = true
    owner.goldgramRefreshActiveToken = "new"
    oldCompletion("goldgram_deadline", false)
    owner.manager.drain()
    expect(task.results == [false], "Task completed twice")
    expect(owner.goldgramRefreshActiveToken == "new", "Old callback cleared new token")
    expect(owner.goldgramRefreshActive, "Old callback cleared new task")
}
// No-account and owner-deallocation paths still complete the actual system task.
do {
    let owner = Owner(), task = Task()
    owner.install(task, hasLease: false)
    owner.goldgramRefreshFinish?("no_account", false)
    expect(task.results == [false], "No-account task leaked")
}
do {
    var owner: Owner? = Owner()
    let task = Task()
    owner!.install(task)
    owner = nil
    task.expirationHandler?()
    expect(task.results == [false], "Owner-deallocation task leaked")
}
// Dropping the launch-handler argument must not deallocate the task during its drain.
do {
    let owner = Owner()
    var task: Task? = Task()
    weak var weakTask: Task? = task
    owner.install(task!)
    task = nil
    expect(weakTask != nil, "System task was only weakly retained")
    owner.goldgramRefreshFinish?("goldgram_deadline", false)
    expect(weakTask != nil, "Task released before drain completed")
    owner.manager.drain()
    expect(weakTask == nil, "Completed task retained in a cycle")
}
print("Refresh task lifecycle: six Swift scenarios passed")
'''

parser = argparse.ArgumentParser()
parser.add_argument("--require-swift", action="store_true")
args = parser.parse_args()
swift = shutil.which("swift")
if swift is None:
    if args.require_swift:
        raise SystemExit("Swift is required for refresh lifecycle tests")
    print("Refresh source checks passed; Swift execution unavailable on this host")
else:
    with tempfile.TemporaryDirectory() as directory:
        harness = Path(directory) / "RefreshLifecycle.swift"
        harness.write_text(fixtures.replace("/* ACTUAL_COMPLETION */", completion))
        subprocess.run([swift, "-swift-version", "5", str(harness)], check=True, timeout=60)


# App foreground startup UI: optional reminders only, mandatory update unchanged.
update_ui = (root / "submodules/TelegramUpdateUI/Sources/UpdateInfoController.swift").read_text()
app_context = (root / "submodules/TelegramUI/Sources/ApplicationContext.swift").read_text()
update_core = (root / "submodules/TelegramCore/Sources/State/AppUpdate.swift").read_text()
update_policy = update_ui.split("// BEGIN GOLDGRAM_OPTIONAL_UPDATE_REMINDER_V1\n", 1)[1].split("// END GOLDGRAM_OPTIONAL_UPDATE_REMINDER_V1", 1)[0]
assert 'guard !blocking else { return true }' in update_policy
assert 'guard !info.blocking, !info.version.isEmpty' in update_ui
assert 'appUpdateInfo.blocking ? nil : ItemListNavigationButton' in update_ui
assert 'goldgramRememberSkippedUpdate(appUpdateInfo)' in update_ui
assert 'if let appUpdateInfo = appUpdateInfo, goldgramShouldPresentAppUpdate(appUpdateInfo)' in app_context
assert 'self.blocking = (flags & (1 << 0)) != 0' in update_core
assert 'Api.functions.help.getAppUpdate(source: "")' in update_core
if swift is not None:
    with tempfile.TemporaryDirectory() as directory:
        harness = Path(directory) / "OptionalUpdateReminder.swift"
        harness.write_text("import Foundation\n" + update_policy.replace("private enum GoldgramOptionalUpdateReminder", "enum GoldgramOptionalUpdateReminder", 1) + r'''
let now: TimeInterval = 1_800_000_000
let saved: [String: Any] = ["version": "13.5", "installed": "13.2", "dismissedAt": now]
func show(_ blocking: Bool = false, _ version: String = "13.5", _ installed: String = "13.2", _ time: TimeInterval = now, _ record: [String: Any]? = saved) -> Bool {
    GoldgramOptionalUpdateReminder.shouldPresent(blocking: blocking, version: version, installed: installed, now: time, saved: record)
}
precondition(show(false, "13.5", "13.2", now, nil))
precondition(!show())
precondition(!show(false, "13.5", "13.2", now + 604799))
precondition(show(false, "13.5", "13.2", now + 604800))
precondition(show(true))
precondition(show(true, "13.5", "13.2", now + 1))
precondition(show(false, "13.6"))
precondition(show(false, "13.5", "13.3"))
precondition(show(false, "13.5", "13.2", now - 1))
precondition(show(false, "13.5", "13.2", now, ["version": "13.5"]))
precondition(show(false, "13.5", "13.2", now, ["version": "13.5", "installed": "13.2", "dismissedAt": Double.nan]))
precondition(show(false, "13.5", ""))
precondition(show(false, "", "13.2"))
precondition(show(false, "13.5", "13.2", Double.infinity))
print("Goldgram optional update reminder: 14 checks passed")
''')
        subprocess.run([swift, "-swift-version", "5", str(harness)], check=True, timeout=60)


# Background Lifecycle Optimization 1.0a: exercise the exact host deadline methods
# with deterministic clock and timer doubles, including an already queued stale callback.
wakeup = (root / "submodules/TelegramUI/Sources/SharedWakeupManager.swift").read_text()
deadline_methods = "    private func clearBackgroundTimeExtensionDeadline()" + wakeup.split(
    "    private func clearBackgroundTimeExtensionDeadline()", 1
)[1].split("    func replaceCurrentExtensionWithExternalTime", 1)[0].rstrip()
foreground_block = wakeup.split("            if value {", 1)[1].split("            strongSelf.updateBackgroundProcessingTaskStateFromPendingMediaUploads()", 1)[0]
assert "strongSelf.clearBackgroundTimeExtensionDeadline()" in foreground_block
assert "if wasActive { self.clearBackgroundTimeExtensionDeadline() }" in wakeup
assert 'if name == "background-wakeup" { self.clearBackgroundTimeExtensionDeadline() }' in wakeup
assert wakeup.count("self.allowBackgroundTimeExtensionDeadline = nil") == 1
assert "min(30.0, max(0.0, self.backgroundTimeRemaining() - 5.0))" in wakeup
assert "strongSelf.allowBackgroundTimeExtension(timeout: 20.0, extendNow: true)" in wakeup
assert "goldgramSetArchiveAdmission(false, immediately: true)" in wakeup
assert "goldgramArchiveBarrier {" in wakeup
if swift is not None:
    with tempfile.TemporaryDirectory() as directory:
        harness = Path(directory) / "BackgroundDeadline.swift"
        harness.write_text(r'''
import Foundation
var testNow: Double = 100
func CFAbsoluteTimeGetCurrent() -> Double { testNow }
enum SwiftSignalKit {
    enum Queue { case main; static func mainQueue() -> Queue { .main } }
    final class Timer {
        let completion: () -> Void
        var invalidated = false
        var started = false
        init(timeout: Double, repeat: Bool, completion: @escaping () -> Void, queue: Queue) { self.completion = completion }
        func invalidate() { invalidated = true }
        func start() { started = true }
        func fireEvenIfInvalidated() { completion() }
    }
}
final class Owner {
    var allowBackgroundTimeExtensionDeadline: Double?
    var allowBackgroundTimeExtensionDeadlineTimer: SwiftSignalKit.Timer?
    var backgroundTimeExtensionDeadlineGeneration: UInt64 = 0
    var explicitWindow: Int?
    var checks = 0
    var starts = 0
    func startWindow(_ name: String, timeout: Double) -> Int? { starts += 1; return starts }
    func checkTasks() { checks += 1 }
    func foreground() { clearBackgroundTimeExtensionDeadline() }
''' + deadline_methods + r'''
}
let owner = Owner()
owner.allowBackgroundTimeExtension(timeout: 20)
precondition(owner.checks == 1 && owner.allowBackgroundTimeExtensionDeadline == 120)
let first = owner.allowBackgroundTimeExtensionDeadlineTimer!
precondition(first.started)
testNow = 105
owner.allowBackgroundTimeExtension(timeout: 20)
let second = owner.allowBackgroundTimeExtensionDeadlineTimer!
precondition(first.invalidated && owner.checks == 1 && owner.allowBackgroundTimeExtensionDeadline == 125)
first.fireEvenIfInvalidated()
precondition(owner.checks == 1 && owner.allowBackgroundTimeExtensionDeadlineTimer === second)
owner.foreground()
precondition(second.invalidated && owner.allowBackgroundTimeExtensionDeadline == nil && owner.allowBackgroundTimeExtensionDeadlineTimer == nil)
second.fireEvenIfInvalidated()
precondition(owner.checks == 1 && owner.allowBackgroundTimeExtensionDeadline == nil)
owner.allowBackgroundTimeExtension(timeout: 2)
precondition(owner.checks == 2 && owner.allowBackgroundTimeExtensionDeadline == 107)
let third = owner.allowBackgroundTimeExtensionDeadlineTimer!
testNow = 108
owner.allowBackgroundTimeExtension(timeout: 2)
precondition(third.invalidated && owner.checks == 3 && owner.allowBackgroundTimeExtensionDeadline == 110)
let fourth = owner.allowBackgroundTimeExtensionDeadlineTimer!
testNow = 110
fourth.fireEvenIfInvalidated()
precondition(owner.checks == 4 && fourth.invalidated && owner.allowBackgroundTimeExtensionDeadline == nil && owner.allowBackgroundTimeExtensionDeadlineTimer == nil)
fourth.fireEvenIfInvalidated()
precondition(owner.checks == 4)
owner.allowBackgroundTimeExtension(timeout: 2, extendNow: true)
precondition(owner.starts == 1 && owner.checks == 5)
owner.allowBackgroundTimeExtension(timeout: 2, extendNow: true)
precondition(owner.starts == 1 && owner.checks == 6)
print("Background deadline lifecycle: 11 checks passed")
''')
        subprocess.run([swift, "-swift-version", "5", str(harness)], check=True, timeout=60)
