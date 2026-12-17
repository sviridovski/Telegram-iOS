"""IS-02b: exact extracted wire helper, bounded Base64 and catalogue parsing."""
from pathlib import Path
import tempfile
import subprocess
root = Path(__file__).resolve().parents[2]
src = (root / "submodules/ChatListUI/Sources/GoldgramPlugins.swift").read_text()
wire = src.split("// BEGIN GOLDGRAM_OU_IMAGE_WIRE_V1\n",1)[1].split("// END GOLDGRAM_OU_IMAGE_WIRE_V1",1)[0]
fixture = r"""
private func verify() throws {
    let rows = [["id":"z-image-turbo","operations":["generate"]], ["id":"edit","operations":["edit"]], ["id":"off","operations":["generate"],"available":false]] as [[String:Any]]
    let catalogue = try JSONSerialization.data(withJSONObject:["data":rows])
    precondition(GoldgramOUImageWire.catalogue(catalogue) == Set(["z-image-turbo"]))
    for value in [rows, ["models":rows], ["data":rows]] as [Any] {
        let bytes = try JSONSerialization.data(withJSONObject:value)
        precondition(GoldgramOUImageWire.catalogue(bytes) == Set(["z-image-turbo"]))
    }
    for value in ["{}", "{\"data\":[{\"id\":\"x\"}]}", "{\"data\":[{\"id\":\"x\",\"operations\":[\"generate\"]},{\"id\":\"x\",\"operations\":[\"edit\"]}]}"] {
        precondition(GoldgramOUImageWire.catalogue(Data(value.utf8)) == nil)
    }
    precondition(GoldgramOUImageWire.catalogue(Data("[]".utf8)) == Set<String>())
    let blob = Data([1,2,3,4]); let base64 = blob.base64EncodedString()
    let response = try JSONSerialization.data(withJSONObject:["data":[["b64_json":base64]]])
    precondition(GoldgramOUImageWire.imageData(response) == blob)
    for value in ["{}", "{\"data\":[]}", "{\"data\":[{\"url\":\"https://example.com/image.png\"}]}", "{\"data\":[{\"b64_json\":\"!\"}]}", "{\"data\":[{\"b64_json\":\"\"}]}", "{\"data\":[{\"b64_json\":\"AQ==\"},{\"b64_json\":\"AQ==\"}]}"] {
        precondition(GoldgramOUImageWire.imageData(Data(value.utf8)) == nil)
    }
    let limit = GoldgramOUImageWire.responseLimit
    precondition(GoldgramOUImageWire.canAppend(current:limit-1,incoming:1,limit:limit))
    precondition(!GoldgramOUImageWire.canAppend(current:limit,incoming:1,limit:limit))
    precondition(!GoldgramOUImageWire.canAppend(current:0,incoming:-1,limit:limit))
    precondition(!GoldgramOUImageWire.canAppend(current:-1,incoming:0,limit:limit))
    precondition(!GoldgramOUImageWire.canAppend(current:Int.max,incoming:1,limit:limit))
    precondition(GoldgramOUImageWire.imageData(Data(repeating:0,count:limit+1)) == nil)
    print("OU wire PASS: 21 parser and bound checks")
}
try verify()
"""
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp)/"main.swift"
    path.write_text("import Foundation\n"+wire+"\n"+fixture)
    exe = Path(tmp)/"fixture"
    subprocess.run(["swiftc","-O","-swift-version","5","-warnings-as-errors",str(path),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
screen = src.split("private final class GoldgramOUImageStudioScreen:",1)[1].split("private final class GoldgramOUChatScreen:",1)[0]
transport = src.split("private final class GoldgramOUImageTransport:",1)[1].split("// IS-02b:",1)[0]
for term in ["completionHandler(nil)", "response.expectedContentLength", "GoldgramOUImageWire.canAppend", "guard !finished", "CGImageSourceGetCount(source) == 1", "kCGImageSourceThumbnailMaxPixelSize:1600"]:
    assert term in transport, term
for term in ["URLSessionConfiguration.ephemeral","config.urlCredentialStorage = nil","config.httpShouldSetCookies = false","GoldgramPluginRun.reserve(account:account,id:pluginID)","GoldgramPluginRun.releaseUpdateLease(lease)","self.confirmation == approved","credential.read() == initialKey","core.balanceDirty = true","self.operation == token","self.generate(draft,key:key)","GoldgramOUImageWire.generationURL","GoldgramOUImageWire.catalogueURL","end(cancel:true); clearLocal()","GoldgramOUTransportFailure.paid"]:
    assert term in screen, term
assert screen.count("task.resume()") == 1
assert screen.count('request.httpMethod = "POST"') == 1
print("OU image transport integration guards PASS")
