"""IS-02: actual extracted OU image draft model, local only."""
from pathlib import Path
import tempfile
import subprocess
root = Path(__file__).resolve().parents[2]
src = (root / "submodules/ChatListUI/Sources/GoldgramPlugins.swift").read_text()
model = src.split("// BEGIN GOLDGRAM_OU_IMAGE_DRAFT_V1\n",1)[1].split("// END GOLDGRAM_OU_IMAGE_DRAFT_V1",1)[0]
fixture = r"""
private func verify() throws {
    let models = GoldgramOUImageDraft.models
    precondition(models.count == 8 && Set(models.map(\.id)).count == models.count)
    var count = 0
    for model in models {
        for size in GoldgramOUImageDraft.sizes {
            let request = GoldgramOUImageDraft.prepare(modelID:model.id,prompt:"  Ночной город  ",size:size)!
            precondition(request.model == model.id && request.prompt == "Ночной город" && request.n == 1 && request.response_format == "b64_json")
            let encoded = try JSONEncoder().encode(request)
            let decoded = try JSONDecoder().decode(GoldgramOUImageDraft.Request.self,from:encoded)
            precondition(decoded == request)
            count += 1
        }
        precondition(GoldgramOUImageDraft.prepare(modelID:model.id,prompt:String(repeating:"а",count:model.promptLimit),size:"auto") != nil)
        precondition(GoldgramOUImageDraft.prepare(modelID:model.id,prompt:String(repeating:"а",count:model.promptLimit+1),size:"auto") == nil)
        precondition(GoldgramOUImageDraft.prepare(modelID:model.id,prompt:"   ",size:"auto") == nil)
        precondition(GoldgramOUImageDraft.prepare(modelID:model.id,prompt:"test",size:"2048x2048") == nil)
        count += 4
    }
    for id in ["gpt-image-1","qwen-image-3-edit","seedream-v5-5-edit","", "ideogram"] {
        precondition(GoldgramOUImageDraft.prepare(modelID:id,prompt:"test",size:"auto") == nil); count += 1
    }
    print("OU Image draft PASS: \(count) cases")
}
try verify()
"""
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp)/"main.swift"
    path.write_text("import Foundation\n"+model+"\n"+fixture)
    exe = Path(tmp)/"fixture"
    subprocess.run(["swiftc","-O","-swift-version","5","-warnings-as-errors",str(path),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
screen = src.split("private final class GoldgramOUImageStudioScreen:",1)[1].split("private final class GoldgramOUChatScreen:",1)[0]
for forbidden in ["URLSession","URLRequest","UserDefaults","FileManager","credential.read","UIPasteboard","GoldgramPluginRun.reserve"]:
    assert forbidden not in screen, forbidden
assert "UIApplication.didEnterBackgroundNotification" in screen
assert "scopeValid()" in screen and "private func clearLocal()" in screen
assert 'Изображение не создано. Ничего не отправлено, списаний нет.' in screen
assert 'tile(imageStudioButton,"Изображения OU","photo.on.rectangle")' in src
assert 'chatAction("Изображения OU","photo.on.rectangle",imageStudioButton)' in src
print("OU Image local-only source guards PASS")
