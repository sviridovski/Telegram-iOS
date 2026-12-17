"""App Switch Optimization 2.0: compile the actual gate and check narrow integration."""
from pathlib import Path
import tempfile
import subprocess

root = Path(__file__).resolve().parents[2]
src = (root / "submodules/TelegramUI/Sources/ChatController.swift").read_text()
node = (root / "submodules/TelegramUI/Sources/ChatControllerNode.swift").read_text()
media = (root / "submodules/TelegramUI/Sources/StoreDownloadedMedia.swift").read_text()
ops = (root / "submodules/TelegramCore/Sources/State/SynchronizeAutosaveItemOperations.swift").read_text()
model = src.split("// BEGIN GOLDGRAM_RESUME_DISPLAY_GATE\n", 1)[1].split("// END GOLDGRAM_RESUME_DISPLAY_GATE", 1)[0]
fixture = """
private func runFixture() {
    var burst = GoldgramResumeDisplayGate()
    burst.enteredBackground(at: 1)
    precondition(burst.synchronousReturn(at: 5, eligible: true, attached: true))
    burst.enteredBackground(at: 10)
    precondition(!burst.synchronousReturn(at: 15, eligible: true, attached: true))
    burst.enteredBackground(at: 22)
    precondition(!burst.synchronousReturn(at: 34, eligible: true, attached: true))
    burst.enteredBackground(at: 34)
    precondition(burst.synchronousReturn(at: 35, eligible: true, attached: true))
    burst.enteredBackground(at: 36)
    precondition(burst.synchronousReturn(at: 49, eligible: true, attached: true))
    burst.enteredBackground(at: 50)
    precondition(burst.synchronousReturn(at: 51, eligible: false, attached: true))
    burst.enteredBackground(at: 52)
    precondition(burst.synchronousReturn(at: 53, eligible: true, attached: true))
    burst.didDisappear()
    burst.enteredBackground(at: 54)
    precondition(burst.synchronousReturn(at: 55, eligible: true, attached: false))
    burst.beginAppearance()
    burst.enteredBackground(at: 56)
    precondition(burst.synchronousReturn(at: 57, eligible: true, attached: true))
    var gate = GoldgramResumeDisplayGate()
    precondition(gate.resume(eligible: true, attached: false))
    gate.didDisappear()
    for _ in 0..<100 {
        precondition(!gate.resume(eligible: true, attached: false))
        precondition(gate.pending)
        precondition(!gate.consumeIfForeground(false))
    }
    gate.beginAppearance()
    precondition(gate.consumeIfForeground(true))
    precondition(!gate.consumeIfForeground(true))
    precondition(gate.resume(eligible: true, attached: false))
    gate.didDisappear()
    precondition(!gate.resume(eligible: true, attached: false))
    // Reparent without a normal appearance callback.
    precondition(gate.consumeIfForeground(true))
    precondition(!gate.consumeIfForeground(true))
    precondition(!gate.resume(eligible: true, attached: false))
    precondition(gate.resume(eligible: true, attached: true))
    precondition(!gate.pending)
    precondition(!gate.resume(eligible: true, attached: false))
    precondition(gate.resume(eligible: false, attached: false))
    precondition(!gate.pending)
    precondition(gate.resume(eligible: false, attached: true))
    precondition(!gate.resume(eligible: true, attached: false))
    gate.beginAppearance()
    precondition(!gate.consumeIfForeground(false))
    precondition(gate.resume(eligible: true, attached: true))
    precondition(!gate.consumeIfForeground(true))
    print("App Switch Optimization 2.0 display gate PASS: 100 hidden resumes, one-shot catch-up, background, reparent, attached and excluded cases")
}
runFixture()
"""
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "main.swift"
    path.write_text(model + "\n" + fixture)
    exe = Path(tmp) / "resume"
    subprocess.run(["swiftc", "-O", "-swift-version", "5", "-warnings-as-errors", str(path), "-o", str(exe)], check=True)
    subprocess.run([str(exe)], check=True)

resume = src[src.index("var wasInForeground = true"):src.index("self.canReadHistoryDisposable = (combineLatest(")]
assert resume.index("saveInterfaceState()") < resume.index("goldgramResumeDisplayGate.resume(")
assert "applicationResignedActive()" in resume and "stopMediaRecorder()" in resume
assert "updateIsBlurred(!value)" in resume and "Namespaces.Peer.SecretChat" in resume
assert "loadedView?.window != nil" in resume
assert "recursivelyEnsureDisplaySynchronously(synchronous)" in resume
eligibility = src[src.index("private var goldgramCanDeferResumeDisplay:"):src.index("private func goldgramRestoreDeferredResumeDisplay()")]
for term in ("self.didAppear", "self.subject == nil", ".standard(.default)", ".peer(peerId)", "CloudUser", "CloudGroup", "CloudChannel"):
    assert term in eligibility
appear = src[src.index("override public func viewWillAppear("):src.index("var returnInputViewFocus")]
assert appear.index("beginAppearance()") < appear.index("super.viewWillAppear")
assert "self.goldgramRestoreDeferredResumeDisplay()" in appear
assert "self.goldgramResumeDisplayGate.didDisappear()" in src
assert "consumeIfForeground(self.isApplicationInForegroundValue)" in src
assert "self.viewIfLoaded?.window != nil" in src and "DispatchQueue.main.async { [weak self] in" in src
assert "override func didMoveToWindow()" in node and "super.didMoveToWindow()" in node
assert "self.resumeDisplayWindowAttached?()" in node and "[weak controller]" in node
tasks = media[media.index("    func runTasks() {"):]
assert tasks.index("_internal_getSynchronizeAutosaveItemOperations") < tasks.index("guard let self, !items.isEmpty else") < tasks.index("for item in items") < tasks.index("_internal_removeSyncrhonizeAutosaveItemOperations")
assert "self.store(.standalone(media: media), timestamp: item.message.timestamp, peerId: item.message.id.peerId)" in tasks
assert "indices: items.map(\\.index)" in tasks
assert "for index in indices" in ops and "for index in removeIndices" in ops
print("App Switch Optimization 2.0 source integration guards PASS")
