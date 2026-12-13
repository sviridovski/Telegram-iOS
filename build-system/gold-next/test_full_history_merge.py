"""Test the exact production fast path against both unchanged MergeLists implementations."""
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[2]
source = (root / "submodules/TelegramUI/Sources/PreparedChatHistoryViewTransition.swift").read_text()
model = source.split("// BEGIN GOLDGRAM_FULL_HISTORY_MERGE\n", 1)[1].split("// END GOLDGRAM_FULL_HISTORY_MERGE", 1)[0].replace("private func", "func", 1)
fixture = """
struct Entry: Identifiable, Comparable {
    let stableId: Int
    let order: Int
    let content: Int
    static func < (lhs: Entry, rhs: Entry) -> Bool { lhs.order < rhs.order }
}
func make(_ ids: [Int], version: Int = 0) -> [Entry] {
    ids.map { Entry(stableId: $0, order: $0, content: $0 % 3 + version) }
}
func fast(_ a: [Entry], _ b: [Entry], _ full: Bool = true) -> [(Int, Entry, Int)]? {
    goldgramFullHistoryUpdates(previous: a, current: b, allUpdated: full, stableId: { $0.stableId })
}
var cases = 0
func compare(_ a: [Entry], _ b: [Entry], reverse: Bool) {
    guard let actual = fast(a, b) else { preconditionFailure("expected fast path") }
    let old = reverse ? mergeListsStableWithUpdatesReversed(leftList: a, rightList: b, allUpdated: true) : mergeListsStableWithUpdates(leftList: a, rightList: b, allUpdated: true)
    precondition(old.0.isEmpty && old.1.isEmpty)
    precondition(actual.count == old.2.count)
    for (x, y) in zip(actual, old.2) {
        precondition(x.0 == y.0 && x.1 == y.1 && x.2 == y.2)
    }
    cases += 1
}
var state: UInt64 = 1234567
func random() -> UInt64 { state = state &* 6364136223846793005 &+ 1; return state >> 32 }
for reverse in [false, true] {
    for size in [0, 1, 2, 8, 32, 128, 512] {
        let ids = reverse ? Array((0..<size).reversed()) : Array(0..<size)
        let a = make(ids)
        compare(a, a, reverse: reverse)
        compare(a, make(ids, version: 1), reverse: reverse)
        for _ in 0..<30 {
            let b = a.map { Entry(stableId: $0.stableId, order: $0.order, content: Int(random() % 9)) }
            compare(a, b, reverse: reverse)
        }
    }
}
let base = make([1, 2, 3])
precondition(fast(base, base, false) == nil)
precondition(fast(base, make([1, 2, 3, 4])) == nil)
precondition(fast(base, make([1, 3])) == nil)
precondition(fast(base, make([1, 4, 3])) == nil)
precondition(fast(base, make([2, 1, 3])) == nil)
precondition(fast(make([1, 1]), make([1, 1])) == nil)
precondition(fast(make(Array(0..<513)), make(Array(0..<513))) == nil)
// A poll edit combined with insertion/removal/reorder is NEVER fast-pathed.
let poll = Entry(stableId: 2, order: 2, content: 99)
let inserted = [Entry(stableId: 0, order: 0, content: 0), base[0], poll, base[2]]
precondition(fast(base, inserted) == nil)
precondition(fast(base, [base[0], base[2]]) == nil)
let changed = [base[0], poll, base[2]]
compare(base, changed, reverse: false)
precondition(fast(base, changed)!.map { $0.1.content } == changed.map { $0.content })
// Shadow comparison only: ordinary equality-based merge would omit equal rows,
// but that is NOT a proof of UI equivalence (layout/opaque/adjacency dependencies).
let shadow = mergeListsStableWithUpdates(leftList: base, rightList: changed, allUpdated: false)
precondition(shadow.2.count == 1 && fast(base, changed)!.count == 3)
struct NonReflexive: Equatable {
    let id: Int
    static func == (lhs: Self, rhs: Self) -> Bool { false }
}
let bad = [NonReflexive(id: 1)]
precondition(goldgramFullHistoryUpdates(previous: bad, current: bad, allUpdated: true, stableId: { $0.id }) == nil)
print("EN11a full-update merge parity: \\(cases) cases PASS; structural fallback and shadow-only comparison PASS")
"""
with tempfile.TemporaryDirectory() as tmp:
    main = Path(tmp) / "main.swift"
    main.write_text(model + "\n" + fixture)
    exe = Path(tmp) / "merge"
    merge = root / "submodules/MergeLists/Sources"
    subprocess.run(["swiftc", "-O", "-swift-version", "5", "-warnings-as-errors",
                    str(merge / "Identifiable.swift"), str(merge / "MergeLists.swift"),
                    str(main), "-o", str(exe)], check=True)
    subprocess.run([str(exe)], check=True)
assert "let allUpdated = allUpdated || (fromView?.associatedData != toView.associatedData)" in source
assert "mergeResult = ([], [], updates)" in source
assert "mergeListsStableWithUpdatesReversed(leftList: fromView?.filteredEntries" in source
assert "mergeListsStableWithUpdates(leftList: fromView?.filteredEntries" in source
assert "messageTransitionNode.hasOngoingTransitions" in source
print("EN11a integration guards PASS")
