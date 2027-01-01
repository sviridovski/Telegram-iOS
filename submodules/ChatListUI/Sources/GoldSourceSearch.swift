import Foundation

// G03. A posting is a hint only. Match current blob identity and recheck plain text.
enum GoldSourceSearch {
    static func allowed(_ path:String) -> Bool {
        let p = path as NSString
        let formats = "swift h m mm c cpp cc cxx hpp py js ts tsx kt go rs md txt strings stringsdict xcstrings json xml plist storyboard xib bzl bazel sh yml yaml xcconfig proto tl"
        return !path.split(separator:"/").contains { $0.hasPrefix(".") } &&
            (formats.split(separator:" ").contains(Substring(p.pathExtension.lowercased())) ||
             ["BUILD","WORKSPACE","Makefile","Podfile"].contains(p.lastPathComponent))
    }

    static func query(_ raw:[String]) -> [String] {
        let ignore = Set(["отвечает","объясни","найди","устроен","устроена","устроены","настраиваются","считается","реализован","проект","нашего","нашем","нашей","наши","почему","нужно","можно","расскажи","сейчас","используется","находится","только","изменений","правок","настройки"])
        let glossary = ["радар":"radar","вспле":"burst","палит":"palette","цвет":"palette","темы":"theme","тему":"theme","плит":"tile","автор":"author","черно":"draft","энерг":"energy","сообщ":"message","канал":"channel","сравн":"compare","истор":"history","уведо":"notification","кноп":"button","шрифт":"font","балан":"balance"]
        var result:[String] = []
        func put(_ key:String) {
            if !key.isEmpty && !result.contains(key) && result.count < 20 { result.append(key) }
        }
        for item in raw {
            let key = item.lowercased().replacingOccurrences(of:"ё",with:"е")
            if ignore.contains(key) || key.utf8.count > 240 { continue }
            put(key)
            for root in glossary.keys.sorted() where key.hasPrefix(root) {
                if let alias = glossary[root] { put(alias) }
            }
            if key.count > 5,let c = key.first,c >= "а",c <= "я" { put(String(key.prefix(5))) }
        }
        return result
    }

    static func fingerprint(_ word:String) -> UInt32 {
        word.utf8.reduce(UInt32(2166136261)) { ($0 ^ UInt32($1)) &* 16777619 }
    }

    // GG03 followed by ASCII Git object id, little-endian count and sorted UInt32s.
    static func scores(_ data:Data, _ keys:[String]) -> [String:Int] {
        let words = keys.flatMap { $0.split { !$0.isLetter && !$0.isNumber }.map(String.init) }
        let hashes = Set(words.filter { $0.count >= 3 }.prefix(32).map(fingerprint))
        guard data.starts(with:[71,71,48,51]),data.count % 4 == 0 else { return [:] }
        return data.withUnsafeBytes { (bytes:UnsafeRawBufferPointer) -> [String:Int] in
            var result:[String:Int] = [:]
            var offset = 4
            func read(_ pos:Int) -> UInt32 {
                let lo = UInt32(bytes[pos]) | (UInt32(bytes[pos+1]) << 8)
                return lo | (UInt32(bytes[pos+2]) << 16) | (UInt32(bytes[pos+3]) << 24)
            }
            while offset < bytes.count {
                guard bytes.count-offset >= 44 else { return [:] }
                let sha = String(decoding:bytes[offset..<(offset+40)],as:UTF8.self)
                let count = Int(read(offset+40))
                offset += 44
                guard count <= (bytes.count-offset)/4 else { return [:] }
                var hits = 0
                for hash in hashes {
                    var a = 0, b = count
                    while a < b {
                        let mid = (a+b)/2
                        if read(offset+4*mid) < hash { a = mid+1 } else { b = mid }
                    }
                    if a < count && read(offset+4*a) == hash { hits += 1 }
                }
                result[sha] = hits
                offset += 4*count
            }
            return result
        }
    }

    static func clipped(_ text:String,_ budget:Int) -> String {
        guard budget > 0 else { return "" }
        if text.utf8.count <= budget { return text }
        var end = Array(text.utf8.prefix(budget))
        if let newline = end.lastIndex(of:10),newline > 0,
           end[..<newline].contains(10) {
            end.removeSubrange(newline...)
        }
        while !end.isEmpty && String(bytes:end,encoding:.utf8) == nil { end.removeLast() }
        return String(decoding:end,as:UTF8.self)
    }

    // Collect sparse, numbered source lines from the reviewed revision only.
    static func messageRoute(_ question:String) -> Bool {
        let q = question.lowercased()
        let words = q.split { !$0.isLetter && !$0.isNumber }
        return (q.contains("gold mind") || q.contains("goldmind")) && words.contains("ou")
            && ["путь","цепоч","маршрут","архитектур","отправ","поток","trace","flow","pipeline"].contains { q.contains($0) }
    }
    static let routeFiles = ["GoldgramAuthorSearch.swift","GoldgramPlugins.swift","GoldgramAI.swift"].map { "submodules/ChatListUI/Sources/"+$0 }
    static func routeLines(_ source:String,_ path:String) -> String {
        guard let index = routeFiles.firstIndex(of:path) else { return "" }
        let anchors:[String]
        switch index {
        case 0:
            anchors = ["go.addTarget(self,action:#selector(submit)", "@objc private func submit()", "if routeGoldGPT()", "send()",
                "private func routeGoldGPT(", "var intent = GoldGPTCore.intent", "case .chat: return false", "default: startGoldGPT(intent)",
                "private func startGoldGPT(", "developerSubmit(GoldGPTCore.Task", "private func developerSubmit(", "if route == \"read\" || route == \"resume\"",
                "streamProject(developer,inline:true)", "func beginAnalysis(", "runTask(question)", "private func runTask(", "switchGold(target) { self.syncProject",
                "private func syncProject(", "self.startContext(route", "private func startContext(", "else { self.discover(self.agentTask",
                "private func discover(", "searchProject(map,task,keys", "private func searchProject(", "self.fetchCandidates(targets", "private func fetchCandidates(",
                "if repo == P.home { rankProject(agentFiles", "private func rankProject(", "self.proposeTask(route,", "self.proposeTask(selected", "private func proposeTask(", "runAgent(payload,files,samplesForCall",
                "private func runAgent(", "askModel(payload,instruction", "private func askModel(", "self.displayText?(value)", "review(step+", "launch()", "ou.run(presenter:self.liveHost",
                "finish(cut ?", "self.recordTask?(self.agentTask,answer)", "close(false,\"\")", "developer.recordTask =", "self?.pendingGoldGPT = (",
                "developer.closeTurn =", "self.acceptProjectReply()", "private func acceptProjectReply(", "item.projectReplies =", "if save(next) { reset(item.id,keepTrace:",
                "developer.displayText =", "self.preview = text", "self.repaint()", "private func repaint()", "guard let i = rows.lastIndex", "rows[i] = Row(name:\"live\"", "tableView.reloadRows(at:[IndexPath(row:i",
                "private func send()", "transmit(\"\"", "private func transmit(", "ou.run(presenter:self,modelID:model,history:history"]
        case 1:
            anchors = ["final class GoldWorkspaceOU", "func run(presenter:UIViewController,modelID requestedID", "let url = URL(string:GoldgramOUProtocol.completionURL)",
                "let transport = GoldgramSSETransport(providerName:\"OpenUncensored\"", "progress(value.text)", "},result:{ [weak self] value,error", "let cut = value?.reason", "guard let value,value.done", "complete(value.text,cut",
                "request.httpBody = body", "request.setValue(\"text/event-stream\"", "let session = URLSession(configuration:cfg,delegate:transport", "session.dataTask(with:request).resume()", "if let projectReview,photo == nil", "projectReview(notice.joined"]
        default:
            anchors = ["struct GoldgramSSEParser", "mutating func feed(_ data:", "private mutating func consume(", "if value == \"[DONE]\"", "if let delta = choice", "if let content = delta", "text += content", "final class GoldgramSSETransport", "private var parser: GoldgramSSEParser", "guard parser.feed(data)", "if parser.done { finish(parser", "if Date().timeIntervalSince(lastUpdate)", "DispatchQueue.main.async { [update]", "DispatchQueue.main.async { [result] in result(value, error)"]
        }
        var pending = Dictionary(grouping:anchors,by:{ String($0.prefix(4)) })
        var rows:[String] = []
        let lines = source.components(separatedBy:"\n")
        let scope = ["private final class GoldMindScreen","final class GoldWorkspaceOU","struct GoldgramSSEParser"][index]
        let boundary = lines.firstIndex { $0.contains(scope) } ?? lines.count
        for (i,line) in lines.enumerated() {
            if index != 0 && i < boundary { continue }
            let trimmed = line.drop(while:{ $0.isWhitespace })
            let key = String(trimmed.prefix(4))
            guard let group = pending[key],let anchor = group.first(where:{ trimmed.hasPrefix($0) }) else { continue }
            if index == 0 && i < boundary && ["send()", "private func send()", "self.repaint()", "self.preview = text", "private func repaint()", "tableView.reloadRows(at:[IndexPath(row:i"].contains(anchor) { continue }
            pending[key] = group.filter { $0 != anchor }
            let value = String(trimmed)
            rows.append("L"+String(i+1)+" "+clipped(value,550)+(value.utf8.count > 550 ? "…" : ""))
            if rows.count == anchors.count { break }
        }
        let required = [["go.addTarget", "if routeGoldGPT", "streamProject(developer", "ou.run(presenter:self.liveHost", "self.recordTask?", "self.acceptProjectReply", "private func send()", "ou.run(presenter:self,modelID:model,history:history"],
                        ["let transport =", "session.dataTask", "complete(value.text"],
                        ["guard parser.feed", "if Date().timeIntervalSince", "text += content"]][index]
        let missing = pending.values.flatMap { $0 }
        guard !missing.contains(where:{ item in required.contains(where:{ item.hasPrefix($0) }) }),
              rows.count * 5 >= anchors.count * 4 else { return "" }
        return rows.joined(separator:"\n")
    }

    struct Lookups {
        private var seen = Set<[String]>()
        mutating func accept(_ tool:String,_ terms:[String]) -> Bool {
            let keys = terms.map { $0.trimmingCharacters(in:.whitespacesAndNewlines).lowercased() }
            return seen.insert([tool] + Set(keys).sorted()).inserted
        }
    }

    struct Match {
        let score:Int
        let pieces:[String]
        let sites:[Int]
        func sample(_ budget:Int) -> String {
            var output:[String] = []
            var available = max(0,budget)
            for (i,part) in pieces.enumerated() {
                let left = pieces.count-i
                let limit = (available-5*(left-1))/left
                let piece = GoldSourceSearch.clipped(part,limit)
                guard !piece.isEmpty else { break }
                output.append(piece)
                available -= piece.utf8.count+5
            }
            return output.joined(separator:"\n…\n")
        }
    }

    static func best(_ source:String,_ path:String,_ keys:[String],research:Bool = false) -> Match? {
        let terms = keys.filter { !$0.isEmpty }
        guard !terms.isEmpty else { return nil }
        let name = (path as NSString).lastPathComponent.lowercased()
        if terms.count == 1,terms[0] == path.lowercased(),!source.isEmpty {
            return Match(score:1000,pieces:[rangePiece(source.components(separatedBy:"\n"),0)],sites:[0])
        }
        let named = terms.contains { name.contains($0) }
        let lines = source.components(separatedBy:"\n")
        var candidates:[(Int,Int)] = []
        var definitions:[String:Int] = [:]
        let declaration = try? NSRegularExpression(pattern:#"^\s*(?:(?:@objc|@IBAction|@MainActor|private|fileprivate|public|open|internal|final|static|override|mutating|async|indirect|class)\s+)*(?:func|enum|class|struct|protocol|actor|typealias|extension|def|function)\s+(\w+)"#)
        let call = try? NSRegularExpression(pattern:#"\b[A-Z]\w*\.(\w+)\s*\("#)
        let wantsSHA = terms.contains("sha")
        // Keep the strongest definition and a separate use per symbol in one scan.
        var definitionsByKey:[String:(Int,Int)] = [:]
        var usesByKey:[String:(Int,Int)] = [:]
        var methodIndent = -1
        var ownerIndent = -1
        var copySite:Int?, preferenceSite:Int?, formatSite:Int?
        for (i,line) in lines.enumerated() {
            let slice = String(line.prefix(1200))
            let ns = slice as NSString
            let range = NSRange(location:0,length:ns.length)
            let decl = declaration?.firstMatch(in:slice,range:range)
            if let d = decl { definitions[ns.substring(with:d.range(at:1))] = i }
            let lower = slice.lowercased().replacingOccurrences(of:"ё",with:"е")
            if research {
                let indent = slice.prefix { $0.isWhitespace }.count
                if indent <= methodIndent && !slice.trimmingCharacters(in:.whitespaces).isEmpty { methodIndent = -1 }
                if let d = decl,terms.contains(ns.substring(with:d.range(at:1)).lowercased()),lower.contains("func ") {
                    methodIndent = indent
                }
                if indent <= ownerIndent && !slice.trimmingCharacters(in:.whitespaces).isEmpty { ownerIndent = -1 }
                if let d = decl,terms.contains(ns.substring(with:d.range(at:1)).lowercased()),!lower.contains("func ") {
                    ownerIndent = indent
                }
            }
            if wantsSHA && !lower.trimmingCharacters(in:.whitespaces).hasPrefix("//") {
                if copySite == nil && lower.contains("sha") && lower.contains("скопир") && lower.contains("row(") { copySite = i }
                if preferenceSite == nil && lower.contains("sha") && lower.contains("journal.") && lower.contains("uipasteboard") && lower.contains("row(") { preferenceSite = i }
                if formatSite == nil && lower.contains("head.prefix(") && lower.contains("row(") { formatSite = i }
            }
            let hits = terms.filter { lower.contains($0) }
            guard !hits.isEmpty else { continue }
            let trimmed = lower.trimmingCharacters(in:.whitespaces)
            if trimmed.hasPrefix("//") || trimmed.hasPrefix("import ") || lower.contains("keys.insert(") || lower.contains("q.contains(") || lower.contains("let glossary") { continue }
            let code = String(lower.prefix { $0 != "\"" })
            let executable = hits.contains { code.contains($0) }
            var score = min(3,hits.count)*6
            if executable {
                score += 12
                if decl != nil { score += 46 }
                if trimmed.contains("enum ") || trimmed.contains("struct ") { score += 12 }
                if lower.contains("(") { score += 9 }
                if trimmed.hasPrefix("if ") || trimmed.hasPrefix("guard ") { score += 12 }
            }
            if hits.contains(where:{ $0.contains(" ") }) { score += 55 }
            if research && executable {
                let symbol = decl.map { ns.substring(with:$0.range(at:1)).lowercased() }
                let relevance = score + (ownerIndent >= 0 ? 80 : 0) + (methodIndent >= 0 ? 100 : 0)
                for key in hits where code.contains(key) {
                    if symbol == key {
                        if relevance > (definitionsByKey[key]?.0 ?? -1) { definitionsByKey[key] = (relevance,i) }
                    } else {
                        let isCall = code.contains(key+"(") || code.contains(key+" {")
                        var bonus = code.contains("#selector("+key+")") ? 260 : (isCall ? 50 : 0)
                        if code.contains(".resume()") || code.contains(key+" = {") { bonus += 40 }
                        if relevance+bonus > (usesByKey[key]?.0 ?? -1) { usesByKey[key] = (relevance+bonus,i) }
                    }
                }
            }
            candidates.append((score,i))
        }
        candidates.sort { $0.0 == $1.0 ? $0.1 < $1.1 : $0.0 > $1.0 }
        // Follow calls close to matching branches, even if the callee has a different name.
        var score = candidates.first?.0 ?? 0
        var sites:[Int] = []
        for (value,i) in candidates.prefix(32) where value >= 24 {
            for j in i..<min(lines.count,i+9) {
                let ns = String(lines[j].prefix(500)) as NSString
                guard let m = call?.firstMatch(in:ns as String,range:NSRange(location:0,length:ns.length)),
                      let def = definitions[ns.substring(with:m.range(at:1))],abs(def-j) > 8 else { continue }
                let callee = ns.substring(with:m.range(at:1))
                guard callee.first?.isLowercase == true else { continue }
                let direct = j == i && terms.contains { callee.lowercased().contains($0) }
                let conditional = lines[i].range(of:#"^\s*if \w+ == \.\w+ \{\s*$"#,options:.regularExpression) != nil
                let linked = value + (conditional ? 80 : 24) + (direct ? 55 : 0) - (j-i)
                if linked > score { score = linked; sites = [def,max(i,j-5)] }
            }
        }
        if sites.isEmpty {
            for (_,i) in candidates {
                if sites.count == 2 { break }
                if !sites.contains(where:{ abs($0-i) < 14 }) { sites.append(i) }
            }
        }
        if wantsSHA {
            let anchors = [copySite,preferenceSite,formatSite].compactMap { $0 }
            if anchors.count >= 2 {
                sites = anchors
                score = max(score,100*anchors.count)
            }
        }
        if sites.isEmpty && named && !lines.isEmpty { sites = [0] }
        guard !sites.isEmpty else { return nil }
        if research && !wantsSHA {
            var chosen:[Int] = []
            let primary = terms.compactMap { definitionsByKey[$0]?.1 ?? usesByKey[$0]?.1 }
            let references = terms.compactMap { usesByKey[$0]?.1 }
            let selectors = references.filter { lines[$0].contains("#selector(") }
            let ordered = selectors + primary + references + sites
            for start in ordered where chosen.count < 20 {
                if !chosen.contains(where:{ abs($0-start) < 2 }) { chosen.append(start) }
            }
            let pieces = chosen.map { start -> String in
                let block = lines[start...].prefix(28).map { String($0.prefix(1200)).trimmingCharacters(in:.whitespaces) }
                return "L"+String(start+1)+"\n"+block.joined(separator:"\n")
            }
            return Match(score:score + min(12,primary.count)*18 + (named ? 16 : 0),pieces:pieces,sites:chosen)
        }
        let pieces = sites.map { rangePiece(lines,$0) }
        return Match(score:score + (named ? 16 : 0),pieces:pieces,sites:sites)
    }
}

// Memory only. The view and its text are still cleared while the app is locked.
struct GoldMindSuspendedDraft {
    let account:Int64
    let project:String
    let dialog:UUID?
    let text:String

    func restore(_ owner:Int64,_ name:String,_ current:UUID?,exists:Bool) -> String? {
        guard owner == account,name == project,current == dialog,current == nil || exists else { return nil }
        return text
    }
}

@available(iOS 15.0, *)
extension GoldProjectMirror {
    static func select(_ map:Snapshot,_ query:String,_ keys:[String],_ scores:[String:Int],_ visitedPaths:Set<String>,_ safe:(String)->Bool) -> (String,String,Set<String>,[[String:Any]],[[String:Any]]) {
        var rows:[(Int,Entry)] = []
        var paths = Set<String>()
        var covered = 0
        var total = 0
        var fresh:[Entry] = []
        let testing = GoldSourceSearch.wantsTests(query)
        let ui = ["цвет","интерфейс","палитр","оформлен","темы","theme","ui color"].contains { query.contains($0) }
        let codec = ["webp","watchapp","кодек","изображен","сжати","картин","palette.c","palette.h"].contains { query.contains($0) }
        for entry in map.entries {
            let path = entry.path
            let low = path.lowercased()
            paths.insert(low)
            guard entry.type == "blob",["100644","100755"].contains(entry.mode),
                  let size = entry.size,size > 0,size <= 2_000_000,
                  GoldSourceSearch.allowed(path),allowed(path),safe(path),
                  !map.docs || path.hasPrefix("docs/goldgram/") else { continue }
            total += 1
            let hits = scores[entry.sha]
            if hits != nil { covered += 1 }
            if visitedPaths.contains(path) { continue }
            let name = (low as NSString).lastPathComponent
            let exact = query.contains(name)
            if ui && !codec && !exact && low.contains("/libwebp/") {
                rows.append((-100,entry))
                continue
            }
            let named = keys.filter { name.contains($0) }.count
            let folder = keys.contains { low.contains($0) }
            let own = name.hasPrefix("goldgram")
            let content = hits ?? 0
            var score = content * 42 + named * 24
            if folder { score += 5 }
            if own { score += 32 }
            if content > 0 && name.hasPrefix("gold") { score += 16 }
            if exact { score += 1000 }
            if name == "start_here.md" { score += 10 }
            if !exact && GoldSourceSearch.fixture(low) {
                if !testing { rows.append((-100,entry)); continue }
                if content > 0 || folder { score += 60 }
            }
            if hits == nil && (map.docs || own || (path.hasPrefix("submodules/") && path.hasSuffix(".swift"))) { fresh.append(entry) }
            rows.append((content > 0 || folder || exact || hits == nil ? score : -100,entry))
        }
        rows.sort { $0.0 == $1.0 ? $0.1.path < $1.1.path : $0.0 > $1.0 }
        var ordered = rows.filter { $0.0 > 0 }.map { $0.1 }
        // Reserve a slot for a changed source not present in the shipped directory.
        if let changed = fresh.first, !ordered.prefix(6).contains(where:{ $0.path == changed.path }) {
            ordered.removeAll { $0.path == changed.path }
            ordered.insert(changed,at:min(5,ordered.count))
        }
        let label = "Текстовый индекс · \(covered) из \(total) файлов по SHA" +
            (map.complete && covered == total ? "" : " · неполный, остальные по путям и выборочному чтению")
        let base = map.docs ? "docs/" : "submodules/ChatListUI/"
        let module = map.entries.first { e in
            e.type == "tree" && e.path.hasPrefix("submodules/") && e.path.split(separator:"/").count == 2 &&
            keys.contains((e.path as NSString).lastPathComponent.lowercased())
        }
        let scope = !map.docs ? (module.map { $0.path+"/" } ?? base) : base
        let entries = ordered.prefix(8).map { $0.row }
        let directory = rows.map { $0.1.row }
        return (scope,label,paths,entries,directory)
    }
}


// G04. Only analyse files already opened for this request. A unique lexical
// reference in this set is not proof of dispatch or execution at runtime.
extension GoldSourceSearch {
    static func live(_ summary:String,_ docs:String) -> String {
        guard summary.contains("Gold Next CI #") else { return summary+"\n"+docs }
        var rows = docs.components(separatedBy:"\n")
        if let i = rows.firstIndex(where:{ $0.hasPrefix("## ") }),rows[i].contains("[#") {
            rows[i] = String(rows[i].prefix { $0 != "[" })
        }
        return summary+" · GitHub\n"+rows.joined(separator:"\n")
    }

    static func fixture(_ path:String) -> Bool {
        let p = "/" + path.lowercased()
        let name = (p as NSString).lastPathComponent
        return ["/tests/","/fixtures/","/corpusgoldens/","/snapshots/","/mocks/","/test/"].contains { p.contains($0) } ||
            name.hasPrefix("test_") || name.hasSuffix("tests.swift") ||
            name == "run_notification_handoff.py"
    }
    static func wantsTests(_ query:String) -> Bool {
        let lower = query.lowercased()
        return lower.split { !$0.isLetter }.contains { word in
            ["тест","провероч","заглуш","фикстур","test","mock","fixture","corpusgolden","snapshot"].contains { word.hasPrefix($0) }
        }
    }

    static func rangePiece(_ lines:[String],_ start:Int) -> String {
        let first = lines[start]
        let indent = first.prefix { $0 == " " || $0 == "\t" }.count
        var end = start+1
        if !first.trimmingCharacters(in:.whitespaces).hasSuffix("}") {
            while end < min(lines.count,start+55) {
                let next = lines[end]
                let clean = next.trimmingCharacters(in:.whitespaces)
                let level = next.prefix { $0 == " " || $0 == "\t" }.count
                if !clean.isEmpty && level <= indent {
                    if clean.hasPrefix("}") {
                        if clean == "}" { end += 1 }
                        break
                    }
                    if clean.range(of:#"^(?:(?:private|fileprivate|public|static|final|override|mutating)\s+)*(?:func|enum|class|struct|protocol|extension|def|function)\s+"#,options:.regularExpression) != nil { break }
                }
                end += 1
            }
        }
        return "L\(start+1)\n" + lines[start..<end].map { String($0.prefix(4800)) }.joined(separator:"\n")
    }

    private struct Node {
        let file:Int
        let line:Int
        let owner:String
        let name:String
        var symbol:String { owner.isEmpty ? name : owner+"."+name }
        var location:String { "F\(file):L\(line+1)" }
    }
    private struct Ref {
        let from:Int
        let line:Int
        let symbol:String
        let typeUse:Bool
    }

    static func links(_ sources:[(String,String,Match)],_ terms:[String]) -> [String] {
        guard let declaration = try? NSRegularExpression(pattern:#"^\s*(?:@\w+\s+)*(?:(?:private|fileprivate|public|internal|open|static|final|override|mutating|indirect|class)\s+)*(func|struct|class|enum|actor|extension|protocol)\s+(\w+)"#),
              let calls = try? NSRegularExpression(pattern:#"(?<![\w.])(?:(\w+)\.)?(\w+)\s*\("#),
              let literals = try? NSRegularExpression(pattern:#"//.*|"(?:\\.|[^"\\])*"|/\*.*?\*/"#),
              let param = try? NSRegularExpression(pattern:#"\b(\w+)\s*:\s*([A-Z]\w+)"#) else { return [] }
        let focus = terms.contains("palette") ? terms + ["theme"] : terms
        var focused = Set<String>()
        var anchorLines = Set<String>()
        var nodes:[Node] = []
        var definitions:[String:[Int]] = [:]
        var refs:[Ref] = []
        var weights:[Int:Int] = [:]
        var marks:[(Int,Int,String,Int)] = []
        for (f,item) in sources.enumerated() where item.0.hasSuffix(".swift") {
            let lines = item.1.components(separatedBy:"\n")
            for site in item.2.sites where lines.indices.contains(site) {
                let count = rangePiece(lines,site).components(separatedBy:"\n").count-1
                for index in site..<(site+count) { anchorLines.insert("\(f)/\(index)") }
            }
            var owners:[(Int,String)] = []
            var method:Int?
            var depth = 0
            var types:[String:String] = [:]
            var block = false
            var multiline = false
            for (i,raw) in lines.enumerated() {
                let line = String(raw.prefix(900))
                let trimmed = line.trimmingCharacters(in:.whitespaces)
                if trimmed.isEmpty { continue }
                if block { if trimmed.contains("*/") { block = false }; continue }
                if !multiline && trimmed.hasPrefix("//") { continue }
                if !multiline && trimmed.hasPrefix("/*") { block = !trimmed.contains("*/"); continue }
                if line.components(separatedBy:"\"\"\"").count % 2 == 0 { multiline.toggle(); continue }
                if multiline { continue }
                let indent = line.prefix { $0.isWhitespace }.count
                while let last = owners.last,last.0 >= indent { owners.removeLast() }
                if indent <= depth { method = nil }
                let code = literals.stringByReplacingMatches(in:line,range:NSRange(location:0,length:line.utf16.count),withTemplate:" ")
                let ns = code as NSString
                let range = NSRange(location:0,length:ns.length)
                var isDecl = false
                if let d = declaration.firstMatch(in:code,range:range) {
                    let kind = ns.substring(with:d.range(at:1))
                    let name = ns.substring(with:d.range(at:2))
                    let owner = owners.last?.1 ?? ""
                    let index = nodes.count
                    let node = Node(file:f,line:i,owner:owner,name:name)
                    nodes.append(node)
                    if kind != "extension" { definitions[node.symbol,default:[]].append(index) }
                    if kind == "func" {
                        method = index
                        depth = indent
                        types.removeAll(keepingCapacity:true)
                        for m in param.matches(in:code,range:range) {
                            let type = ns.substring(with:m.range(at:2))
                            types[ns.substring(with:m.range(at:1))] = type
                            if focus.contains(where:{ type.lowercased().contains($0) }) {
                                refs.append(Ref(from:index,line:i,symbol:type,typeUse:true))
                            }
                        }
                    } else {
                        owners.append((indent,name))
                        method = nil
                    }
                    isDecl = true
                }
                guard let src = method else { continue }
                let node = nodes[src]
                let lower = code.lowercased()
                let anchor = item.2.sites.contains(i)
                let relevant = focus.contains { lower.contains($0) }
                let ownerName = node.owner.lowercased()
                let ownerHit = focus.contains { ownerName.contains($0) }
                if (anchor || ownerHit) && !node.owner.isEmpty { focused.insert(node.owner) }
                let weight = anchor ? 100 : (relevant ? 24 : (ownerHit ? 12 : 0))
                weights[src] = max(weights[src] ?? 0,weight)
                if marks.count < 4096 {
                    if lower.contains("picker(") || lower.contains(".post(") || lower.contains(".set(") {
                        let bonus = ownerHit || lower.contains("picker(") && lower.contains("context:") ? 105 : 30
                        marks.append((src,i,line,bonus))
                    } else if relevant && lower.contains(" = ") && !trimmed.hasPrefix("var ") {
                        let assignment = lower.components(separatedBy:" = ")[0].trimmingCharacters(in:.whitespaces)
                        let property = !assignment.contains(" ") && focus.contains { assignment.contains($0) }
                        marks.append((src,i,line,property ? 89 : 64))
                    } else if lower.contains(".addobserver(") {
                        marks.append((src,i,line,40))
                    } else if lower.contains(".append(") || lower.contains(".write(") {
                        marks.append((src,i,line,15))
                    } else if relevant && (lower.contains(" = ") || lower.contains("case ")) {
                        marks.append((src,i,line,10))
                    }
                }
                if refs.count >= 60000 || !code.contains("(") { continue }
                for m in calls.matches(in:code,range:range) {
                    let name = ns.substring(with:m.range(at:2))
                    if isDecl && name == node.name { continue }
                    var receiver = node.owner
                    if m.range(at:1).location != NSNotFound {
                        let lhs = ns.substring(with:m.range(at:1))
                        if let type = types[lhs] { receiver = type }
                        else if lhs.first?.isUppercase == true && lhs != "Self" { receiver = lhs }
                        else if lhs != "self" && lhs != "Self" { continue }
                    }
                    let target = receiver.isEmpty || name.first?.isUppercase == true ? name : receiver+"."+name
                    refs.append(Ref(from:src,line:i,symbol:target,typeUse:false))
                }
            }
        }
        var evidence:[(Int,String)] = []
        var seen = Set<String>()
        for ref in refs {
            guard let matches = definitions[ref.symbol],matches.count == 1,let dest = matches.first,dest != ref.from else { continue }
            let a = nodes[ref.from], b = nodes[dest]
            let related = focused.contains(a.owner) && focused.contains(b.owner)
            let near = anchorLines.contains("\(a.file)/\(ref.line)")
            let sourceWeight = weights[ref.from] ?? 0
            let targetWeight = weights[dest] ?? 0
            if !near && sourceWeight == 100 && targetWeight == 0 { continue }
            let rank = sourceWeight + targetWeight + (related ? 45 : 0)
            guard rank > 0 else { continue }
            let key = "\(a.file)/\(a.owner.isEmpty ? a.name : a.owner)/\(dest)"
            guard seen.insert(key).inserted else { continue }
            let cross = a.file != b.file ? 18 : 0
            let direct = terms.contains { b.name.lowercased().contains($0) } ? 12 : 0
            let action = related && b.name == "save" ? 110 : (related && ["select","resolved"].contains(b.name) ? 75 : 0)
            let relation = ref.typeUse ? "тип" : "→"
            evidence.append((rank+cross+direct+action,"F\(a.file):L\(ref.line+1) \(a.name) \(relation) \(b.symbol) \(b.location)"))
        }
        var facts:[(Int,String)] = []
        for (id,line,raw,bonus) in marks {
            let node = nodes[id]
            let weight = weights[id] ?? 0
            let related = focused.contains(node.owner)
            guard weight > 0 || related else { continue }
            let snippet = String(raw.trimmingCharacters(in:.whitespaces).prefix(108))
            facts.append((min(24,weight)+bonus+(related ? 50 : 0)+(weight == 100 ? 12 : 0),"F\(node.file):L\(line+1) \(node.name) · "+snippet))
        }
        func top(_ rows:[(Int,String)],_ limit:Int) -> [String] {
            rows.sorted { $0.0 == $1.0 ? $0.1 < $1.1 : $0.0 > $1.0 }.prefix(limit).map { $0.1 }
        }
        return top(evidence,6) + top(facts,4)
    }
}
