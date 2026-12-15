"""EN16a: compile the actual target removal reconciliation, and guard timer propagation."""
from pathlib import Path
import tempfile
import subprocess

root = Path(__file__).resolve().parents[2]
src = (root / "submodules/TelegramUI/Components/DCTMultiAnimationRendererImpl/Sources/DCTMultiAnimationRendererImpl.swift").read_text()
model = src.split("// BEGIN GOLDGRAM_ANIMATION_TARGET_REMOVAL\n", 1)[1].split("// END GOLDGRAM_ANIMATION_TARGET_REMOVAL", 1)[0]
fixture = """
private final class ItemAnimationContext {
    var targets: [Bool]
    private(set) var isPlaying: Bool
    var stateUpdated: () -> Void = {}
    init(_ targets: [Bool]) {
        self.targets = targets
        self.isPlaying = targets.contains(true)
    }
    func updateIsPlaying() {
        let next = self.targets.contains(true)
        if self.isPlaying != next {
            self.isPlaying = next
            self.stateUpdated()
        }
    }
}

private final class Group {
    typealias ItemKey = Int
    var itemContexts: [ItemKey: ItemAnimationContext] = [:]
    var isPlaying = false
    var starts = 0
    var stops = 0
    func updateIsPlaying() {
        let next = self.itemContexts.values.contains(where: { $0.isPlaying })
        if self.isPlaying != next {
            self.isPlaying = next
            if next { self.starts += 1 } else { self.stops += 1 }
        }
    }
    func add(_ key: Int, _ item: ItemAnimationContext) {
        self.itemContexts[key] = item
        item.stateUpdated = { [weak self] in self?.updateIsPlaying() }
        self.updateIsPlaying()
    }
    func remove(_ key: Int, _ item: ItemAnimationContext, at index: Int) {
        guard self.itemContexts[key] === item else { return }
        item.targets.remove(at: index)
        self.reconcileRemovedTarget(itemKey: key, itemContext: item)
    }
    func stale(_ key: Int, _ item: ItemAnimationContext) {
        self.reconcileRemovedTarget(itemKey: key, itemContext: item)
    }
""" + model + """
}
private func runFixture() {
    let g = Group()
    for _ in 0..<100 {
        let a = ItemAnimationContext([true, false])
        g.add(1, a)
        precondition(g.isPlaying)
        g.remove(1, a, at: 0)
        precondition(!g.isPlaying && g.itemContexts.count == 1)
        g.remove(1, a, at: 0)
        precondition(g.itemContexts.isEmpty)
        let b = ItemAnimationContext([true])
        let c = ItemAnimationContext([true])
        g.add(1, b)
        g.add(2, c)
        g.stale(1, a)
        precondition(g.itemContexts[1] === b)
        g.remove(1, b, at: 0)
        precondition(g.isPlaying)
        g.remove(2, c, at: 0)
        precondition(!g.isPlaying && g.itemContexts.isEmpty)
        let d = ItemAnimationContext([false, true, true])
        g.add(3, d)
        g.remove(3, d, at: 0)
        precondition(g.isPlaying)
        g.remove(3, d, at: 0)
        precondition(g.isPlaying)
        g.remove(3, d, at: 0)
        precondition(!g.isPlaying)
    }
    precondition(g.starts == 300 && g.stops == 300)
    print("EN16a target lifecycle PASS: 100 cycles, partial/last removal, multiple clients, stale replacement, restart")
}
runFixture()
"""
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "main.swift"
    path.write_text(fixture)
    exe = Path(tmp) / "lifecycle"
    subprocess.run(["swiftc", "-O", "-swift-version", "5", "-warnings-as-errors", str(path), "-o", str(exe)], check=True)
    subprocess.run([str(exe)], check=True)

assert src.count("strongSelf.reconcileRemovedTarget(itemKey: itemKey, itemContext: itemContext)") == 2
assert src.count("itemContext.targets.remove(index)") == 2
for block in src.split("itemContext.targets.remove(index)")[1:]:
    assert block.lstrip().startswith("strongSelf.reconcileRemovedTarget(")
assert "strongSelf.itemContexts[itemKey] === itemContext" in src
assert "target.deinitCallbacks.remove(deinitIndex)" in src
assert "target.updateStateCallbacks.remove(updateStateIndex)" in src
assert "if groupContext.isPlaying" in src
assert "if itemContext.isPlaying" in src
assert "if target.shouldBeAnimating" in src
assert "displayTimer.invalidate()" in src
assert "let frameInterval = Double(self.frameSkip) / 60.0" in src
print("EN16a target lifecycle integration guards PASS")
