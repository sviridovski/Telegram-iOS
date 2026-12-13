"""Exercise the actual periodic range gate; leave ordinary callbacks untouched."""
from pathlib import Path
import tempfile
import subprocess

root = Path(__file__).resolve().parents[2]
source = (root / "submodules/TelegramUI/Sources/ChatHistoryListNode.swift").read_text()
model = source.split("// BEGIN GOLDGRAM_RANGE_REFRESH_GATE\n", 1)[1].split("// END GOLDGRAM_RANGE_REFRESH_GATE", 1)[0].replace("private struct", "struct", 1)
fixture = """
func check(_ value: Bool, _ expected: Bool) { precondition(value == expected) }
var gate = GoldgramRangeRefreshGate()
check(gate.tick(attached: false), true) // preserve never-attached preloading
check(gate.tick(attached: true), true)
check(gate.tick(attached: false), false)
check(gate.tick(attached: false), false)
check(gate.tick(attached: true), true)
for _ in 0..<100 {
    check(gate.foregroundChanged(false, attached: true), false)
    check(gate.foregroundChanged(true, attached: true), false)
}
check(gate.foregroundChanged(false, attached: true), false)
for _ in 0..<20 { check(gate.tick(attached: true), false) }
check(gate.foregroundChanged(true, attached: true), true)
check(gate.foregroundChanged(true, attached: true), false)
check(gate.tick(attached: true), true)
check(gate.foregroundChanged(false, attached: true), false)
check(gate.tick(attached: false), false)
check(gate.foregroundChanged(true, attached: false), false)
check(gate.tick(attached: false), false)
check(gate.tick(attached: true), true)
var initialBackground = GoldgramRangeRefreshGate()
check(initialBackground.foregroundChanged(false, attached: false), false)
check(initialBackground.tick(attached: false), false)
check(initialBackground.foregroundChanged(true, attached: true), true)
print("EN10a range gate PASS")
"""
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "main.swift"
    path.write_text(model + "\n" + fixture)
    exe = Path(tmp) / "gate"
    subprocess.run(["swiftc", "-swift-version", "5", "-warnings-as-errors", str(path), "-o", str(exe)], check=True)
    subprocess.run([str(exe)], check=True)
assert "SwiftSignalKit.Timer(timeout: 10.0, repeat: true" in source
assert "strongSelf.processDisplayedItemRangeChanged(displayedRange: displayedRange, transactionState: transactionState)" in source
assert "self.goldgramRangeForegroundDisposable?.dispose()" in source
assert "allUpdated: !isSavedMusic || forceUpdateAll" in source
assert "if strongSelf.rotated" in source
print("EN10a source guards PASS")
