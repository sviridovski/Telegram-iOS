import Foundation

@main
struct GoldSearchTests {
    static func main() throws {
        typealias S = GoldSourceSearch
        let path = "submodules/ChatListUI/Sources/GoldgramAuthorSearch.swift"
        let bytes = try Data(contentsOf:URL(fileURLWithPath:path))
        let source = String(decoding:bytes,as:UTF8.self)
        let data = try Data(contentsOf:URL(fileURLWithPath:CommandLine.arguments[1]),options:.mappedIfSafe)
        let definitions = S.symbols(["Проверь readBlob, storeBlob, readIndex, rangePiece"],bare:false)
        precondition(definitions == ["readblob","storeblob","readindex","rangepiece"])
        let mirrorPath = "submodules/ChatListUI/Sources/GoldProjectMirror.swift"
        let mirrorText = try String(contentsOfFile:mirrorPath,encoding:.utf8)
        let searchPath = "submodules/ChatListUI/Sources/GoldSourceSearch.swift"
        let searchText = try String(contentsOfFile:searchPath,encoding:.utf8)
        let candidates = S.definitionPages([(path:mirrorPath,text:mirrorText),(path:searchPath,text:searchText)],definitions,[],sensitive:{_ in false})
        precondition(candidates.delivered == Set(definitions),candidates.pages.map{$0.1}.joined(separator:"\n"))
        precondition(candidates.pages.contains{ $0.1.contains("readblob COMPLETE") && $0.1.contains("2_000_000") })
        precondition(candidates.pages.contains{ $0.1.contains("rangepiece COMPLETE") && $0.1.contains("55") })
        print("G06.8 actual definitions/read ranges verified")
        let demo = S.Match(score:80,pieces:["L42\nfunc scan() {\n    RelayBridge.loadPacket()\n    // WrongThing()\n    let x = \"BogusCall()\"\n}"],sites:[41])
        let related = S.related([demo],["scan"])
        precondition(related.contains("relaybridge") && related.contains("loadpacket"))
        precondition(!related.contains("wrongthing") && !related.contains("boguscall") && !related.contains("scan"))
        precondition(S.guide(["a/x.swift","a/y.swift","z/t.rb"]).contains("a/ (2)"))
        precondition(S.allowed("independent/Widget.java") && !S.allowed("a/.env"))
        let custom = "Libraries/Independent/Entry.java"
        precondition(S.explicitPaths("изучи "+custom+".").contains(custom.lowercased()))
        var isolated = GoldProjectMirror.Snapshot(tree:String(repeating:"1",count:40),docs:false)
        for value in [custom,"UI/Entry.java","other/previous.swift","keys/Secrets.swift"] {
            isolated.insert(.init(path:value,sha:String(repeating:"2",count:40),type:"blob",mode:"100644",size:140),prefix:"")
        }
        let selection = GoldProjectMirror.select(isolated,"изучи "+custom.lowercased(),["entry"],[:],["other/previous.swift"]) { _ in true }
        precondition(selection.3.first?["path"] as? String == custom)
        precondition(selection.4.count == 3 && !selection.3.contains { $0["path"] as? String == "other/previous.swift" })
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
        let radar = S.best(source,path,keys)!
        let preview = radar.sample(5200)
        precondition(!preview.contains("struct Revision") && !preview.contains(".detective"))
        let chain = S.links([(path,source,radar)],keys).joined(separator:"\n")
        precondition(chain.contains("GoldResearch.bursts") && chain.contains("completeRadar"),chain)
        precondition(chain.contains("DialogPicker") && chain.contains("radarWindow"),chain)
        let palette = S.best(source,path,["palette","color"])!
        let theme = S.links([(path,source,palette)],["palette","color"]).joined(separator:"\n")
        precondition(theme.contains("GoldgramThemePalette.rgb") && theme.contains("GoldgramThemePreference.save"),theme)
        let impl = "enum MathBox {\n    static func compute() {}\n}"
        let view = "func render() {\n    // MathBox.compute()\n    let t = \"MathBox.compute()\"\n    MathBox.compute()\n}"
        let a = S.best(impl,"A.swift",["compute"])!
        let b = S.best(view,"B.swift",["compute"])!
        let edges = S.links([("A.swift",impl,a),("B.swift",view,b)],["compute"])
        precondition(edges == ["F1:L4 render → MathBox.compute F0:L2"],edges.description)
        precondition(S.links([("A.swift",impl,a),("B.swift",view,b),("C.swift",impl,a)],["compute"]).isEmpty)
        let fixture = "Tests/CorpusGoldens/generated/palette.txt"
        precondition(S.fixture(fixture) && S.fixture("build-system/gold-next/run_notification_handoff.py"))
        snap.insert(.init(path:fixture,sha:id,type:"blob",mode:"100644",size:12),prefix:"")
        let regular = GoldProjectMirror.select(snap,"радар",keys,scores,[]) { _ in true }
        let tests = GoldProjectMirror.select(snap,"тесты радара",keys,scores,[]) { _ in true }
        precondition(!regular.3.contains { $0["path"] as? String == fixture })
        precondition(tests.3.contains { $0["path"] as? String == fixture })
        let webp = "Telegram/WatchApp/Packages/WebPKit/Sources/WebPCore/libwebp/src/utils/palette.c"
        snap.insert(.init(path:webp,sha:id,type:"blob",mode:"100644",size:300),prefix:"")
        let colors = GoldProjectMirror.select(snap,"цвета интерфейса",["palette"],scores,[]) { _ in true }
        precondition(!colors.3.contains { $0["path"] as? String == webp })
        let explicit = GoldProjectMirror.select(snap,"цвета webp",["palette"],scores,[]) { _ in true }
        precondition(explicit.3.contains { $0["path"] as? String == webp })
        let core = "submodules/Postbox/Sources/GoldgramEnergyMonitorCore.swift"
        let energy = try String(contentsOfFile:core,encoding:.utf8)
        let metric = S.best(energy,core,S.query(["ggenergymetric","отвечает"]))?.sample(1800) ?? ""
        precondition(metric.contains("enum GGEnergyMetric"),metric)
        precondition(S.best("struct Demo {}","Sources/Demo.swift",["sources/demo.swift"])?.sample(80).contains("struct Demo") == true)
        let shaPreview = S.best(source,path,S.query(["sha","меню","настройках"]))?.sample(1200) ?? ""
        precondition(shaPreview.contains("Скопировать SHA") && shaPreview.contains("page.head") &&
                     shaPreview.contains("SHA документации") && shaPreview.contains("head.prefix(12)"),shaPreview)
        let unicode = "L1\nпривет\nещё строчка"
        precondition(S.clipped(unicode,20) == "L1\nпривет")
        let small = S.Match(score:1,pieces:[unicode,unicode],sites:[0,1])
        for bytes in 0...64 {
            let text = small.sample(bytes)
            precondition(text.utf8.count <= bytes && !text.contains("�"))
        }
        var seen = S.Lookups()
        precondition(seen.accept("search_code",["a","B"]))
        precondition(seen.accept("read_file",["a"]))
        precondition(!seen.accept("search_code",[" b ","A"]))
        precondition(seen.accept("search_code",["a"]))
        precondition(!seen.accept("search_code",["A","a"]))
        print("goldGPT G05.1 context and repeated lookups passed")
        print("goldGPT G04.1: WebP isolation and Postbox declaration passed")
        let live = S.live("HEAD abc · Gold Next CI #472 · success","# START_HERE\n## G03 · [#472 queued](url)\nПравила")
        precondition(live.contains("success") && !live.contains("queued") && live.contains("Правила"))
        let dialog = UUID()
        let draft = GoldMindSuspendedDraft(account:1,project:"A",dialog:dialog,text:"Тест\n😅")
        precondition(draft.restore(1,"A",dialog,exists:true) == draft.text)
        precondition(draft.restore(2,"A",dialog,exists:true) == nil)
        precondition(draft.restore(1,"B",dialog,exists:true) == nil)
        precondition(draft.restore(1,"A",UUID(),exists:true) == nil)
        precondition(draft.restore(1,"A",dialog,exists:false) == nil)
        print("goldGPT G04: scoped links, fixtures, CI, blob index, ranking, excerpts, draft scope passed")
    }
}
