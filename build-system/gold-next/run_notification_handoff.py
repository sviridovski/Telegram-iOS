#!/usr/bin/env python3
"""Exercise production notification consent + handoff with an encoded cache fake."""
from pathlib import Path
import subprocess,tempfile
root=Path(__file__).resolve().parents[2]
s=(root/'submodules/TelegramCore/Sources/State/GoldgramNativeHistory.swift').read_text()
def extract(start):
 a=s.index(start); b=s.index('{',a); depth=1; end=b+1
 while depth:
  depth+=(s[end]=='{')-(s[end]=='}');end+=1
 return s[a:end]
source=r'''
import Foundation
struct RawId { let value: Int64; func _internalGetInt64Value() -> Int64 { value } }
struct PeerId { let value: Int64; var id: RawId { RawId(value: value) }; func toInt64() -> Int64 { value } }
struct ValueBoxKey: Hashable { let length: Int }
struct ItemCacheEntryId: Hashable { let collectionId: Int; let key: ValueBoxKey }
struct CodableEntry {
 let data: Data
 init?<T: Encodable>(_ value: T) { guard let data = try? JSONEncoder().encode(value) else { return nil }; self.data=data }
 func get<T: Decodable>(_ type: T.Type) -> T? { try? JSONDecoder().decode(type,from:data) }
}
final class Transaction {
 var cache: [ItemCacheEntryId: CodableEntry] = [:]
 var goldgramEnergyEnabled = false
 var energyCounts: [GGEnergyMetric: UInt64] = [:]
 func goldgramEnergyCount(_ metric: GGEnergyMetric, units: UInt64 = 1) {
  guard goldgramEnergyEnabled else { return }
  energyCounts[metric, default: 0] += units
 }
 func retrieveItemCacheEntry(id: ItemCacheEntryId) -> CodableEntry? { cache[id] }
 func putItemCacheEntry(id: ItemCacheEntryId, entry: CodableEntry) { cache[id]=entry }
}
var host = false
var consent = false
typealias Writer = (UnsafePointer<CChar>?) -> Int32
func goldgramNativeWriter() -> Writer? { host ? { _ in 1 } : nil }
func goldgramNativeHistoryEnabled() -> Bool { consent }
func goldgramCaptureSince(_ account: PeerId) -> Int32 { 123 }
'''
for start in ['private struct GoldgramCaptureSettings:', 'private struct GoldgramPendingEvent:', 'private struct GoldgramPendingEvents:']:
 source+='\n'+extract(start)
for line in s.splitlines():
 if line.startswith('private let goldgramSettingsKey ') or line.startswith('private let goldgramPendingKey '): source+='\n'+line
source+='\n'+extract('func goldgramCaptureEnabled(')+'\n'+extract('private func goldgramWrite(')
source+=r'''
let a = PeerId(value: 1), b = PeerId(value: 2)
let db = Transaction()
precondition(!goldgramCaptureEnabled(accountPeerId: a, transaction: db), "extension defaults to OFF")
host=true; consent=true
precondition(goldgramCaptureEnabled(accountPeerId: a, transaction: db))
host=false; consent=false // extension standard defaults do not inherit host defaults
precondition(goldgramCaptureEnabled(accountPeerId: a, transaction: db))
precondition(!goldgramCaptureEnabled(accountPeerId: b, transaction: db), "account identity is checked")
for index in 0..<700 {
 precondition(goldgramWrite(["accountId":1,"eventKind":0,"text":String(repeating:"я",count:32),"messageId":index],transaction:db))
}
precondition(db.retrieveItemCacheEntry(id: goldgramPendingKey)!.get(GoldgramPendingEvents.self)!.items.count == 512, "entry-count cap")
for index in 0..<60 {
 precondition(goldgramWrite(["accountId":1,"eventKind":0,"text":String(repeating:"я",count:45000),"messageId":index+1000],transaction:db))
}
precondition(goldgramWrite(["accountId":1,"eventKind":2,"text":"Сохранённое удаление","messageId":42],transaction:db))
private let pending=db.retrieveItemCacheEntry(id: goldgramPendingKey)!.get(GoldgramPendingEvents.self)!
precondition(pending.items.count <= 512)
precondition(pending.items.reduce(0) { $0 + $1.data.count } <= 4 * 1024 * 1024)
precondition(pending.items.last?.kind == 2, "discard old observations before event bodies")
let replay = try! JSONSerialization.jsonObject(with: pending.items.last!.data) as! [String:Any]
precondition(replay["text"] as? String == "Сохранённое удаление")
host=true; consent=false
precondition(!goldgramCaptureEnabled(accountPeerId:a,transaction:db))
host=false
precondition(!goldgramCaptureEnabled(accountPeerId:a,transaction:db), "extension follows explicit OFF from host")
precondition(db.energyCounts.isEmpty, "disabled diagnostic does not record")
let observed = Transaction()
observed.goldgramEnergyEnabled = true
host = true
precondition(goldgramWrite(["eventKind": 0], transaction: observed))
precondition(observed.energyCounts[.event0] == 1 && observed.energyCounts[.writerAttempt] == 1 && observed.energyCounts[.writerAccepted] == 1)
host = false
precondition(goldgramWrite(["eventKind": 2], transaction: observed))
precondition(observed.energyCounts[.event2] == 1 && observed.energyCounts[.pending] == 1)
precondition(observed.energyCounts[.serializedBytes, default: 0] > 0)
print("Goldgram #91: production notification consent, account isolation, Codable handoff, bounded event retention and energy observations passed")
'''
energy_root = root / 'submodules/Postbox/Sources'
energy_core = energy_root / 'GoldgramEnergyMonitorCore.swift'
with tempfile.TemporaryDirectory(prefix='goldgram-push-') as tmp:
 p=Path(tmp);(p/'main.swift').write_text(source)
 subprocess.run(['swiftc',str(energy_core),str(p/'main.swift'),'-o',str(p/'test')],check=True)
 subprocess.run([str(p/'test')],check=True)

# #128: production source, not the fixture stored in 'source' above.
nse_swift = (root/'Telegram/NotificationService/Sources/NotificationService.swift').read_text()
assert 'extensionEarlyPostboxFound' in nse_swift
assert 'extensionEarlyPostboxMissing' in nse_swift
assert nse_swift.index('extensionEarlyPostboxFound') < nse_swift.index('goldgramCaptureNotificationOriginal(')
assert 'transaction.getMessage(messageId)' in nse_swift
assert 'if !early.containsSecretMedia' in nse_swift
print("Goldgram #128: production early Postbox NSE original before RPC OK")


# Notification Extension Fix 1.0: symbolicated initial BEGIN failure. Exercise
# the actual production method with two real SQLite connections, without touching
# app data. The checkTransactionResult double records the pre-existing strict path.
box = (root / 'submodules/Postbox/Sources/SqliteValueBox.swift').read_text()
postbox = (root / 'submodules/Postbox/Sources/Postbox.swift').read_text()
account = (root / 'submodules/TelegramCore/Sources/Account/Account.swift').read_text()
begin = box[box.index("    private func beginInternal(database:"):box.index("    private func commitInternal(database:")].rstrip()
energy_execute = box[box.index("    private func energyExecute("):box.index("    public func beginStats()")].rstrip()
transient = box[box.index("func isTransientSqliteResultCode("):box.index("/// Whether a failed `sqlite3_open_v2`")].rstrip()
assert box.count("self.beginInternal(database: database)") == 1
assert box.index("guard self.beginInternal(database: database) else {") < box.index("let result = self.getUserVersion(database)")
assert "return nil\n        }\n\n        postboxLog(\"Did begin transaction\")" in box
assert "private func checkTransactionResult(" in box and "preconditionFailure(\"SqliteValueBox:" in box
assert 'setValueBoxStrictErrorHandling(true)' in nse_swift
assert 'subscriber.putNext(.error)' in postbox
standalone = account.split("public func standaloneStateManager(", 1)[1]
open_call = standalone.split("let postbox = openPostbox(", 1)[1].split("Logger.shared.log", 1)[0]
for guard in ('isMainProcess: false', 'isTemporary: false', 'isReadOnly: false', 'removeDatabaseOnError: false'):
 assert guard in open_call
assert 'case .error:' in standalone and 'return .single(nil)' in standalone
assert 'guard let stateManager = stateManager else {' in nse_swift
source = r'''
import Foundation
import SQLite3
var valueBoxStrictErrorHandling = true
var failures = 0
var successfulChecks = 0
var recoveryLogs = 0
func postboxLog(_ message: String) { recoveryLogs += 1 }
func checkTransactionResult(_ resultCode: Bool, database: Database, operation: String) {
    if resultCode { successfulChecks += 1 } else { failures += 1 }
}
final class Queue {
    func isCurrent() -> Bool { true }
    func async(_ action: @escaping () -> Void) { action() }
}
final class Database {
    var handle: OpaquePointer?
    init(_ path: String) { precondition(sqlite3_open(path, &handle) == SQLITE_OK); sqlite3_busy_timeout(handle, 0) }
    deinit { precondition(sqlite3_close(handle) == SQLITE_OK) }
    func execute(_ sql: String) -> Bool { sqlite3_exec(handle, sql, nil, nil, nil) == SQLITE_OK }
    func count() -> Int32 {
        var statement: OpaquePointer?
        precondition(sqlite3_prepare_v2(handle, "SELECT count(*) FROM entries", -1, &statement, nil) == SQLITE_OK)
        defer { sqlite3_finalize(statement) }
        precondition(sqlite3_step(statement) == SQLITE_ROW)
        return sqlite3_column_int(statement, 0)
    }
}
''' + transient + r'''
final class Box {
    let queue = Queue()
    private var goldgramEnergySQLiteOwner: AnyObject?
    let isReadOnly: Bool
    let isTemporary: Bool
    let removeDatabaseOnError: Bool
    init(readOnly: Bool = false, temporary: Bool = false, owner: Bool = false) {
        isReadOnly = readOnly; isTemporary = temporary; removeDatabaseOnError = owner
    }
    func attempt(_ database: Database) -> Bool { beginInternal(database: database) }
''' + energy_execute + '\n' + begin + r'''
}
let path = CommandLine.arguments[1]
let first = Database(path), second = Database(path)
precondition(first.execute("PRAGMA journal_mode=WAL"))
precondition(first.execute("CREATE TABLE entries (id INTEGER PRIMARY KEY)"))
precondition(first.execute("BEGIN IMMEDIATE"))
precondition(first.execute("INSERT INTO entries VALUES (1)"))
let extensionBox = Box()
precondition(!extensionBox.attempt(second))
precondition(sqlite3_get_autocommit(second.handle) != 0 && failures == 0 && recoveryLogs == 1)
precondition(sqlite3_errcode(second.handle) == SQLITE_BUSY)
precondition(second.count() == 0)
// Other callers retain their original checkTransactionResult path.
precondition(Box(temporary: true).attempt(second) && failures == 1)
precondition(Box(owner: true).attempt(second) && failures == 2)
valueBoxStrictErrorHandling = false
precondition(extensionBox.attempt(second) && failures == 3)
valueBoxStrictErrorHandling = true
precondition(first.execute("COMMIT"))
precondition(extensionBox.attempt(second) && successfulChecks == 1)
precondition(sqlite3_get_autocommit(second.handle) == 0 && second.count() == 1)
// Nested BEGIN is not transient and must keep strict handling.
precondition(extensionBox.attempt(second) && failures == 4 && recoveryLogs == 1)
precondition(second.execute("ROLLBACK"))
precondition(Box(readOnly: true).attempt(second) && successfulChecks == 2)
precondition(second.execute("COMMIT") && first.count() == 1)
precondition(isTransientSqliteResultCode(SQLITE_BUSY | (1 << 8)))
precondition(!isTransientSqliteResultCode(SQLITE_CORRUPT))
print("Notification Postbox open: real WAL lock, no transaction on abort, prior strict paths, reopen and data integrity passed")
'''
with tempfile.TemporaryDirectory(prefix='goldgram-notification-open-') as tmp:
 p=Path(tmp); (p/'main.swift').write_text(source)
 subprocess.run(['swiftc',str(energy_core),
                 str(energy_root / 'GoldgramEnergyRuntime.swift'),
                 str(energy_root / 'GoldgramEnergySQLiteProbe.swift'),
                 str(p/'main.swift'),'-lsqlite3','-o',str(p/'test')],check=True)
 subprocess.run([str(p/'test'),str(p/'fixture.sqlite')],check=True)
