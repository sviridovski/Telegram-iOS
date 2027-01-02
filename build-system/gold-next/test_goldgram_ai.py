#!/usr/bin/env python3
import pathlib, subprocess, tempfile
root = pathlib.Path(__file__).resolve().parents[2]
s = (root / "submodules/ChatListUI/Sources/GoldgramAI.swift").read_text()
chat = (root / "submodules/TelegramUI/Sources/ChatController.swift").read_text()
protocol = s.split("private enum GoldgramAIProtocol {",1)[1].split("\nfinal class GoldgramAISettings",1)[0]
fixture = '''
let request = GoldgramAIProtocol.request(key:"test",model:"deepseek-chat",prompt:"prompt",draft:"source")!
precondition(request.url?.absoluteString == "https://api.deepseek.com/chat/completions")
precondition(request.httpMethod == "POST")
let obj = try! JSONSerialization.jsonObject(with: request.httpBody!) as! [String:Any]
let messages = obj["messages"] as! [[String:String]]
precondition(messages[0]["content"] == "prompt" && messages[1]["content"] == "source")
precondition(GoldgramAIProtocol.request(key:"test",model:"x",prompt:"p",draft:" ") == nil)
let data = Data(#"{"choices":[{"message":{"content":" answer "}}]}"#.utf8)
precondition(GoldgramAIProtocol.answer(data) == "answer")
precondition(GoldgramAIProtocol.answer(Data("{}".utf8)) == nil)
print("Goldgram #268 native AI request/response fixtures passed")
'''
with tempfile.TemporaryDirectory() as tmp:
    path = pathlib.Path(tmp)/"main.swift"
    path.write_text("import Foundation\n#if canImport(FoundationNetworking)\nimport FoundationNetworking\n#endif\nprivate enum GoldgramAIProtocol {"+protocol+fixture)
    subprocess.run(["swift",str(path)],check=True)
assert "kSecAttrAccessibleWhenUnlockedThisDeviceOnly" in s and "completionHandler(nil)" in s
assert "self.snapshot() == draft" in s and "self.token == token" in s
assert "session?.invalidateAndCancel()" in s and "Передать текст в DeepSeek?" in s
assert "self.goldgramAIEpoch &+= 1" in chat and "interactive: false" in chat
assert "self.presentationInterfaceState.copyProtectionEnabled" in chat
print("Goldgram #268 privacy/lifecycle source contracts passed")

# #270 confirmation policy is native, opt-in, scoped to the installed plugin.
plugins = (root / "submodules/ChatListUI/Sources/GoldgramPlugins.swift").read_text()
policy = plugins.split("private struct GoldgramPluginConfirmationPolicy:",1)[1].split("\nprivate struct GoldgramPluginRecord",1)[0]
fixture = '''
let grants = ["network.fetch", "chat.write"]
precondition(!GoldgramPluginConfirmationPolicy.skipRequest(nil, grants: grants, event: "floating.tap"))
precondition(!GoldgramPluginConfirmationPolicy.skipDraft(nil, grants: grants))
let p = GoldgramPluginConfirmationPolicy(allowRequestWithoutPrompt: true, allowDraftWithoutPreview: true)
precondition(GoldgramPluginConfirmationPolicy.skipRequest(p, grants: grants, event: "floating.tap"))
precondition(GoldgramPluginConfirmationPolicy.skipRequest(p, grants: grants, event: "context.tap"))
precondition(!GoldgramPluginConfirmationPolicy.skipRequest(p, grants: grants, event: "settings.action"))
precondition(!GoldgramPluginConfirmationPolicy.skipRequest(p, grants: [], event: "floating.tap"))
precondition(GoldgramPluginConfirmationPolicy.skipDraft(p, grants: grants))
precondition(!GoldgramPluginConfirmationPolicy.skipDraft(p, grants: []))
let decoded = try! JSONDecoder().decode(GoldgramPluginConfirmationPolicy.self, from: JSONEncoder().encode(p))
precondition(decoded == p)
private struct LegacyRecord: Codable { var confirmationPolicy: GoldgramPluginConfirmationPolicy? }
private let legacy = try! JSONDecoder().decode(LegacyRecord.self, from: Data("{}".utf8))
precondition(legacy.confirmationPolicy == nil)
print("Goldgram #270 confirmation policy fixtures passed")
'''
with tempfile.TemporaryDirectory() as tmp:
    path = pathlib.Path(tmp)/"main.swift"
    path.write_text("import Foundation\nprivate struct GoldgramPluginConfirmationPolicy:"+policy+fixture.replace("let p =", "private let p =").replace("let decoded =", "private let decoded ="))
    subprocess.run(["swift",str(path)],check=True)
# Source contract follows the shared replacement path introduced in #287.
# The native update policy fixture in test_plugin_engine.py also exercises the
# actual consent reset on update and rollback.
replacement = plugins.split("static func replacement(_ current: GoldgramPluginRecord, code: String) -> GoldgramPluginRecord {", 1)[1].split("\n}\n", 1)[0]
assert "next.confirmationPolicy = nil" in replacement
assert "next.enabled = false" in replacement and "next.grants = []" in replacement
assert "let next = GoldgramPluginUpdate.replacement(current, code: code)" in plugins
assert "self.applyReplacement(code, expected: current.code, editor: true)" in plugins
assert "confirmReplacement(previous, expected: p.code, rollback: true)" in plugins
assert "_ = self.applyReplacement(code, expected: expected)" in plugins
assert "p.confirmationPolicy = nil" in plugins
assert "current.code == record.code" in plugins and "current.grants == record.grants" in plugins
assert "personalConsent: self.conversation ? self.personalConsent() : false) && !(payload.flatMap { String(data:$0,encoding:.utf8) }.map(GoldgramPersonalChatRules.Document.requiresConfirmation) ?? false) { send(); return }" in s
assert "policy.skip && !forcePreview" in s and "let deliver = replyInsert ?? insert" in s
assert "snapshot() == draft" in s and "completionHandler(nil)" in s
print("Goldgram #270 confirmation consent source contracts passed")


# #271 routing and three-way settings/storage merge; pure Swift fixtures.
routing = plugins.split("enum GoldgramPluginRouting {",1)[1].split("\nstruct GoldgramPluginRegistration",1)[0]
fixture = '''
let a = UUID(), b = UUID()
let x = GoldgramPluginRouting.actionKey(a, "same:local")
let y = GoldgramPluginRouting.actionKey(b, "same:local")
precondition(x != y)
precondition(GoldgramPluginRouting.splitAction(x)?.0 == a)
precondition(GoldgramPluginRouting.splitAction(x)?.1 == "same:local")
precondition(GoldgramPluginRouting.splitAction("invalid") == nil)
precondition(GoldgramPluginRouting.splitAction(a.uuidString + ":") == nil)
precondition(GoldgramPluginRouting.merge(base:["one":"1"],latest:["one":"1","other":"2"],proposed:["one":"3"]) == ["one":"3","other":"2"])
precondition(GoldgramPluginRouting.merge(base:["one":"1"],latest:["one":"2"],proposed:["one":"3"]) == nil)
precondition(GoldgramPluginRouting.merge(base:["one":"1"],latest:["one":"1","other":"2"],proposed:[:]) == ["other":"2"])
precondition(GoldgramPluginRouting.merge(base:["one":"1"],latest:["one":"2"],proposed:["one":"1"]) == ["one":"2"])
precondition(GoldgramPluginRouting.merge(base:[:], latest:["existing":String(repeating:"x",count:40000)], proposed:["new":String(repeating:"x",count:40000)]) == nil)
var slots = GoldgramPluginExecutionSlots()
let lease = slots.reserve(account:"one",id:a)!
precondition(slots.reserve(account:"one",id:a) == nil)
precondition(slots.reserve(account:"one",id:b) != nil)
precondition(slots.reserve(account:"two",id:a) != nil)
precondition(slots.reserve(account:"one",id:UUID()) != nil)
precondition(slots.reserve(account:"one",id:UUID()) == nil)
slots.release(lease)
precondition(slots.reserve(account:"one",id:a) != nil)
print("Goldgram #271 routing, state merge and independent execution slots passed")
'''
with tempfile.TemporaryDirectory() as tmp:
    path = pathlib.Path(tmp)/"main.swift"
    path.write_text("import Foundation\nenum GoldgramPluginRouting {"+routing+fixture)
    subprocess.run(["swift",str(path)],check=True)
assert "running.count < 4" in plugins and "Self.slots.release(lease)" in plugins
assert "return entries.flatMap" in plugins and "static func selected(account:" not in plugins
assert "GoldgramPluginRouting.splitAction(key)" in s and "GoldgramAIButtonGroup" in chat
assert "pendingAlert = alert" in s and "hit === self ? nil : hit" in s
print("Goldgram #271 multi-plugin source contracts passed")


# #272 exact route allow-list, catalog sanitization, freshness and bounds.
policy = s.split("enum GoldgramNetworkPolicy {",1)[1].split("// BEGIN GOLDGRAM_AI_USAGE_V1",1)[0]
fixture = '''
let root = "https://api.deepseek.com"
precondition(GoldgramNetworkPolicy.route(url:root+"/models",method:"GET",hasBody:false) == .models)
precondition(GoldgramNetworkPolicy.route(url:root+"/user/balance",method:"GET",hasBody:false) == nil)
precondition(GoldgramNetworkPolicy.route(url:root+"/user/balance",method:"GET",hasBody:false,allowBalance:true) == .balance)
precondition(GoldgramNetworkPolicy.route(url:root+"/user/balance",method:"GET",hasBody:true,allowBalance:true) == nil)
precondition(GoldgramNetworkPolicy.route(url:root+"/user/balance?x=1",method:"GET",hasBody:false,allowBalance:true) == nil)
precondition(GoldgramNetworkPolicy.route(url:root+"/models",method:"GET",hasBody:true) == nil)
precondition(GoldgramNetworkPolicy.route(url:root+"/models?secret=x",method:"GET",hasBody:false) == nil)
precondition(GoldgramNetworkPolicy.route(url:root+"/models",method:"POST",hasBody:true) == nil)
precondition(GoldgramNetworkPolicy.route(url:root+"/chat/completions",method:"POST",hasBody:true) == .completion)
precondition(GoldgramNetworkPolicy.route(url:root+"/chat/completions",method:"GET",hasBody:false) == nil)
precondition(GoldgramNetworkPolicy.route(url:"https://api.deepseek.com.evil.example/models",method:"GET",hasBody:false) == nil)
precondition(GoldgramNetworkPolicy.route(url:"http://127.0.0.1/models",method:"GET",hasBody:false) == nil)
precondition(GoldgramNetworkPolicy.modelID("deepseek-flash"))
precondition(!GoldgramNetworkPolicy.modelID("bad id"))
let catalogData = Data(#"{"object":"list","data":[{"id":"test-model","object":"model","name":"Test","context_window":1048576,"max_output_tokens":4096,"input_modalities":["text","image","invalid"],"effort":{"supported_levels":["low","high"],"default_level":"high"},"secret":"drop"},{"id":"test-model","object":"model"},{"id":"bad id","object":"model"}]}"#.utf8)
let models = GoldgramNetworkPolicy.catalog(catalogData)!
precondition(models.count == 1)
precondition(models[0]["id"] as? String == "test-model")
precondition(models[0]["secret"] == nil)
precondition(models[0]["context_window"] as? Int == 1048576)
precondition(models[0]["input_modalities"] as? [String] == ["image","text"])
precondition(GoldgramNetworkPolicy.catalog(Data(#"{"object":"list","data":[]}"#.utf8)) == nil)
precondition(GoldgramNetworkPolicy.catalog(Data(repeating:0,count:131073)) == nil)
precondition(GoldgramNetworkPolicy.fresh(updated:100,now:200))
precondition(!GoldgramNetworkPolicy.fresh(updated:100,now:86500))
precondition(!GoldgramNetworkPolicy.fresh(updated:100,now:99))
print("Goldgram #272 endpoint and catalog fixtures passed")
'''
with tempfile.TemporaryDirectory() as tmp:
    path = pathlib.Path(tmp)/"main.swift"
    path.write_text("import Foundation\nenum GoldgramNetworkPolicy {"+policy+fixture)
    subprocess.run(["swift",str(path)],check=True)
assert 'self.config.readKey() == key' in s and 'GoldgramAINoRedirect()' in s
assert 'self.config.saveCatalog(models)' in s and 'if saved { clearCatalog() }' in s
assert 'modelSource' in plugins and 'refreshModels' in plugins
print("Goldgram #272 catalog and secure transport source contracts passed")


# #274 SSE parser: actual helper source, packet split, CRLF, UTF-8,
# bounded inputs, terminal usage and partial compatibility.
stream = s.split("struct GoldgramStreamOptions:",1)[1].split("// URLSession owns the delegate",1)[0]
fixture = r'''
let options = GoldgramStreamOptions()
precondition(!options.enabled && options.preview && options.reasoning && !options.partial && options.usage)
let encoded = try! JSONEncoder().encode(options)
precondition(try! JSONDecoder().decode(GoldgramStreamOptions.self, from: encoded) == options)
struct OldPluginRecord: Codable { var streamingOptions: GoldgramStreamOptions? }
precondition(try! JSONDecoder().decode(OldPluginRecord.self, from: Data("{}".utf8)).streamingOptions == nil)
// OU display must stay separate from the answer, including length-only stops.
var ouDisplay = GoldgramSSEParser(largeResponse:true,extendedResponse:true)
ouDisplay.displayOUTrace = true
let traceFrames = "data: {\"choices\":[{\"delta\":{\"reasoning_content\":\"Этап \"}}]}\n\ndata: {\"choices\":[{\"delta\":{\"reasoning\":\"2\"}}]}\n\n"
for byte in traceFrames.utf8 { precondition(ouDisplay.feed(Data([byte]))) }
precondition(ouDisplay.ouTrace == "Этап 2" && ouDisplay.text.isEmpty && ouDisplay.thinking)
var exhausted = ouDisplay
precondition(exhausted.feed(Data("data: {\"choices\":[{\"delta\":{},\"finish_reason\":\"length\"}]}\n\ndata: [DONE]\n\n".utf8)))
precondition(exhausted.done && exhausted.reason == "length" && exhausted.text.isEmpty)
var plainOU = GoldgramSSEParser(largeResponse:true)
precondition(plainOU.feed(Data(traceFrames.utf8)) && plainOU.ouTrace.isEmpty)
var projectDS = GoldgramSSEParser(largeResponse:true,extendedResponse:true)
projectDS.displayOUTrace = true
precondition(projectDS.feed(Data(traceFrames.utf8)))
precondition(projectDS.feed(Data("data: {\"choices\":[{\"delta\":{\"content\":\"answer\"},\"finish_reason\":\"stop\"}]}\n\ndata: [DONE]\n\n".utf8)))
precondition(projectDS.done && projectDS.ouTrace == "Этап 2" && projectDS.text == "answer")
let projectJSON = try! JSONSerialization.data(withJSONObject:projectDS.response(partial:false))
precondition(!String(decoding:projectJSON,as:UTF8.self).contains("Этап"))
let bigTrace = "data: {\"choices\":[{\"delta\":{\"reasoning\":\""+String(repeating:"x",count:64000)+"\"}}]}\n\n"
for _ in 0..<5 { precondition(ouDisplay.feed(Data(bigTrace.utf8))) }
precondition(ouDisplay.traceClipped && ouDisplay.ouTrace.utf8.count <= 256 * 1024)
precondition(ouDisplay.feed(Data("data: {\"choices\":[{\"delta\":{\"content\":\"ok\"},\"finish_reason\":\"stop\"}]}\n\ndata: [DONE]\n\n".utf8)))
precondition(ouDisplay.done && ouDisplay.text == "ok" && !ouDisplay.thinking)
let visibleJSON = try! JSONSerialization.data(withJSONObject:ouDisplay.response(partial:false))
precondition(!String(decoding:visibleJSON,as:UTF8.self).contains("Этап") && visibleJSON.count < 1024)
var p = GoldgramSSEParser()
let chunks = ": keepalive\r\n\r\ndata: {\"choices\":[{\"delta\":{\"reasoning_content\":\"private\"}}]}\r\n\r\ndata: {\"choices\":[{\"delta\":{\"content\":\"Привет 🌍\"}}]}\n\n"
for byte in chunks.utf8 { precondition(p.feed(Data([byte]))) }
precondition(p.text == "Привет 🌍" && !p.thinking && !p.done)
precondition(p.feed(Data("data: {\"choices\":[{\"delta\":{},\"finish_reason\":\"stop\"}],\"usage\":{\"total_tokens\":12,\"completion_tokens\":4}}\n\n".utf8)))
precondition(p.usage["total_tokens"] == 12 && !p.done)
precondition(p.feed(Data("data: [DONE]\n\n".utf8)) && p.done)
let result = p.response(partial:false)
precondition(result["goldgram_partial"] as? Bool == false)
let msg = (result["choices"] as! [[String:Any]])[0]["message"] as! [String:String]
precondition(msg["content"] == "Привет 🌍" && msg["reasoning_content"] == nil)
precondition((p.response(partial:true)["choices"] as! [[String:Any]])[0]["finish_reason"] as? String == "cancelled")
var q = GoldgramSSEParser()
precondition(q.feed(Data("data: {\"choices\":[{\"delta\":{\"reasoning_content\":\"private\"}}]}\n\n".utf8)) && q.thinking && q.text.isEmpty)
precondition(!q.feed(Data("data: invalid\n\n".utf8)))
var oversized = GoldgramSSEParser()
precondition(!oversized.feed(Data(repeating:65,count:65537)))
var error = GoldgramSSEParser()
precondition(!error.feed(Data("data: {\"error\":{},\"choices\":[]}\n\n".utf8)))
var incomplete = GoldgramSSEParser()
precondition(incomplete.feed(Data("data: {\"choices\":[]}\n\n".utf8)) && !incomplete.done)
var multi = GoldgramSSEParser()
precondition(multi.feed(Data("data: {\"choices\":\ndata: []}\n\n".utf8)))
var limit = GoldgramSSEParser()
precondition(!limit.feed(Data(repeating:10,count:524289)))
var invalidEnd = GoldgramSSEParser()
precondition(!invalidEnd.feed(Data("data: [DONE]\n\n".utf8)))
var filtered = GoldgramSSEParser()
precondition(!filtered.feed(Data("data: {\"choices\":[{\"finish_reason\":\"content_filter\"}]}\n\n".utf8)))
// Web SSE: final annotations survive, raw tool data and private reasoning do not.
let webFrames = "data: {\"choices\":[{\"delta\":{\"reasoning_content\":\"private\"},\"server_tool_event\":{\"type\":\"call_started\"}}]}\n\ndata: {\"choices\":[{\"delta\":{\"content\":\"Hello \"}}]}\n\ndata: {\"choices\":[{\"delta\":{\"content\":\"world\",\"annotations\":[{\"type\":\"url_citation\",\"url_citation\":{\"url\":\"https://example.com\",\"title\":\"Source\"}},{\"type\":\"url_citation\",\"url_citation\":{\"url\":\"https://example.com\",\"title\":\"Duplicate\"}},{\"type\":\"url_citation\",\"url_citation\":{\"url\":\"javascript:bad\"}}],\"server_tool_calls\":[{\"signature\":\"secret\"}]},\"finish_reason\":\"stop\"}]}\n\ndata: {\"choices\":[],\"usage\":{\"total_tokens\":42}}\n\ndata: [DONE]\n\n"
var webParser = GoldgramSSEParser(webSearch:true)
for byte in webFrames.utf8 { precondition(webParser.feed(Data([byte]))) }
precondition(webParser.done && webParser.text == "Hello world" && webParser.usage["total_tokens"] == 42)
let webMessage = (webParser.response(partial:false)["choices"] as! [[String:Any]])[0]["message"] as! [String:Any]
precondition((webMessage["annotations"] as? [[String:Any]])?.count == 1 && webMessage["server_tool_calls"] == nil && webMessage["reasoning_content"] == nil)
let partialWebMessage = (webParser.response(partial:true)["choices"] as! [[String:Any]])[0]["message"] as! [String:Any]
precondition(partialWebMessage["annotations"] == nil)
var ordinaryParser = GoldgramSSEParser()
precondition(ordinaryParser.feed(Data(webFrames.utf8)))
let ordinaryMessage = (ordinaryParser.response(partial:false)["choices"] as! [[String:Any]])[0]["message"] as! [String:Any]
precondition(ordinaryMessage["annotations"] == nil)
var webLimit = GoldgramSSEParser(webSearch:true)
precondition(!webLimit.feed(Data(repeating:10,count:2097153)))
let longText = String(repeating:"x",count:96*1024)
let longFrame = "data: "+String(data:try! JSONSerialization.data(withJSONObject:["choices":[["delta":["content":longText]]]]),encoding:.utf8)!+"\n\n"
var longPersonal = GoldgramSSEParser(largeResponse:true)
precondition(longPersonal.feed(Data(longFrame.utf8)) && longPersonal.text == longText)
precondition(longPersonal.feed(Data("data: {\"choices\":[{\"finish_reason\":\"length\"}]}\n\ndata: [DONE]\n\n".utf8)) && longPersonal.done && longPersonal.reason == "length")
var shortNative = GoldgramSSEParser()
precondition(!shortNative.feed(Data(longFrame.utf8)))
var hugePersonal = GoldgramSSEParser(largeResponse:true)
precondition(!hugePersonal.feed(Data(repeating:65,count:8*1024*1024+1)))
var extendedPersonal = GoldgramSSEParser(largeResponse:true,extendedResponse:true)
let extendedText = String(repeating:"x",count:384*1024)
let extendedFrame = "data: "+String(data:try! JSONSerialization.data(withJSONObject:["choices":[["delta":["content":extendedText]]]]),encoding:.utf8)!+"\n\n"
precondition(extendedPersonal.feed(Data(extendedFrame.utf8)) && extendedPersonal.text == extendedText)
precondition(!extendedPersonal.feed(Data(longFrame.utf8)) && !extendedPersonal.done && extendedPersonal.text == extendedText)
var oldPersonal = GoldgramSSEParser(largeResponse:true)
precondition(!oldPersonal.feed(Data(extendedFrame.utf8)))
var hugeExtended = GoldgramSSEParser(largeResponse:true,extendedResponse:true)
precondition(!hugeExtended.feed(Data(repeating:65,count:32*1024*1024+1)))
print("Goldgram #274 SSE parser and default options fixtures passed")
'''
with tempfile.TemporaryDirectory() as tmp:
    path = pathlib.Path(tmp)/"main.swift"
    path.write_text("import Foundation\nimport CoreFoundation\nenum GoldgramNetworkPolicy {"+policy+"\n"+s.split("// BEGIN GOLDGRAM_AI_USAGE_V1\n",1)[1].split("// END GOLDGRAM_AI_USAGE_V1",1)[0]+"\nstruct GoldgramStreamOptions:"+stream+fixture)
    subprocess.run(["swift",str(path)],check=True)
assert "streamingOptions() == options" in s and "streamGuard?() == true" in s
assert "task?.cancel(); session?.invalidateAndCancel()" in s
assert "self?.replyProgress" in plugins and "progressHandlers.delete" in plugins
assert "streamingOptions: GoldgramStreamOptions?" in plugins
print("Goldgram #274 lifecycle and policy source contracts passed")


# #275 UI options and bounds (exact native policy source, no UIKit).
ui = plugins.split("struct GoldgramPluginUIOptions:",1)[1].split("\nprivate struct GoldgramPluginRecord",1)[0]
fixture = '''
let options = GoldgramPluginUIOptions()
let actions = [["id":"one","title":"One"],["id":"two","title":"Two"]]
precondition(options.enhanced && options.visibleActions(actions) == actions)
var changed = options
changed.hiddenActions = ["one"]
precondition(changed.visibleActions(actions) == [actions[1]])
changed.contextEnabled = false
precondition(changed.visibleActions(actions).isEmpty)
precondition(try! JSONDecoder().decode(GoldgramPluginUIOptions.self,from:JSONEncoder().encode(changed)) == changed)
precondition(GoldgramPluginUIRules.number(7.3,min:0,max:10,step:0.5) == 7.5)
precondition(GoldgramPluginUIRules.number(100,min:0,max:10,step:0.5) == 10)
precondition(GoldgramPluginUIRules.number(-1,min:0,max:10,step:0.5) == 0)
precondition(GoldgramPluginUIRules.number(.nan,min:0,max:10,step:1) == nil)
precondition(GoldgramPluginUIRules.number(2,min:10,max:0,step:1) == nil)
precondition(GoldgramPluginUIRules.number(2,min:0,max:10,step:0) == nil)
precondition(GoldgramPluginUIRules.text("hello",limit:5) == "hello")
precondition(GoldgramPluginUIRules.text("hello",limit:4) == nil)
precondition(GoldgramPluginUIRules.text(String(repeating:"🌍",count:2100),limit:6000) == nil)
struct OldUIRecord: Codable { var uiOptions: GoldgramPluginUIOptions? }
precondition(try! JSONDecoder().decode(OldUIRecord.self,from:Data("{}".utf8)).uiOptions == nil)
print("Goldgram #275 UI options, action routing and numeric/text bounds passed")
'''
with tempfile.TemporaryDirectory() as tmp:
    path = pathlib.Path(tmp)/"main.swift"
    path.write_text("import Foundation\nstruct GoldgramPluginUIOptions:"+ui+fixture)
    subprocess.run(["swift",str(path)],check=True)
assert "Self.visibleActions(p,account:account,routePeer:routePeer).contains" in plugins and "Self.visibleActions(current,account:account,routePeer:routePeer).contains" in plugins
assert "current.settingsSchema = schema" in plugins and "current.settingsSchema == record.settingsSchema" in plugins
assert "clearSections:" in plugins and 'result["schemaCleared"] as? Bool == true' in plugins
assert "UISwitch()" in plugins and "UISlider()" in plugins and "UIStepper()" in plugins and "UIProgressView(" in plugins
print("Goldgram #275 native UI and hidden-action source contracts passed")

# GoldAPI 1.4 balance and bounded persistent usage ledger policy.
usage_policy = s.split("// BEGIN GOLDGRAM_AI_USAGE_V1\n",1)[1].split("// END GOLDGRAM_AI_USAGE_V1",1)[0]
fixture = r'''
let sample = Data(#"{"is_available":true,"balance_infos":[{"currency":"USD","total_balance":"2.50","granted_balance":"0.50","topped_up_balance":"2.00","secret":"drop"}]}"#.utf8)
let balance = GoldgramAIUsagePolicy.balance(sample)!
precondition(balance["is_available"] as? Bool == true)
let rows = balance["balance_infos"] as! [[String:String]]
precondition(rows[0]["total_balance"] == "2.50" && rows[0]["secret"] == nil)
precondition(GoldgramAIUsagePolicy.balance(Data(#"{"is_available":1,"balance_infos":[]}"#.utf8)) == nil)
precondition(GoldgramAIUsagePolicy.balance(Data(#"{"is_available":true,"balance_infos":[{"currency":"USD","total_balance":"NaN","granted_balance":"0","topped_up_balance":"0"}]}"#.utf8)) == nil)
let usage = GoldgramAIUsagePolicy.tokens(["total_tokens": 10, "prompt_tokens": true, "completion_tokens": -1, "completion_tokens_details":["reasoning_tokens": 2], "secret": 1])
precondition(usage == ["total_tokens":10,"reasoning_tokens":2])
precondition(GoldgramAIUsagePolicy.elapsed(10,now:10.5) == 500)
var ledger = GoldgramAIUsageLedger(data:nil)
for i in 0..<140 { ledger.append(GoldgramAIUsageRecord(timestamp:Double(i),durationMs:10,outcome:"completed",model:"mock",httpStatus:200,tokens:usage)) }
precondition(ledger.records.count == 128 && ledger.records.first?.timestamp == 12)
let restored = GoldgramAIUsageLedger(data:ledger.encoded())
precondition(restored.records.count == 128)
let report = GoldgramAIUsagePolicy.report(restored.records)
precondition(report["requests"] as? Int == 128)
precondition((report["totals"] as? [String:Int64])?["total_tokens"] == 1280)
precondition(report["cost"] is NSNull)
print("Goldgram AI usage/balance native policy passed")
'''
with tempfile.TemporaryDirectory() as tmp:
    path = pathlib.Path(tmp)/"main.swift"
    path.write_text("import Foundation\nimport CoreFoundation\n"+usage_policy+fixture)
    subprocess.run(["swift",str(path)],check=True)
assert 'allowBalance: true, completion: diagnosticNetworkCallback(callback)' in plugins
assert 'else if route != .balance {' in s and 'if self.webConsent() { send(); return }' in s
assert 'let isWeb = conversation && webSearch && route == .completion' in s
assert 'usageStart = nil' in s and 'if route == .completion { self.beginUsage() }' in s

# Finance V2: pure Foundation pricing/aggregation fixture.
finance = s.split("// BEGIN GOLDGRAM_FINANCE_V2\n",1)[1].split("// END GOLDGRAM_FINANCE_V2",1)[0]
record = s.split("struct GoldgramAIUsageRecord: Codable {",1)[1].split("\nstruct GoldgramAIUsageLedger",1)[0]
fixture = r'''
let t = GoldgramFinancePricing.validFrom
func record(_ timestamp: Double, model: String? = "deepseek-flash", outcome: String = "completed", tokens: [String:Int] = ["prompt_tokens":1000,"prompt_cache_hit_tokens":500,"prompt_cache_miss_tokens":500,"completion_tokens":100,"total_tokens":1100]) -> GoldgramAIUsageRecord {
    GoldgramAIUsageRecord(timestamp:timestamp,durationMs:1000,outcome:outcome,model:model,httpStatus:200,tokens:tokens)
}
let price = GoldgramFinancePricing.estimate(record(t))!
precondition(price.low == Decimal(string:"0.0001365")! && price.high == price.low)
let weekday = GoldgramFinancePricing.estimate(record(t + 2*86400 + 2*3600))!
precondition(weekday.high == weekday.low*2)
precondition(GoldgramFinancePricing.estimate(record(t-1)) == nil)
precondition(GoldgramFinancePricing.estimate(record(t+30*86400)) == nil)
precondition(GoldgramFinancePricing.estimate(record(t,model:"unknown")) == nil)
precondition(GoldgramFinancePricing.estimate(record(t,outcome:"partial")) == nil)
precondition(GoldgramFinancePricing.estimate(record(t,tokens:["prompt_tokens":1000])) == nil)
precondition(GoldgramFinancePricing.positive("1.25") == Decimal(string:"1.25"))
precondition(GoldgramFinancePricing.positive("0") == nil && GoldgramFinancePricing.positive("nan") == nil)
var ledger = GoldgramFinanceLedger(data:nil,legacy:[record(t)])
precondition(GoldgramFinanceLedger.totals(ledger.selected(3,now:Date(timeIntervalSince1970:t))).priced == 0)
for _ in 0..<140 { ledger.append(record(t)) }
let totals = GoldgramFinanceLedger.totals(ledger.selected(0,now:Date(timeIntervalSince1970:t)))
precondition(ledger.recent.count == 128 && totals.requests == 141 && totals.priced == 140)
precondition(totals.tokens["total_tokens"] == 155100 && totals.high == price.high * 140)
let restored = GoldgramFinanceLedger(data:try! JSONEncoder().encode(ledger),legacy:[record(t)])
precondition(GoldgramFinanceLedger.totals(restored.selected(0,now:Date(timeIntervalSince1970:t))).requests == 141)
precondition(restored.selected(0,now:Date(timeIntervalSince1970:t+86400)).isEmpty)
precondition(!restored.selected(1,now:Date(timeIntervalSince1970:t+86400)).isEmpty)
ledger.append(record(t+366*86400))
precondition(ledger.days.count == 1)
print("Finance V2: 16 checks passed")
'''
with tempfile.TemporaryDirectory() as tmp:
    path = pathlib.Path(tmp)/"main.swift"
    path.write_text("import Foundation\nstruct GoldgramAIUsageRecord: Codable {"+record+"\n"+finance+fixture)
    subprocess.run(["swift",str(path)],check=True,timeout=90)
assert 'route == .completion && self.config.financeBudgetReached()' in s
assert 'network.fetch(["url":"https://api.deepseek.com/user/balance","method":"GET"],allowBalance:true)' in s
assert 'GoldgramFinanceScreen(config:' in plugins
assert 'GoldgramPluginRun.releaseUpdateLease(lease)' in plugins


# AI Search Foundation: strict provider proposal, local dates, no message history in payload.
search = (root / "submodules/ChatListUI/Sources/GoldgramAuthorSearch.swift").read_text()
planner = search.split("// BEGIN GOLDGRAM_AI_SEARCH_FOUNDATION\n",1)[1].split("// END GOLDGRAM_AI_SEARCH_FOUNDATION",1)[0]
fixture = r'''
var cal = Calendar(identifier:.gregorian); cal.timeZone = TimeZone(secondsFromGMT:0)!
let now = GoldgramAIQueryPlan.day("2026-11-28",calendar:cal)!
private let p = GoldgramAIQueryPlan.parse(#"{"terms":["отпуск","ОТПУСК","график"],"author":"Лёша","relativeDays":7,"source":"all"}"#,now:now,calendar:cal)!
precondition(p.terms == ["отпуск","график"] && p.author == "Лёша" && p.source == 2)
precondition(p.dates!.0 == Int32(GoldgramAIQueryPlan.day("2026-11-22",calendar:cal)!.timeIntervalSince1970))
precondition(p.dates!.1 == Int32(GoldgramAIQueryPlan.day("2026-11-29",calendar:cal)!.timeIntervalSince1970)-1)
precondition(GoldgramAIQueryPlan.parse(#"{"terms":[],"from":"2026-02-30","through":"2026-03-01"}"#) == nil)
precondition(GoldgramAIQueryPlan.parse(#"{"terms":[],"from":"2026-11-30","through":"2026-11-01"}"#) == nil)
precondition(GoldgramAIQueryPlan.parse(#"{"terms":[],"relativeDays":true}"#) == nil)
precondition(GoldgramAIQueryPlan.parse(#"{"terms":[],"relativeDays":2,"relativeMonths":1}"#) == nil)
precondition(GoldgramAIQueryPlan.parse(#"{"terms":[],"peerId":"123"}"#) == nil)
precondition(GoldgramAIQueryPlan.parse(#"{"terms":[],"source":"secret"}"#) == nil)
precondition(GoldgramAIQueryPlan.parse(#"{"terms":[],"event":"edited","media":"photos"}"#) == nil)
precondition(GoldgramAIQueryPlan.parse(#"{"terms":["x","y","z","a","b","c","d"]}"#) == nil)
precondition(GoldgramAIQueryPlan.parse(#"{"terms":[],"author":null,"chat":null}"#) != nil)
precondition(GoldgramAIQueryPlan.parse(#"{"terms":[],"source":"telegram","event":"deleted"}"#) == nil)
precondition(GoldgramAIQueryPlan.parse(#"{"terms":[],"relativeMonths":3}"#,now:now,calendar:cal)!.dates!.0 == Int32(GoldgramAIQueryPlan.day("2026-08-28",calendar:cal)!.timeIntervalSince1970))
precondition(GoldgramAIQueryPlan.response(#"{"choices":[{"finish_reason":"length","message":{"content":"{\"terms\":[]}"}}]}"#) == nil)
precondition(GoldgramAIQueryPlan.response(#"{"choices":[{"finish_reason":"stop","message":{"content":"{\"terms\":[\"x\"]}"}}]}"#)?.terms == ["x"])
precondition(GoldgramAIQueryPlan.query(String(repeating:"a",count:1001)) == nil)
print("AI Search Foundation: 17 checks passed")
'''
with tempfile.TemporaryDirectory() as tmp:
    path = pathlib.Path(tmp)/"main.swift"
    path.write_text("import Foundation\nimport CoreFoundation\n"+planner+fixture)
    subprocess.run(["swift",str(path)],check=True,timeout=90)
assert 'self.config = GoldgramAIConfig(account: id + ".native-search")' in search
assert '["role":"user","content":query]' in search
assert 'self.authorHint = plan.author; self.chatHint = plan.chat' in search
assert 'analyzed,authorHint == nil,chatHint == nil' in search
assert 'self.updateButtons(); self.submit()' in search


# Foundation 2.0: bounded OR terms and actual Unicode ranges.
terms = search.split("// BEGIN GOLDGRAM_SEARCH_TERMS_V2\n",1)[1].split("// END GOLDGRAM_SEARCH_TERMS_V2",1)[0]
fixture = r'''
let base = GoldgramSearchTerms.base("депрессия | тревога | ДЕПРЕССИЯ")
precondition(base == ["депрессия","тревога"])
let expanded = GoldgramSearchTerms.expand(base,morphology:true).terms
precondition(expanded.contains("депрессии") && expanded.contains("депрессией") && expanded.contains("депрессию"))
precondition(GoldgramSearchTerms.expand(base,morphology:false).terms == base)
let text = "😀 Депрессией, депрессии и депрессия. антидепрессия"
let hits = GoldgramSearchTerms.ranges(text,terms:expanded).map { (text as NSString).substring(with:$0) }
precondition(hits == ["Депрессией","депрессии","депрессия"])
precondition(GoldgramSearchTerms.ranges("депрессии",terms:["депрессия"]).isEmpty)
precondition(GoldgramSearchTerms.ranges("ЛЁША",terms:["леша"]).count == 1)
precondition(GoldgramSearchTerms.ranges("рабочий график",terms:["рабочий график"]).count == 1)
precondition(GoldgramSearchTerms.ranges("рабочий новый график",terms:["рабочий график"]).isEmpty)
precondition(GoldgramSearchTerms.snippet(String(repeating:"x ",count:250)+"депрессией",terms:expanded).contains("депрессией"))
precondition(GoldgramSearchTerms.expand(["депрессия","линия","станция","решение","событие","скорость"],morphology:true).terms.count <= GoldgramSearchTerms.limit)
print("Foundation 2.0 search terms: 10 checks passed")
'''
with tempfile.TemporaryDirectory() as tmp:
    path = pathlib.Path(tmp)/"main.swift"
    path.write_text("import Foundation\n"+terms+fixture)
    subprocess.run(["swift",str(path)],check=True,timeout=90)
assert "query: remoteTerm, state: state" in search
assert '"needle": queryTerms[index]' in search
assert "self.remoteIndex == index" in search
assert "private func nextRemoteTerm(" in search
assert "self.localDone.insert(index)" in search
assert "private func resultCard(" in search

controller = (root / "submodules/TelegramUI/Sources/ChatController.swift").read_text()
shared = (root / "submodules/TelegramUI/Sources/SharedAccountContext.swift").read_text()
highlight = (root / "submodules/TelegramUI/Components/Chat/ChatMessageTextBubbleContentNode/Sources/ChatMessageTextBubbleContentNode.swift").read_text()
assert "GoldgramAuthorSearchBridge.nativeSearchJump" in search and "GoldgramAuthorSearchBridge.nativeSearchJump" in shared
assert "controllerInteraction.goldgramSearchHighlight = self.goldgramSearchHighlight" in controller
assert "goldgram?.0 == item.message.id" in highlight
assert "!layout.segments.contains(where: { !$0.spoilers.isEmpty })" in highlight
assert "layout.rangeRects(in:match.range)" in highlight
assert "private final class GoldgramSearchArchivePreview" in search
assert "remoteRequestLimit" in search and "archiveVisited" in search


# AI Intelligence V1: payload limits, source numbering and strict provider references.
intelligence = search.split("// BEGIN GOLDGRAM_INTELLIGENCE_V1\n",1)[1].split("// END GOLDGRAM_INTELLIGENCE_V1",1)[0]
fixture = r'''
private let a = GoldgramIntelligenceRules.Source(date:"2026-11-28T12:00:00Z",text:"Текст")
let payload = GoldgramIntelligenceRules.payload([a],task:0,question:"ignored")!
let object = try! JSONSerialization.jsonObject(with:Data(payload.utf8)) as! [String:Any]
precondition(object["question"] as? String == "")
precondition((object["sources"] as! [[String:Any]])[0]["source"] as? Int == 1)
precondition(GoldgramIntelligenceRules.payload([],task:0,question:"") == nil)
precondition(GoldgramIntelligenceRules.payload(Array(repeating:a,count:20),task:0,question:"") != nil)
precondition(GoldgramIntelligenceRules.payload(Array(repeating:a,count:20),task:2,question:"",groups:Array(repeating:1,count:10)+Array(repeating:2,count:10))?.contains("\"channel\"") == true)
precondition(GoldgramIntelligenceRules.payload([a,a],task:2,question:"",groups:[1,1]) == nil)
precondition(GoldgramIntelligenceRules.payload([a,a],task:2,question:"",groups:[1,5]) == nil)
precondition(GoldgramIntelligenceRules.payload([a,a],task:2,question:"",groups:[1]) == nil)
precondition(GoldgramIntelligenceRules.payload(Array(repeating:.init(date:"x",text:String(repeating:"a",count:2400)),count:20),task:0,question:"") == nil)

precondition(GoldgramIntelligenceRules.payload(Array(repeating:a,count:21),task:0,question:"") == nil)
precondition(GoldgramIntelligenceRules.payload([a],task:5,question:" ") == nil)
precondition(GoldgramIntelligenceRules.payload([a],task:5,question:"Что известно?") != nil)
precondition(GoldgramIntelligenceRules.payload([a],task:6,question:"") == nil)
precondition(GoldgramIntelligenceRules.payload([.init(date:"x",text:String(repeating:"я",count:1201))],task:0,question:"") == nil)
func envelope(_ content:String, finish:String="stop") -> String {
    let v:[String:Any] = ["choices":[["finish_reason":finish,"message":["content":content]]]]
    return String(data:try! JSONSerialization.data(withJSONObject:v),encoding:.utf8)!
}
precondition(GoldgramIntelligenceRules.parse(envelope(#"{"findings":[{"text":"Утверждение","refs":[1,2]}]}"#),count:2)?.first?.refs == [1,2])
precondition(GoldgramIntelligenceRules.parse(envelope(#"{"findings":[{"text":"x","refs":[3]}]}"#),count:2) == nil)
precondition(GoldgramIntelligenceRules.parse(envelope(#"{"findings":[{"text":"x","refs":[20]}]}"#),count:20) != nil)
precondition(GoldgramIntelligenceRules.parse(envelope(#"{"findings":[{"text":"x","refs":[21]}]}"#),count:20) == nil)
precondition(GoldgramIntelligenceRules.parse(envelope(#"{"findings":[{"text":"x","refs":[true]}]}"#),count:2) == nil)
precondition(GoldgramIntelligenceRules.parse(envelope(#"{"findings":[{"text":"x","refs":[1.5]}]}"#),count:2) == nil)
precondition(GoldgramIntelligenceRules.parse(envelope(#"{"findings":[{"text":"x","refs":[]}]}"#),count:2) == nil)
precondition(GoldgramIntelligenceRules.parse(envelope(#"{"findings":[{"text":"x","refs":[1]}]}"#,finish:"length"),count:2) == nil)
precondition(GoldgramIntelligenceRules.channelRejection(broadcast:true,member:true,protected:false) == nil)
precondition(GoldgramIntelligenceRules.channelRejection(broadcast:true,member:false,protected:false) != nil)
precondition(GoldgramIntelligenceRules.channelRejection(broadcast:true,member:true,protected:true) != nil)
precondition(GoldgramIntelligenceRules.channelRejection(broadcast:false,member:true,protected:false) != nil)
precondition(GoldgramIntelligenceRules.channelRejection(broadcast:false,member:false,protected:true) != nil)
precondition(GoldgramIntelligenceRules.channelRejection(broadcast:true,member:false,protected:true) != nil)

private let planned = GoldgramIntelligenceRules.batchRanges(Array(repeating:a,count:20),task:0,question:"")!
precondition(planned == [0..<6,6..<12,12..<18,18..<20])
precondition(planned.flatMap { Array($0) } == Array(0..<20))
precondition(GoldgramIntelligenceRules.batchRanges([],task:0,question:"") == nil)
precondition(GoldgramIntelligenceRules.batchRanges(Array(repeating:a,count:21),task:0,question:"") == nil)
precondition(GoldgramIntelligenceRules.batchRanges([a],task:5,question:" ") == nil)
precondition(GoldgramIntelligenceRules.batchRanges([.init(date:"x",text:String(repeating:"я",count:1201))],task:0,question:"") == nil)
private let escaped = GoldgramIntelligenceRules.Source(date:"x",text:String(repeating:"\u{0001}",count:2400))
private let dense = GoldgramIntelligenceRules.batchRanges(Array(repeating:escaped,count:4),task:0,question:"")!
precondition(dense == [0..<1,1..<2,2..<3,3..<4])
precondition(GoldgramIntelligenceRules.batchRanges(Array(repeating:escaped,count:9),task:0,question:"") == nil)
private let mapped = GoldgramIntelligenceRules.batchFindings(envelope(#"{"findings":[{"text":"claim","refs":[1,2]}]}"#),range:6..<8)!
precondition(mapped.first?.refs == [7,8])
precondition(GoldgramIntelligenceRules.batchFindings(envelope(#"{"findings":[{"text":"x","refs":[3]}]}"#),range:6..<8) == nil)
precondition(GoldgramIntelligenceRules.batchFindings(envelope(#"{"findings":[{"text":"x","refs":[1]}]}"#),range:19..<21) == nil)
precondition(GoldgramIntelligenceRules.batchSummaryPayload(mapped,sourceCount:20,task:0,question:"") != nil)
precondition(GoldgramIntelligenceRules.batchSummaryPayload(mapped,sourceCount:6,task:0,question:"") == nil)
precondition(GoldgramIntelligenceRules.batchSummaryPayload([],sourceCount:20,task:0,question:"") == nil)
precondition(GoldgramIntelligenceRules.batchSummaryFindings(envelope(#"{"findings":[{"text":"summary","refs":[7,8]}]}"#),intermediate:mapped,sourceCount:20)?.first?.refs == [7,8])
precondition(GoldgramIntelligenceRules.batchSummaryFindings(envelope(#"{"findings":[{"text":"invented","refs":[1]}]}"#),intermediate:mapped,sourceCount:20) == nil)
print("AI Intelligence 5.0: 16 bounded batch / reference checks passed")
print("AI Intelligence: extended source bounds and group payload checks passed")
'''
with tempfile.TemporaryDirectory() as tmp:
    path = pathlib.Path(tmp)/"main.swift"
    path.write_text("import Foundation\nimport CoreFoundation\n"+intelligence+fixture)
    subprocess.run(["swift",str(path)],check=True,timeout=90)

# Intelligence 5.0: same selected entries, consent broker and cancellation.
batch_screen = search.split("private final class GoldgramIntelligenceScreen:",1)[1].split("// BEGIN GOLDGRAM_DEEP_SEARCH_V1",1)[0]
assert "GoldgramIntelligenceRules.batchRanges(entries.map { $0.source }" in batch_screen
assert "comparisonChannels.isEmpty,!batchRanges.isEmpty" in batch_screen
assert "self.entries == snapshot && self.batchIndex == index" in batch_screen
assert "self.broker === network" in batch_screen
assert "self.findings.append(contentsOf:mapped); self.batchIndex += 1" in batch_screen
assert "GoldgramIntelligenceRules.batchSummaryPayload(intermediate" in batch_screen
assert "GoldgramIntelligenceRules.batchSummaryFindings(body,intermediate:intermediate" in batch_screen
assert "watch.set(nil); stop(); entries = []; resetBatch()" in batch_screen
assert "self.stop(); self.resetBatch()" in batch_screen
assert "batchAttempts < GoldgramIntelligenceRules.batchMaxAttempts" in batch_screen
assert "Следующий пакет запускается вручную" in batch_screen
print("AI Intelligence 5.0: 11 integration source guards passed")

assert "case .broadcast = channel.info" in search
assert "raw.minAutoremoveOrClearTimeout != nil || raw.autoremoveAttribute != nil" in search
assert "$0.type == .Spoiler" in search
assert "self.entries == snapshot" in search
assert "entries.map { $0.source }" in search
assert "self.config = GoldgramAIConfig(account:account+\".native-search\")" in search
assert "private func toggleIntelligence(" in search

assert "channel.participationStatus == .member" in search
assert "id.peerId.namespace == Namespaces.Peer.CloudChannel" in search
assert "getMessagesLoadIfNecessary([id],strategy:.cloud(skipLocal:false))" in search
assert "screen.intelligenceCheckToken == token && screen.generation == searchToken" in search
assert "finish(GoldgramIntelligenceEntry.rejection" in search
entry = search.split("private struct GoldgramIntelligenceEntry:",1)[1].split("\n}\n",1)[0]
# Scope the privacy contract to this top-level struct, not later unrelated screens.
assert "static func from(context:AccountContext,message:EngineMessage,peer:EnginePeer)" in entry
assert "private final class" not in entry
assert "addressName" not in entry
assert "GoldgramMediaEntry.eligible(message,verifiedPeer:peer)" in entry
assert "raw.isCopyProtected()" in entry


# Deep search: first term across peers, per-dialog / per-term pagination and resumable cursor.
deep = search.split("// BEGIN GOLDGRAM_DEEP_SEARCH_V1\n",1)[1].split("// END GOLDGRAM_DEEP_SEARCH_V1",1)[0]
fixture = r'''
private var q = GoldgramDeepSearchQueue<Int,String>()
q.start(peers:[2,1,2],terms:2)
precondition(q.total == 4 && q.remaining == 4)
precondition(q.next?.peer == 2 && q.next?.term == 0 && q.next?.cursor == nil)
q.advance(nextCursor:"p2t0",completed:false,limited:false)
precondition(q.next?.peer == 1 && q.next?.term == 0 && q.finished == 0 && q.firstPassPeers == [2])
q.advance(nextCursor:nil,completed:true,limited:false)
precondition(q.next?.peer == 2 && q.next?.term == 1 && q.finished == 1 && q.firstPassPeers == [1,2])
q.advance(nextCursor:nil,completed:false,limited:true)
precondition(q.limited == 1 && q.finished == 2)
q.advance(nextCursor:nil,completed:true,limited:false)
precondition(q.next?.peer == 2 && q.next?.term == 0 && q.next?.page == 1 && q.next?.cursor == "p2t0")
q.advance(nextCursor:nil,completed:true,limited:false)
precondition(q.next == nil && q.remaining == 0 && q.finished == 4)
q.start(peers:Array(1...382),terms:9)
precondition(q.total == 3438)
for _ in 0..<120 { q.advance(nextCursor:nil,completed:true,limited:false) }
precondition(q.firstPassPeers.count == 120 && q.next?.peer == 121 && q.next?.term == 0)
for _ in 120..<382 { q.advance(nextCursor:nil,completed:true,limited:false) }
precondition(q.firstPassPeers.count == 382 && q.next?.peer == 1 && q.next?.term == 1)
q.start(peers:Array(1...2000),terms:2)
for _ in 0..<3999 { q.advance(nextCursor:nil,completed:true,limited:false) }
precondition(q.remaining == 1 && q.finished == 3999 && q.next?.peer == 2000 && q.next?.term == 1)
q.advance(nextCursor:nil,completed:true,limited:false)
precondition(q.remaining == 0 && q.finished == q.total)
q.start(peers:[1],terms:0)
precondition(q.next == nil && q.total == 0 && q.firstPassPeers.isEmpty)
print("Deep search queue: 13 checks passed")
'''
with tempfile.TemporaryDirectory() as tmp:
    path = pathlib.Path(tmp)/"main.swift"
    path.write_text("import Foundation\n"+deep+fixture)
    subprocess.run(["swift",str(path)],check=True,timeout=90)
assert "deepQueue.start(peers:deepPeers,terms:queryTerms.count)" in search
assert "query:queryTerms[job.term],state:job.cursor" in search
assert "deepBatchLimit = 480" in search
assert "deepPageLimit = 50" in search
assert "self.deepSerial == serial" in search
assert "self.deepQueue.advance(nextCursor:nextState" in search
assert "pauseDeepForBackground" in search
assert "allowed.contains(job.peer)" in search
assert "UIProgressView(progressViewStyle:.default)" in search
assert "deepProgress.setProgress" in search
assert "UIStackView(arrangedSubviews:[quickButton,deepButton])" in search
assert "submitSearch(deep:true)" in search
assert "if deepRunning { pauseDeepSearch" in search
assert "deepQueue.firstPassPeers.count" in search

# Channel Intelligence 2.0: scope, settings, dashboard and existing consent path.
assert "presentIntelligenceFromController:" in search
assert "intelligenceOnly:true" in search
assert "candidates.filter { GoldgramIntelligenceEntry.channelRejection($0) == nil }" in search
assert "chosenChat = channel.id; chosenChatName = channel.compactDisplayTitle" in search
assert "message.id.peerId == channel.id" in search
assert "GoldgramIntelligenceEntry.rejection(context:context,message:message,peer:message.enginePeers[channel.id] ?? channel)" in search
assert "channelOnly:intelligenceChannel != nil" in search
assert "self.authorHint = nil; self.chatHint = nil" in search
assert "topic:scoped ? (channelOptions?.topic ?? term) : nil,coverage:coverage" in search
assert "if scoped && (remoteBusy || deepRunning || deepCanContinue) { stopSearch() }" in search
assert "intelligenceChannel == nil ? deepBatchLimit : 60" in search
assert "self.intelligenceChannel == nil ? self.deepPageLimit : 10" in search
assert "settingsOnly:true" in search
mx_recipe = (root / "build-system/gold-next/prepare_mx.py").read_text()
assert "identifier:35 compact:NO" in mx_recipe and "presentIntelligenceFromController:" in mx_recipe
print("Channel Intelligence 2.0: 14 source contract checks passed")

# IC 6.0: navigation-only hub and explicit comparison entry.
center = search.split("private func renderCenter() {",1)[1].split("private func pickChannel()",1)[0]
center_home = search.split("private final class GoldgramIntelligenceHome:",1)[1].split("// BEGIN GOLDGRAM_COMMENTS_V1",1)[0]
for tile in ["AI Search","Channel Intelligence","AI Compare","Comments Intelligence","Deep Analysis","Модель и финансы"]:
    assert center.count('button("'+tile+'"') == 1
assert "mode:Mode = .center" in center_home
assert "if mode == .center { renderCenter(); return }" in center_home
assert "guard mode == .center,active,broker == nil,let nav = navigationController" in center_home
assert "nav.transitionCoordinator == nil" in center_home
assert "nav.pushViewController(destination,animated:true)" in center_home
assert center.count("guard let self,self.active else { return }") == 6
assert center.count("GoldgramUnifiedSearchScreen(context:self.context,chatId:nil)") == 2
assert "GoldgramIntelligenceHome(context:self.context,mode:.channel)" in center
assert "GoldgramIntelligenceHome(context:self.context,mode:.compare)" in center
assert "GoldgramCommentsScreen(context:self.context)" in center
assert "settingsOnly:true" in center
assert "(mode != .compare || !additionalChannels.isEmpty)" in center_home
assert "network.fetch" not in center and "GoldgramPluginNetwork(" not in center
print("AI Intelligence 6.0: center navigation source checks passed")


# Channel Intelligence 2.1 automatic selection: compile the pure model and test actual rules.
sample = search.split("// BEGIN GOLDGRAM_CHANNEL_SAMPLE_V1\n",1)[1].split("// END GOLDGRAM_CHANNEL_SAMPLE_V1",1)[0]
fixture = r'''
precondition(GoldgramChannelSample.candidates([Int](),limit:8).isEmpty)
precondition(GoldgramChannelSample.candidates([1,2],limit:4).isEmpty)
precondition(GoldgramChannelSample.candidates([1,1],limit:3) == [1])
precondition(GoldgramChannelSample.candidates([1,2],limit:3) == [1,2])
precondition(Array(GoldgramChannelSample.candidates(Array(1...100),limit:3).prefix(3)) == [1,50,100])
precondition(GoldgramChannelSample.candidates(Array(1...100),limit:8).count == 24)
precondition(Set(GoldgramChannelSample.candidates(Array(1...100),limit:8)).count == 24)
precondition(GoldgramChannelSample.candidates([1,2,2,3,4,5],limit:5) == [1,2,3,4,5])
precondition(GoldgramChannelSample.candidates(Array(1...100),limit:20).count == 60)
precondition(GoldgramChannelSample.roundRobin([[1,2,3],[11,12,13]],limit:4) == [1,11,2,12])
precondition(GoldgramChannelSample.balanced([Array(1...100),Array(101...200)],limit:20).count == 20)
precondition(GoldgramChannelSample.balanced([[1],[11,12,13,14,15,16]],limit:6).count == 4)
precondition(GoldgramChannelSample.balanced([[1,2],[]],limit:4) == [1,2])
precondition(GoldgramChannelSample.topic("  Новости  ") == "Новости")
precondition(GoldgramChannelSample.topic(" \n ") == nil)
precondition(GoldgramChannelSample.topic("a\nb") == nil)
precondition(GoldgramChannelSample.topic(String(repeating:"a",count:201)) == nil)
precondition(GoldgramChannelSample.topic(String(repeating:"😀",count:129)) == nil)
print("Channel Intelligence sample and balanced comparison checks passed")
'''
with tempfile.TemporaryDirectory() as tmp:
    path = pathlib.Path(tmp)/"main.swift"
    path.write_text("import Foundation\n"+sample+fixture)
    subprocess.run(["swift",str(path)],check=True,timeout=90)

assert "title = \"AI Channel Intelligence\"" in search
assert "pair(button(\"Канал\"" in search
assert "pair(button(\"Публикации\"" in search
assert "pair(button(\"Словоформы\"" in search
assert "button(\"Найти и проанализировать\"" in search
assert "private var synonyms = true" in search
assert "private var morphology = true" in search
assert "GoldgramChannelSample.candidates(chronological,limit:self.sampleLimit)" in search
assert "toggleIntelligence(id,automatic:true)" in search
assert "guard generation == token,autoSampleRunning" in search
assert "self.autoSampleFailed += 1" in search
assert "autoSampleRunning = false; autoSampleCandidates.removeAll()" in search
assert "guard deepCanContinue,deepActive,!semanticBusy" in search
assert "if !success { self.autoSampleFailed += 1 }" in search
assert "guard synonyms else { launch(channel,topic:topic,terms:original); return }" in search
assert "GoldgramSearchTerms.base((original+plan.terms).joined(separator:\"|\"))" in search
assert "\"content\":topic" in search
assert "self.entries == snapshot" in search
assert "if channelOptions != nil && (semanticBusy || remoteBusy) { stopSearch() }" in search
assert "let options = GoldgramChannelOptions(topic:topic,terms:terms.joined(separator:\" | \")" in search

# Channel Intelligence 2.2: strict semantic classification, full-source bounds and candidate priority.
semantic = search.split("// BEGIN GOLDGRAM_SEMANTIC_V1\n",1)[1].split("// END GOLDGRAM_SEMANTIC_V1",1)[0]
fixture = r'''
func envelope(_ content:String, finish:String="stop") -> String {
    let v:[String:Any] = ["choices":[["finish_reason":finish,"message":["content":content]]]]
    return String(data:try! JSONSerialization.data(withJSONObject:v),encoding:.utf8)!
}
precondition(GoldgramSemanticRules.priority(topic:"Рост цен на жильё",text:"Цены на жильё выросли") > GoldgramSemanticRules.priority(topic:"Рост цен на жильё",text:"Цены на овощи выросли"))
precondition(GoldgramSemanticRules.priority(topic:"Рост цен на жильё",text:"Рост цен на жильё") > GoldgramSemanticRules.priority(topic:"Рост цен на жильё",text:"Рост и цены, жильё"))
precondition(GoldgramSemanticRules.payload(topic:"Тема",texts:["Полный текст"]) != nil)
precondition(GoldgramSemanticRules.payload(topic:"Тема",texts:[]) == nil)
precondition(GoldgramSemanticRules.payload(topic:"Тема",texts:Array(repeating:"x",count:17)) == nil)
precondition(GoldgramSemanticRules.payload(topic:"Тема",texts:[String(repeating:"я",count:1201)]) == nil)
precondition(GoldgramSemanticRules.payload(topic:"Тема",texts:Array(repeating:String(repeating:"x",count:2400),count:16)) == nil)
precondition(GoldgramSemanticRules.parse(envelope(#"{"grades":[{"source":2,"grade":0},{"source":1,"grade":2}]}"#),count:2) == [2,0])
precondition(GoldgramSemanticRules.parse(envelope(#"{"grades":[{"source":1,"grade":1}]}"#),count:1) == [1])
precondition(GoldgramSemanticRules.parse(envelope(#"{"grades":[{"source":1,"grade":2},{"source":1,"grade":0}]}"#),count:2) == nil)
precondition(GoldgramSemanticRules.parse(envelope(#"{"grades":[{"source":3,"grade":2}]}"#),count:1) == nil)
precondition(GoldgramSemanticRules.parse(envelope(#"{"grades":[{"source":1,"grade":true}]}"#),count:1) == nil)
precondition(GoldgramSemanticRules.parse(envelope(#"{"grades":[{"source":1,"grade":2.5}]}"#),count:1) == nil)
precondition(GoldgramSemanticRules.parse(envelope(#"{"grades":[{"source":1,"grade":3}]}"#),count:1) == nil)
precondition(GoldgramSemanticRules.parse(envelope(#"{"grades":[]}"#),count:1) == nil)
precondition(GoldgramSemanticRules.parse(envelope(#"{"grades":[{"source":1,"grade":2}]}"#,finish:"length"),count:1) == nil)
print("Channel semantic rules: 16 checks passed")
'''
with tempfile.TemporaryDirectory() as tmp:
    path = pathlib.Path(tmp)/"main.swift"
    path.write_text("import Foundation\nimport CoreFoundation\n"+semantic+fixture)
    subprocess.run(["swift",str(path)],check=True,timeout=90)

assert "GoldgramSemanticRules.priority(topic:options.topic,text:message.text)" in search
assert "GoldgramSemanticRules.payload(topic:topic,texts:batch.map { $0.source.text })" in search
assert "values.compactMap({ $0 }) == batch" in search
assert "self.semanticFresh && self.semanticEntries == batch" in search
assert "grades[$0.offset] == 2" in search
assert "semanticEvaluated.formUnion(batch.map { $0.id })" in search
assert "!semanticEvaluated.contains($0.id)" in search
assert "if let semanticMatches { order = order.filter { semanticMatches.contains($0) } }" in search
assert "semanticMatches?.contains(id) != true" in search
assert "channelOptions != nil && semanticMatches == nil" in search
assert "semanticWatchToken == serial" in search
assert "semanticBroker?.cancel()" in search
assert "semanticEntries.append(entry)" in search
assert "Кандидат · смысл ещё не проверен" in search
assert "Проверить смысл / ещё" in search
assert "semanticEvaluated.removeAll()" in search

# #309 native Intelligence source handoff: same report, modal chain and live recheck.
assert "presentPersonal(GoldgramIntelligenceHome(context:context),from:controller)" in search
assert "public static var nativeNestedSearchJump" in search
assert "chain.last === navigation" in search
assert "root.dismiss(animated:true)" in search
assert "navigation.topViewController === screen" in search
assert "return self.jump(id,from:report)" in search
assert "openAfterPreview(entry,attempt:0)" in search
assert "if !sourceHandoff { entries = []; findings = []; ready = false }" in search
assert "watch.set(nil); ready = false" in search
assert "didReturn()" in search
assert "sourceOffset = scroll.contentOffset" in search
assert "if !self.entries.isEmpty && self.entries != next" in search
assert "restoreSearchPresentation(root:root,chain:chain" in search
assert "if handingOff || returnOffset != nil" in search
assert "GoldgramAuthorSearchBridge.nativeNestedSearchJump =" in shared
assert "modalChain:chain" in shared
assert "GoldgramAuthorSearchBridge.restoreSearchPresentation(root:presenter,chain:chain" in shared
assert "chain.allSatisfy({ $0.presentingViewController == nil && $0.presentedViewController == nil })" in shared
assert "presenter.present(self.archiveNavigation, animated: false)" in shared

# #310: explicit weak screen capture in both nested closures (Swift 6 compiler).
assert "root.dismiss(animated:true) { [weak self, weak screen] in" in search
assert "{ [weak self,weak screen] restored in" in search

# AI Compare scope and actual enlarged selection contracts.
assert "static let maxSources = 20" in search
assert "static let limits = [3,5,8,12,16,20]" in search
assert "comparisonChannels.first(where:{ $0.id == message.id.peerId })" in search
assert "allowed = Set(peers); total = peers.count; pending = peers" in search
assert "GoldgramChannelSample.roundRobin(groups,limit:GoldgramSemanticRules.maxCandidates)" in search
assert "GoldgramChannelSample.balanced(groups,limit:self.sampleLimit)" in search
assert "Set(groups).count != comparisonChannels.count" in search
assert "groups:groups" in search
assert "GoldgramIntelligenceRules.comparePrompt" in search

# Picker returns EnginePeer? even in intelligence-only mode. Unwrap before ID access.
assert "choose: @escaping (EnginePeer?) -> Void" in search
assert "guard let self,self.valid,let peer,GoldgramIntelligenceEntry.channelRejection(peer) == nil else { return }" in search
assert "guard let self,self.valid,let peer,GoldgramIntelligenceEntry.channelRejection(peer) == nil,\n                  self.channel?.id != peer.id," in search

# AI Comments: pure batching, minimized payload and strict aggregate validation.
comments = search.split("// BEGIN GOLDGRAM_COMMENTS_V1\n",1)[1].split("// END GOLDGRAM_COMMENTS_V1",1)[0]
fixture = r'''
func envelope(_ content:String) -> String {
    String(data:try! JSONSerialization.data(withJSONObject:["choices":[["finish_reason":"stop","message":["content":content]]]]),encoding:.utf8)!
}
precondition(GoldgramCommentsRules.minimized("hello @user https://t.me/example") == "hello [скрыто] [скрыто]")
precondition(GoldgramCommentsRules.minimized(String(repeating:"x",count:6001)) == nil)
precondition(GoldgramCommentsRules.payload(post:"news",comments:[]) == nil)
precondition(GoldgramCommentsRules.batchSize(post:"news",remaining:Array(repeating:"ok",count:100)) == 30)
precondition(GoldgramCommentsRules.batchSize(post:"news",remaining:Array(repeating:String(repeating:"x",count:6000),count:30)) == 3)
private let batch = GoldgramCommentsRules.parse(envelope(#"{"counts":[1,2,0,1],"themes":["topic"],"disagreements":[],"repeated":[]}"#),count:4)!
precondition(GoldgramCommentsRules.totals([batch,batch]) == [2,4,0,2])
precondition(GoldgramCommentsRules.parse(envelope(#"{"counts":[true,2,0,1],"themes":[],"disagreements":[],"repeated":[]}"#),count:4) == nil)
precondition(GoldgramCommentsRules.parse(envelope(#"{"counts":[1,2,0,1],"themes":[],"disagreements":[],"repeated":[]}"#),count:5) == nil)
precondition(GoldgramCommentsRules.unique(["Topic","topic","other"]) == ["Topic","other"])
print("Goldgram AI Comments V1: batch bounds, aggregate accounting, minimization and parser passed")
'''
with tempfile.TemporaryDirectory() as tmp:
    path = pathlib.Path(tmp)/"main.swift"
    path.write_text("import Foundation\nimport CoreFoundation\n"+comments+fixture)
    subprocess.run(["swift",str(path)],check=True,timeout=90)
assert "thread.channelMessageId == post.id,thread.peerId == group" in search
assert "goldgramDiscussionReplies(peerId:thread.peerId,threadId:thread.threadId,state:previous)" in search
assert "self.seen.insert(message.id).inserted" in search
assert "self.processed += count" in search
assert "self.processed == offset" in search
assert "GoldgramCommentsRules.maxRequestsPerRun" in search
assert "scopeOK && self.serial == token" in search
assert "GoldgramCommentsScreen(context:self.context)" in search


# Personal AI 4.1: exact standalone native rules and ordinary worker isolation.
personal_chat = s.split("// BEGIN GOLDGRAM_PERSONAL_CHAT_V1\n",1)[1].split("// END GOLDGRAM_PERSONAL_CHAT_V1",1)[0]
personal_fixture = r'''
let prompt = "Personal prompt"
var thread = GoldgramPersonalChatRules.Thread(profileID:"wsp1", model:"deepseek-flash", mode:"smart")
let readExcerpt = String(repeating:"я",count:11000)
precondition(GoldgramPersonalChatRules.request(thread:thread,prompt:"p",question:readExcerpt,projectRead:true) != nil)
precondition(GoldgramPersonalChatRules.request(thread:thread,prompt:"p",question:readExcerpt) == nil)
precondition(GoldgramPersonalChatRules.request(thread:thread,prompt:"p",question:readExcerpt+"!",projectRead:true) == nil)

let one = GoldgramPersonalChatRules.request(thread:thread,prompt:prompt,question:"first")!
precondition(one.pairs == 0 && one.available == 0)
thread.turns.append(.init(question:"first",answer:"answer one",truncated:false))
let two = GoldgramPersonalChatRules.request(thread:thread,prompt:prompt,question:"second")!
let data = try! JSONSerialization.jsonObject(with:Data(two.body.utf8)) as! [String:Any]
let rows = data["messages"] as! [[String:String]]
let photoBody = Data(two.body.utf8)
precondition(GoldgramPersonalChatRules.withPhoto(photoBody,nil) == photoBody)
precondition(GoldgramPersonalChatRules.withPhoto(photoBody,Data([0,1])) == nil)
precondition(GoldgramPersonalChatRules.withPhoto(photoBody,Data(repeating:255,count:2097153)) == nil)
let photoJSON = GoldgramPersonalChatRules.withPhoto(photoBody,Data([255,216,255,217]))!
let photoObject = try! JSONSerialization.jsonObject(with:photoJSON) as! [String:Any]
let photoRows = photoObject["messages"] as! [[String:Any]]
precondition(photoRows.count == rows.count && photoRows[1]["content"] as? String == "first")
let photoParts = photoRows.last!["content"] as! [[String:Any]]
precondition(photoParts[0]["text"] as? String == "second" && photoParts[1]["type"] as? String == "image_url")
precondition(GoldgramPersonalChatRules.cleanMessages(photoRows,conversation:true) == nil)
precondition(rows.map{$0["role"]!} == ["system","user","assistant","user"])
precondition(rows[2]["content"] == "answer one" && rows[3]["content"] == "second")
precondition(GoldgramPersonalChatRules.cleanMessages(rows,conversation:false) == nil)
precondition(GoldgramPersonalChatRules.cleanMessages(rows,conversation:true)?.count == 4)
precondition(GoldgramPersonalChatRules.cleanMessages([rows[0],rows[2]],conversation:true) == nil)
precondition(GoldgramPersonalChatRules.cleanMessages([rows[0],["role":"user","content":"question","name":"extra"]],conversation:true) == nil)
precondition(GoldgramPersonalChatRules.request(thread:thread,prompt:prompt,question:String(repeating:"я",count:4001)) == nil)
precondition(GoldgramPersonalChatRules.request(thread:thread,prompt:prompt,question:"first",replacingLast:true)?.pairs == 0)
for i in 0..<20 { thread.turns.append(.init(question:"question \(i)",answer:"answer \(i)",truncated:false)) }
let bounded = GoldgramPersonalChatRules.request(thread:thread,prompt:prompt,question:"next")!
precondition(bounded.pairs == 12 && bounded.available == 21)
// Personal AI 5.1: extended context is selectable, with the original byte limits.
var expanded = GoldgramPersonalChatRules.Thread(profileID:"friend",model:"deepseek-flash",mode:"fast")
var expandedPrefs = GoldgramPersonalChatRules.Preferences()
expandedPrefs.contextPairs = 48
expanded.preferences = expandedPrefs
for i in 0..<50 { expanded.turns.append(.init(question:"q\(i)",answer:"a\(i)",truncated:false)) }
let expandedRequest = GoldgramPersonalChatRules.request(thread:expanded,prompt:prompt,question:"new")!
precondition(expandedRequest.pairs == 48 && expandedRequest.available == 50)
let expandedJSON = try! JSONSerialization.jsonObject(with:Data(expandedRequest.body.utf8)) as! [String:Any]
let expandedRows = expandedJSON["messages"] as! [[String:String]]
precondition(expandedRows.count == 98 && expandedRows[1]["content"] == "q2" && expandedRows[96]["content"] == "a49")
precondition(GoldgramPersonalChatRules.cleanMessages(expandedRows,conversation:true)?.count == 98)
precondition(GoldgramPersonalChatRules.cleanMessages(expandedRows,conversation:false) == nil)
let oversizedRows = [expandedRows[0],["role":"user","content":"extra"],["role":"assistant","content":"extra"]] + Array(expandedRows.dropFirst())
precondition(GoldgramPersonalChatRules.cleanMessages(oversizedRows,conversation:true) == nil)
// Only the native Workspace can select adaptive history. Existing callers stay bounded.
let mindExpanded = GoldgramPersonalChatRules.request(thread:expanded,prompt:prompt,question:"new",adaptiveMind:true)!
precondition(mindExpanded.pairs == 50 && mindExpanded.available == 50)
precondition(GoldgramPersonalChatRules.cleanMessages(oversizedRows,conversation:true,adaptiveMind:true)?.count == 100)
precondition(GoldgramPersonalChatRules.cleanMessages(oversizedRows,conversation:false,adaptiveMind:true) == nil)
let expandedBook = GoldgramPersonalChatRules.Book(active:expanded.id,threads:[expanded])
precondition(GoldgramPersonalChatRules.read(GoldgramPersonalChatRules.encode(expandedBook)!)?.threads.first?.preferences?.contextPairs == 48)
expanded.turns = Array(repeating:.init(question:String(repeating:"я",count:500),answer:String(repeating:"x",count:2000),truncated:false),count:50)
let byteLimited = GoldgramPersonalChatRules.request(thread:expanded,prompt:prompt,question:"new")!
precondition(GoldgramPersonalChatRules.request(thread:expanded,prompt:prompt,question:"new",adaptiveMind:true)?.pairs == 9)
precondition(byteLimited.pairs == 9 && byteLimited.body.utf8.count <= 48000)
precondition(GoldgramPersonalChatRules.request(thread:expanded,prompt:prompt,question:"new",replacingLast:true)?.available == 49)

thread.turns.append(.init(question:"large",answer:String(repeating:"x",count:30000),truncated:false))
precondition(GoldgramPersonalChatRules.request(thread:thread,prompt:prompt,question:"next")?.pairs == 0)
let book = GoldgramPersonalChatRules.Book(active:thread.id,threads:[thread])
let encoded = GoldgramPersonalChatRules.encode(book)!
precondition(GoldgramPersonalChatRules.read(encoded)?.threads.first?.turns.count == 22)
precondition(GoldgramPersonalChatRules.read(Data("broken".utf8)) == nil)
precondition(GoldgramPersonalChatRules.read(Data(repeating:0,count:512*1024+1)) == nil)
precondition(GoldgramPersonalChatRules.encode(.init(active:UUID(),threads:[thread])) == nil)
let success = #"{"choices":[{"message":{"role":"assistant","content":"answer"},"finish_reason":"stop"}]}"#
precondition(GoldgramPersonalChatRules.response(["status":200,"body":success])?.answer == "answer")
precondition(GoldgramPersonalChatRules.response(["status":400,"body":success]) == nil)
precondition(GoldgramPersonalChatRules.response(["status":200,"body":success.replacingOccurrences(of:"stop",with:"length")])?.truncated == true)
let partial = #"{"goldgram_partial":true,"choices":[{"message":{"role":"assistant","content":"part"},"finish_reason":"cancelled"}]}"#
precondition(GoldgramPersonalChatRules.response(["status":200,"body":partial])?.partial == true)
// Legacy Codable book has neither preference nor direct-send keys.
precondition(GoldgramPersonalChatRules.read(encoded)?.directSend == nil)
precondition(GoldgramPersonalChatRules.read(encoded)?.threads.first?.preferences == nil)
var settings = GoldgramPersonalChatRules.Preferences.inherited(["temperature":9,"asstTone":8,"asstLength":"long","asstEmoji":false],streaming:false,partial:true)
precondition(settings.valid && settings.creativity == 9 && settings.liveliness == 8 && settings.length == "long" && !settings.emoji && !settings.streaming && settings.partial)
settings.emotion = 9; settings.contextPairs = 0; settings.maxTokens = 512
precondition(settings.style.contains("Живой") && settings.style.contains("Выраженная эмоциональность") && settings.style.contains("Развёрнуто") && settings.style.contains("Без эмодзи"))
var styledThread = GoldgramPersonalChatRules.Thread(profileID:"friend",model:"deepseek-flash",mode:"fast",preferences:settings)
styledThread.turns = [.init(question:"old",answer:"old answer",truncated:false)]
let styledRequest = GoldgramPersonalChatRules.request(thread:styledThread,prompt:settings.style,question:"new")!
let styledJSON = try! JSONSerialization.jsonObject(with:Data(styledRequest.body.utf8)) as! [String:Any]
precondition(styledRequest.pairs == 0 && styledRequest.available == 1)
precondition(styledJSON["temperature"] as? Double == 0.9 && styledJSON["max_tokens"] as? Int == 512)
let styledBook = GoldgramPersonalChatRules.Book(active:styledThread.id,threads:[styledThread],directSend:true)
let restored = GoldgramPersonalChatRules.read(GoldgramPersonalChatRules.encode(styledBook)!)!
precondition(restored.directSend == true && restored.threads.first?.preferences == settings)
settings.contextPairs = 49; styledThread.preferences = settings
precondition(!settings.valid && GoldgramPersonalChatRules.request(thread:styledThread,prompt:"p",question:"q") == nil)
precondition(GoldgramPersonalChatRules.encode(.init(active:styledThread.id,threads:[styledThread])) == nil)
for ordinary in [false,true] {
    for personal in [false,true] {
        precondition(GoldgramPersonalChatRules.canSkipConfirmation(conversation:false,completion:true,ordinaryConsent:ordinary,personalConsent:personal) == ordinary)
        precondition(GoldgramPersonalChatRules.canSkipConfirmation(conversation:true,completion:true,ordinaryConsent:ordinary,personalConsent:personal) == personal)
        precondition(!GoldgramPersonalChatRules.canSkipConfirmation(conversation:true,completion:false,ordinaryConsent:ordinary,personalConsent:personal))
    }
}
// Personal AI 4.3 — optional legacy field, explicit per-dialog/per-note transfer and quotas.
precondition(GoldgramPersonalChatRules.read(encoded)?.threads.first?.memory == nil)
typealias ChatMemory = GoldgramPersonalChatRules.Memory
var mem = ChatMemory()
precondition(mem.valid && mem.includedCount == 0 && mem.promptSuffix() == "")
mem.notes = [.init(text:"remember blue"), .init(text:"excluded red",included:false)]
var memoryThread = GoldgramPersonalChatRules.Thread(profileID:"friend",model:"deepseek-flash",mode:"fast",memory:mem)
let localOnly = GoldgramPersonalChatRules.request(thread:memoryThread,prompt:prompt,question:"q")!
precondition(localOnly.memoryCount == 0 && !localOnly.body.contains("remember blue"))
mem.enabled = true; memoryThread.memory = mem
let withMemory = GoldgramPersonalChatRules.request(thread:memoryThread,prompt:prompt,question:"q")!
let memoryJSON = try! JSONSerialization.jsonObject(with:Data(withMemory.body.utf8)) as! [String:Any]
let memoryRows = memoryJSON["messages"] as! [[String:String]]
precondition(withMemory.memoryCount == 1 && memoryRows[0]["content"]!.contains("remember blue") && !withMemory.body.contains("excluded red"))
precondition(memoryRows.map{$0["role"]!} == ["system","user"])
var zeroContext = GoldgramPersonalChatRules.Preferences(); zeroContext.contextPairs = 0
memoryThread.preferences = zeroContext
memoryThread.turns.append(.init(question:"old",answer:"old answer",truncated:false))
precondition(GoldgramPersonalChatRules.request(thread:memoryThread,prompt:prompt,question:"q")?.memoryCount == 1)
precondition(GoldgramPersonalChatRules.request(thread:memoryThread,prompt:prompt,question:"q")?.pairs == 0)
precondition(GoldgramPersonalChatRules.request(thread:memoryThread,prompt:prompt,question:"old",replacingLast:true)?.memoryCount == 1)
let otherThread = GoldgramPersonalChatRules.Thread(profileID:"friend",model:"deepseek-flash",mode:"fast")
let memoryBook = GoldgramPersonalChatRules.Book(active:memoryThread.id,threads:[memoryThread,otherThread],directSend:true)
let restoredMemoryBook = GoldgramPersonalChatRules.read(GoldgramPersonalChatRules.encode(memoryBook)!)!
precondition(restoredMemoryBook.threads[0].memory == mem && restoredMemoryBook.threads[1].memory == nil)
precondition(restoredMemoryBook.threads[0].turns.count == 1 && restoredMemoryBook.directSend == true)
precondition(!GoldgramPersonalChatRules.request(thread:otherThread,prompt:prompt,question:"q")!.body.contains("remember blue"))
mem.notes[0].included = false; memoryThread.memory = mem
precondition(GoldgramPersonalChatRules.request(thread:memoryThread,prompt:prompt,question:"q")?.memoryCount == 0)
mem.notes[0].included = true; mem.notes[0].text = "updated"; memoryThread.memory = mem
precondition(GoldgramPersonalChatRules.request(thread:memoryThread,prompt:prompt,question:"q")!.body.contains("updated"))
mem.enabled = false; memoryThread.memory = mem
precondition(!GoldgramPersonalChatRules.request(thread:memoryThread,prompt:prompt,question:"q")!.body.contains("updated"))
mem.enabled = true; mem.notes.removeAll(); memoryThread.memory = mem
precondition(GoldgramPersonalChatRules.request(thread:memoryThread,prompt:prompt,question:"q")?.memoryCount == 0)
mem.notes = [.init(text:" ")]; precondition(!mem.valid)
mem.notes = [.init(text:String(repeating:"я",count:501))]; precondition(!mem.valid)
mem.notes = Array(repeating:.init(text:"x"),count:21); precondition(!mem.valid)
mem.notes = Array(repeating:.init(text:String(repeating:"x",count:1000)),count:6); precondition(!mem.valid)
mem.notes = [.init(text:String(repeating:"\u{0001}",count:1000))]; precondition(!mem.valid)
memoryThread.memory = mem
precondition(GoldgramPersonalChatRules.request(thread:memoryThread,prompt:prompt,question:"q") == nil)
precondition(GoldgramPersonalChatRules.encode(.init(active:memoryThread.id,threads:[memoryThread])) == nil)
print("Personal chat memory: opt-in, isolation, revocation and quota checks passed")
// Personal AI 4.4: old history, local search, pin ordering, non-destructive fork, fenced display.
precondition(GoldgramPersonalChatRules.read(encoded)?.threads.first?.customTitle == nil)
precondition(GoldgramPersonalChatRules.read(encoded)?.threads.first?.pinned == nil)
typealias ChatRules = GoldgramPersonalChatRules
var first = ChatRules.Thread(profileID:"friend",model:"deepseek-flash",mode:"fast",memory:ChatRules.Memory(enabled:true,notes:[.init(text:"secret note")]),customTitle:"Рабочий",pinned:true)
first.turns = [.init(question:"Первая тема",answer:"Ответ альфа",truncated:false),.init(question:"Вторая тема",answer:"Ответ БЕТА",truncated:false)]
var second = ChatRules.Thread(profileID:"work",model:"deepseek-flash",mode:"fast",customTitle:"Второй")
second.updated = first.updated.addingTimeInterval(60)
let historyBook = ChatRules.Book(active:first.id,threads:[second,first],directSend:true)
let restoredHistory = ChatRules.read(ChatRules.encode(historyBook)!)!
precondition(restoredHistory.threads[1].customTitle == "Рабочий" && restoredHistory.threads[1].pinned == true)
precondition(ChatRules.historyHits(restoredHistory,query:"").map(\.threadID) == [first.id,second.id])
precondition(ChatRules.historyHits(restoredHistory,query:"рабочий").first?.threadID == first.id)
precondition(ChatRules.historyHits(restoredHistory,query:"бета").first?.row == 3)
precondition(ChatRules.historyHits(restoredHistory,query:"тема").compactMap(\.row) == [0,2])
precondition(ChatRules.historyHits(restoredHistory,query:"бета",only:second.id).isEmpty)
precondition(ChatRules.historyHits(restoredHistory,query:"secret note").isEmpty)
let forked = ChatRules.fork(restoredHistory,source:first.id,turnIndex:1,includeTurn:false)!
let branch = forked.threads.last!
precondition(forked.active == branch.id && branch.id != first.id && forked.threads.count == 3)
precondition(branch.turns.count == 1 && branch.turns[0].question == "Первая тема")
precondition(branch.memory == nil && branch.pinned == nil && branch.profileID == first.profileID && forked.directSend == true)
precondition(forked.threads[1].turns.count == 2 && forked.threads[1].memory == first.memory)
precondition(ChatRules.fork(restoredHistory,source:first.id,turnIndex:1,includeTurn:true)?.threads.last?.turns.count == 2)
precondition(ChatRules.fork(restoredHistory,source:first.id,turnIndex:2,includeTurn:true) == nil)
var invalidName = first; invalidName.customTitle = String(repeating:"я",count:101)
precondition(ChatRules.encode(.init(active:invalidName.id,threads:[invalidName])) == nil)
let markup = "Heading\n```swift\nlet x = 1\n```\nTail"
let blocks = ChatRules.displayBlocks(markup)
precondition(blocks.count == 3 && !blocks[0].isCode && blocks[1].isCode && !blocks[2].isCode)
precondition(blocks[1].language == "swift" && blocks[1].text == "let x = 1")
precondition(ChatRules.displayBlocks("~~~\nunfinished").first?.text == "unfinished")
precondition(ChatRules.displayBlocks("plain **bold**").first?.text == "plain **bold**")
print("Personal chat 4.4: local search, metadata, forks and display block tests passed")
// Personal AI 4.5: bounded text decoding, reversible chunks and explicit document request marker.
typealias Doc = GoldgramPersonalChatRules.Document
precondition(Doc.textExtensions.contains("js") && Doc.textExtensions.contains("ips") && !Doc.textExtensions.contains("exe"))
precondition(Doc.decodeText(Data("Привет".utf8)) == "Привет")
precondition(Doc.decodeText(Data([0xef,0xbb,0xbf,65])) == "A")
precondition(Doc.decodeText(Data([0xff,0xfe,65,0])) == "A")
precondition(Doc.decodeText(Data([0xfe,0xff,0,65])) == "A")
precondition(Doc.decodeText(Data([0xff,0xff])) == nil)
precondition(Doc.decodeText(Data(repeating:65,count:Doc.maxTextBytes+1)) == nil)
precondition(Doc.chunks("  \n") == nil && Doc.chunks("a\u{0000}b") == nil)
precondition(Doc.chunks("a\u{007f}b") == nil)
let originalDocument = String(repeating:"строка 😀\n\"\\/",count:1000)
let documentParts = Doc.chunks(originalDocument)!
precondition(documentParts.count > 1 && documentParts.joined() == originalDocument)
precondition(documentParts.allSatisfy{ $0.utf8.count <= Doc.maxChunkEncodedBytes })
precondition(Doc.chunks(String(repeating:"x",count:Doc.maxTextBytes+1)) == nil)
let documentQuestion = Doc.makeQuestion("найди ошибку",name:"test.js",part:1,parts:documentParts.count,text:documentParts[0])!
precondition(documentQuestion.hasPrefix("найди ошибку\n\n") && Doc.requiresConfirmation(documentQuestion))
let documentJSON = documentQuestion.components(separatedBy:Doc.marker+"\n")[1]
let parsedDocument = try! JSONSerialization.jsonObject(with:Data(documentJSON.utf8)) as! [String:Any]
precondition(parsedDocument["text"] as? String == documentParts[0] && parsedDocument["name"] as? String == "test.js")
precondition(parsedDocument["part"] as? Int == 1 && parsedDocument["parts"] as? Int == documentParts.count)
precondition(Doc.makeQuestion("",name:"x",part:1,parts:1,text:"data")!.hasPrefix("Проанализируй"))
precondition(Doc.makeQuestion(documentQuestion,name:"x",part:1,parts:1,text:"data") == nil)
precondition(Doc.makeQuestion(String(repeating:"x",count:8000),name:"x",part:1,parts:1,text:"data") == nil)
precondition(Doc.makeQuestion("q",name:"x",part:2,parts:1,text:"data") == nil)
precondition(Doc.makeQuestion("q",name:"x",part:1,parts:1,text:String(repeating:"\"",count:3000)) == nil)
precondition(!Doc.requiresConfirmation("ordinary message"))
print("Personal chat 4.5 document decoding, chunks, payload and marker checks passed")
// Personal AI 5.0: optional local metrics, trusted provider fields, partial exclusion, branch isolation.
typealias PersonalRules = GoldgramPersonalChatRules
let metricBody = #"{"model":"deepseek-flash","choices":[{"message":{"role":"assistant","content":"answer"},"finish_reason":"stop"}],"usage":{"prompt_tokens":12,"completion_tokens":8,"total_tokens":20,"prompt_cache_hit_tokens":true,"secret":99}}"#
let metricResult: [String:Any] = ["status":200,"body":metricBody,"durationMs":1234]
let savedMetrics = PersonalRules.ResponseMetrics.read(metricResult,requestedModel:"deepseek-v4-pro",contextPairs:2,memoryCount:1,requestBytes:900)!
precondition(savedMetrics.valid && savedMetrics.actualModel == "deepseek-flash" && savedMetrics.requestedModel == "deepseek-v4-pro")
precondition(savedMetrics.durationMs == 1234 && savedMetrics.tokens == ["prompt_tokens":12,"completion_tokens":8,"total_tokens":20])
precondition(savedMetrics.contextPairs == 2 && savedMetrics.memoryCount == 1 && savedMetrics.requestBytes == 900)
precondition(PersonalRules.ResponseMetrics.read(metricResult,requestedModel:"deepseek-flash",contextPairs:48,memoryCount:0,requestBytes:80)?.contextPairs == 48)
let absentMetrics = PersonalRules.ResponseMetrics.read(["status":200,"body":success],requestedModel:"deepseek-flash",contextPairs:0,memoryCount:0,requestBytes:80)!
precondition(absentMetrics.actualModel == nil && absentMetrics.durationMs == nil && absentMetrics.tokens.isEmpty)
precondition(PersonalRules.ResponseMetrics.read(["status":200,"body":partial],requestedModel:"deepseek-flash",contextPairs:0,memoryCount:0,requestBytes:80) == nil)
precondition(PersonalRules.ResponseMetrics.read(metricResult,requestedModel:"deepseek-flash",contextPairs:49,memoryCount:0,requestBytes:80) == nil)
precondition(PersonalRules.ResponseMetrics.read(metricResult,requestedModel:"deepseek-flash",contextPairs:0,memoryCount:21,requestBytes:80) == nil)
precondition(PersonalRules.ResponseMetrics.read(metricResult,requestedModel:"deepseek-flash",contextPairs:0,memoryCount:0,requestBytes:48001) == nil)
var metricThread = PersonalRules.Thread(profileID:"friend",model:"deepseek-flash",mode:"fast")
metricThread.turns = [.init(question:"one",answer:"old",truncated:false),.init(question:"two",answer:"new",truncated:false,metrics:savedMetrics),.init(question:"three",answer:"newer",truncated:false,metrics:absentMetrics)]
let metricBook = PersonalRules.Book(active:metricThread.id,threads:[metricThread])
let savedMetricBook = PersonalRules.read(PersonalRules.encode(metricBook)!)!
precondition(savedMetricBook.threads[0].turns[0].metrics == nil && savedMetricBook.threads[0].turns[1].metrics == savedMetrics)
let metricSummary = PersonalRules.summary(savedMetricBook.threads[0])
precondition(metricSummary.answers == 3 && metricSummary.measured == 2 && metricSummary.tokenAnswers == 1 && metricSummary.totalTokens == 20)
precondition(metricSummary.timedAnswers == 1 && metricSummary.averageMs == 1234)
let metricFork = PersonalRules.fork(savedMetricBook,source:metricThread.id,turnIndex:2,includeTurn:true)!
precondition(metricFork.threads.last!.turns.allSatisfy { $0.metrics == nil })
precondition(metricFork.threads[0].turns[1].metrics == savedMetrics)
precondition(PersonalRules.template("summarize",draft:documentQuestion)?.hasSuffix(documentQuestion) == true)
precondition(PersonalRules.template("summarize",draft:String(repeating:"x",count:8000)) == nil)
precondition(PersonalRules.template("translate",draft:"") == "translate")
// Personal AI 5.2 — provider citations are bounded, local and never executable.
precondition(PersonalRules.webTools(model:"deepseek-flash",conversation:true)?.count == 2)
precondition(PersonalRules.webTools(model:"deepseek-v4-pro",conversation:true) == nil)
precondition(PersonalRules.webTools(model:"deepseek-flash",conversation:false) == nil)
let citationBody = #"{"choices":[{"message":{"role":"assistant","content":"answer","annotations":[{"type":"url_citation","url_citation":{"url":"https://example.com/a","title":"Official"}},{"type":"url_citation","url_citation":{"url":"https://example.com/a","title":"Duplicate"}},{"type":"url_citation","url_citation":{"url":"javascript:alert(1)","title":"Bad"}},{"type":"url_citation","url_citation":{"url":"https://user:password@example.com/","title":"Credentials"}},{"type":"url_citation","url_citation":{"url":"https://example.org/b","title":null}}]},"finish_reason":"stop"}]}"#
let citationResult: [String:Any] = ["status":200,"body":citationBody]
let citations = PersonalRules.webSources(citationResult)
precondition(citations.count == 2 && citations[0].title == "Official" && citations[1].title == "example.org")
precondition(PersonalRules.webSources(["status":400,"body":citationBody]).isEmpty)
precondition(PersonalRules.webSources(["status":200,"body":success]).isEmpty)
var webThread = PersonalRules.Thread(profileID:"friend",model:"deepseek-flash",mode:"fast")
webThread.turns = [.init(question:"q",answer:"a",truncated:false,webSources:citations)]
webThread.webSearchEnabled = true
let webBook = PersonalRules.Book(active:webThread.id,threads:[webThread],webDirectSend:true)
precondition(PersonalRules.read(PersonalRules.encode(webBook)!)?.webDirectSend == true)
precondition(PersonalRules.read(PersonalRules.encode(webBook)!)?.threads[0].webSearchEnabled == true)
precondition(PersonalRules.read(encoded)?.webDirectSend == nil)
precondition(PersonalRules.read(encoded)?.threads.first?.webSearchEnabled == nil)
precondition(PersonalRules.read(PersonalRules.encode(webBook)!)?.threads[0].turns[0].webSources == citations)
precondition(!PersonalRules.request(thread:webThread,prompt:"p",question:"next")!.body.contains("example.com"))
precondition(PersonalRules.fork(webBook,source:webThread.id,turnIndex:0,includeTurn:true)?.threads.last?.turns.first?.webSources == citations)
precondition(PersonalRules.read(encoded)?.threads.first?.turns.first?.webSources == nil)
webThread.turns[0].webSources = Array(repeating:citations[0],count:13)
precondition(PersonalRules.encode(.init(active:webThread.id,threads:[webThread])) == nil)
print("Personal chat 5.2: web tool and citation rules passed")
print("Personal chat 5.0: response metrics, dialogue summary, branch and template checks passed")
print("Personal chat: legacy plus settings/consent checks passed")
'''
with tempfile.TemporaryDirectory() as tmp:
    path = pathlib.Path(tmp)/"main.swift"
    path.write_text("import Foundation\nimport CoreFoundation\nenum GoldgramNetworkPolicy {"+policy+usage_policy+personal_chat+personal_fixture)
    subprocess.run(["swiftc","-swift-version","6",str(path),"-o",str(path.parent/"personal-chat-test")],check=True,timeout=90)
    subprocess.run([str(path.parent/"personal-chat-test")],check=True,timeout=30)
plugins = (root / "submodules/ChatListUI/Sources/GoldgramPlugins.swift").read_text()
assert "conversation: Bool = false" in s and "GoldgramPersonalChatRules.canSkipConfirmation(conversation: self.conversation" in s
assert '("personalChat", "Чат с DeepSeek"' in plugins and "var personalChatData: Data?" in plugins
screen = plugins.split("private final class GoldgramPersonalChatScreen:",1)[1].split("// Native AI is opt-in",1)[0]
assert "conversation:true" in screen and "GoldgramPluginRun.reserve" in screen and "readProfiles(record)" in screen
assert "currentRecord()" in screen and "record.personalChatData == storedData" in screen and "GoldgramPersonalChatRules" in screen
assert 'chat.currentChatInfo' not in screen and 'setDraftText' not in screen and 'selectedMessage' not in screen
assert 'input["personalChatData"]' not in plugins
assert "GoldgramPluginStore.profileEngine(current)" in screen and "credential.readKey()" in screen
assert "personalConsent: @escaping () -> Bool = { false }" in s
assert 'return (saved.directSend == true || GoldgramPluginStore.profileEngine(current)) && !documentConfirmation && request.memoryCount == 0' in screen and 'Rules.read(current.personalChatData)' in screen
assert 'next.directSend = directSend' in screen and 'preferences.style' in screen
# Routine personal send is direct; the independent web-search opt-in remains explicit.
personal_preferences = screen.split("private final class GoldgramPersonalPreferencesScreen:",1)[1]
assert 'toggle(cell,title:"Подтверждать отправку",value:false) { _ in }' in personal_preferences
assert '(cell.accessoryView as? UISwitch)?.isEnabled = false' in personal_preferences
assert 'Отправлять без повторного подтверждения?' not in personal_preferences
assert 'control.setOn(true,animated:true)' in personal_preferences and 'Веб-поиск без повторного подтверждения?' in personal_preferences
assert 'options.enabled = web || preferences.streaming; options.partial = preferences.partial' in screen
assert "record.personalChatData == storedData" in screen and "current.personalChatData == expected" in screen
assert "next.threads[index].memory = memory" in screen and "next.notes.append(.init(text:text,included:false))" in screen
assert "($0.memory?.notes.isEmpty ?? true)" in screen
assert "memory.enabled = true" in screen and "Разрешить передачу памяти?" in screen
assert "request.memoryCount" in screen and "var memory: Memory?" in s
assert 'prompt + suffix' in s and 'notes.filter(\.included)' in s
assert "Rules.fork(book,source:source,turnIndex:index,includeTurn:includeTurn)" in screen
assert "current.personalChatData == expected" in screen and "self.jumpRow = hit.row" in screen
assert "Rules.historyHits(book,query:" in screen and "GoldgramPersonalRichText.render(row.1)" in screen
assert "UIPasteboard.general.string = block.text" in screen and "branch.turns = Array(original.turns.prefix" in s
assert "var customTitle: String?" in s and "var pinned: Bool?" in s
assert "UIDocumentPickerDelegate" in screen and "UIDocumentPickerViewController(forOpeningContentTypes:types,asCopy:true)" in screen
assert "GoldgramPersonalFileReader.read(url)" in screen and "Rules.Document.makeQuestion" in screen
assert "PDFDocument(data:data)" in screen and "pdf.pageCount <= Doc.maxPDFPages" in screen
assert "fileSelection?.token == selection.token" in screen and "current.personalChatData == selection.expected" in screen
assert "Rules.Document.requiresConfirmation(request.body)" in screen and "self.question.text = combined" in screen
# #329: UIKit responder name, nested weak capture and optional property clearing regressions.
# The preview is shared across Swift files by Gold Mind and personal chat.
document_marker = "final class GoldgramPersonalDocumentScreen:"
assert screen.count(document_marker) == 1, "Expected exactly one shared document preview"
document_screen = screen.partition(document_marker)[2].partition("// Local rendering only.")[0]
assert "GoldgramPersonalFileReader.read(url,anyFile:true)" in search
assert "GoldgramPersonalDocumentScreen(document:document,ouStyle:true,attaching:true" in search
assert "private let nextButton = UIButton" in document_screen and "private let next = UIButton" not in document_screen
assert "arrangedSubviews:[previous,nextButton]" in document_screen and "nextButton.isEnabled" in document_screen
assert 'closing = true; self.document = nil; preview.text = ""' in document_screen
assert "DispatchQueue.global(qos:.userInitiated).async { [weak self] in\n            let result = GoldgramPersonalFileReader.read(url)" in screen
assert "GoldgramPersonalCenterScreen(" in screen and '("personalCenter", "Центр Personal AI 5.0"' in plugins
assert "Rules.ResponseMetrics.read(result" in screen and "metrics:metrics" in screen
assert "Rules.summary(thread)" in screen and "Rules.template(instruction,draft:" in screen
assert "GoldgramFinanceScreen(config:credential" in screen and "record.grants.contains(\"gold.ai.balance\")" in screen
assert "var metrics: ResponseMetrics? = nil" in s and "GoldgramAIUsagePolicy.tokens(root[\"usage\"])" in s
assert "static let maxContextPairs = 48" in s and "range:0...GoldgramPersonalChatRules.maxContextPairs" in screen
assert "let isWeb = conversation && webSearch && route == .completion" in s and "if self.webConsent() { send(); return }" in s
assert 'clean["tools"] = tools' in s and "let streaming = route == .completion && options.enabled" in s
assert "webSearch:web" in screen and "if web { thread.memory = nil }" in screen and "Rules.webSources(result)" in screen
assert "if web && Rules.Document.requiresConfirmation(request.body)" in screen
assert "webSearchThreadID" not in screen and "thread.webSearchEnabled != true" in screen
assert "return saved.webDirectSend == true && !documentConfirmation" in screen and "next.webDirectSend = webDirectSend" in screen
assert "Подтверждать веб-поиск" in screen and "if webSearch && !partial && done" in s
assert '(web ? "Веб-поиск: "+' in screen
print("Personal AI native-only scope, consent and storage contracts passed")

# OpenUncensored pure API contracts; no key, network, or provider spend.
ou = s.split("// BEGIN GOLDGRAM_OU_V1\n",1)[1].split("// END GOLDGRAM_OU_V1",1)[0]
ou_fixture = r'''
precondition(GoldgramOUProtocol.validKey("ou-cus_fixture123"))
precondition(!GoldgramOUProtocol.validKey("sk-fixture"))
precondition(!GoldgramOUProtocol.validKey("ou-cus_\r\nx"))
let catalogue = #"{"object":"list","data":[{"id":"text-1","modality":"text","available":true,"pricing":{"prompt":"0.000001","completion":"0.000002"}},{"id":"image-1","modality":"image"},{"id":"text-1","modality":"text"},{"id":"offline","modality":"text","available":false}]}"#
let models = GoldgramOUProtocol.catalog(Data(catalogue.utf8))!
precondition(models.count == 1 && models[0].id == "text-1")
precondition(abs(GoldgramOUProtocol.listEstimate(models[0],usage:["prompt_tokens":10,"completion_tokens":20])! - 0.00005) < 0.0000001)
precondition(GoldgramOUProtocol.listEstimate(models[0],usage:[:]) == nil)
let balance = #"{"object":"credits","data":{"remaining_usd":4.18,"currency":"usd"}}"#
precondition(GoldgramOUProtocol.credits(Data(balance.utf8)) == 4.18)
precondition(GoldgramOUProtocol.credits(Data(balance.replacingOccurrences(of:"usd",with:"eur").utf8)) == nil)
let fullCredit = #"{"object":"credits","data":{"remaining_usd":4.18,"balance_usd":4.2,"pending_usage_usd":0.02,"currency":"usd"}}"#
let detailedCredit = GoldgramOUProtocol.creditSnapshot(Data(fullCredit.utf8))!
precondition(detailedCredit.remaining == 4.18 && detailedCredit.settled == 4.2 && detailedCredit.pending == 0.02)
let debt = #"{"object":"credits","data":{"remaining_usd":"-0.01","balance_usd":0,"pending_usage_usd":"0.01","currency":"USD"}}"#
precondition(GoldgramOUProtocol.credits(Data(debt.utf8)) == -0.01)
precondition(GoldgramOUProtocol.creditSnapshot(Data(fullCredit.replacingOccurrences(of:"0.02",with:"-0.02").utf8)) == nil)
precondition(GoldgramOUProtocol.creditSnapshot(Data(fullCredit.replacingOccurrences(of:"4.18",with:"true").utf8)) == nil)
precondition(GoldgramOUProtocol.creditSnapshot(Data(fullCredit.replacingOccurrences(of:"4.2",with:"null").utf8)) == nil)
precondition(GoldgramOUProtocol.creditSnapshot(Data(balance.utf8))?.pending == nil)

let body = GoldgramOUProtocol.payload(model:"text-1",history:[["role":"user","content":"q"],["role":"assistant","content":"a"]],question:"next")!
let decoded = try! JSONSerialization.jsonObject(with:body) as! [String:Any]
precondition(decoded["stream"] as? Bool == true && decoded["thinking"] == nil && decoded["tools"] == nil)
precondition((decoded["messages"] as? [[String:String]])?.count == 3)
precondition(GoldgramOUProtocol.payload(model:"text-1",history:[["role":"system","content":"bad"]],question:"next") == nil)
var style = GoldgramOUResponseStyle()
style.creativity = 9; style.liveliness = 8; style.emotion = 9; style.length = "long"; style.maxTokens = 1024
let styledBody = GoldgramOUProtocol.payload(model:"text-1",history:[],question:"next",prompt:"Keep my profile",style:style)!
let styled = try! JSONSerialization.jsonObject(with:styledBody) as! [String:Any]
let styledMessages = styled["messages"] as! [[String:String]]
precondition(styled["max_tokens"] as? Int == 1024 && styled["temperature"] == nil && styled["stream"] as? Bool == true)
precondition(styledMessages.count == 2 && styledMessages[0]["role"] == "system")
precondition(styledMessages[0]["content"]!.hasPrefix("Keep my profile\n\n"))
precondition(styledMessages[0]["content"]!.contains("Креативность 9/10.") && styledMessages[0]["content"]!.contains("Без эмодзи."))
precondition(styledMessages[1]["content"] == "next")
let noProfile = GoldgramOUProtocol.payload(model:"text-1",history:[],question:"next",style:style)!
precondition((try! JSONSerialization.jsonObject(with:noProfile) as! [String:Any])["max_tokens"] as? Int == 1024)
let oldInstruction = style.instruction
style.creativity = 10
precondition(style.instruction != oldInstruction)
style.emoji = true
precondition(style.instruction.contains("Уместные эмодзи разрешены."))
for c in [0,6,10] {
    for l in [1,5,10] {
        for e in [1,5,10] {
            var maxStyle = style
            maxStyle.creativity = c; maxStyle.liveliness = l; maxStyle.emotion = e
            precondition(GoldgramOUProtocol.payload(model:"text-1",history:[],question:"next",prompt:String(repeating:"x",count:3200),style:maxStyle) != nil)
        }
    }
}
style.maxTokens = 9999
precondition(GoldgramOUProtocol.payload(model:"text-1",history:[],question:"next",style:style) == nil)
let tools = GoldgramOUTelegramOptions.Tool.allCases
precondition(tools.count == 9)
for tool in tools {
    precondition(GoldgramOUTelegramOptions.tool(event:"context.tap",key:"aicc_ctx_"+tool.rawValue) == tool)
    for streaming in [true,false] {
        let telegramBody = GoldgramOUProtocol.telegramPayload(model:"text-1",text:"Chosen text",prompt:"My profile",style:GoldgramOUResponseStyle(),tool:tool,streaming:streaming)!
        let telegram = try! JSONSerialization.jsonObject(with:telegramBody) as! [String:Any]
        let messages = telegram["messages"] as! [[String:String]]
        precondition(telegram["stream"] as? Bool == streaming && (telegram["stream_options"] != nil) == streaming)
        precondition(messages.count == 2 && messages[0]["role"] == "system" && messages[1] == ["role":"user","content":"Chosen text"])
        precondition(messages[0]["content"]!.contains("My profile") && messages[0]["content"]!.contains(tool.instruction))
        precondition(telegram["peerId"] == nil && telegram["history"] == nil && telegram["tools"] == nil)
    }
}
// Native Telegram Reply must explicitly distinguish final visible answer lengths,
// even when the profile asks for a contradictory length. No token-budget reduction.
for length in ["short","medium","long"] {
    for streaming in [true,false] {
        var replyStyle = GoldgramOUResponseStyle()
        replyStyle.length = length
        replyStyle.maxTokens = 1024
        let profile = "Всегда отвечай одним предложением."
        let body = GoldgramOUProtocol.telegramPayload(model:"text-1",text:"Chosen text",prompt:profile,style:replyStyle,tool:.reply,streaming:streaming)!
        let json = try! JSONSerialization.jsonObject(with:body) as! [String:Any]
        let messages = json["messages"] as! [[String:String]]
        let system = messages[0]["content"]!
        precondition(system.contains(GoldgramOUProtocol.telegramReplyLength(length)))
        precondition(system.contains("важнее противоречащих пожеланий профиля о длине"))
        precondition(system.contains(profile) && messages[1]["content"] == "Chosen text")
        precondition(json["max_tokens"] as? Int == 1024)
        for other in ["short","medium","long"] where other != length {
            precondition(!system.contains(GoldgramOUProtocol.telegramReplyLength(other)))
        }
        let rewrite = GoldgramOUProtocol.telegramPayload(model:"text-1",text:"Chosen text",prompt:profile,style:replyStyle,tool:.rewrite,streaming:streaming)!
        let rewriteJSON = try! JSONSerialization.jsonObject(with:rewrite) as! [String:Any]
        let rewriteMessages = rewriteJSON["messages"] as! [[String:String]]
        precondition(!rewriteMessages[0]["content"]!.contains("важнее противоречащих пожеланий профиля о длине"))
        for c in [0,6,10] {
            for l in [1,5,10] {
                for e in [1,5,10] {
                    var maxStyle = replyStyle
                    maxStyle.creativity = c; maxStyle.liveliness = l; maxStyle.emotion = e
                    precondition(GoldgramOUProtocol.telegramPayload(model:"text-1",text:"Chosen",prompt:String(repeating:"x",count:3200),style:maxStyle,tool:.reply,streaming:streaming) != nil)
                }
            }
        }
    }
}
// OU 2.3c: custom library actions keep an explicit text-only payload.
precondition(GoldgramOUTelegramOptions.customActionID(event:"context.tap",key:"aicc_ctx_wst42") == "wst42")
for key in ["aicc_ctx_reply","aicc_ctx_panel","aicc_ctx_wst0","aicc_ctx_wst01","aicc_ctx_wst123456789","aicc_ctx_wst1x"] {
    precondition(GoldgramOUTelegramOptions.customActionID(event:"context.tap",key:key) == nil)
}
precondition(GoldgramOUTelegramOptions.customActionID(event:"floating.tap",key:"aicc_ctx_wst42") == nil)
precondition(GoldgramOUTelegramOptions.customDraft(output:"default",defaultOutput:"draft"))
precondition(GoldgramOUTelegramOptions.customDraft(output:"draft",defaultOutput:"sheet"))
for mode in ["insert","clipboard","sheet"] {
    precondition(!GoldgramOUTelegramOptions.customDraft(output:mode,defaultOutput:"draft"))
    precondition(!GoldgramOUTelegramOptions.customDraft(output:"default",defaultOutput:mode))
}
for streaming in [true,false] {
    let customBody = GoldgramOUProtocol.customTelegramPayload(model:"text-1",text:"Chosen only",prompt:"My OU profile",style:GoldgramOUResponseStyle(),instruction:"My custom prompt",streaming:streaming)!
    let customJSON = try! JSONSerialization.jsonObject(with:customBody) as! [String:Any]
    let customMessages = customJSON["messages"] as! [[String:String]]
    precondition(customMessages.count == 2 && customMessages[1] == ["role":"user","content":"Chosen only"])
    precondition(customMessages[0]["content"]!.contains("My custom prompt") && customMessages[0]["content"]!.contains("My OU profile"))
    precondition(customJSON["stream"] as? Bool == streaming && (customJSON["stream_options"] != nil) == streaming)
    precondition(customJSON["peerId"] == nil && customJSON["history"] == nil && customJSON["tools"] == nil)
}
precondition(GoldgramOUProtocol.customTelegramPayload(model:"text-1",text:"",prompt:nil,style:nil,instruction:"Task",streaming:true) == nil)
precondition(GoldgramOUProtocol.customTelegramPayload(model:"text-1",text:"Chosen",prompt:nil,style:nil,instruction:" ",streaming:true) == nil)
precondition(GoldgramOUProtocol.customTelegramPayload(model:"text-1",text:"Chosen",prompt:nil,style:nil,instruction:String(repeating:"x",count:1201),streaming:true) == nil)
precondition(GoldgramOUProtocol.customTelegramPayload(model:"text-1",text:"Chosen",prompt:nil,style:nil,instruction:String(repeating:"界",count:1100),streaming:true) == nil)
precondition(GoldgramOUProtocol.customTelegramPayload(model:"text-1",text:String(repeating:"x",count:8001),prompt:nil,style:nil,instruction:"Task",streaming:true) == nil)
precondition(GoldgramOUProtocol.customTelegramPayload(model:"text-1",text:"Chosen",prompt:String(repeating:"p",count:3200),style:GoldgramOUResponseStyle(),instruction:String(repeating:"界",count:1000),streaming:false) != nil)
precondition(GoldgramOUProtocol.payload(model:"text-1",history:[["role":"user","content":"q"],["role":"assistant","content":"a"]],question:"Chosen",task:"Task",customInstruction:"Custom") == nil)
precondition(GoldgramOUProtocol.payload(model:"text-1",history:[],question:"Chosen",customInstruction:"Custom") == nil)
// OU 2.3d: independent, backward-compatible menu controls.
var menuOptions = GoldgramOUTelegramOptions()
let replyID = "aicc_ctx_reply", customID = "aicc_ctx_wst7", dsID = "aicc_ctx_panel"
let registeredMenu = [["id":replyID,"title":"Reply"],["id":customID,"title":"Custom"],["id":dsID,"title":"Panel"]]
let legacyMenu = [registeredMenu[2]]
precondition(menuOptions.contextMenu == nil)
menuOptions.provider = "ou"
precondition(menuOptions.visibleContextActions(registered:registeredMenu,legacyVisible:legacyMenu,peer:nil) == legacyMenu)
menuOptions.contextMenu = .init()
precondition(menuOptions.visibleContextActions(registered:registeredMenu,legacyVisible:legacyMenu,peer:nil) == registeredMenu)
precondition(menuOptions.contextMenu!.setVisible(false,id:replyID))
precondition(menuOptions.visibleContextActions(registered:registeredMenu,legacyVisible:legacyMenu,peer:nil) == Array(registeredMenu.suffix(2)))
precondition(menuOptions.contextMenu!.setVisible(false,id:customID))
precondition(menuOptions.visibleContextActions(registered:registeredMenu,legacyVisible:legacyMenu,peer:nil) == legacyMenu)
precondition(!menuOptions.contextMenu!.setVisible(false,id:dsID))
precondition(menuOptions.contextMenu!.setVisible(true,id:replyID))
menuOptions.contextMenu!.enabled = false
precondition(menuOptions.visibleContextActions(registered:registeredMenu,legacyVisible:legacyMenu,peer:nil) == legacyMenu)
menuOptions.contextMenu!.enabled = true
precondition(menuOptions.setBinding(.init(provider:"deepseek",profile:nil),peer:"menu-ds"))
precondition(menuOptions.visibleContextActions(registered:registeredMenu,legacyVisible:legacyMenu,peer:"menu-ds") == legacyMenu)
menuOptions.provider = "deepseek"
precondition(menuOptions.setBinding(.init(provider:"ou",profile:nil),peer:"menu-ou"))
precondition(menuOptions.visibleContextActions(registered:registeredMenu,legacyVisible:legacyMenu,peer:"menu-ou") == [registeredMenu[0],registeredMenu[2]])
precondition(menuOptions.visibleContextActions(registered:registeredMenu,legacyVisible:legacyMenu,peer:nil) == legacyMenu)
precondition(menuOptions.visibleContextActions(registered:legacyMenu,legacyVisible:legacyMenu,peer:"menu-ou") == legacyMenu)
precondition(menuOptions.valid && (try! JSONDecoder().decode(GoldgramOUTelegramOptions.self,from:JSONEncoder().encode(menuOptions))) == menuOptions)
menuOptions.contextMenu!.retain(Set([replyID]))
precondition(menuOptions.contextMenu!.hidden.isEmpty)
menuOptions.contextMenu = .init(enabled:true,hidden:[dsID])
precondition(!menuOptions.valid)
menuOptions.contextMenu = .init(enabled:true,hidden:[replyID,replyID])
precondition(!menuOptions.valid)
var menuCap = GoldgramOUTelegramOptions.ContextMenu()
for n in 1...24 { precondition(menuCap.setVisible(false,id:"aicc_ctx_wst"+String(n))) }
precondition(!menuCap.setVisible(false,id:"aicc_ctx_wst25") && menuCap.valid)
precondition(menuCap.setVisible(true,id:"aicc_ctx_wst1") && menuCap.setVisible(false,id:"aicc_ctx_wst25"))
let legacyMenuOptions = try! JSONDecoder().decode(GoldgramOUTelegramOptions.self,from:Data(#"{"provider":"ou","streaming":true}"#.utf8))
precondition(legacyMenuOptions.contextMenu == nil && legacyMenuOptions.valid)
var chatOptions = GoldgramOUTelegramOptions()
let pinnedProfile = UUID()
let peerA = "cloud:1:nil", peerB = "cloud:2:Optional(7)"
precondition(chatOptions.effectiveProvider(peerA) == "deepseek" && chatOptions.binding(peerA) == nil)
precondition(chatOptions.setBinding(.init(provider:"ou",profile:pinnedProfile),peer:peerA))
precondition(chatOptions.effectiveProvider(peerA) == "ou" && chatOptions.binding(peerA)?.profile == pinnedProfile)
precondition(chatOptions.effectiveProvider(peerB) == "deepseek" && chatOptions.valid)
chatOptions.provider = "ou"
precondition(chatOptions.setBinding(.init(provider:"deepseek",profile:nil),peer:peerB))
precondition(chatOptions.effectiveProvider(peerB) == "deepseek" && chatOptions.effectiveProvider(nil) == "ou")
precondition((try! JSONDecoder().decode(GoldgramOUTelegramOptions.self,from:JSONEncoder().encode(chatOptions))) == chatOptions)
precondition(chatOptions.setBinding(nil,peer:peerB) && chatOptions.effectiveProvider(peerB) == "ou")
precondition(!chatOptions.setBinding(.init(provider:"deepseek",profile:pinnedProfile),peer:peerB))
precondition(!chatOptions.setBinding(.init(provider:"ou",profile:nil),peer:"\n"))
var cappedBindings = GoldgramOUTelegramOptions()
for index in 0..<128 { precondition(cappedBindings.setBinding(.init(provider:"ou",profile:nil),peer:"peer-"+String(index))) }
precondition(!cappedBindings.setBinding(.init(provider:"ou",profile:nil),peer:"overflow") && cappedBindings.valid)
precondition(cappedBindings.setBinding(nil,peer:"peer-0") && cappedBindings.setBinding(.init(provider:"deepseek",profile:nil),peer:"overflow"))
let legacyRoute = try! JSONDecoder().decode(GoldgramOUTelegramOptions.self,from:Data(#"{"provider":"ou","streaming":true}"#.utf8))
precondition(legacyRoute.chatBindings == nil && legacyRoute.effectiveProvider(peerA) == "ou")
precondition(GoldgramOUTelegramOptions.tool(event:"floating.tap",key:nil) == .reply)
precondition(GoldgramOUTelegramOptions.tool(event:"context.tap",key:"aicc_ctx_panel") == nil)
precondition(GoldgramOUTelegramOptions.tool(event:"context.tap",key:"aicc_ctx_profile") == nil)
precondition(GoldgramOUTelegramOptions.tool(event:"chat.opened",key:"aicc_ctx_reply") == nil)
precondition(GoldgramOUTelegramOptions.tool(event:"settings.action",key:"aicc_ctx_reply") == nil)
precondition(GoldgramOUProtocol.telegramPayload(model:"text-1",text:"",prompt:nil,style:nil,tool:.reply,streaming:true) == nil)
precondition(GoldgramOUProtocol.telegramPayload(model:"text-1",text:String(repeating:"x",count:8001),prompt:nil,style:nil,tool:.reply,streaming:true) == nil)
precondition(GoldgramOUProtocol.telegramPayload(model:"text-1",text:"Chosen",prompt:String(repeating:"x",count:3200),style:GoldgramOUResponseStyle(),tool:.reply,streaming:false) != nil)
let scope = GoldgramOUTelegramOptions.Approval(model:"text-1",profile:nil,revision:nil,style:nil)
let changedScope = GoldgramOUTelegramOptions.Approval(model:"text-2",profile:nil,revision:nil,style:nil)
var routing = GoldgramOUTelegramOptions()
precondition(routing.provider == "deepseek" && routing.streaming && !routing.maySkip(scope,timed:false,document:false))
routing.provider = "ou"; routing.approval = scope
precondition(routing.valid && routing.maySkip(scope,timed:false,document:false))
precondition(!routing.maySkip(scope,timed:true,document:false) && !routing.maySkip(scope,timed:false,document:true))
precondition(!routing.maySkip(changedScope,timed:false,document:false))
precondition(!routing.maySkip(.init(model:"text-1",profile:UUID(),revision:UUID(),style:nil),timed:false,document:false))
precondition(!routing.maySkip(.init(model:"text-1",profile:nil,revision:nil,style:GoldgramOUResponseStyle()),timed:false,document:false))
precondition(GoldgramOUTelegramOptions.eligibleExpiry(nil,now:1000) && GoldgramOUTelegramOptions.eligibleExpiry(1001,now:1000))
precondition(!GoldgramOUTelegramOptions.eligibleExpiry(1000,now:1000) && !GoldgramOUTelegramOptions.eligibleExpiry(.infinity,now:1000))
let json = #"{"choices":[{"finish_reason":"stop","message":{"content":"OK","tool_calls":null}}]}"#
precondition(GoldgramOUProtocol.completion(Data(json.utf8))?.text == "OK" && GoldgramOUProtocol.completion(Data(json.utf8))?.truncated == false)
precondition(GoldgramOUProtocol.completion(Data(json.replacingOccurrences(of:"stop",with:"length").utf8))?.truncated == true)
precondition(GoldgramOUProtocol.completion(Data(json.replacingOccurrences(of:"stop",with:"tool_calls").utf8)) == nil)
precondition(GoldgramOUProtocol.completion(Data(json.replacingOccurrences(of:"null",with:"[{}]").utf8)) == nil)
precondition(GoldgramOUProtocol.completion(Data(repeating:65,count:512*1024+1)) == nil)
for (length,budget) in [("short",4096),("medium",8192),("long",16384)] {
    var personalStyle = GoldgramOUResponseStyle(); personalStyle.length = length
    let body = GoldgramOUProtocol.payload(model:"text-1",history:[],question:"Next",style:personalStyle,adaptive:true)!
    precondition((try! JSONSerialization.jsonObject(with:body) as! [String:Any])["max_tokens"] as? Int == budget)
    let nativeBody = GoldgramOUProtocol.telegramPayload(model:"text-1",text:"Chosen",prompt:nil,style:personalStyle,tool:.reply,streaming:true)!
    precondition((try! JSONSerialization.jsonObject(with:nativeBody) as! [String:Any])["max_tokens"] as? Int == 2048)
}
let customBudget = GoldgramOUProtocol.payload(model:"text-1",history:[],question:"Next",adaptive:true,personalOutputTokens:16384)!
precondition((try! JSONSerialization.jsonObject(with:customBudget) as! [String:Any])["max_tokens"] as? Int == 16384)
precondition(GoldgramOUProtocol.payload(model:"text-1",history:[],question:"Next",personalOutputTokens:8192) == nil)
precondition(GoldgramOUProtocol.payload(model:"text-1",history:[],question:"Next",adaptive:true,personalOutputTokens:99999) == nil)
for (length,target) in [("short","20–60"),("medium","100–200"),("long","350–700")] {
    var personalStyle = GoldgramOUResponseStyle(); personalStyle.length = length
    let body = GoldgramOUProtocol.payload(model:"text-1",history:[],question:"Same question",prompt:String(repeating:"x",count:3200),style:personalStyle,adaptive:true,personalOutputTokens:16384)!
    let decoded = try! JSONSerialization.jsonObject(with:body) as! [String:Any]
    let rows = decoded["messages"] as! [[String:String]]
    precondition(decoded["max_tokens"] as? Int == 16384)
    precondition(rows.first?["role"] == "system" && rows.first?["content"]?.contains(target) == true)
    precondition(rows.first?["content"]?.contains("важнее противоречащих указаний профиля") == true)
    precondition(rows.last?["content"] == "Same question")
    let telegram = GoldgramOUProtocol.telegramPayload(model:"text-1",text:"Same question",prompt:nil,style:personalStyle,tool:.reply,streaming:true)!
    let nativeRows = (try! JSONSerialization.jsonObject(with:telegram) as! [String:Any])["messages"] as! [[String:String]]
    precondition(nativeRows.first?["content"]?.contains("Приоритет длины видимого ответа") == false)
}
let defaultPersonal = GoldgramOUProtocol.payload(model:"text-1",history:[],question:"Q",adaptive:true)!
precondition(String(data:defaultPersonal,encoding:.utf8)!.contains("100–200"))
let meta = #"{"object":"list","data":[{"id":"large","name":"Large model","base_model":"base/model","modality":"text","context_length":1048576,"max_output_tokens":8192,"available":true,"providers":[{"name":"a"}],"input_modalities":["text","image"]},{"id":"bad","modality":"text","context_length":true},{"id":"offline","modality":"text","available":false},{"id":"img","modality":"image"}]}"#
let report = GoldgramOUProtocol.catalogueReport(Data(meta.utf8))!
precondition(report.total == 4 && report.rejected == 2 && report.models.count == 2)
let large = report.models.first(where:{$0.id == "large"})!
precondition(large.contextLength == 1048576 && large.maxOutput == 8192 && large.providerCount == 1 && large.imageInput == true && large.baseModel == "base/model")
precondition(report.models.first(where:{$0.id == "bad"})!.contextLength == nil)
precondition(report.models.sorted(by:GoldgramOUProtocol.catalogueOrder).first?.id == "large")
precondition(GoldgramOUProtocol.modelIDURL("../bad") == nil && GoldgramOUProtocol.modelIDURL("a/b")?.contains("%2F") == true)
let largePlan = GoldgramOUProtocol.contextPlan(model:large,fresh:true,requestedBytes:512000,output:16384)
let projectExcerpt = String(repeating:"я",count:11000)
precondition(GoldgramOUProtocol.payload(model:"large",history:[],question:projectExcerpt,adaptive:true,personalPlan:largePlan,projectRead:true) != nil)
precondition(GoldgramOUProtocol.payload(model:"large",history:[],question:projectExcerpt,adaptive:true,personalPlan:largePlan) == nil)
precondition(GoldgramOUProtocol.payload(model:"large",history:[],question:projectExcerpt+"!",adaptive:true,personalPlan:largePlan,projectRead:true) == nil)
precondition(largePlan.textBytes == 512000 && largePlan.outputTokens == 8192 && largePlan.expanded)
precondition(GoldgramOUProtocol.contextPlan(model:large,fresh:false,requestedBytes:512000,output:16384).textBytes == 28000)
precondition(GoldgramOUProtocol.contextPlan(model:nil,fresh:true,requestedBytes:512000,output:16384).textBytes == 28000)
var small = large; small.contextLength = 8192
let smallPlan = GoldgramOUProtocol.contextPlan(model:small,fresh:true,requestedBytes:512000,output:16384)
precondition(smallPlan.outputTokens == 4096 && smallPlan.inputLimit == 3840 && !smallPlan.expanded)
let longHistory = Array(repeating:[["role":"user","content":String(repeating:"я",count:1000)],["role":"assistant","content":String(repeating:"x",count:1000)]],count:40).flatMap{$0}
let bigBody = GoldgramOUProtocol.payload(model:"large",history:longHistory,question:"Q",adaptive:true,personalPlan:largePlan)!
let bigEstimate = GoldgramOUProtocol.requestEstimate(bigBody,model:large)!
precondition(bigBody.count > 48000 && bigEstimate.input > 28000 && bigEstimate.output == 8192)
let smallBody = GoldgramOUProtocol.payload(model:"large",history:longHistory,question:"Q",adaptive:true,personalPlan:smallPlan)!
precondition(GoldgramOUProtocol.requestEstimate(smallBody,model:small)!.input <= smallPlan.inputLimit!)
precondition(GoldgramOUProtocol.payload(model:"large",history:[],question:String(repeating:"я",count:2000),adaptive:true,personalPlan:smallPlan) == nil)
precondition(GoldgramOUProtocol.payload(model:"large",history:[],question:"Q",personalPlan:largePlan) == nil)
precondition(GoldgramOUProtocol.outputLabel(4096).contains("4 096") && GoldgramOUProtocol.outputLabel(16384).contains("Высокий") && GoldgramOUProtocol.outputLabel(65536).contains("Максимальный"))
precondition(GoldgramOUProtocol.outputSettingLabel(nil,length:"long").contains("16384") && GoldgramOUProtocol.outputSettingLabel(8192,length:"short").contains("Сбалансированный"))
var expandedModel = large; expandedModel.maxOutput = 65536
let extendedPlan = GoldgramOUProtocol.contextPlan(model:expandedModel,fresh:true,requestedBytes:28000,output:65536)
precondition(extendedPlan.outputTokens == 65536 && extendedPlan.textBytes == 28000)
precondition(GoldgramOUProtocol.contextPlan(model:expandedModel,fresh:true,requestedBytes:28000,output:32768).outputTokens == 32768)
precondition(GoldgramOUProtocol.contextPlan(model:expandedModel,fresh:false,requestedBytes:28000,output:65536).outputTokens == 16384)
expandedModel.maxOutput = nil
precondition(GoldgramOUProtocol.contextPlan(model:expandedModel,fresh:true,requestedBytes:28000,output:65536).outputTokens == 16384)
precondition(GoldgramOUProtocol.contextPlan(model:nil,fresh:true,requestedBytes:28000,output:65536).outputTokens == 16384)
expandedModel.maxOutput = 65536; expandedModel.contextLength = 32768
precondition(GoldgramOUProtocol.contextPlan(model:expandedModel,fresh:true,requestedBytes:28000,output:65536).outputTokens == 16384)
precondition(GoldgramOUProtocol.contextPlan(model:large,fresh:true,requestedBytes:28000,output:65536).outputTokens == 8192)
// Gold Mind must not apply the automatic 16K fallback to a confirmed manual limit.
for fresh in [true,false] {
    var incomplete = large
    incomplete.maxOutput = fresh ? nil : 16384
    incomplete.contextLength = fresh ? 100000 : 32768
    let choice = GoldgramOUProtocol.contextPlan(model:incomplete,fresh:fresh,requestedBytes:28000,output:65536,explicitMindLimit:true)
    let request = GoldgramOUProtocol.payload(model:"large",history:[],question:"Q",adaptive:true,personalOutputTokens:65536,personalPlan:choice)!
    let decoded = try! JSONSerialization.jsonObject(with:request) as! [String:Any]
    precondition(decoded["max_tokens"] as? Int == 65536)
}
precondition(GoldgramOUProtocol.contextPlan(model:large,fresh:true,requestedBytes:28000,output:65536,explicitMindLimit:true).outputTokens == 8192)
let extendedBody = GoldgramOUProtocol.payload(model:"large",history:[],question:"Q",adaptive:true,personalOutputTokens:65536,personalPlan:extendedPlan,personalLengthOverride:"detailed")!
precondition(GoldgramOUProtocol.requestEstimate(extendedBody,model:large)?.output == 65536)
precondition(String(data:extendedBody,encoding:.utf8)!.contains("1000–3000"))
let unboundedBody = GoldgramOUProtocol.payload(model:"large",history:[],question:"Q",adaptive:true,personalOutputTokens:65536,personalLengthOverride:"unbounded")!
precondition(GoldgramOUProtocol.requestEstimate(unboundedBody,model:large)?.output == 16384)
precondition(String(data:unboundedBody,encoding:.utf8)!.contains("без заданного лимита слов"))
precondition(GoldgramOUProtocol.payload(model:"large",history:[],question:"Q",personalLengthOverride:"detailed") == nil)
precondition(GoldgramOUProtocol.payload(model:"large",history:[],question:"Q",adaptive:true,personalLengthOverride:"bad") == nil)
precondition(GoldgramOUProtocol.personalOutputBudget(length:"detailed") == 16384 && GoldgramOUProtocol.personalOutputBudget(length:"unbounded") == 16384)
// Gold Mind automatic text mode must not impose the old word-count instruction.
let autoUnknown = GoldgramOUProtocol.automaticMindPlan(model:nil,fresh:false,requestedBytes:512000)
precondition(autoUnknown.outputTokens == 65536 && autoUnknown.textBytes == 28000)
var autoSmall = GoldgramOUProtocol.Model(id:"test-small",input:nil,output:nil)
autoSmall.contextLength = 32768
autoSmall.maxOutput = 12000
let autoKnown = GoldgramOUProtocol.automaticMindPlan(model:autoSmall,fresh:true,requestedBytes:512000)
precondition(autoKnown.outputTokens == 12000 && autoKnown.inputLimit == 20512 && autoKnown.textBytes == 20512)
let autoStale = GoldgramOUProtocol.automaticMindPlan(model:autoSmall,fresh:false,requestedBytes:512000)
precondition(autoStale.outputTokens == 12000 && autoStale.textBytes <= 28000)
let autoBody = GoldgramOUProtocol.payload(model:"test-small",history:[["role":"user","content":"previous"],["role":"assistant","content":"answer"]],question:"Swift 6",prompt:"neutral",adaptive:true,personalPlan:autoKnown,automaticMind:true)!
let autoJSON = try! JSONSerialization.jsonObject(with:autoBody) as! [String:Any]
let autoMessages = autoJSON["messages"] as! [[String:String]]
precondition(autoMessages.count == 4 && autoMessages[0]["content"] == "neutral" && autoMessages.last?["content"] == "Swift 6")
precondition(autoJSON["max_tokens"] as? Int == 12000 && autoJSON["stream"] as? Bool == true && autoJSON["temperature"] == nil)
precondition(GoldgramOUProtocol.payload(model:"test-small",history:[],question:"q",adaptive:true,personalPlan:autoKnown,projectRead:true,automaticMind:true) == nil)
precondition(GoldgramOUProtocol.payload(model:"test-small",history:[],question:"q",style:GoldgramOUResponseStyle(),adaptive:true,personalPlan:autoKnown,automaticMind:true) == nil)
print("OpenUncensored API fixtures passed")
'''
with tempfile.TemporaryDirectory() as tmp:
    path = pathlib.Path(tmp)/"main.swift"
    path.write_text("import Foundation\nimport CoreFoundation\n"+ou+ou_fixture)
    subprocess.run(["swiftc","-swift-version","6",str(path),"-o",str(path.parent/"ou-test")],check=True,timeout=90)
    subprocess.run([str(path.parent/"ou-test")],check=True,timeout=30)
assert 'GoldgramAI.OpenUncensored.v1' in s and 'GoldgramAI.DeepSeek.v1' in s
assert 'GoldgramOUProtocol.completionURL' in plugins and 'GoldgramOUProtocol.modelsURL,key:nil' in plugins
assert 'GoldgramSSETransport(providerName:"OpenUncensored",update:' in plugins and 'GoldgramOUProtocol.creditsURL,key:key' in plugins
assert 'GoldgramOUChatScreen' in plugins and 'self.credential.read() == key' in plugins

# #337: UIKit deinit is nonisolated under Swift 6; release the residual lease on MainActor.
ou_screen = plugins.split("private final class GoldgramOUChatScreen:",1)[1].split("private final class GoldgramPersonalChatScreen:",1)[0]
ou_deinit = ou_screen.split("    deinit {",1)[1].split("    @objc private func backgrounded()",1)[0]
assert 'Task { @MainActor in\n                GoldgramPluginRun.releaseUpdateLease(lease)' in ou_deinit
assert 'session?.invalidateAndCancel()' in ou_deinit
# Inspect executable lines only: the explanatory comment contains "self.".
ou_deinit_code = "\n".join(line for line in ou_deinit.splitlines() if not line.lstrip().startswith("//"))
ou_cleanup_task = ou_deinit_code.split("Task { @MainActor in",1)[1].split("}",1)[0].strip()
assert ou_cleanup_task == "GoldgramPluginRun.releaseUpdateLease(lease)"
assert 'self.' not in ou_deinit_code

# OU 2.0 core: exercise the exact Codable state and refresh policy.
ou_finance = s.split("// BEGIN GOLDGRAM_OU_FINANCE_V1\n",1)[1].split("// END GOLDGRAM_OU_FINANCE_V1",1)[0]
ou_core = s.split("// BEGIN GOLDGRAM_OU_CORE_V2\n",1)[1].split("// END GOLDGRAM_OU_CORE_V2",1)[0]
ou_profiles_for_core = s.split("// BEGIN GOLDGRAM_OU_PROFILES_V1\n",1)[1].split("// END GOLDGRAM_OU_PROFILES_V1",1)[0]
ou_core_fixture = r'''
var state = GoldgramOUCore()
precondition(state.interval == 5 && state.autoBalance && !state.directSend)
precondition(state.catalogueDue(now:1000) && state.balanceDue(now:1000))
state.selectedModel = "model-a"
let first = GoldgramOUProtocol.Model(id:"model-a",input:0.000001,output:0.000002)
let second = GoldgramOUProtocol.Model(id:"model-b",input:nil,output:nil)
precondition(state.acceptCatalogue([first,second],now:1000) && state.selectedAvailable)
precondition(!state.catalogueDue(now:1001) && state.catalogueDue(now:4600))
precondition(state.acceptBalance(4.5,now:1000) && state.balanceFresh(now:1299))
precondition(!state.balanceFresh(now:1300) && state.balanceDue(now:1300))
state.balanceAttempt = 1300
precondition(!state.balanceDue(now:1301) && state.balanceDue(now:1360))
state.balanceDirty = true
precondition(!state.balanceFresh(now:1100) && state.balance?.usd == 4.5)
state.directSend = true
precondition(state.maySkipConfirmation(document:false) && !state.maySkipConfirmation(document:true))
state.autoBalance = false
precondition(!state.balanceDue(now:2000))
let saved = state.encode()!
precondition(GoldgramOUCore.decode(saved) == state)
var restored = GoldgramOUCore.decode(saved)!
precondition(restored.acceptCatalogue([],now:1999) && restored.selectedModel == "model-a" && !restored.selectedAvailable)
precondition(GoldgramOUProtocol.catalog(Data(#"{"object":"list","data":[]}"#.utf8))?.isEmpty == true)
precondition(restored.acceptCatalogue([second],now:2000) && restored.selectedModel == "model-a" && !restored.selectedAvailable)
precondition(!restored.acceptCatalogue([second,second],now:2001) && restored.catalogue?.models.count == 1)
precondition(!restored.acceptBalance(-1_000_001,now:2001) && restored.balance?.usd == 4.5)
precondition(restored.acceptBalance(-0.01,now:2001) && restored.balance?.usd == -0.01)
precondition(restored.acceptBalance(.init(remaining:4.18,settled:4.2,pending:0.02),now:2001))
precondition(GoldgramOUCore.decode(restored.encode())?.balance?.pendingUSD == 0.02)
precondition(GoldgramOUCore.decode(saved)?.balance?.settledUSD == nil)
precondition(!restored.acceptBalance(.init(remaining:4.18,settled:4.2,pending:-1),now:2001))
precondition(restored.acceptBalance(4.0,now:2001) && restored.selectedModel == "model-a")
let approvedID = UUID()
restored.profileApprovals = [approvedID.uuidString:.init(revision:approvedID,model:"model-a")]
precondition(GoldgramOUCore.decode(restored.encode()) == restored)
restored.resetCredentialScope()
precondition(restored.profileApprovals == nil)
precondition(restored.selectedModel == "model-a" && restored.catalogue == nil && restored.balance == nil && !restored.directSend)
restored.interval = 2
precondition(restored.encode() == nil)
precondition(GoldgramOUCore.decode(Data(repeating:65,count:GoldgramOUCore.maxBytes+1)) == nil)
precondition(!GoldgramOUCore.fresh(2000,now:1000,seconds:300))
var legacyContext = GoldgramOUCore()
legacyContext.directSend = true
legacyContext.profileApprovals = [approvedID.uuidString:.init(revision:approvedID,model:"model-a")]
precondition(legacyContext.contextLimit == 12)
legacyContext.upgradeContext()
precondition(legacyContext.contextLimit == 60 && !legacyContext.directSend && legacyContext.profileApprovals == nil)
legacyContext.directSend = true
precondition(legacyContext.setContext(24) && legacyContext.directSend)
precondition(legacyContext.setContext(60) && !legacyContext.directSend)
precondition(!legacyContext.setContext(61) && legacyContext.contextLimit == 60)
precondition(GoldgramOUCore.decode(legacyContext.encode()) == legacyContext)
precondition(legacyContext.personalContext)
legacyContext.setPersonalContext(false)
precondition(!legacyContext.personalContext && legacyContext.contextLimit == 60)
precondition(GoldgramOUCore.decode(legacyContext.encode())?.personalContext == false)
legacyContext.setPersonalContext(true)
precondition(legacyContext.personalContext && legacyContext.contextLimit == 60)
var legacyOff = GoldgramOUCore(); precondition(legacyOff.setContext(0) && !legacyOff.personalContext)
legacyOff.setPersonalContext(true); precondition(legacyOff.personalContext && legacyOff.contextLimit == 0)
precondition(legacyOff.effectivePersonalOutput == 8192)
legacyOff.personalOutputTokens = 16384
precondition(GoldgramOUCore.decode(legacyOff.encode())?.effectivePersonalOutput == 16384)
legacyOff.personalOutputTokens = 65536; legacyOff.personalLengthOverride = "detailed"
precondition(GoldgramOUCore.decode(legacyOff.encode())?.effectivePersonalOutput == 65536)
precondition(GoldgramOUCore.decode(legacyOff.encode())?.effectivePersonalLength == "detailed")
legacyOff.personalLengthOverride = nil; legacyOff.personalOutputTokens = 16384
legacyOff.personalOutputTokens = 99999
precondition(legacyOff.encode() == nil)
var styleCore = GoldgramOUCore()
styleCore.upgradeContext()
styleCore.directSend = true
styleCore.profileApprovals = [approvedID.uuidString:.init(revision:approvedID,model:"model-a")]
var settings = GoldgramOUResponseStyle()
precondition(styleCore.responseStyle == nil && styleCore.style == settings)
precondition(styleCore.setStyle(settings) && !styleCore.directSend && styleCore.profileApprovals == nil)
styleCore.directSend = true
settings.partial = false
precondition(styleCore.setStyle(settings) && styleCore.directSend)
settings.maxTokens = 1024
precondition(styleCore.setStyle(settings) && styleCore.directSend)
settings.maxTokens = 2048
precondition(styleCore.setStyle(settings) && !styleCore.directSend)
styleCore.directSend = true
settings.liveliness = 6
precondition(styleCore.setStyle(settings) && !styleCore.directSend)
precondition(GoldgramOUCore.decode(styleCore.encode()) == styleCore)
let beforeStyle = styleCore
settings.creativity = 11
precondition(!styleCore.setStyle(settings) && styleCore == beforeStyle)
var telegramCore = GoldgramOUCore()
precondition(telegramCore.telegramOptions == nil && telegramCore.telegram.provider == "deepseek")
let telegramApproval = GoldgramOUTelegramOptions.Approval(model:"model-a",profile:nil,revision:nil,style:nil)
telegramCore.telegramOptions = .init(provider:"ou",streaming:false,approval:telegramApproval)
precondition(GoldgramOUCore.decode(telegramCore.encode()) == telegramCore)
telegramCore.resetCredentialScope()
precondition(telegramCore.telegram.provider == "ou" && !telegramCore.telegram.streaming && telegramCore.telegram.approval == nil)
telegramCore.telegramOptions?.approval = telegramApproval
precondition(telegramCore.setStyle(GoldgramOUResponseStyle()) && telegramCore.telegram.approval == nil)
telegramCore.telegramOptions?.provider = "unknown"
precondition(telegramCore.encode() == nil)
var recallConsent = GoldgramOUCore()
recallConsent.directSend = true
precondition(recallConsent.maySendPersonal(document:false,manualMemory:false,recalled:false))
precondition(!recallConsent.maySendPersonal(document:false,manualMemory:false,recalled:true))
recallConsent.personalRecallDirect = true
precondition(recallConsent.maySendPersonal(document:false,manualMemory:false,recalled:true))
precondition(!recallConsent.maySendPersonal(document:true,manualMemory:false,recalled:true))
precondition(!recallConsent.maySendPersonal(document:false,manualMemory:true,recalled:true))
precondition(GoldgramOUCore.decode(recallConsent.encode())?.allowsPersonalRecallDirect == true)
recallConsent.setPersonalContext(false)
precondition(!recallConsent.maySendPersonal(document:false,manualMemory:false,recalled:true))
recallConsent.setPersonalContext(true); recallConsent.resetCredentialScope()
precondition(!recallConsent.allowsPersonalRecallDirect)
var manualCore = GoldgramOUCore()
precondition(manualCore.saveManualModel(.init(id:"ergo-uncensored",input:nil,output:nil),checked:nil))
precondition(manualCore.personalModels.count == 1 && manualCore.isManualPersonal("ergo-uncensored") && !manualCore.selectedAvailable)
manualCore.selectedModel = "ergo-uncensored"; manualCore.personalContextBytes = 512000
precondition(!manualCore.selectedAvailable && manualCore.personalPlan(for:"ergo-uncensored").textBytes == 28000)
precondition(GoldgramOUCore.decode(manualCore.encode())?.personalContextBytes == 512000)
precondition(!manualCore.saveManualModel(.init(id:"../bad",input:nil,output:nil),checked:nil))
manualCore.resetCredentialScope()
precondition(manualCore.personalModels.isEmpty && manualCore.personalContextBytes == nil)
var financeCore = GoldgramOUCore()
financeCore.financeEpoch = UUID(); financeCore.financeBudget = .init(daily:0.1,monthly:1,lowBalance:0.2)
precondition(GoldgramOUCore.decode(financeCore.encode())?.financeBudget == financeCore.financeBudget)
financeCore.financeBudget = .init(daily:0,monthly:nil,lowBalance:nil)
precondition(financeCore.encode() == nil)
financeCore.resetCredentialScope()
precondition(financeCore.financeBudget == nil && financeCore.financeEpoch == nil)
print("OpenUncensored core v2 functional fixtures passed")
'''
with tempfile.TemporaryDirectory() as tmp:
    path = pathlib.Path(tmp)/"main.swift"
    path.write_text("import Foundation\nimport CoreFoundation\n"+ou+ou_finance+ou_core+ou_profiles_for_core+ou_core_fixture)
    subprocess.run(["swiftc","-swift-version","6",str(path),"-o",str(path.parent/"ou-core-test")],check=True,timeout=90)
    subprocess.run([str(path.parent/"ou-core-test")],check=True,timeout=30)

# OU 2.1a: profile data validation, selection, duplication and prompt-only import.
ou_profiles = s.split("// BEGIN GOLDGRAM_OU_PROFILES_V1\n",1)[1].split("// END GOLDGRAM_OU_PROFILES_V1",1)[0]
ou_profiles_fixture = r'''
var book = GoldgramOUProfiles.read(nil)!
precondition(book.entries.isEmpty && book.current == nil)
let profile = GoldgramOUProfiles.Entry(title:"Work",prompt:"Be concise",model:"model-a",favorite:true)
precondition(book.save(profile))
book.active = profile.id
precondition(book.current == profile)
precondition(GoldgramOUProfiles.read(book.encode()) == book)
precondition(!book.save(.init(title:"work",prompt:"duplicate")))
precondition(book.copyPrompt(title:"Work",prompt:"Be concise"))
precondition(book.entries.count == 2 && book.entries.last?.title == "Work (2)")
precondition(book.entries.last?.model == nil && book.entries.last?.favorite == false)
precondition(book.current == profile && book.sorted.first == profile)
precondition(!book.save(.init(title:"Too big",prompt:String(repeating:"x",count:1201))))
precondition(book.remove(profile.id) && book.active == nil)
precondition(GoldgramOUProfiles.read(Data(repeating:65,count:GoldgramOUProfiles.maxBytes+1)) == nil)
let request = GoldgramOUProtocol.payload(model:"model-a",history:[],question:"Hello",prompt:"Be concise")!
let decoded = try! JSONSerialization.jsonObject(with:request) as! [String:Any]
let messages = decoded["messages"] as! [[String:String]]
precondition(messages.count == 2 && messages[0] == ["role":"system","content":"Be concise"] && messages[1]["role"] == "user")
precondition(GoldgramOUProtocol.payload(model:"model-a",history:[],question:"Hello",prompt:String(repeating:"x",count:3201)) == nil)
var transferBook = GoldgramOUProfiles()
let original = GoldgramOUProfiles.Entry(title:"Work",prompt:"Be concise",model:"model-a",favorite:true)
precondition(transferBook.save(original)); transferBook.active = original.id
let approval = GoldgramOUApproval(revision:original.approvalRevision,model:"model-a")
precondition(approval.matches(revision:original.approvalRevision,model:"model-a",document:false))
precondition(!approval.matches(revision:original.approvalRevision,model:"model-a",document:true))
precondition(!approval.matches(revision:original.approvalRevision,model:"model-b",document:false))
var changed = original; changed.title = "Renamed"; precondition(transferBook.save(changed))
precondition(transferBook.current?.approvalRevision == original.approvalRevision)
changed.prompt = "New prompt"; precondition(transferBook.save(changed))
precondition(transferBook.current?.approvalRevision != original.approvalRevision)
precondition(!approval.matches(revision:transferBook.current!.approvalRevision,model:"model-a",document:false))
let exported = transferBook.exportPrompts()!
precondition(!exported.contains("model-a") && !exported.contains(original.id.uuidString) && !exported.contains("revision"))
let items = GoldgramOUProfiles.parseTransfer(exported)!
precondition(items.count == 1 && items[0].prompt == "New prompt")
let imported = transferBook.importing(items)!
precondition(imported.entries.count == 2 && imported.current == transferBook.current)
precondition(imported.entries.last?.title == "Renamed (2)" && imported.entries.last?.model == nil && imported.entries.last?.id != original.id)
precondition(GoldgramOUProfiles.parseTransfer(exported.replacingOccurrences(of:"goldgram-ou-profiles",with:"wrong")) == nil)
precondition(GoldgramOUProfiles.parseTransfer(String(repeating:"x",count:GoldgramOUProfiles.maxBytes+1)) == nil)
precondition(transferBook.importing([.init(title:"",prompt:"bad")]) == nil)
precondition(transferBook.importing(Array(repeating:items[0],count:64)) == nil)
precondition(GoldgramOUProfiles.read(imported.encode()) == imported)
var savedProfiles = imported
savedProfiles.active = imported.entries.last!.id
let savedRevision = transferBook.current!.approvalRevision
precondition(savedProfiles.matchesDialogue(profile:original.id,revision:savedRevision))
precondition(!savedProfiles.matchesDialogue(profile:original.id,revision:original.approvalRevision))
precondition(savedProfiles.matchesDialogue(profile:nil,revision:nil))
precondition(!savedProfiles.matchesDialogue(profile:nil,revision:savedRevision))
precondition(!savedProfiles.matchesDialogue(profile:original.id,revision:nil))
precondition(savedProfiles.remove(original.id))
precondition(!savedProfiles.matchesDialogue(profile:original.id,revision:savedRevision))
print("OU profiles functional fixtures passed")
'''
with tempfile.TemporaryDirectory() as tmp:
    path = pathlib.Path(tmp)/"main.swift"
    path.write_text("import Foundation\nimport CoreFoundation\n"+ou+ou_profiles+ou_profiles_fixture)
    subprocess.run(["swiftc","-swift-version","6",str(path),"-o",str(path.parent/"ou-profile-test")],check=True,timeout=90)
    subprocess.run([str(path.parent/"ou-profile-test")],check=True,timeout=30)

# OU 2.1b: separate local transfer and per-profile paid confirmation.
assert 'profileApprovals = nil' in s and 'approvalRevision' in s
assert 'core.maySendPersonal(document:document,manualMemory:memoryIncluded,recalled:!included.isEmpty)' in ou_screen and 'if core.maySendPersonal(document:document,manualMemory:memoryIncluded,recalled:!included.isEmpty)' in ou_screen
assert 'currentRecord()?.ouProfileData == expected' in ou_screen and 'credential.read() == key' in ou_screen
assert 'UIDocumentPickerViewController(forOpeningContentTypes:[.json,.plainText],asCopy:true)' in ou_screen
assert 'book.importing(items)' in ou_screen and 'read(upToCount:GoldgramOUProfiles.maxBytes+1)' in ou_screen
assert 'share.completionWithItemsHandler' in ou_screen and 'profileApprovals = nil' in ou_screen

# OU 2.2a: native independent dialogue book and exact context scope.
ou_dialogs = s.split("// BEGIN GOLDGRAM_OU_DIALOGS_V1\n",1)[1].split("// END GOLDGRAM_OU_DIALOGS_V1",1)[0]
ou_dialog_fixture = r'''
let scope = GoldgramOUDialogs.Scope(model:"model-a",profile:nil,revision:nil)
let other = GoldgramOUDialogs.Scope(model:"model-b",profile:nil,revision:nil)
let now = Date(timeIntervalSince1970:1000)
let empty = GoldgramOUDialogs.read(nil)!
precondition(empty.current == nil && empty.valid)
let first = empty.appending(scope:scope,question:"First",answer:"Answer",now:now)!
precondition(first.current?.title == "First" && first.current?.messages.count == 2)
precondition(GoldgramOUDialogs.read(first.encode()) == first)
precondition(first.appending(scope:other,question:"wrong",answer:"wrong",now:now) == nil)
let profile = UUID()
let revised = GoldgramOUDialogs.Scope(model:"model-a",profile:profile,revision:UUID())
precondition(first.appending(scope:revised,question:"wrong",answer:"wrong",now:now) == nil)
precondition(!GoldgramOUDialogs.Scope(model:"model-a",profile:profile,revision:nil).valid)
var more = first
for i in 1...14 { more = more.appending(scope:scope,question:"Q"+String(i),answer:"A",now:now)! }
precondition(more.current?.messages.count == 30 && more.current?.context().count == 30)
more.active = nil
let separate = more.appending(scope:other,question:"New",answer:"New answer",now:now)!
precondition(separate.dialogs.count == 2 && separate.current?.scope == other)
precondition(separate.dialogs.first?.turns.count == 15)
var renamed = separate
renamed.dialogs[0].title = "Renamed"; renamed.dialogs[0].pinned = true
precondition(renamed.sorted.first?.title == "Renamed")
let prior = renamed.dialogs[0].id
renamed.remove(prior)
precondition(renamed.dialogs.count == 1 && renamed.current?.scope == other)
renamed.remove(renamed.current!.id)
precondition(renamed.current == nil && renamed.dialogs.isEmpty)
precondition(first.appending(scope:scope,question:"",answer:"A",now:now) == nil)
// #366 raised the per-answer limit; keep explicit boundary coverage.
precondition(GoldgramOUProtocol.personalAnswerBytes == 384 * 1024)
precondition(first.appending(scope:scope,question:"Q",answer:String(repeating:"x",count:65537),now:now) != nil)
precondition(first.appending(scope:scope,question:"Q",answer:String(repeating:"x",count:131072),now:now) != nil)
precondition(first.appending(scope:scope,question:"Q",answer:String(repeating:"x",count:131073),now:now) != nil)
precondition(first.appending(scope:scope,question:"Q",answer:String(repeating:"x",count:393216),now:now) != nil)
precondition(first.appending(scope:scope,question:"Q",answer:String(repeating:"x",count:393217),now:now) == nil)
precondition(GoldgramOUDialogs.read(Data(repeating:65,count:GoldgramOUDialogs.maxBytes+1)) == nil)
var invalid = first; invalid.active = UUID()
precondition(invalid.encode() == nil)
var capped = first
for _ in 1..<80 { capped = capped.appending(scope:scope,question:"Q",answer:"A",now:now)! }
precondition(capped.appending(scope:scope,question:"Q",answer:"A",now:now) == nil)
var full = empty
for _ in 0..<40 { full.active = nil; full = full.appending(scope:scope,question:"Q",answer:"A",now:now)! }
full.active = nil
precondition(full.appending(scope:scope,question:"Q",answer:"A",now:now) == nil)
var sixty = first
for i in 1...64 { sixty = sixty.appending(scope:scope,question:"Q"+String(i),answer:"A",now:now)! }
precondition(sixty.current?.context().count == 120)
precondition(sixty.current?.context(limit:12).count == 24)
precondition(sixty.current?.context(limit:0).isEmpty == true)
let longBody = GoldgramOUProtocol.payload(model:"model-a",history:sixty.current!.context(),question:"Next")!
let longRows = (try! JSONSerialization.jsonObject(with:longBody) as! [String:Any])["messages"] as! [[String:String]]
precondition(longRows.count == 121 && longRows.first?["content"] == "Q5" && longRows.last?["content"] == "Next")
let oversized = Array(repeating:[["role":"user","content":String(repeating:"\u{0001}",count:250)],["role":"assistant","content":String(repeating:"\u{0001}",count:250)]],count:60).flatMap{$0}
let trimmed = GoldgramOUProtocol.payload(model:"model-a",history:oversized,question:"Last",prompt:"System")!
let trimmedRows = (try! JSONSerialization.jsonObject(with:trimmed) as! [String:Any])["messages"] as! [[String:String]]
precondition(trimmed.count <= 48000 && trimmedRows.count < 122 && trimmedRows.count % 2 == 0)
precondition(trimmedRows.first?["role"] == "system" && trimmedRows.last?["content"] == "Last")
precondition(GoldgramOUProtocol.payload(model:"model-a",history:oversized+[["role":"user","content":"x"],["role":"assistant","content":"y"]],question:"Last") == nil)
let forkSource = first.appending(scope:scope,question:"Second",answer:"Another",now:now)!
let forkID = forkSource.current!.id
let forked = forkSource.fork(source:forkID,keeping:1,now:now)!
precondition(forked.current?.id != forkID && forked.dialogs.count == 2)
precondition(forked.current?.scope == scope && forked.current?.turns == first.current?.turns)
precondition(forked.dialogs.first == forkSource.current && forkSource.dialogs.count == 1)
precondition(forked.current?.pinned == false && forked.current?.title.hasPrefix("Ветка · ") == true)
precondition(GoldgramOUDialogs.read(forked.encode()) == forked)
let redo = forkSource.fork(source:forkID,keeping:0,now:now)!
precondition(redo.active == nil && redo.dialogs == forkSource.dialogs)
let repeated = redo.appending(scope:scope,question:"Edited",answer:"New",now:now)!
precondition(repeated.dialogs.count == 2 && repeated.dialogs.first == forkSource.current)
precondition(forkSource.fork(source:UUID(),keeping:1,now:now) == nil)
precondition(forkSource.fork(source:forkID,keeping:-1,now:now) == nil)
precondition(forkSource.fork(source:forkID,keeping:3,now:now) == nil)
var forkFull = full; forkFull.active = forkFull.dialogs.first?.id
precondition(forkFull.fork(source:forkFull.current!.id,keeping:1,now:now) == nil)
var forkBig = GoldgramOUDialogs()
for _ in 0..<5 { forkBig = forkBig.appending(scope:scope,question:"Q",answer:String(repeating:"a",count:65536),now:now)! }
precondition(forkBig.fork(source:forkBig.current!.id,keeping:5,now:now) == nil)
var curated = GoldgramOUMemory()
precondition(curated.valid && curated.includedCount == 0 && curated.promptSuffix() == "")
curated.notes = [.init(text:"LocalOnly"),.init(text:"SelectedFact",included:true)]
precondition(curated.valid && curated.promptSuffix() == "")
curated.enabled = true
precondition(curated.includedCount == 1 && curated.promptSuffix()!.contains("SelectedFact") && !curated.promptSuffix()!.contains("LocalOnly"))
let withMemory = first.settingMemory(curated,source:first.current!.id,now:now)!
precondition(withMemory.current?.memory == curated && withMemory.current?.turns == first.current?.turns)
precondition(GoldgramOUDialogs.read(withMemory.encode()) == withMemory && GoldgramOUDialogs.read(first.encode())?.current?.memory == nil)
precondition(withMemory.appending(scope:scope,question:"Again",answer:"OK",now:now)?.current?.memory == curated)
precondition(withMemory.fork(source:withMemory.current!.id,keeping:1,now:now)?.current?.memory == nil)
precondition(withMemory.settingMemory(curated,source:UUID(),now:now) == nil)
precondition(withMemory.settingMemory(GoldgramOUMemory(),source:withMemory.current!.id,now:now)?.current?.memory == nil)
let memBody = GoldgramOUProtocol.payload(model:"model-a",history:[],question:"Q",memory:curated)!
let memRows = (try! JSONSerialization.jsonObject(with:memBody) as! [String:Any])["messages"] as! [[String:String]]
precondition(memRows.count == 2 && memRows.first?["role"] == "system" && memRows.first?["content"]?.contains("SelectedFact") == true && memRows.first?["content"]?.contains("LocalOnly") == false)
precondition(GoldgramOUProtocol.payload(model:"model-a",history:[],question:"Q",task:"Telegram",memory:curated) == nil)
curated.enabled = false
let offBody = GoldgramOUProtocol.payload(model:"model-a",history:[],question:"Q",memory:curated)!
precondition((try! JSONSerialization.jsonObject(with:offBody) as! [String:Any])["messages"] as! [[String:String]] == [["role":"user","content":"Q"]])
curated.notes = [.init(text:String(repeating:"x",count:1001),included:true)]
precondition(!curated.valid && GoldgramOUProtocol.payload(model:"model-a",history:[],question:"Q",memory:curated) == nil)
curated.notes = Array(repeating:.init(text:String(repeating:"a",count:1000),included:true),count:6)
precondition(!curated.valid)
curated.notes = Array(repeating:.init(text:"a"),count:21)
precondition(!curated.valid)
let docMarker = "GOLDGRAM_DOCUMENT_V1"
let docQuestion = "Analyze\n\n"+docMarker+"\n{\"name\":\"example.log\",\"part\":1,\"parts\":2,\"text\":\"selected fragment\"}"
let docBody = GoldgramOUProtocol.payload(model:"model-a",history:[],question:docQuestion)!
let docRows = (try! JSONSerialization.jsonObject(with:docBody) as! [String:Any])["messages"] as! [[String:String]]
precondition(docRows.count == 1 && docRows[0]["content"] == docQuestion)
precondition(String(data:docBody,encoding:.utf8)!.contains(docMarker))
let docHistory = first.appending(scope:scope,question:docQuestion,answer:"Result",now:now)!
let withDocHistory = GoldgramOUProtocol.payload(model:"model-a",history:docHistory.current!.context(),question:"Continue")!
precondition(String(data:withDocHistory,encoding:.utf8)!.contains(docMarker))
let noDocHistory = GoldgramOUProtocol.payload(model:"model-a",history:docHistory.current!.context(limit:0),question:"Continue")!
precondition(!String(data:noDocHistory,encoding:.utf8)!.contains(docMarker))
let docMemory = GoldgramOUMemory(enabled:true,notes:[.init(text:"Relevant note",included:true)])
let docMemBody = GoldgramOUProtocol.payload(model:"model-a",history:[],question:docQuestion,memory:docMemory)!
precondition(String(data:docMemBody,encoding:.utf8)!.contains(docMarker) && String(data:docMemBody,encoding:.utf8)!.contains("Relevant note"))
print("OU dialogue persistence fixtures passed")
'''
with tempfile.TemporaryDirectory() as tmp:
    path = pathlib.Path(tmp)/"main.swift"
    path.write_text("import Foundation\nimport CoreFoundation\n"+ou+ou_dialogs+ou_dialog_fixture)
    subprocess.run(["swiftc","-swift-version","6",str(path),"-o",str(path.parent/"ou-dialog-test")],check=True,timeout=90)
    subprocess.run([str(path.parent/"ou-dialog-test")],check=True,timeout=30)
assert "var ouDialogData: Data?" in plugins and 'input["ouDialogData"]' not in plugins
assert "record.ouDialogData == dialogData" in ou_screen and "record.ouDialogData == expectedDialogData" in ou_screen
assert "dialogs.context(limit:core.contextLimit)" not in ou_screen and "compatibleDialog" in ou_screen
assert "self.persistDialogs(next)" in ou_screen and "guard detachDialog()" in ou_screen
assert "history.append" not in ou_screen and "Ответ не сохранён" in ou_screen

# OU 2.2b: 60 context pairs, bounded JSON, native rich chat and opt-in styled choices.
assert "static let maxContextPairs = 60" in ou and "Array(history.dropFirst(first))" in ou
assert "func upgradeContext()" in ou_core and "if value > contextLimit" in ou_core
assert "GoldgramPersonalRichText.render(row.text)" in ou_screen and "UITableViewDataSource, UITableViewDelegate" in ou_screen
assert "ouStyle:true" in ou_screen and "GoldgramOUAppearance.editor" in ou_screen
assert "UIPasteboard.general.string = blocks.map" in ou_screen and "private let transcript = UITextView()" not in ou_screen
assert "contextButton" in ou_screen and "if core.maySendPersonal(document:document,manualMemory:memoryIncluded,recalled:!included.isEmpty)" in ou_screen

# OU 2.2c: separate grouped preferences, explicit style and search/templates.
assert "struct GoldgramOUResponseStyle" in ou and "style?.maxTokens ?? 2048" in ou
assert "func setStyle(" in ou_core and "responseStyle == nil" in ou_core
assert "style:core.responseStyle" in ou_screen and "core.style.partial" in ou_screen
assert "private final class GoldgramOUPreferencesScreen:" in ou_screen and "GoldgramOUPreferencesScreen(core:initial" in ou_screen
assert "next.setPersonalContext(enabled)" in ou_screen and "self.credential.read() == expectedKey" in ou_screen
assert "if onSave(style,enabled,interval,auto,output,recallDirect,contextBytes,personalLengthOverride)" in ou_screen
assert "scopeValid:" in ou_screen and "showArchivePages()" in ou_screen
assert "Шаблон вставлен. Отправьте вручную." in ou_screen and "self.question.text = text" in ou_screen
assert 'input["responseStyle"]' not in plugins and 'input["ouDialogData"]' not in plugins

# OU 2.3a: explicitly selected native Telegram text route, isolated provider consent.
assert 'struct GoldgramOUTelegramOptions' in ou and 'history:[],question:text' in ou
assert 'if streaming { body["stream_options"]' in ou and 'static func completion(_ data: Data)' in ou
assert 'telegramOptions?.approval = nil' in ou_core and 'telegram.valid' in ou_core
assert 'GoldgramOUTelegramSettingsScreen' in ou_screen and 'next.telegramOptions = options' in ou_screen
assert 'private enum GoldgramOUTelegramRoute' in plugins and 'GoldgramPluginStore.profileEngine(record)' in plugins
native_route = plugins.split('        if GoldgramOUTelegramRoute.enabled(account:account,record:p,peer:routePeer),',1)[1].split('        var input = context',1)[0]
assert 'GoldgramOUProtocol.telegramPayload' in native_route and 'credential.read() == apiKey' in native_route
assert 'selected?["text"]' in native_route and 'context["draft"]' in native_route
assert 'context["messages"]' not in native_route and 'context["peerId"]' not in native_route and 'personalChatData' not in native_route
assert 'core.telegram.maySkip(scope,timed:expiry != nil,document:document)' in native_route
assert 'current.telegram == core.telegram' in native_route and 'record.ouProfileData == p.ouProfileData' in native_route
assert 'selected.removeValue(forKey: "_goldOUTimedUntil")' in plugins and 'selected["_goldOUTimedUntil"] = Double' in chat
assert 'GoldgramOUTelegramOptions.eligibleExpiry(expiresAt' in s and 'forcePreview: output["provider"] as? String == "ou"' in s
assert 'GoldgramOUJSONTransport' in s and 'GoldgramOUJSONTransport(result:' in plugins
assert 'if native && mediaOnly { return nil }' in plugins
# DeepSeek and OU use separate draft-preview permissions; neither can bypass the native writable/scope checks.
assert 'guard policy.allowed else { return }' in s
assert 'if (policy.skip && !forcePreview) || (forcePreview && ouKind.map { GoldgramPluginChatRun.skipOUReplyDraft(account:config.account,id:pluginId,routePeer:routePeer,kind:$0) } == true) { _ = deliver(draft, answer); return }' in s
assert 'GoldgramOUTelegramRun' in plugins and 'GoldgramSSETransport(providerName:"OpenUncensored"' in plugins

# OU 2.2d: explicit local dialogue branches and editable retry; never send automatically.
assert 'func fork(source: UUID, keeping count: Int, now: Date)' in ou_dialogs
assert 'Array(original.turns.prefix(count))' in ou_dialogs and 'next.active = nil' in ou_dialogs
assert 'row.saved, token == nil, compatibleDialog' in ou_screen and 'forkDialog(source:source' in ou_screen
ou_fork_ui = ou_screen.split('    private func forkDialog(',1)[1].split('    private func start()',1)[0]
assert 'localSnapshot(expected)' in ou_fork_ui and 'profileData == expectedProfile' in ou_fork_ui
assert 'pendingQuestion.isEmpty, partial.isEmpty' in ou_fork_ui and 'persistDialogs(next)' in ou_fork_ui
assert 'question.text = draft' in ou_fork_ui and 'sendOrStop' not in ou_fork_ui and 'stream(' not in ou_fork_ui

# OU 2.2e: per-dialogue native notes; external inclusion always requires confirmation.
assert 'struct GoldgramOUMemory: Codable, Equatable' in ou
assert 'guard memory == nil || task == nil' in ou and 'notes.filter(\.included)' in ou
assert 'var memory: GoldgramOUMemory?' in ou_dialogs and 'func settingMemory(' in ou_dialogs
assert 'memory:memory,adaptive:true,personalOutputTokens:core.personalOutputTokens,personalPlan:plan,personalLengthOverride:core.personalLengthOverride)' in ou_screen and 'if core.maySendPersonal(document:document,manualMemory:memoryIncluded,recalled:!included.isEmpty)' in ou_screen
assert 'GoldgramPersonalMemoryScreen(memory:editorMemory,ouStyle:true' in ou_screen
ou_mem_ui = ou_screen.split('    @objc private func openOUMemory()',1)[1].split('    @objc private func openCoreSettings()',1)[0]
assert 'record.ouDialogData == expected' in ou_mem_ui and 'record.ouProfileData == expectedProfile' in ou_mem_ui
assert 'GoldgramPluginRun.reserve' in ou_mem_ui and 'record.ouDialogData = data' in ou_mem_ui and 'self.store.put(record)' in ou_mem_ui
assert 'stream(' not in ou_mem_ui and 'sendOrStop' not in ou_mem_ui

# OU 2.2f: bounded local file extraction, preview and manual insertion; no raw upload.
assert 'UIDocumentPickerDelegate' in ou_screen and 'picker.allowsMultipleSelection = false' in ou_screen
ou_file = ou_screen.split('    private func invalidateOUFile()',1)[1].split('    @objc private func openOUMemory()',1)[0]
assert 'GoldgramPersonalFileReader.read(url)' in ou_file and 'GoldgramPersonalDocumentScreen(document:document,ouStyle:true' in ou_file
assert 'record.ouDialogData == selection.dialogue' in ou_file and 'record.ouProfileData == selection.profile' in ou_file
assert '(question.text ?? "") == selection.draft' in ou_file and 'fileEpoch == selection.epoch' in ou_file
assert 'GoldgramPersonalChatRules.Document.makeQuestion(selection.draft' in ou_file and 'self.question.text = combined' in ou_file
assert 'stream(' not in ou_file and 'sendOrStop' not in ou_file and 'URLSession' not in ou_file
assert 'if core.maySendPersonal(document:document,manualMemory:memoryIncluded,recalled:!included.isEmpty)' in ou_screen and 'В запросе есть фрагмент документа' in ou_screen
assert 'guard fileSelection == nil, !fileReading' in ou_screen
assert 'ouStyle: Bool = false' in document_screen and 'OpenUncensored и обслуживающий модель провайдер' in document_screen

# OU 2.5a: authoritative credit breakdown, safe errors and one foreground settlement refresh.
assert 'struct CreditSnapshot: Equatable' in ou and 'pending_usage_usd' in ou and 'balance_usd' in ou
assert 'balance.snapshot.valid' in ou_core and 'var pendingUSD: Double?' in ou_core
assert 'self.core.acceptBalance(snapshot' in ou_screen and 'balanceDetails(allowed:' in ou_screen
assert 'no-cache, no-store, max-age=0' in ou_screen and 'GoldgramOUMetadataTransport(authenticated:key != nil)' in ou_screen
assert 'if metadataBusy { release() }\n        requestBalance()' in ou_screen
assert 'deadline:.now()+35' in ou_screen and 'self.balanceRefreshEpoch == epoch' in ou_screen
assert 'self.refreshAfterPayment(key:key)' in ou_screen and 'self.coreStore.read().autoBalance' in ou_screen

# OU 2.3b: native local chat binding, no implicit consent or external peer identifiers.
assert 'var chatBindings: [String:ChatBinding]?' in ou and 'static let maxChatBindings = 128' in ou
assert 'core.telegram.binding(routePeer) == nil && core.telegram.maySkip' in native_route
assert 'GoldgramOUTelegramRoute.profile(core:core,book:book,peer:routePeer)?.prompt' in native_route
assert 'profile?.id != pinned { return nil }' in plugins
assert 'func configureOUChat(account:' in plugins and 'options.setBinding(binding,peer:peer)' in plugins
assert 'UILongPressGestureRecognizer(target:self,action:#selector(configureOUChat(_:)))' in s
assert 'routePeer:routePeer' in s and 'routePeer:routePeer' in chat
assert 'current.telegram == core.telegram' in native_route and 'context["peerId"]' not in native_route

# OU 2.3c: native context menu routes use the authoritative workspace, not a second registry.
assert 'GoldgramOUTelegramOptions.customActionID(event:event,key:key)' in plugins
assert 'GoldgramWorkspaceLibrary.combined(legacy:record.fileData?["aicc-workspace-v1.json"]' in plugins
assert '$0.id == id && $0.menu == true' in plugins
assert 'guard customID == nil || custom != nil' in native_route
assert 'GoldgramOUProtocol.customTelegramPayload' in native_route
assert 'record.fileData != p.fileData || record.settings != p.settings' in native_route
assert 'let skip = customID == nil && (replyKind.map' in native_route and 'core.telegram.maySkipReply(replyApproval' in native_route
assert 'customTitle:custom?.title,customPrompt:custom?.prompt' in native_route
assert 'customActionID(event:"context.tap",key:local)' in plugins
assert 'customActionID(event:"context.tap",key:id)' in plugins
assert 'customDraft(output:$0.output,defaultOutput:defaultOutput)' in native_route

# OU 2.3d: menu display, invocation, timed consent and draft preview share peer scope.
assert 'var contextMenu: ContextMenu?' in ou and '(contextMenu?.valid ?? true)' in ou
assert 'visibleActions(p,account:account,routePeer:routePeer)' in plugins
assert 'Self.visibleActions(current,account:account,routePeer:routePeer)' in plugins
assert 'options.visibleContextActions(registered:registered,legacyVisible:legacy,peer:routePeer)' in plugins
assert 'registrations(account: account,routePeer:routePeer).contains(where: { $0.id == id && $0.actions.contains' in plugins
assert 'event != "context.tap" || core.telegram.contextMenu == nil' in native_route
assert 'GoldgramOUTelegramRoute.enabled(account:account,record:current,peer:routePeer) == initialOU' in plugins
assert 'current.contextActions == record.contextActions, current.fileData == record.fileData' in ou_screen
assert 'next.contextMenu = menu' in plugins and 'Контекстное меню OU' in plugins
assert 'draftPolicy(account: config.account, id: pluginId, routePeer:routePeer)' in s
assert 'draftPolicy(account: self.config.account, id: pluginId, routePeer:self.routePeer)' in s


# OU 3.0a1: real filesystem fixtures; no live app migration or paid request.
ou_archive = s.split("// BEGIN GOLDGRAM_OU_PAGED_ARCHIVE_V1\n",1)[1].split("// END GOLDGRAM_OU_PAGED_ARCHIVE_V1",1)[0]
ou_archive_fixture = r'''
let root = FileManager.default.temporaryDirectory.appendingPathComponent("OU-archive-"+UUID().uuidString,isDirectory:true)
defer { try? FileManager.default.removeItem(at:root) }
let archive = GoldgramOUPagedArchive(root:root)
let scope = GoldgramOUDialogs.Scope(model:"model-a",profile:nil,revision:nil)
let now = Date(timeIntervalSince1970:1000)
var old = GoldgramOUDialogs()
for i in 0..<80 { old = old.appending(scope:scope,question:"Q"+String(i),answer:"A"+String(i),now:now)! }
old.dialogs[0].pinned = true
old.dialogs[0].memory = GoldgramOUMemory(enabled:true,notes:[.init(text:"Pinned fact",included:true)])
let original = old
let oldBytes = old.encode()!
precondition(try! archive.readIndex() == nil)
var index = try! archive.migrate(old)
precondition(old == original && GoldgramOUDialogs.read(oldBytes) == old)
precondition(index.current?.id == old.current?.id && index.current?.scope == scope && index.current?.pinned == true)
precondition(index.current?.title == old.current?.title && index.current?.updated == now && index.current?.memory == old.current?.memory)
precondition(index.current?.count == 80 && index.current?.pages.count == 10)
let migrated = try! index.current!.pages.flatMap { try archive.readPage($0) }
precondition(migrated == old.current!.turns)
precondition((try! archive.recent(index.current!,limit:60)) == Array(migrated.suffix(60)))
precondition((try! archive.recent(index.current!,limit:0)).isEmpty)
do { _ = try archive.migrate(old); preconditionFailure("migration replaced index") } catch {}
let firstPage = index.current!.pages.first!
let stale = index
let dialogue = index.current!.id
for i in 80..<1000 {
    index = try! archive.append(expected:index,dialogue:dialogue,scope:scope,turn:.init(question:"Q"+String(i),answer:"A"+String(i)),now:now)
}
precondition(index.current?.count == 1000 && index.current?.pages.count == 125)
precondition(index.current?.pages.first == firstPage)
precondition((try! archive.readPage(firstPage)).first?.question == "Q0")
precondition((try! archive.recent(index.current!,limit:60)).first?.question == "Q940")
precondition((try! archive.recent(index.current!,limit:60)).last?.answer == "A999")
precondition(try! GoldgramOUPagedArchive(root:root).readIndex() == index)
let reloaded = try! index.current!.pages.flatMap { try archive.readPage($0) }
precondition(reloaded.enumerated().allSatisfy { $0.element.question == "Q"+String($0.offset) && $0.element.answer == "A"+String($0.offset) })
do { _ = try archive.append(expected:stale,dialogue:dialogue,scope:scope,turn:.init(question:"Stale",answer:"No"),now:now); preconditionFailure("stale commit") } catch {}
do { _ = try archive.append(expected:index,dialogue:dialogue,scope:.init(model:"other",profile:nil,revision:nil),turn:.init(question:"Wrong",answer:"No"),now:now); preconditionFailure("scope changed") } catch {}
precondition(try! archive.readIndex() == index)
let corrupt = index.current!.pages.last!
let corruptURL = root.appendingPathComponent(corrupt.id.uuidString+".json")
try! Data("broken".utf8).write(to:corruptURL)
do { _ = try archive.readPage(corrupt); preconditionFailure("corrupt page accepted") } catch {}
do { _ = try archive.append(expected:index,dialogue:dialogue,scope:scope,turn:.init(question:"After",answer:"No"),now:now); preconditionFailure("corrupt tail overwritten") } catch {}
precondition(try! archive.readIndex() == index)
let independentRoot = root.deletingLastPathComponent().appendingPathComponent("OU-independent-"+UUID().uuidString,isDirectory:true)
defer { try? FileManager.default.removeItem(at:independentRoot) }
let independent = GoldgramOUPagedArchive(root:independentRoot)
precondition(try! independent.readIndex() == nil)
let empty = try! independent.migrate(GoldgramOUDialogs())
precondition(empty.dialogues.isEmpty && empty.active == nil)
print("OU paged archive migration, 1000-turn persistence and fail-closed fixtures passed")
'''
with tempfile.TemporaryDirectory() as tmp:
    path = pathlib.Path(tmp)/"main.swift"
    path.write_text("import Foundation\nimport CoreFoundation\n"+ou+ou_dialogs+ou_archive+ou_archive_fixture)
    subprocess.run(["swiftc","-swift-version","6",str(path),"-o",str(path.parent/"ou-archive-test")],check=True,timeout=90)
    subprocess.run([str(path.parent/"ou-archive-test")],check=True,timeout=60)
assert 'var ouDialogData: Data?' in plugins
assert 'GoldgramOULiveBook.migrate(legacy,archive:archive)' in ou_screen
assert 'try bytes.write(to:indexURL,options:[.atomic' in ou_archive
assert 'GoldgramOUProtocol.maxContextPairs' in ou_archive

# OU 3.0a2: record-embedded index, bounded display, migration and shared prefix.
ou_live = s.split("// BEGIN GOLDGRAM_OU_LIVE_ARCHIVE_V2\n",1)[1].split("// END GOLDGRAM_OU_LIVE_ARCHIVE_V2",1)[0]
ou_live_fixture = r'''
let base = FileManager.default.temporaryDirectory.appendingPathComponent("OU-live-"+UUID().uuidString,isDirectory:true)
defer { try? FileManager.default.removeItem(at:base) }
let plugin = UUID()
let archive = GoldgramOULiveBook.location(account:"account-a",plugin:plugin,base:base)!
let other = GoldgramOULiveBook.location(account:"account-b",plugin:plugin,base:base)!
precondition(archive.root != other.root)
let scope = GoldgramOUDialogs.Scope(model:"model-a",profile:nil,revision:nil)
let now = Date(timeIntervalSince1970:1000)
var legacy = GoldgramOUDialogs()
for i in 0..<80 { legacy = legacy.appending(scope:scope,question:"Q"+String(i),answer:"A"+String(i),now:now)! }
legacy.dialogs[0].pinned = true
legacy.dialogs[0].memory = GoldgramOUMemory(enabled:true,notes:[.init(text:"fact",included:true)])
let original = legacy
let prepared = try! GoldgramOULiveBook.migrate(legacy,archive:archive)
precondition(legacy == original && prepared.current?.count == 80 && prepared.tail.count == 60)
precondition(prepared.current?.memory == legacy.current?.memory && prepared.current?.id == legacy.active)
func publish(_ book: GoldgramOULiveBook) -> GoldgramOULiveBook {
    try! book.writeStaged()
    let data = book.encode()!
    let verified = try! GoldgramOULiveBook.read(data,archive:book.archive)
    verified.prune()
    return verified
}
let hugeAnswer = String(repeating:"я",count:192*1024)
let longBook = try! GoldgramOULiveBook.read(nil,archive:other)
let publishedLong = publish(longBook.appending(scope:scope,question:"Long answer",answer:hugeAnswer,now:now,truncated:true)!)
precondition(publishedLong.tail.last?.answer == hugeAnswer && publishedLong.tail.last?.truncated == true)
precondition((try! GoldgramOULiveBook.read(publishedLong.encode(),archive:other)).tail.last?.answer == hugeAnswer)
precondition(publishedLong.appending(scope:scope,question:"Q",answer:hugeAnswer+"x",now:now) == nil)
var live = publish(prepared)
let migrationRecord = live.encode()!
precondition(GoldgramOUDialogs.read(migrationRecord) == nil)
let orphanCandidate = live.appending(scope:scope,question:"Unpublished",answer:"No commit",now:now)!
try! orphanCandidate.writeStaged()
let stillPublished = try! GoldgramOULiveBook.read(migrationRecord,archive:archive)
precondition(stillPublished.current?.count == 80 && stillPublished.tail.last?.question == "Q79")
precondition(stillPublished.prune())
precondition(!FileManager.default.fileExists(atPath:archive.root.appendingPathComponent(orphanCandidate.staged[0].ref.id.uuidString+".json").path))
precondition((try! GoldgramOULiveBook.read(migrationRecord,archive:archive)).current?.count == 80)
precondition((try! live.current!.pages.flatMap { try archive.readPage($0) }) == legacy.current!.turns)
precondition(live.offset == 20 && live.context(limit:12).count == 24 && live.context(limit:0).isEmpty)
// Dialogue Engine 2.0: rebind without changing immutable pages/owner or memory.
let originalDialogue = live.current!
let newScope = GoldgramOUDialogs.Scope(model:"model-b",profile:UUID(),revision:UUID())
precondition(live.rebinding(source:UUID(),to:newScope) == nil)
precondition(live.rebinding(source:originalDialogue.id,to:.init(model:"",profile:nil,revision:nil)) == nil)
let rebound = live.rebinding(source:originalDialogue.id,to:newScope)!
precondition(rebound.current?.scope == scope && rebound.current?.effectiveScope == newScope)
precondition(rebound.current?.id == originalDialogue.id && rebound.current?.pages == originalDialogue.pages && rebound.current?.memory == originalDialogue.memory)
precondition(rebound.current?.title == originalDialogue.title && rebound.current?.digest == originalDialogue.digest && rebound.current?.curation == originalDialogue.curation && rebound.tail == live.tail)
precondition(rebound.staged.isEmpty && live.current?.effectiveScope == scope)
let reboundData = rebound.encode()!
precondition((try! JSONDecoder().decode(GoldgramOULiveBook.Record.self,from:reboundData)).format == 3)
precondition((try! JSONDecoder().decode(GoldgramOULiveBook.Record.self,from:migrationRecord)).format == 2)
let reopenedRebound = try! GoldgramOULiveBook.read(reboundData,archive:archive)
precondition(reopenedRebound.current?.effectiveScope == newScope && reopenedRebound.tail == live.tail)
precondition(reopenedRebound.appending(scope:scope,question:"wrong",answer:"wrong",now:now) == nil)
let candidateRebound = reopenedRebound.appending(scope:newScope,question:"new context",answer:"OK",now:now)!
precondition(candidateRebound.current?.count == 81 && candidateRebound.current?.scope == scope)
try! candidateRebound.writeStaged()
let readAfterReboundAppend = try! GoldgramOULiveBook.read(candidateRebound.encode(),archive:archive)
precondition(readAfterReboundAppend.current?.effectiveScope == newScope && readAfterReboundAppend.tail.last?.question == "new context")
precondition((try! GoldgramOULiveBook.read(migrationRecord,archive:archive)).tail.last?.question == "Q79")
precondition(live.prune())
let reboundFork = reopenedRebound.fork(source:originalDialogue.id,keeping:64,now:now)!
precondition(reboundFork.index.valid && reboundFork.current?.scope == scope && reboundFork.current?.effectiveScope == newScope)
precondition(reboundFork.current?.pages.first == originalDialogue.pages.first)
var renamed = reopenedRebound
renamed.dialogs[0].title = "Renamed dialogue"
let reopenedRenamed = try! GoldgramOULiveBook.read(renamed.encode(),archive:archive)
precondition(reopenedRenamed.current?.title == "Renamed dialogue" && reopenedRenamed.current?.pages == originalDialogue.pages && reopenedRenamed.current?.effectiveScope == newScope)
precondition(reopenedRenamed.current?.memory == originalDialogue.memory && reopenedRenamed.tail == live.tail)
let returnedScope = reopenedRebound.rebinding(source:originalDialogue.id,to:scope)!
precondition(returnedScope.current?.continuationScope == scope && returnedScope.current?.effectiveScope == scope)
precondition((try! JSONDecoder().decode(GoldgramOULiveBook.Record.self,from:returnedScope.encode()!)).format == 3)
let wrongFormat = try! JSONEncoder().encode(GoldgramOULiveBook.Record(format:2,index:rebound.index))
do { _ = try GoldgramOULiveBook.read(wrongFormat,archive:archive); preconditionFailure("v2 override accepted") } catch { }

for i in 80..<160 { live = publish(live.appending(scope:scope,question:"Q"+String(i),answer:"A"+String(i),now:now)!) }
precondition(live.current?.count == 160 && live.tail.count == 60 && live.offset == 100)
let adaptiveRows = try! GoldgramOUArchiveSearch.adaptiveRecent(archive:archive,refs:live.current!.pages,budget:28000)
precondition(adaptiveRows.count == 320 && adaptiveRows.first?["content"] == "Q0" && adaptiveRows.last?["content"] == "A159")
let adaptiveBody = GoldgramOUProtocol.payload(model:"model-a",history:adaptiveRows,question:"Next",adaptive:true)!
precondition((try! JSONSerialization.jsonObject(with:adaptiveBody) as! [String:Any])["messages"].map { ($0 as! [[String:String]]).count } == 322)
precondition(GoldgramOUProtocol.payload(model:"model-a",history:adaptiveRows,question:"Next") == nil)
precondition(GoldgramOUProtocol.payload(model:"model-a",history:adaptiveRows,question:"Next",task:"Reply",adaptive:true) == nil)
let tinyRows = try! GoldgramOUArchiveSearch.adaptiveRecent(archive:archive,refs:live.current!.pages,budget:72)
precondition(tinyRows.count == 2 && tinyRows.first?["content"] == "Q159")
precondition((try! GoldgramOUArchiveSearch.adaptiveRecent(archive:archive,refs:live.current!.pages,budget:0)).isEmpty)
let cancelledAdaptive = GoldgramOUArchiveSearch.Cancellation(); cancelledAdaptive.cancel()
do { _ = try GoldgramOUArchiveSearch.adaptiveRecent(archive:archive,refs:live.current!.pages,budget:28000,cancellation:cancelledAdaptive); preconditionFailure("cancelled adaptive context accepted") } catch {}
let escapedRows = Array(repeating:[["role":"user","content":String(repeating:"\"",count:1000)],["role":"assistant","content":String(repeating:"\\",count:1000)]],count:60).flatMap{$0}
let escapedBody = GoldgramOUProtocol.payload(model:"model-a",history:escapedRows,question:"Next",adaptive:true)!
precondition(escapedBody.count <= 48000)

let adaptiveRecall = try! GoldgramOUArchiveSearch.recall(archive:archive,refs:live.current!.pages,question:"Q10",recent:100,adaptive:true)
precondition(adaptiveRecall.contains(where:{$0.ordinal == 11}) && adaptiveRecall.allSatisfy({$0.ordinal <= 60}))
let pageIndex = GoldgramOUArchiveSearch.PageIndex()
let indexedFirst = try! GoldgramOUArchiveSearch.recall(archive:archive,refs:live.current!.pages,question:"Q42",recent:0,adaptive:true,index:pageIndex)
let indexedSecond = try! GoldgramOUArchiveSearch.recall(archive:archive,refs:live.current!.pages,question:"Q42",recent:0,adaptive:true,index:pageIndex)
precondition(indexedFirst.map(\.ordinal) == indexedSecond.map(\.ordinal))
let diskIndex = GoldgramOUArchiveSearch.PageIndex.location(archive:archive,base:base)
let indexWork = GoldgramOUArchiveSearch.Cancellation()
let activeID = live.current!.id
let persistentIndex = GoldgramOUArchiveSearch.PageIndex()
persistentIndex.load(diskIndex,dialogue:activeID,refs:live.current!.pages)
try! persistentIndex.rebuild(archive:archive,refs:live.current!.pages,dialogue:activeID,cancellation:indexWork)
precondition(persistentIndex.coverage(live.current!.pages) == live.current!.pages.count)
precondition(persistentIndex.save(diskIndex,dialogue:activeID,refs:live.current!.pages,cancellation:indexWork))
let loadedIndex = GoldgramOUArchiveSearch.PageIndex()
loadedIndex.load(diskIndex,dialogue:activeID,refs:live.current!.pages)
precondition(loadedIndex.coverage(live.current!.pages) == live.current!.pages.count)
let loadedRecall = try! GoldgramOUArchiveSearch.recall(archive:archive,refs:live.current!.pages,question:"Q42",recent:0,adaptive:true,index:loadedIndex)
precondition(loadedRecall.map(\.ordinal) == indexedFirst.map(\.ordinal))
let otherIndex = GoldgramOUArchiveSearch.PageIndex()
otherIndex.load(diskIndex,dialogue:UUID(),refs:live.current!.pages)
precondition(otherIndex.coverage(live.current!.pages) == 0)
try! Data("broken".utf8).write(to:diskIndex)
let corruptIndex = GoldgramOUArchiveSearch.PageIndex()
corruptIndex.load(diskIndex,dialogue:activeID,refs:live.current!.pages)
precondition(corruptIndex.coverage(live.current!.pages) == 0)
try! FileManager.default.removeItem(at:diskIndex)
let sourceFact = GoldgramOUPagedArchive.Digest.Fact(ordinal:43,quote:"Q42")
precondition((try! GoldgramOUArchiveSearch.source(archive:archive,refs:live.current!.pages,fact:sourceFact)).question == "Q42")
var policy = GoldgramOUPagedArchive.Curation()
precondition(policy.pin(sourceFact) && policy.facts(nil) == [sourceFact])
precondition(policy.exclude(sourceFact) && policy.pinned.isEmpty && policy.suppresses("Q42"))
let excludedRecall = try! GoldgramOUArchiveSearch.recall(archive:archive,refs:live.current!.pages,question:"Q42",recent:0,adaptive:true,curation:policy)
precondition(!excludedRecall.contains(where:{$0.ordinal == 43}))
let curated = live.settingCuration(policy,source:activeID)!
let reopenedCurated = try! GoldgramOULiveBook.read(curated.encode(),archive:archive)
precondition(reopenedCurated.current?.curation == policy && reopenedCurated.current?.pages == live.current?.pages)
let rebuiltDigest = try! GoldgramOUArchiveSearch.buildDigest(archive:archive,refs:live.current!.pages,existing:nil)
precondition(curated.settingDigest(rebuiltDigest,source:activeID)?.current?.curation == policy)
let indexedMiss = try! GoldgramOUArchiveSearch.recall(archive:archive,refs:live.current!.pages,question:"unfindableterm",recent:0,adaptive:true,index:pageIndex)
precondition(indexedMiss.isEmpty)
let allOld = try! GoldgramOUArchiveSearch.recall(archive:archive,refs:live.current!.pages,question:"Q10",recent:0,adaptive:true)
precondition(allOld.count > 4 && allOld.reduce(0,{$0+$1.bytes+GoldgramOUArchiveSearch.adaptivePairOverhead}) <= GoldgramOUArchiveSearch.recallMaxBytes)

precondition(live.tail.first?.question == "Q100" && live.tail.last?.answer == "A159")
let searchOld = try! GoldgramOUArchiveSearch.search(archive:archive,refs:live.current!.pages,query:"q0")
precondition(searchOld.matches == 1 && searchOld.scanned == 160 && searchOld.hits.first?.ordinal == 1)
precondition(searchOld.hits.first?.pageIndex == 0 && searchOld.hits.first?.turnIndex == 0)
let searchAll = try! GoldgramOUArchiveSearch.search(archive:archive,refs:live.current!.pages,query:"Q")
precondition(searchAll.matches == 160 && searchAll.hits.count == 40 && searchAll.hits.first?.ordinal == 160 && searchAll.hits.last?.ordinal == 121)
let searchBoth = try! GoldgramOUArchiveSearch.search(archive:archive,refs:live.current!.pages,query:"Q159 A159")
precondition(searchBoth.matches == 1 && searchBoth.hits.first?.ordinal == 160)
precondition(GoldgramOUArchiveSearch.terms("Ёлка ЕЛКА") == ["елка"] && GoldgramOUArchiveSearch.terms(" ") == nil)
precondition(GoldgramOUArchiveSearch.terms(String(repeating:"x",count:257)) == nil)
do { _ = try GoldgramOUArchiveSearch.search(archive:archive,refs:[live.current!.pages[0],live.current!.pages[0]],query:"Q"); preconditionFailure("duplicate refs") } catch {}
precondition(GoldgramOUPagedArchive.quotaBytes == 512*1024*1024)
precondition(GoldgramOUPagedArchive.maxPages > 4096 && GoldgramOUPagedArchive.indexBytes > 1024*1024)
let largeRefs = (0..<4097).map { _ in GoldgramOUPagedArchive.Ref(id:UUID(),count:8,bytes:120000,checksum:1) }
var largeIndex = live.index
largeIndex.dialogues[0].pages = largeRefs
precondition(largeIndex.valid && largeIndex.current?.count == 32776)
precondition((try! JSONEncoder().encode(largeIndex)).count < GoldgramOUPagedArchive.indexBytes)
largeIndex.dialogues[0].pages = largeRefs.map { .init(id:$0.id,count:8,bytes:140000,checksum:1) }
precondition(!largeIndex.valid)
let recalled = try! GoldgramOUArchiveSearch.recall(archive:archive,refs:live.current!.pages,question:"Напомни Q42",recent:60)
precondition(recalled.count == 1 && recalled[0].ordinal == 43 && recalled[0].question == "Q42" && recalled[0].answer == "A42")
precondition((try! GoldgramOUArchiveSearch.recall(archive:archive,refs:live.current!.pages,question:"Q159",recent:60)).isEmpty)
precondition((try! GoldgramOUArchiveSearch.recall(archive:archive,refs:live.current!.pages,question:"Q42",recent:0)).isEmpty)
let cancelledRecall = GoldgramOUArchiveSearch.Cancellation(); cancelledRecall.cancel()
do { _ = try GoldgramOUArchiveSearch.recall(archive:archive,refs:live.current!.pages,question:"Q42",recent:60,cancellation:cancelledRecall); preconditionFailure("cancelled recall accepted") } catch {}
var factDigest = try! GoldgramOUArchiveSearch.buildDigest(archive:archive,refs:live.current!.pages,existing:nil)
precondition(factDigest.through == 160 && factDigest.facts.isEmpty)
let newFact = live.appending(scope:scope,question:"Мы решили использовать тестовый архив",answer:"OK",now:now,truncated:true,preparedDigest:factDigest)!
let factBook = publish(newFact)
precondition(factBook.current?.digest?.through == 161 && factBook.current?.digest?.facts.last?.ordinal == 161)
precondition(factBook.tail.last?.truncated == true && factBook.tail.last!.continuationPrompt.utf8.count <= 8000)
let giantTurn = GoldgramOUDialogs.Turn(question:"GOLDGRAM_DOCUMENT_V1 "+String(repeating:"界",count:2000),answer:String(repeating:"界",count:40000),truncated:true)
precondition(giantTurn.valid && giantTurn.continuationPrompt.utf8.count <= 8000 && giantTurn.continuationPrompt.contains("GOLDGRAM_DOCUMENT_V1"))
let giantBook = publish(factBook.appending(scope:scope,question:giantTurn.question,answer:giantTurn.answer,now:now,truncated:true)!)
let clipped = try! GoldgramOUArchiveSearch.adaptiveRecent(archive:archive,refs:giantBook.current!.pages,budget:28000)
precondition(clipped.count == 2 && clipped[0]["content"] == giantTurn.question && clipped[1]["content"]!.contains("[Часть длинного ответа пропущена]"))
precondition(clipped.reduce(0,{$0+($1["content"] ?? "").utf8.count}) < 28000)
let giantReloaded = try! GoldgramOULiveBook.read(giantBook.encode(),archive:archive)
precondition(giantReloaded.tail.last == giantTurn)

let backfill = try! GoldgramOUArchiveSearch.buildDigest(archive:archive,refs:giantBook.current!.pages,existing:factDigest)
precondition(backfill == giantBook.current!.digest)
let remembered = try! GoldgramOUArchiveSearch.recall(archive:archive,refs:giantBook.current!.pages,question:"Что мы решили",recent:0,adaptive:true,digest:backfill)
precondition(remembered.contains(where:{$0.ordinal == 161}))
precondition(GoldgramOUPagedArchive.Digest.quote("GOLDGRAM_DOCUMENT_V1 запомни текст") == nil)
precondition(GoldgramOUPagedArchive.Digest.quote("У меня есть вопрос?") == nil)
precondition(GoldgramOUPagedArchive.Digest.quote("Продолжи предыдущий незавершённый ответ. У меня проект") == nil)
live = giantBook
let prior = live.current!
let branch = publish(live.fork(source:prior.id,keeping:137,now:now)!)
precondition(branch.current?.count == 137 && branch.dialogues.count == 2 && branch.current?.memory == nil)
precondition(branch.current?.pages.first == prior.pages.first && branch.tail.last?.question == "Q136")
precondition(branch.index.valid)
var invalid = branch.index
invalid.dialogues[1] = .init(id:UUID(),scope:.init(model:"other",profile:nil,revision:nil),title:"Invalid share",pinned:false,updated:now,memory:nil,pages:branch.current!.pages)
invalid.active = invalid.dialogues[1].id
precondition(!invalid.valid)
var deleted = branch
deleted.remove(prior.id)
deleted = publish(deleted)
precondition(deleted.dialogues.count == 1 && (try! archive.readPage(deleted.current!.pages.first!)).first?.question == "Q0")
let ref = deleted.current!.pages.last!
let url = archive.root.appendingPathComponent(ref.id.uuidString+".json")
let bytes = try! Data(contentsOf:url)
var corrupt = bytes
let position = corrupt.firstIndex(of:81)! // ASCII Q
corrupt[position] = 82
try! corrupt.write(to:url)
do { _ = try archive.readPage(ref); preconditionFailure("same size corruption") } catch {}
do { _ = try GoldgramOUArchiveSearch.search(archive:archive,refs:deleted.current!.pages,query:"Q0"); preconditionFailure("corrupt search accepted") } catch {}
try! bytes.write(to:url)
var detached = deleted
detached.active = nil
detached = publish(detached)
precondition(detached.current == nil && detached.tail.isEmpty)
let new = publish(detached.appending(scope:scope,question:"New",answer:"OK",now:now)!)
precondition(new.current?.count == 1 && new.dialogues.count == 2)
precondition((try! GoldgramOUArchiveSearch.search(archive:archive,refs:new.current!.pages,query:"Q0")).hits.isEmpty)
precondition((try! GoldgramOULiveBook.read(new.encode(),archive:archive)).current?.id == new.active)
precondition((try! GoldgramOULiveBook.read(nil,archive:other)).dialogues.isEmpty)
print("OU live archive v2 migration, paging, append, shared fork, corruption fixtures passed")
'''
with tempfile.TemporaryDirectory() as tmp:
    path = pathlib.Path(tmp)/"main.swift"
    ou_search = s.split("// BEGIN GOLDGRAM_OU_ARCHIVE_SEARCH_V1\n",1)[1].split("// END GOLDGRAM_OU_ARCHIVE_SEARCH_V1",1)[0]
    path.write_text("import Foundation\nimport CoreFoundation\n"+ou+ou_dialogs+ou_archive+ou_live+ou_search+ou_live_fixture)
    subprocess.run(["swiftc","-swift-version","6",str(path),"-o",str(path.parent/"ou-live-test")],check=True,timeout=90)
    subprocess.run([str(path.parent/"ou-live-test")],check=True,timeout=60)
assert 'let verified = try GoldgramOULiveBook.read(data,archive:next.archive)' in ou_screen
assert 'record = latest; record.ouDialogData = data' in ou_screen and 'archiveCleanupWarning = !verified.prune()' in ou_screen
assert 'if !next.staged.isEmpty { try next.writeStaged() }' in ou_screen
assert 'archivePagesButton' in ou_screen and 'dialogBook?.offset' in ou_screen
assert 'GoldgramOULiveBook' not in native_route

# OU 3.0b1: search is local, scoped to one dialogue; source readback and UI revalidation.
assert 'let root = book.archive.root, refs = dialog.pages, dialogueID = dialog.id' in ou_screen
assert 'GoldgramOUArchiveSearch.search(archive:GoldgramOUPagedArchive(root:root),refs:refs,query:query)' in ou_screen
assert 'self.archiveSearchEpoch == epoch' in ou_screen
assert 'current.ouDialogData == expected && current.ouProfileData == expectedProfile && self.dialogBook?.current?.id == dialogueID' in ou_screen
assert 'GoldgramOUArchiveSearch' not in native_route
assert 'GoldgramOUArchiveSearch.adaptiveRecent(archive:archive,refs:refs,budget:budget,cancellation:work)' in ou_screen

# OU reply preferences and native selected reply target.
assert 'withUpdatedReplyMessageSubject(reply).withUpdatedEffectiveInputState' in chat
assert 'replyInsert:local == "aicc_ctx_reply" ? replyInsert : nil' in s
assert 'let deliver = replyInsert ?? insert' in s and '_ = deliver(draft, answer)' in s
assert 'input.removeValue(forKey:"_goldOUContextRows")' in plugins
assert 'source:replySource.text' in native_route and 'style:core.style' in native_route
assert 'current.telegram.replyTuning(replyKind) == tuning' in native_route and 'current.telegram.replyScope(currentScope,kind:replyKind) == replyApproval' in native_route
assert 'GoldgramOUTelegramOptions.ReplyKind.allCases.count' in plugins
ou_reply_fixture = r'''
var options = GoldgramOUTelegramOptions()
let scope = GoldgramOUTelegramOptions.Approval(model:"test-model",profile:nil,revision:nil,style:nil)
precondition(!options.maySkipReply(scope,kind:.group,limit:12,document:false))
options.setReplyPreference(.init(request:scope,contextLimit:12,skipDraft:true),kind:.group)
precondition(options.valid && options.maySkipReply(scope,kind:.group,limit:12,document:false))
precondition(!options.maySkipReply(scope,kind:.user,limit:12,document:false))
precondition(!options.maySkipReply(scope,kind:.group,limit:13,document:false))
precondition(!options.maySkipReply(scope,kind:.group,limit:12,document:true))
precondition(options.replyPreference(.group).skipDraft && !options.replyPreference(.timed).skipDraft)
precondition(try! JSONDecoder().decode(GoldgramOUTelegramOptions.self,from:JSONEncoder().encode(options)) == options)
precondition(GoldgramOUTelegramOptions.ReplyKind.resolve(type:"group",comments:true,timed:false) == .comments)
precondition(GoldgramOUTelegramOptions.ReplyKind.resolve(type:"group",comments:true,timed:true) == .timed)
let rows: [[String:Any]] = (1...5).map { ["id":String($0),"id_num":Int32($0),"timestamp":Int32($0),"text":"old-"+String($0)] }
let source = GoldgramOUTelegramOptions.replySource(text:"target",rows:rows,target:rows[3],limit:1,timed:false)
precondition(source.count == 2 && source.text.contains("old-2") && source.text.contains("old-3") && !source.text.contains("old-4") && !source.text.contains("old-5"))
precondition(GoldgramOUTelegramOptions.replySource(text:"target",rows:rows,target:rows[3],limit:12,timed:true).text == "target")
precondition(GoldgramOUTelegramOptions.replySource(text:"target",rows:rows,target:rows[3],limit:0,timed:false).count == 0)
precondition(GoldgramOUTelegramOptions.replySource(text:String(repeating:"x",count:7990),rows:rows,target:nil,limit:12,timed:false).count == 0)
print("OU per-category reply preferences and bounded visible context fixtures passed")
'''
with tempfile.TemporaryDirectory() as tmp:
    path = pathlib.Path(tmp)/"main.swift"
    path.write_text("import Foundation\nimport CoreFoundation\n"+ou+ou_reply_fixture)
    subprocess.run(["swiftc","-swift-version","6",str(path),"-o",str(path.parent/"ou-reply-test")],check=True,timeout=90)
    subprocess.run([str(path.parent/"ou-reply-test")],check=True,timeout=30)

# Independent OU reply tuning, isolated migration and consent invalidation.
assert 'telegram.migrateReplyTuning(style:value.style,limit:value.contextLimit)' in s
assert 'style:replyStyle,tool:tool' in native_route and 'limit:replyLimit,timed:expiry != nil' in native_route
assert 'GoldgramOUReplyTuningScreen(kind:kind,tuning:options.replyTuning(kind))' in plugins
assert 'telegramOptions?.clearReplyApprovals()' in ou_core
ou_reply_tuning_fixture = r'''
var options = GoldgramOUTelegramOptions()
var style = GoldgramOUResponseStyle()
style.liveliness = 9
let scope = GoldgramOUTelegramOptions.Approval(model:"test-model",profile:nil,revision:nil,style:style)
options.setReplyPreference(.init(request:scope,contextLimit:12,skipDraft:true),kind:.group)
options.migrateReplyTuning(style:style,limit:12)
precondition(options.valid && options.replyTuning(.group).style == style && options.replyTuning(.timed).pairs == 0)
precondition(options.maySkipReply(options.replyScope(scope,kind:.group),kind:.group,limit:12,document:false))
var comments = options.replyTuning(.comments)
comments.style.liveliness = 2
comments.pairs = 3
precondition(options.setReplyTuning(comments,kind:.comments))
precondition(options.replyTuning(.group).style.liveliness == 9 && options.replyTuning(.comments).pairs == 3)
options.migrateReplyTuning(style:.init(),limit:60)
precondition(options.replyTuning(.comments) == comments && options.replyTuning(.group).pairs == 12)
var group = options.replyTuning(.group)
group.style.emotion = 1
precondition(options.setReplyTuning(group,kind:.group))
precondition(!options.maySkipReply(options.replyScope(scope,kind:.group),kind:.group,limit:12,document:false))
precondition(options.replyPreference(.group).skipDraft)
precondition(!options.setReplyTuning(.init(pairs:1),kind:.timed))
let encoded = try! JSONEncoder().encode(options)
precondition(try! JSONDecoder().decode(GoldgramOUTelegramOptions.self,from:encoded) == options)
options.clearReplyApprovals()
precondition(options.replyTuning(.comments) == comments && options.replyTuning(.group) == group)
print("OU independent reply tuning, migration and scoped consent fixtures passed")
'''
with tempfile.TemporaryDirectory() as tmp:
    path = pathlib.Path(tmp)/"main.swift"
    path.write_text("import Foundation\nimport CoreFoundation\n"+ou+ou_reply_tuning_fixture)
    subprocess.run(["swiftc","-swift-version","6",str(path),"-o",str(path.parent/"ou-reply-tuning-test")],check=True,timeout=90)
    subprocess.run([str(path.parent/"ou-reply-tuning-test")],check=True,timeout=30)

# Standing consent is explicitly enabled, independent of model/profile, and
# never inferred from an old scoped approval. Documents and timed warnings remain protected.
assert 'self.options.disableRoutineWindows(); self.tableView.reloadData()' in plugins
assert 'core.telegram.maySkipPersistentTool(scope,timed:expiry != nil,document:document)' in native_route
assert 'let skip = customID == nil &&' in native_route
assert 'persistentToolApproval = nil' in ou
ou_standing_fixture = r'''
var options = GoldgramOUTelegramOptions()
options.migrateReplyTuning(style:.init(),limit:60)
let first = GoldgramOUTelegramOptions.Approval(model:"model-a",profile:nil,revision:nil,style:.init())
let second = GoldgramOUTelegramOptions.Approval(model:"model-b",profile:UUID(),revision:UUID(),style:.init())
precondition(!options.allRoutineWindowsOff && !options.maySkipReply(first,kind:.comments,limit:18,document:false))
options.disableRoutineWindows()
precondition(options.valid && options.allRoutineWindowsOff)
for kind in GoldgramOUTelegramOptions.ReplyKind.allCases {
    let count = options.replyTuning(kind).pairs
    precondition(options.maySkipReply(first,kind:kind,limit:count,document:false))
    precondition(options.maySkipReply(second,kind:kind,limit:count,document:false))
    precondition(!options.maySkipReply(second,kind:kind,limit:count,document:true))
    precondition(options.replyPreference(kind).skipDraft)
}
precondition(!options.maySkipReply(second,kind:.timed,limit:1,document:false))
precondition(options.maySkipPersistentTool(second,timed:false,document:false))
precondition(!options.maySkipPersistentTool(second,timed:true,document:false))
precondition(!options.maySkipPersistentTool(second,timed:false,document:true))
var tuning = options.replyTuning(.comments)
tuning.style.liveliness = 10
tuning.pairs = 3
precondition(options.setReplyTuning(tuning,kind:.comments))
precondition(options.maySkipReply(second,kind:.comments,limit:3,document:false))
precondition(!options.maySkipReply(second,kind:.comments,limit:18,document:false))
options.setPersistentReply(false,kind:.comments)
precondition(!options.maySkipReply(second,kind:.comments,limit:3,document:false))
precondition(options.maySkipReply(second,kind:.group,limit:18,document:false))
let data = try! JSONEncoder().encode(options)
precondition(try! JSONDecoder().decode(GoldgramOUTelegramOptions.self,from:data) == options)
options.clearReplyApprovals()
precondition(!options.maySkipReply(second,kind:.group,limit:18,document:false))
precondition(!options.maySkipPersistentTool(second,timed:false,document:false))
precondition(options.replyPreference(.group).skipDraft && options.replyTuning(.comments) == tuning)
print("OU standing explicit consent, category isolation and credential reset passed")
'''
with tempfile.TemporaryDirectory() as tmp:
    path = pathlib.Path(tmp)/"main.swift"
    path.write_text("import Foundation\nimport CoreFoundation\n"+ou+ou_standing_fixture)
    subprocess.run(["swiftc","-swift-version","6",str(path),"-o",str(path.parent/"ou-standing-test")],check=True,timeout=90)
    subprocess.run([str(path.parent/"ou-standing-test")],check=True,timeout=30)

# Owner's routine defaults are applied at read time, not only after saving UI.
assert 'telegram.disableRoutineWindows()' in s and 'value.directSend = true' in s
assert 'standardManual = GoldgramPluginStore.profileEngine(record)' in plugins
assert 'standardManual && GoldgramPluginStore.profileEngine(current)' in plugins
assert 'GoldgramPluginStore.profileEngine(current) || GoldgramPluginConfirmationPolicy.skipDraft' in plugins
assert 'core.maySendPersonal(document:document,manualMemory:memoryIncluded,recalled:!included.isEmpty)' in ou_screen
assert 'if core.maySendPersonal(document:document,manualMemory:memoryIncluded,recalled:!included.isEmpty)' in ou_screen
assert 'request.memoryCount == 0' in plugins
assert 'replyKind:draftKind,writable:' in native_route

# OU 3.0b2: bounded long-term recall and exact preview; no second paid request.
assert 'GoldgramOUArchiveSearch.recall(archive:archive,refs:refs,question:text,recent:recent.count/2,cancellation:work,adaptive:true,digest:digest,index:index,byteLimit:plan.expanded ? min(64000,plan.textBytes/4) : 8000,curation:curation)' in ou_screen
assert 'self.recallWork === work' in ou_screen and 'self.archiveSearchEpoch == epoch' in ou_screen
assert 'if core.maySendPersonal(document:document,manualMemory:memoryIncluded,recalled:!included.isEmpty)' in ou_screen
assert 'Найденные старые пары, которые войдут в этот запрос:' in ou_screen
assert 'let retained = min(recalled.count,max(0,pairs-tail.count/2))' in ou_screen
assert 'range.count <= 128' in ou_screen
assert 'GoldgramOUArchiveSearch.recall' not in native_route

# OU 3.0b3: adaptive personal context, not a fixed number of stored or sent pairs.
assert 'var personalContextEnabled: Bool?' in ou_core and 'mutating func setPersonalContext' in ou_core
assert 'var personalRecallDirect: Bool?' in ou_core and 'personalRecallDirect = nil' in ou_core
assert 'Старая память без окна' in ou_screen and 'next.personalRecallDirect = recallDirect' in ou_screen
assert 'self.coreStore.read().personalRecallDirect == expectedRecallDirect' in ou_screen
assert 'history.count <= (adaptive ? 28000 : maxContextPairs * 2)' in ou
assert 'guard !adaptive || (task == nil && customInstruction == nil)' in ou
assert 'Контекст: автоматически · весь диалог' in ou_screen
assert 'Предыдущих пар в контексте' not in ou_screen
assert 'memory:memory,adaptive:true' in ou_screen
assert 'GoldgramOUArchiveSearch.adaptiveRecent' not in native_route

# OU 3.0c1: independent large personal output, explicit truncation and local extractive memory.
assert 'personalOutputLimits = [4096,8192,16384,32768,65536]' in ou
assert 'personalOutputTokens: Int?' in ou_core
assert 'personalContextBytes: Int?' in ou_core and 'personalManualModels' in ou_core
assert 'Диагностика каталога' in ou_screen and 'Добавить / проверить ID модели' in ou_screen
assert 'core.isManualPersonal(selected)' in ou_screen and '&& !manual' in ou_screen
assert 'contextProgress.progress' in ou_screen and 'personalPlan:plan' in ou_screen
assert 'class PageIndex' in ou_search and 'index.mightMatch(ref,words:words)' in ou_search
assert 'Memory Center · OU' in ou_screen and 'Перестроить индекс и сводку' in ou_screen
assert 'outputSettingLabel(output,length:personalLength)' in ou_screen and 'outputLabel(value)' in ou_screen
assert 'func settingCuration' in ou_live and 'func settingDigest' in ou_live
assert 'policy.suppresses(turn.question)' in ou_search and 'curation:curation' in ou_screen
assert 'Memory Center · OU' not in native_route and 'settingCuration' not in native_route
assert 'personalManualModels' not in native_route and 'personalPlan:' not in native_route
assert 'largeResponse:true,extendedResponse:extended,update:' in ou_screen
assert 'core.effectivePersonalOutput <= GoldgramOUProtocol.standardPersonalOutputLimit' in ou_screen
assert 'personalLengthOverride:core.personalLengthOverride' in ou_screen and 'personalLengthOverride:' not in native_route
assert 'Открыть полный текст' in ou_screen and 'row.text.utf8.prefix(32 * 1024)' in ou_screen
assert 'selectedModel:selected' in ou_screen
assert 'truncated:value.reason == "length",preparedDigest:digest' in ou_screen
assert 'Продолжить незавершённый ответ' in ou_screen
assert 'question.text = turn.continuationPrompt' in ou_screen
assert 'GoldgramOUArchiveSearch.buildDigest' in ou_screen and 'Сводка и факты' in ou_screen
assert 'GoldgramOUArchiveSearch.buildDigest' not in native_route

assert 'let document = question.contains("GOLDGRAM_DOCUMENT_V1") || answer.contains("GOLDGRAM_DOCUMENT_V1")' in ou_dialogs
assert 'Часть длинного ответа пропущена' in ou_search
assert 'turns[fact.ordinal-offset-1].question.contains(fact.quote)' in ou_screen

assert 'finish(keepIncomplete ? parser : nil, "Поток прерван до завершения.")' in s
assert 'let received = value?.text ?? self.partial' in ou_screen

# OU financial center: bounded and credential-epoch scoped local request ledger.
ou_finance_fixture = r'''
var ledger = GoldgramOUFinanceLedger(epoch:UUID())
let epoch = ledger.epoch, now = Date(timeIntervalSince1970:1_800_000_000), op = UUID(), stopped = UUID(), pending = UUID(), profile = UUID()
precondition(ledger.begin(id:op,now:now,model:"model-a",profile:profile))
precondition(!ledger.begin(id:op,now:now,model:"model-a",profile:nil))
precondition(ledger.begin(id:stopped,now:now,model:"model-a",profile:nil))
precondition(ledger.begin(id:pending,now:now,model:"model-b",profile:nil))
precondition(ledger.finish(id:op,outcome:.truncated,usage:["prompt_tokens":100,"completion_tokens":20,"reasoning_tokens":5],estimateUSD:0.123))
precondition(!ledger.finish(id:op,outcome:.completed,usage:[:],estimateUSD:nil))
precondition(ledger.finish(id:stopped,outcome:.stopped,usage:["total_tokens":10],estimateUSD:0.5))
let totals = GoldgramOUFinanceLedger.totals(ledger.selected(.today,now:now))
precondition(totals.requests == 3 && totals.finished == 1 && totals.truncated == 1 && totals.stopped == 1 && totals.unconfirmed == 1)
precondition(totals.tokens == 120 && totals.knownTokens == 1 && totals.reasoning == 5 && totals.knownReasoning == 1 && totals.knownCost == 1 && totals.estimateUSD == 0.123)
precondition(GoldgramOUFinanceLedger.decode(ledger.encode(),epoch:epoch) == ledger)
precondition(GoldgramOUFinanceLedger.decode(ledger.encode(),epoch:UUID())?.entries.isEmpty == true)
precondition(GoldgramOUFinanceLedger.decode(Data("broken".utf8),epoch:epoch) == nil)
precondition(ledger.selected(.all,now:now.addingTimeInterval(-1)).isEmpty)
let invalid = UUID(); precondition(ledger.begin(id:invalid,now:now,model:"m",profile:nil))
precondition(ledger.finish(id:invalid,outcome:.completed,usage:["prompt_tokens":-1,"completion_tokens":2,"total_tokens":100_000_001],estimateUSD:Double.infinity))
precondition(ledger.entries.last?.knownTotal == nil && ledger.entries.last?.estimateUSD == nil)
var bounded = GoldgramOUFinanceLedger(epoch:UUID())
for _ in 0...GoldgramOUFinanceLedger.maxRecords { precondition(bounded.begin(id:UUID(),now:now,model:"m",profile:nil)) }
precondition(bounded.entries.count == 1024 && bounded.dropped == 1 && bounded.encode() != nil)
var worst = GoldgramOUFinanceLedger(epoch:UUID())
for _ in 0..<GoldgramOUFinanceLedger.maxRecords {
    let id = UUID()
    precondition(worst.begin(id:id,now:now,model:String(repeating:"/",count:160),profile:UUID(),source:.telegram))
    precondition(worst.finish(id:id,outcome:.completed,usage:["prompt_tokens":100_000_000,"completion_tokens":100_000_000,"total_tokens":100_000_000,"reasoning_tokens":100_000_000],estimateUSD:200_000_000_000_000))
}
precondition(worst.encode() != nil && GoldgramOUFinanceLedger.decode(worst.encode(),epoch:worst.epoch) == worst)
let tg = UUID()
precondition(ledger.begin(id:tg,now:now,model:"model-a",profile:nil,source:.telegram))
precondition(ledger.entries.first?.effectiveSource == .personal && ledger.entries.last?.effectiveSource == .telegram)
precondition(GoldgramOUFinanceLedger.decode(ledger.encode(),epoch:epoch)?.entries.last?.effectiveSource == .telegram)
let budget = GoldgramOUFinanceLedger.Budget.parse("0,10","1.00","0.20")!
precondition(budget.valid && budget.daily == 0.1 && budget.monthly == 1 && budget.lowBalance == 0.2)
precondition(GoldgramOUFinanceLedger.Budget.parse("","","")?.empty == true)
for bad in ["-1","nan","inf","0","1000001","1e4","1.1234567"] { precondition(GoldgramOUFinanceLedger.Budget.parse(bad,"","") == nil) }
precondition(budget.warnings(ledger:ledger,projected:0,balance:nil,now:now).count == 2)
precondition(budget.warnings(ledger:ledger,projected:1,balance:0.1,now:now).count == 4)
precondition(GoldgramOUFinanceLedger.Budget(daily:1,monthly:nil,lowBalance:nil).warnings(ledger:ledger,projected:0,balance:nil,now:now).isEmpty)
precondition(!budget.warnings(ledger:nil,projected:nil,balance:nil,now:now).isEmpty)
let oldJSON = "{\"version\":1,\"epoch\":\"\(epoch.uuidString)\",\"entries\":[{\"id\":\"\(op.uuidString)\",\"timestamp\":1800000000,\"model\":\"model-a\",\"outcome\":\"started\"}],\"dropped\":0}"
precondition(GoldgramOUFinanceLedger.decode(Data(oldJSON.utf8),epoch:epoch)?.entries.first?.effectiveSource == .personal)
let bData = try! JSONEncoder().encode(budget)
precondition(try! JSONDecoder().decode(GoldgramOUFinanceLedger.Budget.self,from:bData) == budget)
print("OU finance ledger fixtures passed")
'''
with tempfile.TemporaryDirectory() as tmp:
    path = pathlib.Path(tmp)/"main.swift"
    path.write_text("import Foundation\nimport CoreFoundation\n"+ou+ou_finance+ou_finance_fixture)
    subprocess.run(["swiftc","-swift-version","6",str(path),"-o",str(path.parent/"ou-finance-test")],check=True,timeout=90)
    subprocess.run([str(path.parent/"ou-finance-test")],check=True)
assert 'financeEpoch = nil' in ou_core
assert 'GoldgramAI.OpenUncensored.finance.v1.' in s
assert 'beginOUFinance(op,model:model.id,profile:scope.profile)' in ou_screen
assert 'finishOUFinance(op,outcome:' in ou_screen
assert 'gold.ai.usage' in ou_screen
assert 'GoldgramOUFinanceScreen' in ou_screen and 'GoldgramOUFinanceScreen' not in native_route
assert 'beginOUFinance' not in native_route and 'writeFinance' not in native_route
assert 'beginTelegramFinance' in native_route and 'finishTelegramFinance' in native_route
assert 'financeAllowed = expiry == nil' in native_route
assert '&& financeNotice.isEmpty' in ou_screen

# OU stability: bounded local error diagnostics; no provider response text or credentials in failures.
ou_failure = "enum GoldgramOUTransportFailure {" + s.split("enum GoldgramOUTransportFailure {",1)[1].split("// Bounded non-streaming response transport",1)[0].strip()
ou_failure_fixture = r'''
for (code,part) in [(0,"нет HTTP"),(200,"формат"),(302,"отклонено"),(401,"API-ключ"),(402,"баланс"),(403,"запрещён"),(408,"ожидания"),(429,"лимит"),(500,"сервера"),(504,"ожидания"),(418,"418")] {
    precondition(GoldgramOUTransportFailure.http(code).contains(part))
}
for (code,part) in [(NSURLErrorCancelled,"отменён"),(NSURLErrorTimedOut,"ожидания"),(NSURLErrorNotConnectedToInternet,"интернету"),(NSURLErrorNetworkConnectionLost,"прервано"),(NSURLErrorCannotFindHost,"недоступен"),(NSURLErrorSecureConnectionFailed,"защищённого"),(-9999,"-9999")] {
    let error = NSError(domain:NSURLErrorDomain,code:code,userInfo:[NSLocalizedDescriptionKey:"secret https://example.invalid"])
    let message = GoldgramOUTransportFailure.network(error)
    precondition(message.contains(part) && !message.contains("secret"))
}
precondition(GoldgramOUTransportFailure.network(nil).contains("не завершён"))
precondition(GoldgramOUTransportFailure.network(NSError(domain:"private",code:401)).contains("транспорта"))
precondition(GoldgramOUTransportFailure.paid("Ошибка").contains("списание неизвестно"))
print("OU stability failure fixtures passed")
'''
with tempfile.TemporaryDirectory() as tmp:
    path = pathlib.Path(tmp)/"main.swift"
    path.write_text("import Foundation\n"+ou_failure+"\n"+ou_failure_fixture)
    subprocess.run(["swiftc","-swift-version","6",str(path),"-o",str(path.parent/"ou-failure-test")],check=True,timeout=90)
    subprocess.run([str(path.parent/"ou-failure-test")],check=True)
assert 'else if providerName == "OpenUncensored" { finish(keepIncomplete ? parser : nil, GoldgramOUTransportFailure.paid' in s
assert 'guard completion != nil, session == nil else { return }' in plugins
assert 'guard valid(), completion != nil, self.session === session else' in plugins
assert 'let record = currentRecord(), record.ouProfileData == expectedProfileData, record.ouDialogData == expectedDialogData else' in ou_screen
assert 'GoldgramOUMetadataTransport(authenticated:key != nil)' in ou_screen

# OU metadata bounds are enforced before storing chunks, not after dataTask completion.
ou_metadata_buffer = "struct GoldgramOUMetadataBuffer {" + s.split("struct GoldgramOUMetadataBuffer {",1)[1].split("// Bounded OU GET reception",1)[0].strip()
ou_metadata_transport = s.split("// Bounded OU GET reception",1)[1].split("// Local nonmodal progress",1)[0]
ou_metadata_fixture = r'''
for limit in [GoldgramOUMetadataBuffer.catalogueLimit, GoldgramOUMetadataBuffer.balanceLimit] {
    var buffer = GoldgramOUMetadataBuffer(limit:limit)
    precondition(buffer.accepts(length:-1))
    precondition(buffer.accepts(length:Int64(limit)))
    precondition(!buffer.accepts(length:Int64(limit)+1))
    precondition(buffer.take() == nil)
    precondition(buffer.append(Data(repeating:1,count:limit-1)))
    precondition(buffer.append(Data([2])))
    precondition(!buffer.append(Data([3])))
    precondition(buffer.data.count == limit)
    precondition(buffer.take()?.last == 2)
    precondition(buffer.data.isEmpty)
    precondition(!buffer.append(Data(repeating:4,count:limit+1)))
    precondition(buffer.take() == nil)
}
print("OU metadata buffer fixtures passed")
'''
with tempfile.TemporaryDirectory() as tmp:
    path = pathlib.Path(tmp)/"main.swift"
    path.write_text("import Foundation\n"+ou_metadata_buffer+"\n"+ou_metadata_fixture)
    subprocess.run(["swiftc","-swift-version","6",str(path),"-o",str(path.parent/"ou-metadata-test")],check=True,timeout=90)
    subprocess.run([str(path.parent/"ou-metadata-test")],check=True)
assert 'guard buffer.accepts(length:response.expectedContentLength)' in ou_metadata_transport
assert 'guard buffer.append(chunk)' in ou_metadata_transport
assert 'completionHandler(nil)' in ou_metadata_transport
assert 'guard !finished else { return }; finished = true' in ou_metadata_transport
assert 'key == nil || key == currentKey else' in ou_screen
assert 'let task = session.dataTask(with:request)' in ou_screen

# OU Dialogue Engine 2.0: per-dialog selection stays separate from Telegram defaults.
assert 'var effectiveScope: GoldgramOUDialogs.Scope { continuationScope ?? scope }' in ou_archive
assert 'owners[ref.id] != dialog.scope' in ou_archive
assert 'next.index.dialogues[i].effectiveScope == scope' in ou_live
assert 'next.index.dialogues[i].continuationScope = value' in ou_live
assert 'continuationScope:original.continuationScope' in ou_live
assert 'dialogBook?.current?.effectiveScope ?? defaultScope' in ou_screen
assert 'self.localSnapshot(expected)' in ou_screen and 'book.rebinding(source:dialog.id,to:value)' in ou_screen
assert 'prompt:personalProfile?.prompt' in ou_screen
assert '&& !requiresDialogueConfirmation && !manual' in ou_screen
assert 'profileName:defaultProfileName,menuRows:' in ou_screen
assert 'dialogTitleButton.addTarget(self,action:#selector(renameCurrentDialogue)' in ou_screen
assert 'self.editDialog(dialog.id,expected:expected) { $0.title = name }' in ou_screen

assert 'profileBook.matchesDialogue(profile:value.profile,revision:value.revision)' in ou_screen
assert 'navigationItem.titleView = dialogTitleButton' in ou_screen

# OU Chat UI 3.0a: presentation only, existing action and scope contracts.
assert "overrideUserInterfaceStyle = .dark" in ou_screen
assert "ConversationCell.self,forCellReuseIdentifier:\"OUConversationV3\"" in ou_screen
assert "bubble.widthAnchor.constraint(lessThanOrEqualTo:contentView.widthAnchor,multiplier:0.84)" in ou_screen
assert "chatPanel.addArrangedSubview(table)" in ou_screen
assert "question.delegate = self" in ou_screen
assert "min(136,max(44,ceil(measured)))" in ou_screen
assert "questionPlaceholder.isHidden = !(question.text ?? \"\").isEmpty" in ou_screen
assert "view.keyboardLayoutGuide.topAnchor" in ou_screen
assert "action:#selector(showDialogs)" in ou_screen
assert "UIBarButtonItem(image:UIImage(systemName:\"ellipsis.circle\"),menu:menu)" in ou_screen
assert "button.sendActions(for:.touchUpInside)" in ou_screen
assert "guard let self,let button,self.valid(),button.isEnabled else { return }" in ou_screen
assert "attachButton.showsMenuAsPrimaryAction = true" in ou_screen
assert "chatAction(\"Центр памяти\",\"brain\",memoryButton)" in ou_screen
assert "chatAction(\"Архив и поиск в чате\",\"text.magnifyingglass\",archivePagesButton)" in ou_screen
assert "sendButton.accessibilityLabel = stopping ? \"Остановить\" : \"Отправить\"" in ou_screen
assert "chatStatusDetails" in ou_screen
assert "Подробнее в •••" in ou_screen
assert "cell.messageLabel.attributedText = rich" in ou_screen
assert "guard chatChromeState != state else { return }" in ou_screen
assert 'chatPanel.addArrangedSubview(chatHeader)' not in ou_screen
print("OU Chat UI 3.0a: 21 presentation source checks passed")

# OU Chat UI 3.0b: local drawer, guarded selection and lifecycle cleanup.
assert "fileprivate final class DialogueDrawer:UIView, UITableViewDataSource, UITableViewDelegate, UISearchBarDelegate" in ou_screen
assert "panel.widthAnchor.constraint(lessThanOrEqualToConstant:380)" in ou_screen
assert "UIAccessibility.isReduceMotionEnabled" in ou_screen
assert "item.title.localizedStandardContains(query)" in ou_screen
assert "(\"Закреплённые\",[])" in ou_screen
assert "cell.accessoryType = .detailButton" in ou_screen
assert "if showingChat { showDialogueDrawer(book); return }" in ou_screen
assert "let items = book.sorted.map { DialogueDrawer.Item" in ou_screen
assert "rootContentStack?.accessibilityElementsHidden = true" in ou_screen
assert "rootContentStack?.accessibilityElementsHidden = false" in ou_screen
assert "closeDialogueDrawer(); archiveSearchEpoch" in ou_screen
assert "closeDialogueDrawer(); invalidateOUFile()" in ou_screen
assert "self.localSnapshot(expected) && self.profileData == expectedProfile" in ou_screen
assert "self.openSavedDialogue(dialog,expected:expected)" in ou_screen
assert "self?.openSavedDialogue(dialog,expected:expected)" in ou_screen
assert "guard persistDialogs(next) else { render(); return }" in ou_screen
assert "pendingQuestion.isEmpty,partial.isEmpty else" in ou_screen
assert "guard detachDialog() else { render(); return }" in ou_screen
assert "status.isHidden = !warning && !metadataBusy && !busy && routine" in ou_screen
assert "chatModelButton.setTitle(compactModel+chosenState+\" ▾\",for:.normal)" in ou_screen
assert "chatModelButton.accessibilityLabel = \"Модель: \"+chosenTitle+chosenState" in ou_screen
print("OU Chat UI 3.0b: 21 drawer source checks passed")

# OU Chat UI 3.0c: short tap dismisses keyboard, long hold opens existing actions.
assert "let messageHold = UILongPressGestureRecognizer(target:self,action:#selector(handleMessageHold(_:)))" in ou_screen
assert "messageHold.minimumPressDuration = 0.5" in ou_screen
assert "messageHold.allowableMovement = 10" in ou_screen
assert "messageHold.cancelsTouchesInView = true" in ou_screen
assert "table.addGestureRecognizer(messageHold)" in ou_screen
assert "guard recognizer.state == .began,recognizer.view === table" in ou_screen
assert "table.indexPathForRow(at:recognizer.location(in:table))" in ou_screen
assert "_ = showMessageActions(at:path)" in ou_screen
assert "guard showingChat,dialogueDrawer == nil, indexPath.section == 0" in ou_screen
assert "UIAccessibilityCustomAction(name:\"Действия сообщения\"" in ou_screen
assert "self.rows[path.row] == row" in ou_screen
assert "Ответ ограничен лимитом · удерживайте для действий" in ou_screen
assert "table.keyboardDismissMode = .interactive" in ou_screen
ou_tap = ou_screen.split('    func tableView(_ tableView: UITableView, didSelectRowAt indexPath: IndexPath)',1)[1].split('    @objc private func handleMessageHold',1)[0]
assert 'question.resignFirstResponder()' in ou_tap
assert 'showMessageActions' not in ou_tap and 'present(' not in ou_tap and 'question.text' not in ou_tap
print('OU Chat UI 3.0c: 15 gesture source checks passed')

# Gold Developer: replay the two searches returned together on iOS #464.
gd_source = (root / "submodules/ChatListUI/Sources/GoldgramAuthorSearch.swift").read_text()
gd_parser = gd_source[gd_source.index("    static func searchBatch("):gd_source.index("    static func terms(_ task:String)")]
gd_sensitive = gd_source[gd_source.index("    static func sensitive(_ value:String)"):gd_source.index("    static func tree(_ files:[File])")]
assert "if let terms = P.searchBatch(answer)" in gd_source
assert "presentSources(Array(hits.prefix(4)),terms,edit)" in gd_source
gd_read_support = gd_source[gd_source.index("    struct File {"):gd_source.index("    static func tokenPart(")] + gd_source[gd_source.index("    static func safe(_ path:String)"):gd_source.index("    static func sensitive(_ value:String)")]
gd_clip = gd_source[gd_source.index("    static func clip(_ value:String,_ bytes:Int)"):gd_source.index("\n    static func ",gd_source.index("    static func clip(_ value:String,_ bytes:Int)"))]
gd_fixture = "import Foundation\nenum SearchTest {\n" + '    static let home = "sviridovski/Telegram-iOS"\n' + gd_read_support + gd_sensitive + gd_parser + gd_clip + "}\n" + r'''
let first = #"{"tool":"search_code","term":"GoldDeveloper","summary":"Ищу раздел Gold Developer и его настройки"}"#
let second = #"{"tool":"search_code","term":"GoldgramDeveloper","summary":"Ищу раздел Gold Developer и его настройки"}"#
let unsafe = #"{"tool":"next","term":"other"}"#
let expected = ["GoldDeveloper","GoldgramDeveloper"]
let pair = first + "\n" + second
precondition((try? JSONSerialization.jsonObject(with: Data(pair.utf8))) == nil)
precondition(SearchTest.unwrapCommand("```json\n"+first+"\n```") == first)
precondition(SearchTest.unwrapCommand("Пояснение\n```json\n"+first+"\n```").hasPrefix("Пояснение"))
precondition(SearchTest.unwrapCommand("```swift\nlet a = 1\n```").hasPrefix("```swift"))
let dsTerms = ["GoldMindScreen","GoldgramOUProtocol","requestOU","sendMessage","goldMind"]
func dsCall(_ word:String) -> String {
    """
    <｜DSML｜invoke name="search_code">
    <｜DSML｜parameter name="term" string="true">\(word)</｜DSML｜parameter>
    <｜DSML｜parameter name="summary" string="true">ищем экран Gold Mind</｜DSML｜parameter>
    </｜DSML｜invoke>
    """
}
let dsPacket = "<｜DSML｜calls>\n"+dsTerms.map(dsCall).joined(separator:"\n")+"\n</｜DSML｜calls>"
let dsResult = SearchTest.projectCommand(dsPacket)!
precondition(SearchTest.searchBatch(dsResult) == dsTerms)
precondition(!SearchTest.canPreview(dsPacket))
precondition(!SearchTest.canPreview("  <｜DS"))
precondition(SearchTest.canPreview("Проверил отправку сообщения."))
precondition(!SearchTest.projectText(dsPacket).contains("DSML"))
precondition(SearchTest.projectCommand(first) == first)
precondition(SearchTest.projectCommand("Обычный ответ") == "Обычный ответ")
let spaced = dsPacket.replacingOccurrences(of:"｜DSML｜",with:" | DSML | ")
precondition(SearchTest.searchBatch(SearchTest.projectCommand(spaced)!) == dsTerms)
for invalid in [String(dsPacket.dropLast()),"текст"+dsPacket,dsPacket+"ответ",dsPacket+dsPacket,
                dsPacket.replacingOccurrences(of:"search_code",with:"create_file"),
                dsPacket.replacingOccurrences(of:"</｜DSML｜calls>",with:dsCall("six")+"</｜DSML｜calls>"),
                dsPacket.replacingOccurrences(of:"requestOU",with:""),
                dsPacket.replacingOccurrences(of:"requestOU",with:String(repeating:"a",count:201))] {
    precondition(SearchTest.projectCommand(invalid) == nil)
}
let browse = #"{"tool":"list_tree","term":"GoldMind*","summary":"directory"}"#
let names = ["GoldMindScreen","completionURL","stream","GoldgramOUProtocol"]
let calls = names.map { #"{"tool":"search_code","term":"\#($0)"}"# }
let mixed = "["+(calls+[browse]).joined(separator:",")+"]"
precondition(SearchTest.searchBatch(mixed) == []) // legacy search-only gate
for packet in [mixed,(calls+[browse]).joined(separator:"\n"),"```json\n"+mixed+"\n```"] {
    let parsed = SearchTest.projectCommand(packet)!
    precondition(!SearchTest.rejectAnalysis(parsed,final:false))
    precondition(SearchTest.rejectAnalysis(parsed,final:true))
    let combo = SearchTest.combinedLookup(parsed)!
    precondition(combo.terms == names && combo.tree == "GoldMind*" && combo.note == "directory")
    let page = SearchTest.treePage(["Sources/GoldMindView.swift","Other.swift"],combo.tree)!
    precondition(page.contains("GoldMindView.swift") && !page.contains("Other.swift"))
}
let comboXML = "<｜DSML｜calls>\n"+names.map(dsCall).joined(separator:"\n")+"\n"+dsCall("GoldMind*").replacingOccurrences(of:"search_code",with:"list_tree")+"\n</｜DSML｜calls>"
let normalizedBatch = SearchTest.projectCommand(comboXML)!
precondition(SearchTest.combinedLookup(normalizedBatch)?.terms == names)
precondition(SearchTest.combinedLookup(normalizedBatch)?.tree == "GoldMind*")
precondition(SearchTest.directReport("Ответь сразу, без правок"))
precondition(!SearchTest.directReport("Проследи путь сообщения"))
for bad in [mixed+" extra", String(mixed.dropLast()),"["+browse+","+browse+"]",
            mixed.replacingOccurrences(of:"list_tree",with:"create_file"),
            mixed.replacingOccurrences(of:"completionURL",with:""),
            "["+(calls+[first,browse]).joined(separator:",")+"]",
            "["+browse+","+unsafe+"]",
            "["+browse+","+#"{"tool":"search_code","term":"x","edits":[]}"#+"]"] {
    precondition(SearchTest.combinedLookup(bad) == nil)
    precondition(SearchTest.rejectAnalysis(bad,final:false))
}
print("G06.3 mixed search and directory batch passed")
var pass = SearchTest.AnalysisPass()
let identity = ["repo","commit","model","question"]
precondition(!pass.take(identity,call:1,limit:5))
pass.allow(identity,after:1,limit:5)
for round in 2...5 { precondition(pass.take(identity,call:round,limit:5)) }
precondition(!pass.take(identity,call:6,limit:5))
pass.allow(identity,after:1,limit:5)
precondition(!pass.take(identity+["other"],call:2,limit:5))
precondition(!pass.take(identity,call:2,limit:5))
pass.allow(identity,after:2,limit:5)
precondition(!pass.take(identity,call:3,limit:6))
pass.allow(identity,after:2,limit:5)
precondition(pass.take(identity,call:3,limit:5))
precondition(!pass.take(identity,call:3,limit:5))
print("G06.4 scoped OU rounds passed")
let brokenDSML = "<｜DSML｜calls><｜DSML｜invoke name=\"unsupported\"></｜DSML｜invoke></｜DSML｜calls>"
precondition(SearchTest.projectCommand(brokenDSML) == nil)
precondition(SearchTest.canFinishAfterDSML(brokenDSML,final:false,used:1,limit:5,evidence:true))
precondition(!SearchTest.canFinishAfterDSML(brokenDSML,final:true,used:2,limit:5,evidence:true))
precondition(!SearchTest.canFinishAfterDSML(brokenDSML,final:false,used:1,limit:1,evidence:true))
precondition(!SearchTest.canFinishAfterDSML(brokenDSML,final:false,used:1,limit:5,evidence:false))
precondition(!SearchTest.canFinishAfterDSML(brokenDSML+" sk-"+String(repeating:"x",count:30),final:false,used:1,limit:5,evidence:true))
precondition(!SearchTest.canFinishAfterDSML("plain",final:false,used:1,limit:5,evidence:true))
for final in [false,true] {
    for corrected in [false,true] {
        let prompt = SearchTest.analysisPrompt(final:final,corrected:corrected)
        precondition(prompt.utf8.count <= 3200, "analysis prompt exceeds wire budget")
        precondition(prompt.contains("search_code") == !final)
        precondition(prompt.contains("Предыдущий формат не принят") == (!final && corrected))
    }
}
print("G06.5 DSML final-only checks passed")

let five = ["func send","func submit","GoldMindPolicy","completionURL","GoldMindClient"]
let canonical = five.map { #"{"tool":"search_code","term":"\#($0)","summary":null}"# }
let aliases = five.map { #"{"name":"search_code","arguments":{"query":"\#($0)"}}"# }
let canonicalArray = "["+canonical.joined(separator:",")+"]"
let aliasArray = "["+aliases.joined(separator:",")+"]"
let wrapper = "{\"commands\":"+aliasArray+"}"
let fenced = "\u{0060}\u{0060}\u{0060}json\n"+aliasArray+"\n\u{0060}\u{0060}\u{0060}"
let packets:[String] = [canonicalArray,canonical.joined(separator:"\n"),wrapper,fenced]
for packet in packets {
    precondition(SearchTest.researchReads(packet) == five.map{ .search($0) })
}
let varied = #"[{"tool":"search_code","terms":["fetch","store"]},{"tool":"list_tree","filter":"Sources"},{"function":{"name":"read_file","arguments":"{\"path\":\"Sources/One.swift\"}"},"type":"function","id":"a"},{"find":"func submit","file":0}]"#
precondition(SearchTest.researchReads(varied) == [.search("fetch"),.search("store"),.tree("Sources"),.read("Sources/One.swift"),.find(0,"func submit")])
precondition(SearchTest.researchReads(dsPacket) == dsTerms.map{ .search($0) })
for bad in [varied+" prose",varied.replacingOccurrences(of:"read_file",with:"create_file"),varied.replacingOccurrences(of:"\"file\":0",with:"\"file\":true"),varied.replacingOccurrences(of:"\"query\":",with:"\"write\":"),
            #"[{"tool":"search_code","term":"ok"},{"tool":"exec","term":"ls"}]"#,
            #"{"tool":"search_code","term":"ok","edits":[]}"#,
            #"{"tool":"search_code","term":"ok","query":"other"}"#,
            #"{"tool":"search_code","term":"sk-aaaaaaaaaaaaaaaaaaaaaaaaaaa"}"#,
            #"{"tool":"search_code","terms":["a","b","c","d","e","f"]}"#] {
    if bad == varied { continue }
    precondition(SearchTest.researchReads(bad) == nil)
}
precondition(SearchTest.researchRecovery("[]",final:false,used:1,limit:5,corrected:false) == 1)
precondition(SearchTest.researchRecovery("[]",final:false,used:2,limit:5,corrected:true) == 2)
precondition(SearchTest.researchRecovery("[]",final:false,used:4,limit:5,corrected:false) == 2)
precondition(SearchTest.researchRecovery("[]",final:true,used:5,limit:5,corrected:true) == 0)
precondition(SearchTest.researchRecovery("sk-aaaaaaaaaaaaaaaaaaaaaaaaaaa",final:false,used:1,limit:5,corrected:false) == 0)
print("G06.6 OU read protocol passed")

let repoPaths = (0..<43).map { String(format:"Sources/File%02d.swift",$0) }
let folders = ["Alpha/UI/App.swift","Alpha/UI/Loader.swift","Alpha/Root.swift","Beta/File.swift","README.md"]
let topFolders = SearchTest.treePage(folders,"dir:/")!
precondition(topFolders.contains("Alpha/") && topFolders.contains("README.md") && !topFolders.contains("Loader.swift"))
let nestedFolders = SearchTest.treePage(folders,"dir:Alpha")!
precondition(nestedFolders.contains("Alpha/UI/") && nestedFolders.contains("Alpha/Root.swift") && !nestedFolders.contains("Beta/"))
precondition(SearchTest.treePage(folders,"dir:../") == nil)
precondition(SearchTest.treePage(repoPaths,"*")!.contains("@40:*"))
precondition(SearchTest.treePage(repoPaths,"@40:*")!.hasSuffix("File42.swift"))
precondition(SearchTest.treePage(repoPaths,"@40:*")!.contains("File39") == false)
precondition(SearchTest.treePage(repoPaths,"@-1:*") == nil)
precondition(SearchTest.treePage(repoPaths,"@44:*") == nil)
precondition(SearchTest.treePage(repoPaths,"file09")!.hasSuffix("File09.swift"))
precondition(SearchTest.searchBatch(pair) == expected)
precondition(SearchTest.searchBatch("[" + first + "," + second + "]") == expected)
precondition(SearchTest.searchBatch(first + "\r\n" + first) == ["GoldDeveloper"])
precondition(SearchTest.searchBatch(first) == nil)
precondition(SearchTest.searchBatch(unsafe) == nil)
let step:[String:Any] = ["tool":"next","term":"GoldMindScreen","plan":["summary":"test","edits":[]] as [String:Any]]
let stepData = try! JSONSerialization.data(withJSONObject:step)
precondition(SearchTest.searchBatch(String(decoding:stepData,as:UTF8.self)) == nil)
precondition(SearchTest.analysisTool(step) == "search_code")
precondition(SearchTest.analysisTool(["tool":"next","term":"GoldMindScreen"]) == "search_code")
precondition(SearchTest.analysisTool(["tool":"next","plan":["edits":[["file":0]]]]) == nil)
precondition(SearchTest.analysisTool(["tool":"next","plan":NSNull()]) == nil)
precondition(SearchTest.analysisTool(["tool":"create_file"]) == nil)
precondition(SearchTest.analysisTool(["tool":"read_file"]) == "read_file")
precondition(SearchTest.rejectAnalysis(nil,final:false))
precondition(SearchTest.rejectAnalysis("[{",final:false))
precondition(!SearchTest.rejectAnalysis(dsResult,final:false))
precondition(SearchTest.rejectAnalysis(dsResult,final:true))
precondition(!SearchTest.rejectAnalysis("Вывод по проекту",final:true))
precondition(!SearchTest.finalAnalysis(call:1,limit:5,inlineOU:true))
precondition(!SearchTest.finalAnalysis(call:2,limit:5,inlineOU:true))
precondition(SearchTest.finalAnalysis(call:5,limit:5,inlineOU:true))
precondition(SearchTest.finalAnalysis(call:1,limit:1,inlineOU:true))
precondition(!SearchTest.finalAnalysis(call:2,limit:5,inlineOU:false))
precondition(SearchTest.finalAnalysis(call:5,limit:5,inlineOU:false))
precondition(!SearchTest.analysisPrompt(final:false).contains("next"))
precondition(SearchTest.analysisPrompt(final:false).contains("search_code"))
precondition(!SearchTest.analysisPrompt(final:true).contains("search_code"))
precondition(SearchTest.analysisPrompt(final:false).utf8.count <= 3200)
precondition(SearchTest.searchBatch("plain answer") == nil)
precondition(SearchTest.searchBatch(#"{"file":0,"find":"head"}"#) == nil)
for bad in [first + "\n" + unsafe, first + "\n{", first + "\ntext", "[]",
            #"{"tool":"search_code","term":"x","edits":[]}"#,
            #"{"tool":"read_file","term":"x","find":"y","file":0}"#,
            #"{"tool":"unknown","term":"x"}"#, #"{"tool":"search_code","term":42}"#,
            #"{"find":"x","file":true}"#, #"{"find":"x","file":0,"edits":[]}"#,
            "[" + first + ",42]", Array(repeating:first,count:6).joined(separator:"\n"),
            first + "\n" + second.replacingOccurrences(of:"GoldgramDeveloper",with:" "),
            first + "\n" + second.replacingOccurrences(of:"GoldgramDeveloper",with:String(repeating:"я",count:101)),
            first + "\n" + second.replacingOccurrences(of:"GoldgramDeveloper",with:"sk-" + String(repeating:"x",count:20))] {
    precondition(SearchTest.searchBatch(bad) == [])
}
'''
g06 = (root / "submodules/ChatListUI/Sources/GoldSourceSearch.swift").read_text()
# Compile the complete Foundation search implementation (including its extensions).
# The mirror adapter depends on the separately tested repository cache.
mirror_start = g06.index("@available(iOS 15.0, *)\nextension GoldProjectMirror {")
mirror_end = g06.index("// G04. Only analyse files", mirror_start)
gd_fixture += "\n" + g06[:mirror_start] + g06[mirror_end:] + "\n"
gd_fixture += r'''
let source = "button.addTarget(self,action:#selector(start))\n\n@objc func start() {\n    client.fetch()\n}\n\nfunc fetch() {\n    finish()\n}\n\nfunc finish() {}"
let proof = GoldSourceSearch.best(source,"Example.swift",["start","fetch","finish"],research:true)!
precondition(Set(proof.sites).isSuperset(of:[0,2,6,10]))
precondition(proof.sample(120).utf8.count <= 120)
precondition(proof.sample(900).contains("L11"))
let twoScreens = "final class FirstScreen {\n    func routeTask() { startWork() }\n}\nfinal class SecondScreen {\n    func unrelated() { startWork() }\n}"
let routes = GoldSourceSearch.best(twoScreens,"Demo.swift",["routetask","unrelated"],research:true)!.sample(1800)
precondition(routes.contains("тип FirstScreen") && routes.contains("тип SecondScreen"))
print("G06.5 source owner checks passed")
'''
gd_dispatch = gd_source[gd_source.index("    // Each model round"):gd_source.index("    private var requestedLine = 1")]
gd_fixture += r'''
final class FixtureDeveloper {
    typealias P = SearchTest
    typealias JSON = [String:Any]
    struct Map { let tree = "fixture" }
    struct Journal { let files = 24 }
    let repo = P.home, root = "fixture"
    let projectMap:Map? = Map()
    let journal = Journal()
    var active = true,busy = false
    var inlineReview:Bool? = true
    var usedCalls = 1,requestLimit = 5
    var indexed:[JSON],agentFiles:[P.File]
    let corpus:[P.File]
    var agentNote = "",requestedLine = 1
    var requestedPath:String?
    var recoveryReport = false
    var lookups = GoldSourceSearch.Lookups()
    var outputFiles:[P.File] = []
    var outputSamples:[String] = []
    var failed = false
    init(_ data:[String:String]) {
        corpus = data.keys.sorted().map { P.File(path:$0,mode:"100644",original:data[$0]!,text:data[$0]!) }
        indexed = corpus.map { ["path":$0.path] }
        agentFiles = []
    }
    var visited:Set<String> { Set(agentFiles.map{$0.path}) }
    func show(_ s:String) { failed = true }
    func searchProject(_ map:Map,_ query:String,_ terms:[String],_ edit:Bool) {
        let keys = GoldSourceSearch.query(terms)
        let found = corpus.compactMap { file -> (P.File,GoldSourceSearch.Match)? in
            guard let match = GoldSourceSearch.best(file.text,file.path,keys,research:true) else { return nil }
            return (file,match)
        }.sorted { $0.1.score > $1.1.score }
        agentFiles = corpus
        agentNote = "Локальный поиск"
        proposeTask(found.map{$0.0},[],false,matches:found.map{$0.1})
    }
    func presentExact(_ file:P.File,_ edit:Bool) {
        collectOUExact(file,requestedLine,ouRequestedEnd)
        nextOURead()
    }
    func fetchCandidates(_ rows:[JSON],_ i:Int,_ terms:[String],_ edit:Bool) {
        if let path = requestedPath,let file = corpus.first(where:{$0.path==path}) {
            if !agentFiles.contains(where:{$0.path==path}) { agentFiles.append(file) }
            requestedPath = nil; presentExact(file,false)
        } else { searchProject(Map(),"",terms,false) }
    }
    func presentSources(_ files:[P.File],_ terms:[String],_ edit:Bool) { searchProject(Map(),"",terms,false) }
    func proposeTask(_ files:[P.File],_ samples:[String],_ edit:Bool,matches:[GoldSourceSearch.Match]?=nil) {
        if ouCollecting && !edit {
            collectOU(files,samples,matches)
            nextOURead()
            return
        }
        outputFiles = files; outputSamples = samples
    }
    func resolve(_ reads:[P.ResearchRead],_ input:[P.File]) { startOUReads(reads,input) }
''' + gd_dispatch + r'''

}
let fixture = [
    "Sources/MainScreen.swift":"final class GoldMindScreen {\n    func submit() { routeGoldGPT() }\n    func routeGoldGPT() { developer.askModel() }\n}\n",
    "Sources/Developer.swift":"final class GoldDeveloper {\n    func askModel() { workspace.run() }\n}\n",
    "Sources/OU.swift":"final class GoldWorkspaceOU {\n    func run() { transport.stream() }\n    let completionURL = \"https://example.invalid/v1/chat/completions\"\n}\n",
    "Sources/Transport.swift":"final class Transport {\n    func stream() { finish() }\n    func finish() { view.update() }\n}\n"
]
func verifyBatch() {
    let dev = FixtureDeveloper(fixture)
    dev.resolve([.tree("Sources"),.search("func submit"),.read("Sources/OU.swift"),.search("stream"),.find(0,"func submit")],
                [SearchTest.File(path:"Sources/MainScreen.swift",mode:"100644",original:fixture["Sources/MainScreen.swift"]!,text:fixture["Sources/MainScreen.swift"]!)])
    precondition(!dev.failed && dev.outputFiles.contains(where:{$0.path=="Sources/OU.swift"}) && dev.outputSamples.contains(where:{$0.contains("func run")}))
    dev.resolve([.search("func submit"),.search("stream")],[])
    precondition(dev.recoveryReport)
    print("G06.6 mixed local reads and repeated lookup passed")
    let long = (1...260).map { "line_"+String($0)+" "+String(repeating:"x",count:90) }.joined(separator:"\n")
    let reader = FixtureDeveloper(["Sources/Large.swift":long,"Modules/Other.swift":"func uniqueCrossModule() {}"])
    reader.resolve([.search("line_1"),.read("@110-115:Sources/Large.swift"),.read("@200-205:Sources/Large.swift"),.read("Modules/Other.swift")],[])
    precondition(!reader.failed)
    precondition(reader.outputSamples.count >= 3)
    precondition(reader.outputSamples[0].contains("L110 line_110") && reader.outputSamples[0].contains("L115 line_115"))
    precondition(reader.outputSamples[1].contains("L200 line_200") && reader.outputSamples[1].contains("L205 line_205"))
    precondition(reader.outputSamples[2].contains("uniqueCrossModule"))
    reader.resolve([.read("@1-90:Sources/Large.swift")],[])
    let page = reader.outputSamples[0]
    precondition(page.hasPrefix("PAGE L1") && page.contains("Продолжение: @") && page.utf8.count < 3100)
    let cursor = String(page.components(separatedBy:"Продолжение: ").last!)
    reader.resolve([.read(cursor)],[])
    precondition(reader.outputSamples[0] != page && reader.outputSamples[0].contains("PAGE L"))
    precondition(SearchTest.researchRange("@0:Sources/Large.swift") == nil)
    precondition(SearchTest.researchRange("@15-4:Sources/Large.swift") == nil)
    precondition(SearchTest.researchRange("@1:../private") == nil)
    print("G06.7 exact windows, paging and mixed-file priority passed")
}

verifyBatch()
'''
with tempfile.TemporaryDirectory() as gd_tmp:
    gd_path = pathlib.Path(gd_tmp) / "search.swift"
    gd_path.write_text(gd_fixture)
    subprocess.run(["swift",str(gd_path)],check=True,timeout=90)
print("Gold Developer search batch regression passed")

# G01: compile the exact router without UIKit or network credentials.
g01_source = (root / "submodules/ChatListUI/Sources/GoldgramAuthorSearch.swift").read_text()
g01_core = g01_source.split("// BEGIN GOLDGPT_CORE_G01\n",1)[1].split("// END GOLDGPT_CORE_G01",1)[0]
g01_test = "import Foundation\n" + g01_core + r'''
private let fixtures:[(String,GoldGPTCore.Intent)] = [
    ("Как устроен наш радар?",.read),
    ("Бро, найди в Goldgram, где в меню и настройках отображается полный SHA коммита и как он сокращается.",.read),
("Бро, за что отвечает GGEnergyMetric в Goldgram?",.read),
("Бро, найди в Goldgram GGEnergyMetric и объясни, за что он отвечает.",.read),
("Что такое GGEnergyMetric в Goldgram?",.read),
("Бро, почему небо голубое?",.chat),
("А на закате?",.chat),
("За что отвечает генератор в машине?",.chat),
("Бро, что такое плагин?",.chat),
("А как это считается?",.chat),
("Бро, где в Goldgram настраиваются цвета интерфейса?",.read),
    ("Что такое радар?",.chat),
    ("Синхронизируй проект Goldgram.",.sync),
    ("Объясни, как работает Gold Mind",.read),
    ("Бро, разработай в AI Intelligence сравнение пяти каналов",.edit),
    ("Добавь в Gold Developer переключатель полного SHA",.edit),
    ("Создай новый плагин",.clarify),
    ("Как добавить кнопку в Goldgram?",.clarify),
    ("Добавь тему в Goldgram без правок",.read),
    ("? Исправь Goldgram",.read),
    ("Как дела?",.chat),
    ("Покажи прогноз на завтра",.chat),
    ("Сделай мне таблицу расходов",.chat),
    ("Что такое плагин?",.chat),
    ("Статус сборки Goldgram",.ci),
    ("На чём остановились в Goldgram?",.resume),
    ("/save",.chat),
    ("",.chat)
]
for (input,expected) in fixtures { precondition(GoldGPTCore.intent(input) == expected,input) }
private let metricQuestion = "Бро, за что отвечает GGEnergyMetric в Goldgram?"
precondition(GoldGPTCore.anchor("А как это считается?",[metricQuestion]) == metricQuestion)
precondition(GoldGPTCore.anchor("Объясни проще",[metricQuestion,"А как это считается?"]) == metricQuestion)
precondition(GoldGPTCore.anchor("А как это считается?",[]) == nil)
precondition(GoldGPTCore.anchor("А на закате?",[metricQuestion]) == nil)
precondition(GoldGPTCore.anchor("Добавь кнопку",[metricQuestion]) == nil)
precondition(GoldGPTCore.anchor("А как это работает?",["Исправь Goldgram"]) == nil)
precondition(!GoldGPTCore.archiveRelevant(["отвеч","goldg","ggene"],["отвеч","goldg"],linked:false))
precondition(GoldGPTCore.archiveRelevant(["отвеч","goldg","ggene"],["ggene"],linked:false))
precondition(GoldGPTCore.archiveRelevant([],[],linked:true))
print("goldGPT G04.1: conversation, project follow-ups and memory passed")
private let shaQuestion = "Бро, найди в Goldgram, где в меню и настройках отображается полный SHA коммита и как он сокращается. Без правок"
private let copyQuestion = "А где он копируется целиком?"
precondition(GoldGPTCore.intent(shaQuestion) == .read)
precondition(GoldGPTCore.intent("Бро, изучи архитектуру Gold Mind в нашем репозитории. Проследи весь путь сообщения от нажатия кнопки отправки до получения ответа OU. Найди потенциальные проблемы производительности и предложи улучшения. Пока без правок.") == .read)
precondition(GoldGPTCore.anchor(copyQuestion,[shaQuestion]) == shaQuestion)
precondition(GoldGPTCore.anchor(copyQuestion,[]) == nil)
precondition(GoldGPTCore.anchor("А как это считается?",[shaQuestion,copyQuestion,metricQuestion]) == metricQuestion)
for input in [copyQuestion,metricQuestion,"А как это считается?","Почему небо голубое?","Что такое память?","Не показывай сводку памяти","А на закате?"] {
    precondition(GoldGPTCore.recallMode(input,enabled:true) == .none)
}
precondition(GoldGPTCore.recallMode("Бро, вспомни поездку",enabled:true) == .search)
precondition(GoldGPTCore.recallMode("/topic пример",enabled:true) == .topic)
precondition(GoldGPTCore.recallMode("Покажи сводку памяти",enabled:true) == .overview)
precondition(GoldGPTCore.recallMode("Покажи сводку памяти",enabled:false) == .none)
private let qwen = GoldGPTCore.Adapter.ou("qwen/test")
private let direct = GoldGPTCore.Adapter.deepSeek("deepseek-test")
precondition(qwen.viaOU && qwen.id == "qwen/test" && !direct.viaOU)
precondition(GoldGPTCore.Task(prompt:"запрос",intent:.read,adapter:qwen).route == "read")
'''
workspace = g01_source[g01_source.index("private enum GoldWorkspace {"):]
g01_test += "\n" + workspace[:workspace.index("        struct Proposal:Codable")] + workspace[workspace.index("        var entries:[Fact]"):workspace.index("        var removed:")] + workspace[workspace.index("        func context(_ query:String,limit:Int)"):workspace.index("    static let limit = 256")] + workspace[workspace.index("    static func terms(_ text:String)"):workspace.index("    static func remember(_ text:String)")] + "}\n"
g01_test += r'''
private var memoryFixture = GoldWorkspace.Memory()
memoryFixture.entries = [
    .init(section:"Обо мне",subject:"Коллекция",text:"CANARY123",manual:false),
    .init(section:"Предпочтения",subject:"Концерт",text:"CANARY456",manual:true)
]
precondition(memoryFixture.context(copyQuestion,limit:1250).isEmpty)
precondition(memoryFixture.context("А как это считается?",limit:1250).isEmpty)
precondition(memoryFixture.context("Концерт",limit:1250).contains("CANARY456"))
precondition(!memoryFixture.context("Концерт",limit:1250).contains("CANARY123"))
precondition(memoryFixture.context("",limit:1250).contains("CANARY123"))
'''
with tempfile.TemporaryDirectory() as g01_dir:
    g01_path = pathlib.Path(g01_dir) / "goldgpt.swift"
    g01_path.write_text(g01_test)
    subprocess.run(["swift",str(g01_path)],check=True,timeout=90)
g01_router = g01_source.split("private func routeGoldGPT()",1)[1].split("private func developerSubmit",1)[0]
for guard in ["!temporary","!web","photo == nil","attached == nil","pickedOU == nil","GoldWorkspace.command","GoldWorkspace.remember"]:
    assert guard in g01_router, guard
assert "if routeGoldGPT() { return }" in g01_source
assert "let route = chatTask?.route" in g01_source
assert "item.projectReplies = Array(replies.suffix(100))" in g01_source
assert "pending.projectReplies = dialog?.projectReplies" in g01_source
assert "let shared = overview ? providerNote" in g01_source
assert "if overview || recallMode == .search" in g01_source
assert "if hits > 0 || global" not in g01_source
assert "if external { sensitive = true }" in g01_source
assert "preview.reviewOnly = true" in g01_source
proposal = g01_source.split("private func proposeTask(",1)[1].split("private var turnError",1)[0]
assert proposal.index("if let inlineReview") < proposal.index("let preview = GoldSourceEditor()")
assert proposal.index('if analysisProvider == "OU"') < proposal.index("inlineReview(info,payload)")
assert "projectReview:consent" in g01_source and "reviewOU || writeMeter(quota)" in g01_source
assert "if projectReview != nil || modelID != requestedID" in (root / "submodules/ChatListUI/Sources/GoldgramPlugins.swift").read_text()
assert "streamProject(developer,inline:true)" in g01_source
assert "if self.inlineReview == nil { close(true" in g01_source
assert "self.clearProjectReview()" in g01_source and "reviewRange.contains(indexPath.row)" in g01_source
assert "if developerMode { developerSubmit(); return }" in g01_source
print("goldGPT G01: local intent, provider routing and chat guards passed")

# G02: test the actual cache and truncated tree walker without GitHub or AI calls.
g02 = (root / "submodules/ChatListUI/Sources/GoldProjectMirror.swift").read_text()
g02_test = r'''
private func testG02() throws {
    typealias M = GoldProjectMirror
    let base = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
    defer { try? FileManager.default.removeItem(at:base) }
    let disk = M.Disk(base:base,account:"one",repo:"a/b")
    let other = M.Disk(base:base,account:"two",repo:"a/b")
    let different = M.Disk(base:base,account:"one",repo:"a/c")
    let sha = String(repeating:"a",count:40)
    let next = String(repeating:"b",count:40)
    let first = Data("hello\n".utf8)
    let id = M.blobID(first)
    precondition(id == "ce013625030ba8dba906f756967f9e9ca394464a")
    try disk.storeBlob(first,sha:id)
    precondition(disk.readBlob(id) == first && other.readBlob(id) == nil && different.readBlob(id) == nil)
    try disk.put(Data("wrong".utf8),"b-"+id)
    precondition(disk.readBlob(id) == nil)
    precondition(!M.allowed("../private") && !M.allowed("a/.env") && !M.allowed("a/key.p8"))
    let file = M.Entry(path:"Main.swift",sha:id,type:"blob",mode:"100644",size:first.count)
    let sub = M.Entry(path:"Sources",sha:next,type:"tree",mode:"040000",size:nil)
    let pin = M.Entry(path:"Vendor",sha:next,type:"commit",mode:"160000",size:nil)
    let link = M.Entry(path:"Link",sha:id,type:"blob",mode:"120000",size:5)
    var index = M.Snapshot(tree:sha,docs:false)
    let rootPart = M.Part(sha:sha,prefix:"",recursive:true)
    let retry = try M.consume(M.Page(sha:sha,truncated:true,tree:[file]),part:rootPart,into:&index)
    precondition(index.entries.isEmpty && retry.count == 1 && !retry[0].recursive)
    let children = try M.consume(M.Page(sha:sha,truncated:false,tree:[sub,pin,link]),part:retry[0],into:&index)
    precondition(children.count == 1 && index.pins.count == 1 && index.excluded == 1)
    _ = try M.consume(M.Page(sha:next,truncated:false,tree:[file]),part:children[0],into:&index)
    precondition(index.entries.last?.path == "Sources/Main.swift")
    try disk.put(JSONEncoder().encode(index),"code")
    precondition(disk.readIndex(sha,docs:false)?.entries.count == 3 && disk.readIndex(next,docs:false) == nil)
    precondition(other.readIndex(sha,docs:false) == nil && disk.readIndex(sha,docs:true) == nil)
    var replaced = M.Snapshot(tree:next,docs:false)
    replaced.insert(M.Entry(path:"New.swift",sha:sha,type:"blob",mode:"100644",size:1),prefix:"")
    try disk.put(JSONEncoder().encode(replaced),"code")
    precondition(disk.readIndex(sha,docs:false) == nil && disk.readIndex(next,docs:false)?.entries.map { $0.path } == ["New.swift"])
    var partial = M.Snapshot(tree:sha,docs:false)
    _ = try M.consume(M.Page(sha:sha,truncated:true,tree:[file]),part:retry[0],into:&partial)
    precondition(!partial.complete)
    let small = M.Disk(base:base,account:"test",repo:"a/b",limit:7)
    try small.storeBlob(first,sha:id)
    let changed = Data("change".utf8)
    try small.storeBlob(changed,sha:M.blobID(changed))
    precondition(small.readBlob(id) == nil && small.readBlob(M.blobID(changed)) == changed)
    try disk.clear()
    precondition(disk.readIndex(next,docs:false) == nil)
}
try testG02()
'''
with tempfile.TemporaryDirectory() as g02_dir:
    g02_file = pathlib.Path(g02_dir) / "mirror.swift"
    g02_file.write_text(g02 + "\n" + g02_test)
    subprocess.run(["swift","-swift-version","5","-warnings-as-errors",str(g02_file)],check=True,timeout=90)
print("goldGPT G02: snapshot replacement, truncation, isolation, blob identity and quota passed")

# G06.9 external API catalogue and immutable model selection; no network or secrets.
external = s.split("struct GoldMindExternalProfile:", 1)[1].split("\nstruct GoldgramOUCredential",1)[0]
external_fixture = r"""
struct GoldgramOUCredential {
    static var keys:[String:String] = [:]
    let account:String
    init(account:String,external:Bool) { self.account = account }
    func read() -> String? { Self.keys[account] }
    func save(_ key:String) -> Bool {
        guard GoldMindExternalProfile.validKey(key) else { return false }
        Self.keys[account] = key; return true
    }
    func remove() -> Bool { Self.keys.removeValue(forKey:account); return true }
}
func checkProvider() throws {
    typealias P = GoldMindExternalProfile
    let id = UUID()
    let endpoint = P.normalizedEndpoint("https://example.invalid/v1/")!
    precondition(endpoint == "https://example.invalid/v1/chat/completions")
    precondition(P.normalizedEndpoint("https://example.invalid") == endpoint)
    precondition(P.normalizedEndpoint(endpoint) == endpoint)
    precondition(P.normalizedEndpoint("https://example.invalid/api/v2") == "https://example.invalid/api/v2/chat/completions")
    for x in ["http://example.invalid/v1","https://user@example.invalid/v1","https://example.invalid/v1?key=x","https://example.invalid/v1#x"] {
        precondition(P.normalizedEndpoint(x) == nil)
    }
    let p = P(id:id,name:"Other",endpoint:endpoint,model:"",tokenField:"max_completion_tokens")
    let key = "sk-test-only-not-a-real-key"
    precondition(P.validKey(key) && P.validKey("xyz.123") && !P.validKey("abc def") && !P.validKey("abc\nxyz") && !P.validKey(""))
    precondition(p.valid && p.models.isEmpty && p.selected(p.selection) == nil)
    let request = p.catalogRequest(key:key)!
    precondition(request.url?.absoluteString == "https://example.invalid/v1/models" && request.httpMethod == "GET" && request.httpBody == nil)
    precondition(request.value(forHTTPHeaderField:"Authorization") == "Bearer "+key)
    precondition(request.value(forHTTPHeaderField:"Accept") == "application/json")
    let payload = Data(#"{"data":[{"id":"namespace/model:free"},{"id":"alpha"},{"id":"alpha"},{"id":"not valid"},{"other":3}]}"#.utf8)
    let models = ["alpha","namespace/model:free"]
    precondition(P.decodeCatalog(payload) == models)
    for x in [#"{"data":[]}"#,#"{"models":["alpha"]}"#,#"{"error":{},"data":[{"id":"alpha"}]}"#] {
        precondition(P.decodeCatalog(Data(x.utf8)) == nil)
    }
    precondition(P.decodeCatalog(Data(repeating:32,count:2*1024*1024+1)) == nil)
    let account = "unit-"+UUID().uuidString
    let store = GoldMindExternalStore(account:account)
    defer { UserDefaults.standard.removeObject(forKey:"Goldgram.Mind.External.v1."+account) }
    precondition(store.add(p,key))
    precondition(!store.updateCatalog(p,"wrong",models))
    precondition(store.updateCatalog(p,key,models))
    precondition(!store.updateCatalog(p,key,models)) // stale profile snapshot
    let loaded = store.provider(id)!
    precondition(loaded.models == models && store.key(loaded) == key)
    let first = store.profile(loaded.legacySelection+":alpha")!
    let second = store.profile(loaded.legacySelection+":namespace/model:free")!
    precondition(first.selection != second.selection && first.model == "alpha" && second.model == "namespace/model:free")
    precondition(store.profile("external:"+UUID().uuidString+":alpha") == nil)
    precondition(store.profile(loaded.legacySelection+":missing") == nil)
    let body = second.body(history:[["role":"user","content":"previous"]],prompt:"system",question:"question",limit:4096)!
    let obj = try JSONSerialization.jsonObject(with:body) as! [String:Any]
    precondition(obj["model"] as? String == second.model && obj["max_completion_tokens"] as? Int == 4096 && obj["max_tokens"] == nil)
    precondition(obj["stream"] as? Bool == true && obj["Authorization"] == nil)
    let autoBody = second.body(history:[],prompt:"",question:"Swift 6",limit:nil)!
    let auto = try JSONSerialization.jsonObject(with:autoBody) as! [String:Any]
    let messages = auto["messages"] as! [[String:String]]
    precondition(auto["max_tokens"] == nil && auto["max_completion_tokens"] == nil && auto["temperature"] == nil && auto["stream"] as? Bool == true)
    precondition(messages == [["role":"user","content":"Swift 6"]])
    let many = (0..<80).flatMap { [["role":"user","content":"Q"+String($0)],["role":"assistant","content":"A"+String($0)]] }
    let trimmed = try JSONSerialization.jsonObject(with:second.body(history:many,prompt:"",question:"new",limit:nil)!) as! [String:Any]
    let kept = trimmed["messages"] as! [[String:String]]
    precondition(kept.count == 121 && kept.first?["content"] == "Q20" && kept.last?["content"] == "new")
    precondition(second.body(history:[["role":"assistant","content":"bad"]],prompt:"",question:"new",limit:nil) == nil)
    precondition(second.body(history:[["role":"system","content":"untrusted"]],prompt:"p",question:"q",limit:4096) == nil)
    let encoded = try JSONEncoder().encode(loaded)
    precondition(!String(decoding:encoded,as:UTF8.self).contains(key))
    precondition(store.updateCatalog(loaded,key,["alpha"]))
    precondition(store.profile(second.selection) == nil && store.profile(first.selection)?.model == "alpha")
    let old = P(id:UUID(),name:"Legacy",endpoint:endpoint,model:"old",tokenField:"max_tokens")
    let oldData = try JSONEncoder().encode(old)
    precondition(!String(decoding:oldData,as:UTF8.self).contains("catalog"))
    let decoded = try JSONDecoder().decode(P.self,from:oldData)
    precondition(decoded.models == ["old"] && decoded.selected(decoded.legacySelection)?.model == "old")
    precondition(store.add(decoded,"legacy-test-key") && store.profile(decoded.legacySelection)?.model == "old")
    precondition(store.remove(loaded) && store.profile(first.selection) == nil)
    precondition(store.remove(decoded))
}
try checkProvider()
print("G06.9 provider model catalogue, scoped selection, legacy and payload passed")
"""
with tempfile.TemporaryDirectory() as tmp:
    path = pathlib.Path(tmp)/"main.swift"
    path.write_text("import Foundation\n#if canImport(FoundationNetworking)\nimport FoundationNetworking\n#endif\nstruct GoldMindExternalProfile:"+external+external_fixture)
    subprocess.run(["swift","-swift-version","5",str(path)],check=True,timeout=90)
assert 'catalogRequest(key:key)' in g01_source or 'catalogRequest(key:key)' in (root / "submodules/ChatListUI/Sources/GoldgramPlugins.swift").read_text()
assert 'Выбрать модель · ' in g01_source and 'Обновить список моделей' in g01_source
assert 'placeholder == "API-ключ"' in g01_source
assert '("ID модели","")' not in g01_source.split("private func addExternalProvider()",1)[1].split("private func tuning()",1)[0]
assert 'add("Отправить в "+traceProvider+" и продолжить поиск"' in g01_source
assert 'externalCatalogue?.invalidateAndCancel()' in g01_source

# Automatic normal chat: source wiring, separate from project and explicit share confirmation.
mind = g01_source.split("private final class GoldMindScreen:",1)[1]
workspace_ou = (root / "submodules/ChatListUI/Sources/GoldgramPlugins.swift").read_text().split("final class GoldWorkspaceOU {",1)[1].split("final class GoldgramPluginManager",1)[0]
assert 'automaticMind:simple' in mind and 'outputLimit:simple ? nil : o.ouLimit' in mind
assert 'traceOpen = !automaticTurn' in mind and 'refresh && !automaticTurn' in mind
assert 'projectReview == nil && photo == nil' in workspace_ou
assert 'if let projectReview { projectReview(notice,review,launch); return }' in workspace_ou
assert 'if automaticMind && !confirm && projectReview == nil { launch(); return }' in workspace_ou
assert '|| confirm || document || !warnings.isEmpty || state.isManualPersonal(modelID)' in workspace_ou
assert 'cfg.timeoutIntervalForResource = 1800' in workspace_ou
print("Gold Mind automatic text and separate project approval wiring passed")
