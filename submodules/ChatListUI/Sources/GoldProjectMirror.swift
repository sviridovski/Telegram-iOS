import Foundation
import CryptoKit

// One immutable Git tree per snapshot. Only the selected sources are fetched.
@available(iOS 15.0, *)
final class GoldProjectMirror: @unchecked Sendable {
    static let io = DispatchQueue(label: "goldGPT.project.cache", qos: .utility)
    struct Entry: Codable {
        let path: String
        let sha: String
        let type: String
        let mode: String
        let size: Int?
        var row: [String:Any] {
            ["path":path,"sha":sha,"type":type,"mode":mode,"size":size ?? 0]
        }
    }
    struct Page: Decodable {
        let sha: String
        let truncated: Bool
        let tree: [Entry]
    }
    struct Snapshot: Codable {
        let tree: String
        let docs: Bool
        var entries: [Entry] = []
        var excluded = 0
        var omissions: [String] = []
        var pins: [String] = []
        var complete = true
        var summary: String {
            let count = entries.reduce(0) { $0 + ($1.type == "blob" ? 1 : 0) }
            var lines = [String(count)+" файлов · исключено "+String(excluded)]
            if !complete { lines.append("Неполная карта. Создание файлов отключено.") }
            if !omissions.isEmpty { lines.append("Примеры пропусков: "+Array(NSOrderedSet(array:omissions).array.compactMap { $0 as? String }.prefix(4)).joined(separator:", ")) }
            if !pins.isEmpty { lines.append("Зависимости и манифесты · "+String(pins.count)+"\n"+pins.prefix(5).joined(separator:"\n")) }
            return lines.joined(separator:"\n")
        }
        mutating func omit(_ name:String) {
            excluded += 1
            let item = String(name.prefix(160))
            if omissions.count < 8 && !omissions.contains(item) { omissions.append(item) }
        }
        mutating func insert(_ e:Entry, prefix:String) {
            let path = prefix+e.path
            guard GoldProjectMirror.valid(e.sha),GoldProjectMirror.allowed(path) else {
                omit("защищённый или некорректный путь"); return
            }
            if e.type == "commit" && e.mode == "160000" {
                pins.append(path+" · "+String(e.sha.prefix(12)))
            } else if e.type == "blob" {
                guard ["100644","100755"].contains(e.mode),let size = e.size,size >= 0,size <= 2_000_000 else {
                    omit(path); return
                }
                let name = (path as NSString).lastPathComponent
                if ["MODULE.bazel","MODULE.bazel.lock","Package.resolved","Podfile.lock","WORKSPACE",".gitmodules"].contains(name) {
                    pins.append(path+" · "+String(e.sha.prefix(12)))
                }
            } else if e.type != "tree" { omit(path); return }
            entries.append(Entry(path:path,sha:e.sha,type:e.type,mode:e.mode,size:e.size))
        }
    }
    static func allowed(_ path:String) -> Bool {
        guard !path.isEmpty,path.utf8.count <= 768,!path.contains("\\"),
              path.rangeOfCharacter(from:.controlCharacters) == nil else { return false }
        let p = path.lowercased()
        let parts = p.components(separatedBy:"/")
        return !parts.contains { $0.isEmpty || $0 == "." || $0 == ".." || $0 == ".git" || $0 == ".ssh" || $0.hasPrefix(".env") || $0 == ".npmrc" || $0 == ".netrc" } &&
            !["credential","secret","privatekey","id_rsa","id_ed25519","github_pat_","password","apikey","api_key","keychain"].contains { p.contains($0) } &&
            ![".key",".p8",".p12",".pem",".mobileprovision",".cer",".jks"].contains { p.hasSuffix($0) }
    }
    static func valid(_ sha:String) -> Bool {
        sha.utf8.count == 40 && sha.utf8.allSatisfy { (48...57).contains($0) || (97...102).contains($0) }
    }
    static func blobID(_ data:Data) -> String {
        var hash = Insecure.SHA1()
        hash.update(data:Data(("blob "+String(data.count)+"\0").utf8))
        hash.update(data:data)
        return hash.finalize().map { String(format:"%02x",$0) }.joined()
    }
    struct Disk {
        let directory: URL
        let limit: Int
        init(base:URL,account:String,repo:String,limit:Int = 64*1024*1024) {
            let id = SHA256.hash(data:Data((account+"|"+repo.lowercased()).utf8)).map { String(format:"%02x",$0) }.joined()
            directory = base.appendingPathComponent("GoldGPT-G02",isDirectory:true).appendingPathComponent(id,isDirectory:true)
            self.limit = limit
        }
        func clear() throws {
            if FileManager.default.fileExists(atPath:directory.path) { try FileManager.default.removeItem(at:directory) }
        }
        func put(_ data:Data,_ name:String) throws {
            guard data.count <= limit else { throw Issue("Карта превышает квоту кэша") }
            let fm = FileManager.default
            try fm.createDirectory(at:directory,withIntermediateDirectories:true)
            let keys:Set<URLResourceKey> = [.fileSizeKey,.contentModificationDateKey]
            var files:[(URL,Int,Date)] = []
            var total = data.count
            for file in try fm.contentsOfDirectory(at:directory,includingPropertiesForKeys:Array(keys)) where file.lastPathComponent != name {
                let info = try file.resourceValues(forKeys:keys)
                let size = info.fileSize ?? 0
                total += size
                files.append((file,size,info.contentModificationDate ?? .distantPast))
            }
            if total > limit {
                for file in files.sorted(by:{ $0.2 < $1.2 }) {
                    try fm.removeItem(at:file.0)
                    total -= file.1
                    if total <= limit { break }
                }
            }
            #if os(iOS)
            try data.write(to:directory.appendingPathComponent(name),options:[.atomic,.completeFileProtection])
            #else
            try data.write(to:directory.appendingPathComponent(name),options:.atomic)
            #endif
        }
        func readBlob(_ sha:String) -> Data? {
            guard GoldProjectMirror.valid(sha) else { return nil }
            let url = directory.appendingPathComponent("b-"+sha)
            guard let data = try? Data(contentsOf:url),data.count <= 2_000_000,
                  GoldProjectMirror.blobID(data) == sha else { return nil }
            return data
        }
        func storeBlob(_ data:Data,sha:String) throws {
            guard data.count <= 2_000_000,GoldProjectMirror.blobID(data) == sha else { throw Issue("SHA файла не совпал") }
            try put(data,"b-"+sha)
        }
        func readIndex(_ sha:String,docs:Bool) -> Snapshot? {
            guard GoldProjectMirror.valid(sha),
                  let data = try? Data(contentsOf:directory.appendingPathComponent(docs ? "docs" : "code")),
                  data.count <= limit,let result = try? JSONDecoder().decode(Snapshot.self,from:data),
                  result.complete,result.tree == sha,result.docs == docs else { return nil }
            return result
        }
    }
    struct Issue: Error {
        let message:String
        init(_ text:String) { message = text }
    }
    struct Part {
        let sha:String
        let prefix:String
        let recursive:Bool
    }
    // A truncated page contributes no rows. Enumerate direct children instead.
    static func consume(_ page:Page,part:Part,into snapshot:inout Snapshot) throws -> [Part] {
        guard page.sha == part.sha else { throw Issue("GitHub вернул другую версию дерева") }
        if page.truncated && part.recursive {
            return [Part(sha:part.sha,prefix:part.prefix,recursive:false)]
        }
        if page.truncated {
            snapshot.complete = false
            snapshot.omit(part.prefix+"…")
        }
        var pending:[Part] = []
        for entry in page.tree {
            if snapshot.docs && part.prefix.isEmpty && entry.path != "docs" { continue }
            let full = part.prefix+entry.path
            if !part.recursive && entry.type == "tree" && allowed(full) && valid(entry.sha) {
                pending.append(Part(sha:entry.sha,prefix:full+"/",recursive:true))
            }
            snapshot.insert(entry,prefix:part.prefix)
        }
        return pending
    }
    private let session:URLSession
    private let token:String
    private let disk:Disk
    private var snapshot:Snapshot
    private var parts:[Part]
    private var requests = 0
    private var stopped = false
    private let done:(Result<Snapshot,Issue>,String)->Void
    init(tree:String,docs:Bool,token:String,disk:Disk,session:URLSession,done:@escaping (Result<Snapshot,Issue>,String)->Void) {
        self.token = token
        self.disk = disk
        self.session = session
        self.done = done
        snapshot = Snapshot(tree:tree,docs:docs)
        parts = [Part(sha:tree,prefix:"",recursive:!docs)]
    }
    func start() {
        Self.io.async { [self] in
            if let cached = disk.readIndex(snapshot.tree,docs:snapshot.docs) {
                finish(.success(cached),"с диска")
            } else { step() }
        }
    }
    func cancel() {
        session.invalidateAndCancel()
        Self.io.async { [self] in stopped = true }
    }
    private func finish(_ result:Result<Snapshot,Issue>,_ label:String = "") {
        guard !stopped else { return }
        stopped = true
        session.finishTasksAndInvalidate()
        DispatchQueue.main.async { [self] in done(result,label) }
    }
    private func step() {
        guard !stopped else { return }
        if requests >= 80 && !parts.isEmpty {
            snapshot.complete = false
            snapshot.omit("лимит обхода, осталось каталогов "+String(parts.count))
            parts.removeAll()
        }
        guard let part = parts.popLast() else {
            guard !snapshot.entries.isEmpty else { finish(.failure(Issue("Пустая карта проекта"))); return }
            var label = "обновлено"
            if snapshot.complete {
                do { try disk.put(JSONEncoder().encode(snapshot),snapshot.docs ? "docs" : "code") }
                catch { label = "только в памяти" }
            } else { label = "частично" }
            finish(.success(snapshot),label)
            return
        }
        guard Self.valid(part.sha),let url = URL(string:"https://api.github.com/repos/sviridovski/Telegram-iOS/git/trees/"+part.sha+(part.recursive ? "?recursive=1" : "")) else {
            finish(.failure(Issue("Ошибка SHA дерева"))); return
        }
        var req = URLRequest(url:url,cachePolicy:.reloadIgnoringLocalCacheData,timeoutInterval:60)
        req.setValue("Bearer "+token,forHTTPHeaderField:"Authorization")
        req.setValue("Goldgram-Developer",forHTTPHeaderField:"User-Agent")
        requests += 1
        session.dataTask(with:req) { [self] data,response,error in
            let status = (response as? HTTPURLResponse)?.statusCode ?? 0
            Self.io.async { [self] in
                guard !stopped else { return }
                guard error == nil,status == 200,let data else {
                    finish(.failure(Issue("Карта недоступна · GitHub "+String(status)+". Повторите при доступной сети."))); return
                }
                do {
                    if data.count > 16_000_000 && part.recursive {
                        parts.append(Part(sha:part.sha,prefix:part.prefix,recursive:false))
                    } else {
                        guard data.count <= 16_000_000 else { throw Issue("Слишком большой каталог") }
                        let page = try JSONDecoder().decode(Page.self,from:data)
                        let children = try Self.consume(page,part:part,into:&snapshot)
                        parts.append(contentsOf:children.reversed())
                    }
                    step()
                } catch {
                    finish(.failure(Issue("Ошибка чтения карты. Старая версия не используется.")))
                }
            }
        }.resume()
    }
}
