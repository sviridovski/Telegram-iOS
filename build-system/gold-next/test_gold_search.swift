import Foundation

@main
struct GoldSearchTests {
    static func main() throws {
        typealias S = GoldSourceSearch
        let path = "submodules/ChatListUI/Sources/GoldgramAuthorSearch.swift"
        let bytes = try Data(contentsOf:URL(fileURLWithPath:path))
        let source = String(decoding:bytes,as:UTF8.self)
        let data = try Data(contentsOf:URL(fileURLWithPath:CommandLine.arguments[1]),options:.mappedIfSafe)
        let keys = S.query(["устроен","радар"])
        let scores = S.scores(data,keys)
        let id = GoldProjectMirror.blobID(bytes)
        precondition((scores[id] ?? 0) > 0)
        precondition(S.scores(Data(data.dropLast()),keys).isEmpty)
        var snap = GoldProjectMirror.Snapshot(tree:id,docs:false)
        snap.insert(.init(path:path,sha:id,type:"blob",mode:"100644",size:bytes.count),prefix:"")
        snap.insert(.init(path:"other/ObjC.m",sha:String(repeating:"0",count:40),type:"blob",mode:"100644",size:25),prefix:"")
        let (_,status,_,rows,all) = GoldProjectMirror.select(snap,"радар",keys,scores,[]) { _ in true }
        precondition(rows.first?["path"] as? String == path && all.count == 2 && status.contains("неполный"))
        let hit = S.best(source,path,keys)?.sample(1200) ?? ""
        precondition(hit.contains("static func bursts(") && hit.contains("GoldResearch.bursts("),hit)
        precondition(!hit.contains("keys.insert") && hit.utf8.count <= 1200)
        let mock = "let example = \"func calculate()\"\n" + String(repeating:"// calculate\n",count:20) + "func calculate() { return }"
        precondition(S.best(mock,"Demo.swift",["calculate"])?.sample(220).contains("func calculate() {") == true)
        precondition(S.best("import Foundation","Other.swift",keys) == nil)
        precondition(S.best("title = \"Открыть архив\"","UI.strings",["открыть архив"]) != nil)
        let dialog = UUID()
        let draft = GoldMindSuspendedDraft(account:1,project:"A",dialog:dialog,text:"Тест\n😅")
        precondition(draft.restore(1,"A",dialog,exists:true) == draft.text)
        precondition(draft.restore(2,"A",dialog,exists:true) == nil)
        precondition(draft.restore(1,"B",dialog,exists:true) == nil)
        precondition(draft.restore(1,"A",UUID(),exists:true) == nil)
        precondition(draft.restore(1,"A",dialog,exists:false) == nil)
        print("goldGPT G03: blob index, ranking, excerpts, draft scope passed")
    }
}
