"""M18: exact cache-cleanup completion gate and cancellation integration checks."""
from pathlib import Path
import tempfile
import subprocess

root = Path(__file__).resolve().parents[2]
src = (root / "submodules/TelegramUI/Sources/AppDelegate.swift").read_text()
gate = src.split("// BEGIN GOLDGRAM_CACHE_CLEANUP_COMPLETION_GATE\n", 1)[1].split("// END GOLDGRAM_CACHE_CLEANUP_COMPLETION_GATE", 1)[0]
fixture = r"""
private func verify() {
    for _ in 0..<100 {
        let gate = GoldgramCacheCleanupCompletionGate()
        let lock = NSLock()
        var wins = 0
        precondition(gate.isOpen())
        DispatchQueue.concurrentPerform(iterations: 64) { _ in
            if gate.claim() { lock.lock(); wins += 1; lock.unlock() }
        }
        precondition(wins == 1 && !gate.isOpen() && !gate.claim())
    }
    for expiryStage in 0...3 {
        let gate = GoldgramCacheCleanupCompletionGate()
        var admitted: [Int] = []
        for stage in 0..<3 {
            if stage == expiryStage { precondition(gate.claim()) }
            if gate.isOpen() { admitted.append(stage) }
        }
        if expiryStage == 3 { precondition(gate.claim()) }
        precondition(admitted == Array(0..<expiryStage))
        precondition(!gate.claim())
    }
    print("M18 cleanup gate PASS: 100 races x 64 callers, 4 staged cancellation models")
}
verify()
"""
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "main.swift"
    path.write_text("import Foundation\n" + gate + "\n" + fixture)
    exe = Path(tmp) / "fixture"
    subprocess.run(["swiftc","-O","-swift-version","5","-warnings-as-errors",str(path),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
registration = src.split("BGTaskScheduler.shared.register(forTaskWithIdentifier: cleanupTaskId",1)[1].split("BGTaskScheduler.shared.getPendingTaskRequests",1)[0]
assert registration.index("task.expirationHandler = {") < registration.index("work.set(self.runCacheReindexTasks")
assert registration.count("guard gate.claim() else { return }") == 2
assert registration.count("task.setTaskCompleted(") == 2
assert "work.dispose()" in registration
assert "shouldContinue: { gate.isOpen() }" in registration
cleanup = src.split("private func runCacheReindexTasks(",1)[1].split("private func resetBadge()",1)[0]
assert cleanup.count("|> mapToSignal") == 2
assert cleanup.count("|> take(1)") == 2
assert cleanup.count("guard shouldContinue() else { return .complete() }") == 2
assert cleanup.count(".start(") == 1
assert "for (_, context, _) in activeAccounts.accounts" in cleanup
assert "signals = signals |> then(context.account.cleanupTasks(lowImpact: lowImpact))" in cleanup
assert "runCacheReindexTasks(lowImpact: true, completion:" in src
assert "request.requiresExternalPower = true" in src
assert "request.requiresNetworkConnectivity = false" in src
print("M18 cache cleanup integration guards PASS")
