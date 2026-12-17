"""IS-03: extracted edit payload and history metadata policy."""
from pathlib import Path
import tempfile
import subprocess
root = Path(__file__).resolve().parents[2]
src = (root / "submodules/ChatListUI/Sources/GoldgramPlugins.swift").read_text()
helper = src.split("// BEGIN GOLDGRAM_OU_IMAGE_EDIT_HISTORY_V2\n",1)[1].split("// END GOLDGRAM_OU_IMAGE_EDIT_HISTORY_V2",1)[0]
store = src.split("// BEGIN GOLDGRAM_OU_IMAGE_HISTORY_STORE_V2\n",1)[1].split("// END GOLDGRAM_OU_IMAGE_HISTORY_STORE_V2",1)[0]
fixture = r"""
private func verify() throws {
    let jpeg = Data([255,216,1,2,255,217])
    for model in ["qwen-image-3-edit","seedream-v5-5-edit"] {
        let body = GoldgramOUImageV2.editBody(model:model,prompt:"Пейзаж",size:"1024x1024",jpeg:jpeg)!
        let json = try JSONSerialization.jsonObject(with:body) as! [String:Any]
        precondition(json["model"] as? String == model && json["n"] as? Int == 1)
        precondition(json["images"] as? [String] == ["data:image/jpeg;base64,"+jpeg.base64EncodedString()])
        precondition(json["response_format"] as? String == "b64_json")
    }
    for value in ["","z-image-turbo","../x"] {
        precondition(GoldgramOUImageV2.editBody(model:value,prompt:"x",size:"auto",jpeg:jpeg) == nil)
    }
    for value in [Data(),Data([1,2,3,4]),Data(repeating:0,count:GoldgramOUImageV2.referenceLimit+1)] {
        precondition(GoldgramOUImageV2.editBody(model:"qwen-image-3-edit",prompt:"x",size:"auto",jpeg:value) == nil)
    }
    precondition(GoldgramOUImageV2.editBody(model:"qwen-image-3-edit",prompt:"",size:"auto",jpeg:jpeg) == nil)
    precondition(GoldgramOUImageV2.editBody(model:"qwen-image-3-edit",prompt:"x",size:"invalid",jpeg:jpeg) == nil)
    precondition(GoldgramOUImageV2.scopeComponent("a/b") == "612f62")
    precondition(GoldgramOUImageV2.scopeComponent("") == nil)
    precondition(GoldgramOUImageV2.scopeComponent(String(repeating:"x",count:101)) == nil)
    let e = GoldgramOUImageV2.Entry(id:UUID(),date:Date(),model:"m",prompt:"p",size:"auto",ext:"png",bytes:6)
    precondition(e.valid)
    let decoded = try JSONDecoder().decode(GoldgramOUImageV2.Entry.self,from:JSONEncoder().encode(e))
    precondition(decoded == e)
    let invalid = GoldgramOUImageV2.Entry(id:UUID(),date:Date(),model:"m",prompt:"p",size:"auto",ext:"../png",bytes:6)
    precondition(!invalid.valid)
    print("OU Image v2 payload/history policy PASS")
}
try verify()
private func verifyHistory() throws {
    let base = FileManager.default.temporaryDirectory.appendingPathComponent("ou-image-fixture-"+UUID().uuidString,isDirectory:true)
    defer { try? FileManager.default.removeItem(at:base) }
    let plugin = UUID()
    let a = GoldgramOUImageHistory(account:"account-A",plugin:plugin,base:base)!
    let b = GoldgramOUImageHistory(account:"account-B",plugin:plugin,base:base)!
    let c = GoldgramOUImageHistory(account:"account-A",plugin:UUID(),base:base)!
    let bytes = Data([1,2,3])
    func entry() -> GoldgramOUImageV2.Entry {
        .init(id:UUID(),date:Date(),model:"m",prompt:"p",size:"auto",ext:"png",bytes:bytes.count)
    }
    let empty = try a.list(); precondition(empty.isEmpty)
    let first = entry(); try a.append(first,bytes:bytes)
    let loaded = try a.read(first); precondition(loaded == bytes)
    let otherAccount = try b.list(), otherPlugin = try c.list(); precondition(otherAccount.isEmpty && otherPlugin.isEmpty)
    do { try a.append(first,bytes:bytes); fatalError("duplicate overwrote") } catch {}
    let pending = a.root.appendingPathComponent(".pending",isDirectory:true)
    try FileManager.default.createDirectory(at:pending,withIntermediateDirectories:false)
    try Data([0]).write(to:pending.appendingPathComponent("partial"))
    let second = entry(); try a.append(second,bytes:bytes)
    let pendingExists = FileManager.default.fileExists(atPath:pending.path); precondition(!pendingExists)
    for _ in 2..<65 { try a.append(entry(),bytes:bytes) }
    let filled = try a.list(); precondition(filled.count == 65)
    let renamed = try a.rename(first,title:"  Моя работа  ")
    precondition(renamed.title == "Моя работа" && renamed.prompt == first.prompt && renamed.id == first.id)
    let exact = try a.read(renamed); precondition(exact == bytes)
    let summaries = try a.summaries(); precondition(summaries.count == 65 && summaries.contains(where:{$0.id == first.id && $0.title == "Моя работа"}))
    do { try a.remove(first); fatalError("stale metadata accepted") } catch {}
    try a.remove(renamed)
    let remaining = try a.list(); precondition(!remaining.contains(renamed) && remaining.count == 64)
    do { _ = try a.read(renamed); fatalError("deleted record read") } catch {}
    try a.append(entry(),bytes:bytes)
    let restored = try a.list(); precondition(restored.count == 65)
    let live = restored[0], liveURL = try a.url(live)
    try Data([0]).write(to:liveURL)
    do { _ = try a.read(live); fatalError("corrupt length accepted") } catch {}
    print("OU Image v2 storage PASS: isolation, roundtrip, duplicate, interrupted stage, retention, delete, corrupt length")
}
try verifyHistory()
"""
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp)/"main.swift"
    path.write_text("import Foundation\n"+helper+"\n"+store+"\n"+fixture)
    exe = Path(tmp)/"fixture"
    subprocess.run(["swiftc","-O","-swift-version","5","-warnings-as-errors",str(path),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
screen = src.split("private final class GoldgramOUImageStudioScreen:",1)[1].split("private final class GoldgramOUChatScreen:",1)[0]
for term in ["self.referenceRevision == revision","GoldgramOUImageV2.editBody","PHPickerViewController","loadFileRepresentation","PHPhotoLibrary.requestAuthorization","UIActivityViewController(activityItems:[url]","history.append(entry,bytes:bytes)","history.remove(entry)","self.localWork == token","self.resultEntry = entry","reference = nil; referenceRevision = UUID()"]:
    assert term in screen, term
assert screen.count("task.resume()") == 1
assert screen.count('request.httpMethod = "POST"') == 1
assert ".completeFileProtection" in src and "isExcludedFromBackup = true" in src
print("OU Image v2 source guards PASS")
