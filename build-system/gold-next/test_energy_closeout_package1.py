"""M17b: extracted Swift arrival eligibility/identity and large search sort parity."""
from pathlib import Path
import tempfile
import subprocess

root = Path(__file__).resolve().parents[2]
backend = (root / "submodules/TelegramUI/Components/Chat/ChatHistoryListViewBackend/Sources/CoreListChatHistoryBackend.swift").read_text()
author = (root / "submodules/ChatListUI/Sources/GoldgramAuthorSearch.swift").read_text()
def extract(source, marker):
    return source.split("// BEGIN " + marker + "\n", 1)[1].split("// END " + marker, 1)[0]
fixture = r"""
struct Insert: Equatable { let index: Int; let id: Int }
func sequences(_ limit: Int) -> [[Int]] {
    var all: [[Int]] = [[]]; var last: [[Int]] = [[]]
    for _ in 0..<limit { last = last.flatMap { prefix in (-1...4).map { prefix + [$0] } }; all += last }
    return all
}
func oldArrival(_ d: [Int], _ i: [Insert], _ previous: Int, _ current: Int, _ local: Bool) -> [Int]? {
    guard !i.isEmpty, d.count <= previous, d.sorted() == Array((previous-d.count)..<previous), !local, i.count < current, i.map({$0.index}).sorted() == Array(0..<i.count) else { return nil }
    return i.reversed().map{$0.id}
}
func newArrival(_ d: [Int], _ i: [Insert], _ previous: Int, _ current: Int, _ local: Bool) -> [Int]? {
    guard !local, i.count < current, goldgramArrivalIndicesMatch(deletedDescending: d.sorted(by: >), insertedAscending: i.sorted(by: {$0.index < $1.index}), previousCount: previous, index: {$0.index}) else { return nil }
    return i.reversed().map{$0.id}
}
var arrivals = 0
let seq = sequences(3)
for d in seq { for ix in seq {
    let ins = ix.enumerated().map { Insert(index:$0.element,id:$0.offset) }
    for previous in 0...5 { for current in 0...5 { for local in [false,true] {
        precondition(oldArrival(d,ins,previous,current,local) == newArrival(d,ins,previous,current,local)); arrivals += 1
    } } }
} }
struct Row: Equatable { let stamp: Int64; let peer: Int; let id: Int; let identity: Int }
func tie(_ a: Row,_ b: Row)->Bool { a.peer != b.peer ? a.peer < b.peer : a.id > b.id }
var sortCases = 0
var seed: UInt64 = 123456789
func rand(_ max: UInt64)->Int { seed = seed &* 6364136223846793005 &+ 1; return Int((seed >> 32) % max) }
for count in [0,1,2,31,127,128,129,256,1000,5000] { for _ in 0..<8 {
    let input = (0..<count).map { i in Row(stamp:Int64(rand(21)-10),peer:rand(7),id:rand(11),identity:i) }
    for oldest in [false,true] {
        var expected = input
        expected.sort { a,b in
            if a.stamp == 0 && b.stamp != 0 { return false }
            if b.stamp == 0 && a.stamp != 0 { return true }
            if a.stamp != b.stamp { return oldest ? a.stamp < b.stamp : a.stamp > b.stamp }
            return tie(a,b)
        }
        var actual = input; var reads = 0
        goldgramSortSearchRows(&actual, oldest: oldest, timestamp: { reads += 1; return $0.stamp }, tieBreak: tie)
        precondition(expected == actual)
        if count >= 128 { precondition(reads == count) }
        sortCases += 1
    }
} }
print("M17b arrival parity \(arrivals), search sort parity \(sortCases)")
"""
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "main.swift"
    path.write_text(extract(backend,"GOLDGRAM_ARRIVAL_INDICES") + "\n" + extract(author,"GOLDGRAM_SEARCH_SORT_KEYS") + "\n" + fixture)
    exe = Path(tmp) / "fixture"
    subprocess.run(["swiftc","-O","-swift-version","5","-warnings-as-errors",str(path),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
assert "let sortedDeleteIndices = deleteIndices.map { $0.index }.sorted(by: >)" in backend
assert "let sortedInsertItems = insertIndicesAndItems.sorted { $0.index < $1.index }" in backend
assert "for index in sortedDeleteIndices {" in backend
assert "for insert in sortedInsertItems {" in backend
assert "deletedDescending: sortedDeleteIndices," in backend
assert "insertedAscending: sortedInsertItems," in backend
assert "guard !options.contains(.RequestItemInsertionAnimations)" in backend
assert "guard insertIndicesAndItems.count < self.entries.count" in backend
assert "return Array(insertIndicesAndItems.reversed().map { AnyHashable($0.stableId) })" in backend
assert "let remote = remoteRows, local = localRows" in author
assert 'return (local[id]?["sentAt"] as? NSNumber)?.int64Value ?? 0' in author
assert "order = Array(Set(remoteRows.keys).union(localRows.keys))" in author
assert "if let semanticMatches { order = order.filter { semanticMatches.contains($0) } }" in author
assert "if ownMessagesMode { ownSelection.formIntersection(Set(order)); refreshOwnButtons() }" in author
assert "if handingOff { needsReload = true } else { tableView.reloadData() }" in author
print("M17b integration guards PASS")
