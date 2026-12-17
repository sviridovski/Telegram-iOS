"""IS-04: exact local prompt helper and shared drawer/history source guards."""
from pathlib import Path
import tempfile
import subprocess
root = Path(__file__).resolve().parents[2]
src = (root / "submodules/ChatListUI/Sources/GoldgramPlugins.swift").read_text()
helper = src.split("// BEGIN GOLDGRAM_OU_IMAGE_PROMPTS_V3\n",1)[1].split("// END GOLDGRAM_OU_IMAGE_PROMPTS_V3",1)[0]
fixture = r"""
private func verify() {
    let source = "Ночной город"
    precondition(GoldgramOUImagePromptTools.presets.count == 7)
    for preset in GoldgramOUImagePromptTools.presets {
        let prepared = GoldgramOUImagePromptTools.applying(source,suffix:preset.suffix,limit:1500)!
        precondition(prepared.hasPrefix(source+"\n\n") && prepared.hasSuffix(preset.suffix))
        precondition(GoldgramOUImagePromptTools.applying(prepared,suffix:preset.suffix,limit:1500) == prepared)
        precondition(GoldgramOUImagePromptTools.applying(source,suffix:preset.suffix,limit:2) == nil)
    }
    let gen = GoldgramOUImagePromptTools.improved(source,editing:false,limit:1500)!
    let edit = GoldgramOUImagePromptTools.improved(source,editing:true,limit:1500)!
    precondition(gen != edit && gen.hasPrefix(source) && edit.hasPrefix(source))
    precondition(GoldgramOUImagePromptTools.improved(gen,editing:false,limit:1500) == gen)
    precondition(GoldgramOUImagePromptTools.improved("   ",editing:false,limit:1500) == nil)
    precondition(GoldgramOUImagePromptTools.improved(String(repeating:"я",count:1500),editing:false,limit:1500) == nil)
    print("OU Image v3 prompt tools PASS")
}
verify()
"""
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp)/"main.swift"
    path.write_text("import Foundation\n"+helper+"\n"+fixture)
    exe = Path(tmp)/"fixture"
    subprocess.run(["swiftc","-O","-swift-version","5","-warnings-as-errors",str(path),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
screen = src.split("private final class GoldgramOUImageStudioScreen:",1)[1].split("private final class GoldgramOUChatScreen:",1)[0]
store = src.split("// BEGIN GOLDGRAM_OU_IMAGE_HISTORY_STORE_V2",1)[1].split("// END GOLDGRAM_OU_IMAGE_HISTORY_STORE_V2",1)[0]
for term in ["GoldgramOUChatScreen.DialogueDrawer(","imageMode:true","history.summaries()","history.entry(id:id)","GoldgramOUImageHistory.workQueue.async","rootContentStack?.accessibilityElementsHidden = true","history.rename(entry,title:title)","history.remove(entry)","confirmDeleteHistory(entry)","GoldgramOUImagePromptTools.improved","GoldgramOUImagePromptTools.presets"]:
    assert term in screen, term
assert "historyLimit" not in store and "try list().contains" not in store
assert "history.list()" not in screen
assert "CGImageSourceThumbnailMaxPixelSize:1600" in src
assert "func textViewDidChange(_ textView: UITextView) {\n        // Typing changes only the composer" in screen
assert "heading.text = imageMode ?" in src and "imageMode:Bool = false" in src
print("OU Image v3 drawer/history source guards PASS")
