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
        let ignore = Set(["устроен","устроена","устроены","настраиваются","считается","реализован","проект","нашего","нашем","нашей","наши","почему","нужно","можно","расскажи","сейчас","используется","находится","только","изменений","правок","настройки"])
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

    struct Match {
        let score:Int
        let pieces:[String]
        func sample(_ budget:Int) -> String {
            var output:[String] = []
            for part in pieces {
                let limit = max(0,budget/max(1,pieces.count)-8)
                var end = Array(part.utf8.prefix(limit))
                while !end.isEmpty && String(bytes:end,encoding:.utf8) == nil { end.removeLast() }
                output.append(String(decoding:end,as:UTF8.self))
            }
            return output.joined(separator:"\n…\n")
        }
    }

    static func best(_ source:String,_ path:String,_ keys:[String]) -> Match? {
        let terms = keys.filter { !$0.isEmpty }
        guard !terms.isEmpty else { return nil }
        let name = (path as NSString).lastPathComponent.lowercased()
        let named = terms.contains { name.contains($0) }
        let lines = source.components(separatedBy:"\n")
        var candidates:[(Int,Int)] = []
        var definitions:[String:Int] = [:]
        let declaration = try? NSRegularExpression(pattern:#"^\s*(?:(?:private|fileprivate|public|open|internal|final|static|override|mutating|async|indirect|class)\s+)*(?:func|enum|class|struct|protocol|actor|typealias|extension|def|function)\s+(\w+)"#)
        let call = try? NSRegularExpression(pattern:#"\b[A-Z]\w*\.(\w+)\s*\("#)
        for (i,line) in lines.enumerated() {
            let slice = String(line.prefix(1200))
            let ns = slice as NSString
            let range = NSRange(location:0,length:ns.length)
            let decl = declaration?.firstMatch(in:slice,range:range)
            if let d = decl { definitions[ns.substring(with:d.range(at:1))] = i }
            let lower = slice.lowercased().replacingOccurrences(of:"ё",with:"е")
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
        if sites.isEmpty && named && !lines.isEmpty { sites = [0] }
        guard !sites.isEmpty else { return nil }
        let pieces = sites.map { i in
            "L\(i+1)\n" + lines[i..<min(lines.count,i+55)].map { String($0.prefix(4800)) }.joined(separator:"\n")
        }
        return Match(score:score + (named ? 16 : 0),pieces:pieces)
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
            if name.hasPrefix("test_") && !query.contains("тест") { score -= 9 }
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
