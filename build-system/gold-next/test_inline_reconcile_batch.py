#!/usr/bin/env python3
"""EN08a: compile the actual batcher and queue methods from TelegramCore."""
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[2]
source = (root / "submodules/TelegramCore/Sources/State/GoldgramNativeHistory.swift").read_text()

def extract(label):
    start = "// BEGIN Goldgram inline reconcile " + label + " fixture"
    end = "// END Goldgram inline reconcile " + label + " fixture"
    assert source.count(start) == source.count(end) == 1
    return source.split(start, 1)[1].split(end, 1)[0]

# Actual purge barriers must precede the old operations; the original direct
# reconciliation loop and provenance/capture guard remain in the source.
assert source.count("flushPendingReconciles()\n                purgePage(account, Array(ids), category: category)") == 1
assert source.count("if journalPurge {\n                    flushPendingReconciles()") == 1
assert source.count("private static func submitReconcile(_ account: Account, _ ids: Set<MessageId>)") == 1
direct = source.split("private static func submitReconcile(", 1)[1].split("private static func messageId(", 1)[0]
assert "guard goldgramNativeHistoryEnabled() else { return }" in direct
assert "for id in ids {" in direct and "goldgramApplyVerifiedInlineHistory(" in direct

fixture = r'''
private final class FixtureOwner {
    let logicalAccount: Int
    init(_ logicalAccount: Int) { self.logicalAccount = logicalAccount }
}

private func runBatchFixture() {
    typealias Batcher = GoldgramInlineReconcileBatcher<ObjectIdentifier, FixtureOwner, Int>
    let a = FixtureOwner(1), b = FixtureOwner(1), c = FixtureOwner(2)
    var queue = Batcher(maxOwners: 2, maxIDsPerOwner: 4)
    func key(_ owner: FixtureOwner) -> ObjectIdentifier { ObjectIdentifier(owner) }
    precondition(queue.enqueue(key: key(a), owner: a, ids: []).isEmpty && queue.isEmpty)
    for _ in 0..<50 {
        precondition(queue.enqueue(key: key(a), owner: a, ids: [1, 2]).isEmpty)
    }
    precondition(queue.enqueue(key: key(a), owner: a, ids: [2, 3]).isEmpty)
    var ready = queue.takeAll()
    precondition(ready.count == 1 && ready[0].owner === a && ready[0].ids == [1, 2, 3])
    precondition(queue.isEmpty && queue.takeAll().isEmpty)

    // Same logical account, different instances: no merging.
    precondition(queue.enqueue(key: key(a), owner: a, ids: [1]).isEmpty)
    precondition(queue.enqueue(key: key(b), owner: b, ids: [2]).isEmpty)
    ready = queue.enqueue(key: key(c), owner: c, ids: [3])
    precondition(ready.count == 2)
    precondition(ready.contains { $0.owner === a && $0.ids == [1] })
    precondition(ready.contains { $0.owner === b && $0.ids == [2] })
    ready = queue.takeAll()
    precondition(ready.count == 1 && ready[0].owner === c && ready[0].ids == [3])

    // Union cap flushes previous work and retains the new request.
    precondition(queue.enqueue(key: key(a), owner: a, ids: [1, 2, 3, 4]).isEmpty)
    ready = queue.enqueue(key: key(a), owner: a, ids: [4, 5])
    precondition(ready.count == 1 && ready[0].ids == [1, 2, 3, 4])
    ready = queue.enqueue(key: key(b), owner: b, ids: [5, 6, 7, 8, 9])
    precondition(ready.count == 2 && ready[0].owner === a && ready[0].ids == [4, 5])
    precondition(ready[1].owner === b && ready[1].ids == [5, 6, 7, 8, 9] && queue.isEmpty)

    // Purge barrier: flush before the purge; subsequent work is separate.
    precondition(queue.enqueue(key: key(a), owner: a, ids: [1, 2]).isEmpty)
    let beforePurge = queue.takeAll()
    precondition(queue.enqueue(key: key(a), owner: a, ids: [2, 3]).isEmpty)
    let afterPurge = queue.takeAll()
    precondition(beforePurge.count == 1 && beforePurge[0].ids == [1, 2])
    precondition(afterPurge.count == 1 && afterPurge[0].ids == [2, 3])

    // Deterministic varied sequence with overflow and turn/barrier drains.
    // Compare exact per-owner union for every interval: no work lost or moved
    // across a barrier, including requests larger than the coalescing cap.
    let owners = [a, b, c]
    var expected: [ObjectIdentifier: Set<Int>] = [:]
    var actual: [ObjectIdentifier: Set<Int>] = [:]
    func collect(_ batches: [Batcher.Batch]) {
        for batch in batches {
            actual[key(batch.owner), default: []].formUnion(batch.ids)
        }
    }
    for index in 0..<1000 {
        let owner = owners[index % owners.count]
        let ids = Set((0..<(index % 8)).map { (index * 7 + $0 * 3) % 31 })
        if !ids.isEmpty { expected[key(owner), default: []].formUnion(ids) }
        collect(queue.enqueue(key: key(owner), owner: owner, ids: ids))
        if index % 17 == 16 || index == 999 {
            collect(queue.takeAll())
            precondition(actual == expected && queue.isEmpty)
            expected.removeAll(); actual.removeAll()
        }
    }
    print("EN08a inline reconcile batch: 50 repeats, overlap, account isolation, overflow, purge barrier, 1000 mixed requests PASS")
}
runBatchFixture()

private typealias Account = FixtureOwner
private typealias MessageId = Int
private final class FixtureQueue {
    private var tasks: [() -> Void] = []
    var count: Int { tasks.count }
    func async(_ action: @escaping () -> Void) { tasks.append(action) }
    func runNext() { precondition(!tasks.isEmpty); tasks.removeFirst()() }
}
private enum FixtureReconciler {
    private static let queue = FixtureQueue()
    private static var submitted: [(Account, Set<MessageId>)] = []
    private static func submitReconcile(_ account: Account, _ ids: Set<MessageId>) {
        submitted.append((account, ids))
    }
'''
fixture_end = r'''
    static func test() {
        let a = Account(1), b = Account(1)
        reconcile(a, [])
        precondition(queue.count == 0 && submitted.isEmpty)
        for _ in 0..<50 { reconcile(a, [1, 2]) }
        reconcile(a, [2, 3])
        reconcile(b, [1])
        precondition(queue.count == 1 && submitted.isEmpty)
        queue.runNext()
        precondition(queue.count == 0 && submitted.count == 2)
        precondition(submitted.contains { $0.0 === a && $0.1 == [1, 2, 3] })
        precondition(submitted.contains { $0.0 === b && $0.1 == [1] })
        submitted.removeAll()
        // Flush before purge, while an already scheduled drain is pending.
        reconcile(a, [4, 5])
        precondition(queue.count == 1)
        flushPendingReconciles()
        precondition(submitted.count == 1 && submitted[0].1 == [4, 5])
        reconcile(a, [5, 6])
        precondition(queue.count == 1)
        queue.runNext()
        precondition(submitted.count == 2 && submitted[1].1 == [5, 6] && queue.count == 0)
        submitted.removeAll()
        // Oversized input is immediately submitted without a new delay.
        reconcile(a, Set(0...512))
        precondition(queue.count == 0 && submitted.count == 1 && submitted[0].1.count == 513)
        submitted.removeAll()
        // Overflow of a union: earlier request delivered first, next at drain.
        reconcile(a, Set(0..<512))
        reconcile(a, [512])
        precondition(queue.count == 1 && submitted.count == 1 && submitted[0].1 == Set(0..<512))
        queue.runNext()
        precondition(queue.count == 0 && submitted.count == 2 && submitted[1].1 == [512])
        print("EN08a actual queue methods: single scheduled drain, same-account instances, purge barrier, oversized/overflow PASS")
    }
}
FixtureReconciler.test()
'''
with tempfile.TemporaryDirectory(prefix="gg-inline-reconcile-") as tmp:
    swift = Path(tmp) / "main.swift"
    binary = Path(tmp) / "fixture"
    swift.write_text(extract("batch") + fixture + extract("queue") + fixture_end)
    subprocess.run(["swiftc", "-O", "-swift-version", "5", "-warnings-as-errors", str(swift), "-o", str(binary)], check=True)
    subprocess.run([str(binary)], check=True)
