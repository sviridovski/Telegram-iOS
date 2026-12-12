import Foundation
import SQLite3

@main struct EnergySQLiteFixture {
    static func main() throws {
        let directory = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: false)
        defer { try? FileManager.default.removeItem(at: directory) }
        let path = directory.appendingPathComponent("fixture.sqlite").path
        var first: OpaquePointer?, second: OpaquePointer?
        precondition(sqlite3_open(path, &first) == SQLITE_OK)
        defer { sqlite3_close(first) }
        precondition(sqlite3_open(path, &second) == SQLITE_OK)
        defer { sqlite3_close(second) }
        func sql(_ db: OpaquePointer?, _ command: String) -> Bool {
            sqlite3_exec(db, command, nil, nil, nil) == SQLITE_OK
        }
        precondition(sql(first, "PRAGMA journal_mode=WAL"))
        precondition(sql(first, "CREATE TABLE fixture (value INTEGER)"))
        var attempts: [GGEnergySQLiteOperation: Int] = [:]
        var failures: [GGEnergySQLiteOperation: Int] = [:]
        var locks = 0, executions = 0, finished = 0, errorReads = 0
        func measured(_ db: OpaquePointer?, _ command: String, _ operation: GGEnergySQLiteOperation) -> Bool {
            operation.measure(start: { kind in attempts[kind, default: 0] += 1; return kind },
                finish: { kind in precondition(kind == operation); finished += 1 },
                failed: { kind, locked in failures[kind, default: 0] += 1; if locked { locks += 1 } },
                execute: { executions += 1; return sql(db, command) },
                isLockContention: {
                    errorReads += 1
                    let code = sqlite3_extended_errcode(db) & 0xff
                    return code == SQLITE_BUSY || code == SQLITE_LOCKED
                })
        }
        precondition(measured(first, "BEGIN IMMEDIATE", .beginImmediate))
        precondition(sql(first, "INSERT INTO fixture VALUES (7)"))
        precondition(!measured(second, "BEGIN IMMEDIATE", .beginImmediate))
        precondition(sqlite3_get_autocommit(second) != 0)
        precondition(measured(first, "COMMIT", .commit))
        precondition(measured(second, "BEGIN DEFERRED", .beginDeferred))
        precondition(measured(second, "COMMIT", .commit))
        precondition(!measured(second, "COMMIT", .commit))
        precondition(measured(first, "PRAGMA wal_checkpoint(PASSIVE)", .checkpointPassive))
        var statement: OpaquePointer?
        precondition(sqlite3_prepare_v2(second, "SELECT value FROM fixture", -1, &statement, nil) == SQLITE_OK)
        defer { sqlite3_finalize(statement) }
        precondition(sqlite3_step(statement) == SQLITE_ROW && sqlite3_column_int(statement, 0) == 7)
        precondition(sqlite3_step(statement) == SQLITE_DONE)
        precondition(attempts == [.beginImmediate: 2, .beginDeferred: 1, .commit: 3, .checkpointPassive: 1])
        precondition(failures == [.beginImmediate: 1, .commit: 1])
        precondition(executions == 7 && finished == 7 && locks == 1 && errorReads == 2)
        print("SQLite boundary fixture PASS: actual WAL database, commit, contention, failure, exactly-once execution, persisted row")
    }
}
