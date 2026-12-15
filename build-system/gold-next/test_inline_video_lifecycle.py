"""EN16b: compile actual inline-video owner guard and status timer with deterministic stubs."""
from pathlib import Path
import tempfile
import subprocess

root = Path(__file__).resolve().parents[2]
src = (root / "submodules/TelegramUI/Components/Chat/ChatMessageInteractiveMediaNode/Sources/ChatMessageInteractiveMediaNode.swift").read_text()
owner = src.split("// BEGIN GOLDGRAM_INLINE_VIDEO_OWNER\n", 1)[1].split("// END GOLDGRAM_INLINE_VIDEO_OWNER", 1)[0]
timer = src.split("// BEGIN GOLDGRAM_INLINE_VIDEO_STATUS_TIMER\n", 1)[1].split("// END GOLDGRAM_INLINE_VIDEO_STATUS_TIMER", 1)[0]
stub = """
import Foundation
final class Queue {
    static func mainQueue() -> Queue { Queue() }
}
enum SwiftSignalKit {
    final class Timer {
        static var all: [Timer] = []
        let completion: (Timer) -> Void
        let timeout: Double
        var valid = false
        init(timeout: Double, repeat: Bool, completion: @escaping (Timer) -> Void, queue: Queue) {
            precondition(`repeat`)
            self.timeout = timeout
            self.completion = completion
        }
        func start() { self.valid = true; Self.all.append(self) }
        func invalidate() { self.valid = false }
        func fire() { if self.valid { self.completion(self) } }
        func lateFire() { self.completion(self) }
    }
}
final class Video {}
final class Node {
    var videoNode: Video?
    var playerUpdateTimer: SwiftSignalKit.Timer?
    var calls = 0
    func updateStatus(animated: Bool) { precondition(!animated); self.calls += 1 }
    func start() { self.ensureHasTimer() }
    func stop() { self.stopTimer() }
""" + timer + """
}
"""
fixture = """
typealias T = SwiftSignalKit.Timer
let node = Node()
node.start()
precondition(T.all.isEmpty)
for _ in 0..<100 {
    let a = Video()
    let b = Video()
    node.videoNode = a
    precondition(goldgramInlineVideoOwnerMatches(node.videoNode, a))
    precondition(!goldgramInlineVideoOwnerMatches(node.videoNode, b))
    node.start()
    let first = T.all.last!
    precondition(first.timeout == 0.5 && first.valid)
    let count = T.all.count
    node.start()
    precondition(T.all.count == count)
    let before = node.calls
    first.fire()
    precondition(node.calls == before + 1)
    node.stop()
    node.videoNode = nil
    precondition(!goldgramInlineVideoOwnerMatches(node.videoNode, a))
    precondition(!goldgramInlineVideoOwnerMatches(node.videoNode, nil))
    precondition(!first.valid)
    first.lateFire()
    node.start()
    precondition(T.all.count == count && node.calls == before + 1)
    node.videoNode = b
    precondition(!goldgramInlineVideoOwnerMatches(node.videoNode, a))
    precondition(goldgramInlineVideoOwnerMatches(node.videoNode, b))
    node.start()
    let next = T.all.last!
    first.lateFire()
    precondition(next !== first && node.calls == before + 1)
    next.fire()
    precondition(node.calls == before + 2)
    node.stop()
    node.videoNode = nil
    next.lateFire()
    precondition(node.calls == before + 2)
}
precondition(node.calls == 200 && T.all.count == 200)
print("EN16b inline-video owner/timer fixture PASS: 100 replacements, stale callbacks, no-owner and restart")
"""
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "main.swift"
    path.write_text(stub + "\n" + owner + "\n" + fixture)
    exe = Path(tmp) / "video-lifecycle"
    subprocess.run(["swiftc", "-O", "-swift-version", "5", "-warnings-as-errors", str(path), "-o", str(exe)], check=True)
    subprocess.run([str(exe)], check=True)

replacement = src.split("if let currentReplaceVideoNode = replaceVideoNode {", 1)[1].split("if currentReplaceVideoNode, let updatedVideoFile", 1)[0]
for term in ("videoNodeReadyDisposable.set(nil)", "playerStatusDisposable.set(nil)", "stopTimer()", "videoNode = nil", "playerStatus = nil"):
    assert term in replacement
assert replacement.index("playerStatusDisposable.set(nil)") < replacement.index("videoNode = nil") < replacement.index("playerStatus = nil")
assert src.count("goldgramInlineVideoOwnerMatches(strongSelf.videoNode, videoNode)") == 2
assert src.count("displayLinkDispatcher.dispatch { [weak strongSelf, weak videoNode] in") == 2
assert "self.playerStatusDisposable.dispose()\n        self.playerUpdateTimer?.invalidate()" in src
assert "videoNode.canAttachContent = true" in src and "videoNode.play()" in src
assert "self.secretTimer?.invalidate()" in src
assert "strongSelf.imageNode.setSignal(updateImageSignal(synchronousLoads, false), attemptSynchronously: synchronousLoads)" in src
print("EN16b inline-video integration guards PASS")
