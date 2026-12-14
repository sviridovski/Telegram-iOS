"""EN15b: compile the actual foreground maintenance gate and guard integration."""
from pathlib import Path
import tempfile
import subprocess
root = Path(__file__).resolve().parents[2]
src = (root / "submodules/TelegramUI/Sources/AppDelegate.swift").read_text()
model = src.split("// BEGIN GOLDGRAM_FOREGROUND_MAINTENANCE_GATE\n", 1)[1].split("// END GOLDGRAM_FOREGROUND_MAINTENANCE_GATE", 1)[0]
fixture = """
private func runFixture() {
    var gate = GoldgramForegroundMaintenanceGate<Int>()
    let launch = gate.generation
    precondition(gate.accepts(launch))
    precondition(gate.admitAnnouncements(account: 1, locale: "ru", now: 0))
    for i in 1...100 {
        let background = gate.transition()
        precondition(gate.accepts(background) && !gate.accepts(launch))
        let foreground = gate.transition()
        precondition(!gate.accepts(background) && gate.accepts(foreground))
        precondition(!gate.admitAnnouncements(account: 1, locale: "ru", now: Double(i)))
    }
    precondition(!gate.admitAnnouncements(account: 1, locale: "ru", now: 599.999))
    precondition(gate.admitAnnouncements(account: 1, locale: "ru", now: 600))
    precondition(gate.admitAnnouncements(account: 2, locale: "ru", now: 601))
    precondition(!gate.admitAnnouncements(account: 2, locale: "ru", now: 602))
    precondition(gate.admitAnnouncements(account: 2, locale: "en", now: 603))
    precondition(gate.admitAnnouncements(account: 1, locale: "ru", now: 604))
    precondition(gate.admitAnnouncements(account: 1, locale: "ru", now: 5))
    let oldBackground = gate.transition()
    let oldForeground = gate.transition()
    let newBackground = gate.transition()
    precondition(!gate.accepts(oldBackground) && !gate.accepts(oldForeground) && gate.accepts(newBackground))
    print("EN15b lifecycle gate PASS: 100 cycles, stale epochs, 600s boundary, account/locale change, backward clock")
}
runFixture()
"""
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "main.swift"
    path.write_text("import Foundation\n" + model + "\n" + fixture)
    exe = Path(tmp) / "gate"
    subprocess.run(["swiftc", "-O", "-swift-version", "5", "-warnings-as-errors", str(path), "-o", str(exe)], check=True)
    subprocess.run([str(exe)], check=True)
bg = src[src.index("func handleDidEnterBackground()"):src.index("func handleWillEnterForeground()")]
fg = src[src.index("func handleWillEnterForeground()"):src.index("func runForegroundTasks()")]
work = src[src.index("func runForegroundTasks()"):src.index("func handleDidBecomeActive()")]
assert bg.count("goldgramForegroundMaintenanceGate.accepts(goldgramEpisode)") == 3
assert fg.count("goldgramForegroundMaintenanceGate.accepts(goldgramEpisode)") == 1
assert work.count("goldgramForegroundMaintenanceGate.accepts(goldgramEpisode)") == 2
assert "let goldgramEpisode = self.goldgramForegroundMaintenanceGate.transition()" in bg
assert "let goldgramEpisode = self.goldgramForegroundMaintenanceGate.transition()" in fg
assert "self.goldgramMinimizedWork.set(nil)" in fg
assert "self.goldgramScheduleRefresh()" in bg
assert 'beginBackgroundTask(withName: "lock"' in bg
assert "allowBackgroundTimeExtension(timeout: 2.0, extendNow: extendNow)" in bg
assert "context.account.postbox.clearCaches()" in bg
assert "updateSGWebSettingsInteractivelly(context: context)" in work
assert "updateSGGHSettingsInteractivelly(context: context)" in work
assert "ProcessInfo.processInfo.systemUptime" in work
assert "DownloadedMediaStoreManagerImpl)?.runTasks()" in work
print("EN15b foreground integration guards PASS")
