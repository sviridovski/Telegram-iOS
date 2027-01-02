import Foundation

// G03. A posting is a hint only. Match current blob identity and recheck plain text.
enum GoldSourceSearch {
    static func allowed(_ path:String) -> Bool {
        let p = path as NSString
        let formats = "swift h m mm c cpp cc cxx hpp py js ts tsx kt go rs md txt strings stringsdict xcstrings json xml plist storyboard xib bzl bazel sh yml yaml xcconfig proto tl java kts gradle rb lua dart cs php scala html css scss jsx mjs cjs toml cmake inl hxx hh ipp metal glsl vert frag asm s bazelrc bzlmod xcscheme pbxproj xcworkspacedata graphql sql"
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
        return postings(data,Set(words.filter { $0.count >= 3 }.prefix(32).map(fingerprint)))
    }

    static func definitionScores(_ data:Data,_ symbol:String) -> [String:Int] {
        postings(data,[fingerprint("definition:"+symbol.lowercased())],includeZero:false)
    }

    private static func postings(_ data:Data,_ hashes:Set<UInt32>,includeZero:Bool = true) -> [String:Int] {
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
                if includeZero || hits > 0 { result[sha] = hits }
                offset += 4*count
            }
            return result
        }
    }


    // Exact names are independent of keyword ranking. For free-form questions,
    // recognise identifiers rather than every ordinary word; tool terms may be bare.
    static func symbols(_ raw:[String],bare:Bool) -> [String] {
        let pattern = #"\b[A-Za-z_][A-Za-z0-9_]*\b"#
        guard let regex = try? NSRegularExpression(pattern:pattern) else { return [] }
        var result:[String] = []
        let ignored = Set(["func","class","struct","enum","protocol","actor","extension","def","function","fn","interface","typealias","public","private","static","return","let","var","swift","json","github","readme","start_here"])
        for value in raw {
            let ns = value as NSString
            let matches = regex.matches(in:value,range:NSRange(location:0,length:ns.length))
            for match in matches {
                let name = ns.substring(with:match.range)
                let key = name.lowercased()
                let prefix = ns.substring(to:match.range.location)
                let suffix = ns.substring(from:match.range.location+match.range.length)
                let camel = name.dropFirst().contains(where:{ $0.isUppercase }) && name.contains(where:{ $0.isLowercase })
                let explicit = prefix.hasSuffix("`") || suffix.hasPrefix("(") || prefix.hasSuffix(".") || suffix.hasPrefix(".")
                if name.count >= 2,!ignored.contains(key),!result.contains(key),
                   camel || name.contains("_") || explicit || (bare && matches.count <= 3) {
                    result.append(key)
                }
                if result.count == 12 { return result }
            }
        }
        return result
    }

    struct Definition {
        let name:String
        let first:Int
        let last:Int
        let closed:Bool
    }
    // A lexical region, not a compiler AST. Exact declaration start, bounded by
    // indentation and a closing brace (or next Python declaration/dedent).
    static func definitions(_ source:String,_ symbols:[String]) -> [Definition] {
        guard !symbols.isEmpty,
              let regex = try? NSRegularExpression(pattern:#"^[ \t]*(?:(?:public|private|fileprivate|internal|open|final|static|class|override|mutating|nonmutating|nonisolated|distributed|async|export|abstract|unsafe|pub)\s+)*(func|def|function|fn|class|struct|enum|protocol|actor|typealias|interface|extension)\s+([A-Za-z_][A-Za-z0-9_]*)\b"#) else { return [] }
        let lines = source.components(separatedBy:"\n")
        let wanted = Set(symbols)
        var result:[Definition] = []
        var block = false, multiline = false
        for (i,line) in lines.enumerated() {
            let trimmed = line.trimmingCharacters(in:.whitespaces)
            if block { if trimmed.contains("*/") { block = false }; continue }
            if multiline { if trimmed.contains("\"\"\"") { multiline = false }; continue }
            if trimmed.hasPrefix("/*") { block = !trimmed.contains("*/"); continue }
            if line.components(separatedBy:"\"\"\"").count % 2 == 0 { multiline = true }
            let ns = line as NSString
            guard let m = regex.firstMatch(in:line,range:NSRange(location:0,length:ns.length)) else { continue }
            let name = ns.substring(with:m.range(at:2))
            guard wanted.contains(name.lowercased()) else { continue }
            let kind = ns.substring(with:m.range(at:1))
            let indent = line.prefix { $0 == " " || $0 == "\t" }.count
            var end = i, closed = false
            if kind == "typealias" || (trimmed.contains("{") && trimmed.hasSuffix("}")) {
                closed = true
            } else {
                var j = i+1, body = trimmed.contains("{")
                while j < lines.count {
                    let next = lines[j].trimmingCharacters(in:.whitespaces)
                    let level = lines[j].prefix { $0 == " " || $0 == "\t" }.count
                    if next.contains("{") { body = true }
                    if !next.isEmpty && level <= indent {
                        if body && (next == "}" || next.hasPrefix("};")) { end = j; closed = true; break }
                        if kind == "def" { closed = true; break }
                        if regex.firstMatch(in:lines[j],range:NSRange(location:0,length:lines[j].utf16.count)) != nil { break }
                    }
                    end = j
                    j += 1
                }
                if kind == "def" && j == lines.count { closed = true }
            }
            result.append(Definition(name:name,first:i+1,last:end+1,closed:closed))
        }
        return result
    }

    // Round-robin across symbols so a frequent name cannot starve independent
    // targets. Definition postings are hints; callers recheck current blob text.
    static func definitionCandidates(_ data:Data,_ symbols:[String],_ directory:[[String:Any]],_ visited:Set<String>,_ scores:[String:Int],testing:Bool) -> [[String:Any]] {
        var lists:[[[String:Any]]] = []
        for symbol in symbols {
            let hits = definitionScores(data,symbol)
            let rows = directory.filter { row in
                guard let path = row["path"] as? String,let sha = row["sha"] as? String else { return false }
                return !visited.contains(path) && (testing || !fixture(path)) && (hits[sha] ?? 0) > 0
            }.sorted { a,b in
                let ap = a["path"] as? String ?? "", bp = b["path"] as? String ?? ""
                let av = (scores[a["sha"] as? String ?? ""] ?? 0)*10 + (ap.lowercased().contains("gold") ? 3 : 0)
                let bv = (scores[b["sha"] as? String ?? ""] ?? 0)*10 + (bp.lowercased().contains("gold") ? 3 : 0)
                return av == bv ? ap < bp : av > bv
            }
            lists.append(Array(rows.prefix(3)))
        }
        var out:[[String:Any]] = [], seen = Set<String>()
        for i in 0..<3 {
            for list in lists where list.indices.contains(i) {
                let row = list[i]
                if let path = row["path"] as? String,seen.insert(path).inserted { out.append(row) }
            }
        }
        return out
    }

    static func definitionPages(_ files:[(path:String,text:String)],_ symbols:[String],_ terms:[String],sensitive:(String)->Bool) -> (pages:[(Int,String)],delivered:Set<String>) {
        // Capture actual declaration regions, not the highest-scoring call site.
        var candidates:[(Int,GoldSourceSearch.Definition)] = []
        for (idx,file) in files.enumerated() {
            for def in GoldSourceSearch.definitions(file.text,symbols) { candidates.append((idx,def)) }
        }
        var pages:[(Int,String)] = []
        var delivered = Set<String>()
        var remaining = 12000
        for pass in 0..<2 {
            for symbol in symbols {
                let found = candidates.filter { $0.1.name.lowercased() == symbol }.sorted {
                    let a = files[$0.0].path.lowercased(), b = files[$1.0].path.lowercased()
                    let x = terms.filter { a.contains($0) }.count*10 + (a.contains("gold") ? 1 : 0)
                    let y = terms.filter { b.contains($0) }.count*10 + (b.contains("gold") ? 1 : 0)
                    return x == y ? (a == b ? $0.1.first < $1.1.first : a < b) : x > y
                }
                guard found.indices.contains(pass),remaining > 700 else { continue }
                let (idx,def) = found[pass]
                let file = files[idx]
                let lines = file.text.components(separatedBy:"\n")
                let budget = min(4500,max(1000,12000/max(1,symbols.count)),remaining)
                var body = "", line = def.first
                while line <= def.last {
                    let item = "L"+String(line)+" "+lines[line-1]+"\n"
                    if body.utf8.count+item.utf8.count > budget-350 { break }
                    body += item; line += 1
                }
                guard !body.isEmpty,!sensitive(body) else { continue }
                let whole = line > def.last && def.closed
                let mark = whole ? "COMPLETE" : "PARTIAL"
                var page = "PAGE DEFINITION "+symbol+" "+mark+" candidate "+String(pass+1)+"/"+String(found.count)+" L"+String(def.first)+"–L"+String(line-1)+" / "+String(lines.count)+"\n"+body
                if line <= def.last { page += "Продолжение: @"+String(line)+"-"+String(def.last)+":"+file.path }
                else if !def.closed { page += "Граница тела не подтверждена; уточни диапазон." }
                remaining -= page.utf8.count
                pages.append((idx,page))
                if whole { delivered.insert(symbol) }
            }
        }
        return (pages,delivered)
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

    // Derive a second index query from actual excerpts, never from a model-supplied path.
    static func related(_ matches:[Match],_ keys:[String]) -> [String] {
        guard let pattern = try? NSRegularExpression(pattern:#"\b([A-Za-z_][A-Za-z0-9_]{3,63})\s*(?:\(|\{|\.|<)"#),
              let skip = try? NSRegularExpression(pattern:#"//.*|"(?:\\.|[^"\\])*"|/\*.*?\*/"#) else { return [] }
        let ignored = Set(keys + ["self","super","guard","else","while","switch","return","init","print","string","array","data","result","error","append","filter","contains","foreach","compactmap","flatmap","dispatchqueue","async","completion","prefix","suffix","count","enumerated","first","last","main","weak","strong","value","object","optional","function","class","struct","enum","func","true","false"])
        var weights:[String:Int] = [:]
        for hit in matches.prefix(4) {
            for piece in hit.pieces.prefix(10) {
                for (offset,line) in piece.split(separator:"\n").dropFirst().prefix(12).enumerated() {
                    let s = String(line.prefix(400))
                    let code = skip.stringByReplacingMatches(in:s,range:NSRange(location:0,length:s.utf16.count),withTemplate:" ")
                    let ns = code as NSString
                    for m in pattern.matches(in:code,range:NSRange(location:0,length:ns.length)) {
                        let symbol = ns.substring(with:m.range(at:1))
                        let key = symbol.lowercased()
                        guard !ignored.contains(key),!key.hasPrefix("__") else { continue }
                        let weight = (symbol.first?.isUppercase == true ? 9 : 0) + (symbol != key ? 5 : 0) + max(0,8-offset)
                        weights[key] = max(weights[key] ?? 0,weight)
                    }
                }
            }
        }
        return Array(weights.keys.sorted { a,b in
            let x = weights[a] ?? 0, y = weights[b] ?? 0
            return x == y ? a < b : x > y
        }.prefix(10))
    }

    static func guide(_ paths:[String]) -> String {
        var roots:[String:Int] = [:]
        for path in paths {
            guard let slash = path.firstIndex(of:"/") else { continue }
            roots[String(path[...slash]),default:0] += 1
        }
        let sorted = roots.keys.sorted { a,b in
            let x = roots[a] ?? 0, y = roots[b] ?? 0
            return x == y ? a < b : x > y
        }
        return "Каталоги (до 24): "+sorted.prefix(24).map { $0+" ("+String(roots[$0] ?? 0)+")" }.joined(separator:", ")
    }

    static func explicitPaths(_ query:String) -> Set<String> {
        let tokens = query.lowercased().split { !$0.isLetter && !$0.isNumber && !"_./-+".contains($0) }
        return Set(tokens.map { String($0).trimmingCharacters(in:CharacterSet(charactersIn:".")) }
            .filter { $0.contains("/") && !$0.hasPrefix("/") && !$0.contains("../") })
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
        var typeStarts:[(start:Int,end:Int,name:String)] = []
        let trackTypes = research && name.hasSuffix(".swift")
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
                if trackTypes,indent == 0 {
                    if slice.hasPrefix("}"),let last = typeStarts.indices.last,typeStarts[last].end == lines.count {
                        typeStarts[last].end = i
                    }
                    if let d = decl,!lower.contains("func "),slice.contains("{"),!slice.contains("}") {
                        typeStarts.append((i,lines.count,String(ns.substring(with:d.range(at:1)).prefix(80))))
                    }
                }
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
                let owner = typeStarts.last { $0.start <= start && start < $0.end }
                let label = owner.map { " · тип "+$0.name } ?? ""
                return "L"+String(start+1)+label+"\n"+block.joined(separator:"\n")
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
        let requested = GoldSourceSearch.explicitPaths(query)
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
            if visitedPaths.contains(path) { rows.append((-100,entry)); continue }
            if requested.contains(low) { rows.append((Int.max,entry)); continue }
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
