"""M16e: actual row resolver parity, bounded media lifecycle model and integration guards."""
from pathlib import Path
import tempfile
import subprocess

root = Path(__file__).resolve().parents[2]
backend = (root / "submodules/TelegramUI/Components/Chat/ChatHistoryListViewBackend/Sources/CoreListChatHistoryBackend.swift").read_text()
author = (root / "submodules/ChatListUI/Sources/GoldgramAuthorSearch.swift").read_text()
def extract(marker):
    return backend.split("// BEGIN " + marker + "\n", 1)[1].split("// END " + marker, 1)[0]
fixture = """
struct Row: Equatable { let id: Int; let value: Int }
func verify(_ ids: [Int], useIndex: Bool) {
    var a = ids.map { Row(id: $0, value: 0) }
    var b = a
    var stale = 0
    var map: [Int:Int]?
    let requests = (0..<max(1, ids.count * 2)).map { i in (i % 3 == 0 ? -1 : (i % max(1, ids.count)), (i * 13 + 7) % max(1, ids.count + 3)) }
    for (n, request) in requests.enumerated() {
        let (index, id) = request
        let old = goldgramResolveRow(rows: a, index: index, id: id, stableId: { $0.id })
        let new = goldgramResolveRow(rows: b, index: index, id: id, stableId: { $0.id }, useIndex: useIndex, staleLookups: &stale, firstIndices: &map)
        precondition(old == new)
        if let old { a[old] = Row(id: id, value: n) }
        if let new { b[new] = Row(id: id, value: n) }
        precondition(a == b)
    }
    if !useIndex || ids.count < 32 { precondition(map == nil) }
}
for count in 0...128 {
    let ids = Array(0..<count)
    for useIndex in [false,true] {
        verify(ids, useIndex: useIndex)
        verify(Array(ids.reversed()), useIndex: useIndex)
        verify(ids.map { $0 % 11 }, useIndex: useIndex)
    }
}
let ids = Array(0..<128)
var reads = 0, stale = 0
var map: [Int:Int]?
for id in ids { precondition(goldgramResolveRow(rows: ids, index: id, id: id, stableId: { reads += 1; return $0 }, useIndex: true, staleLookups: &stale, firstIndices: &map) == id) }
precondition(reads == 128 && map == nil && stale == 0)
reads = 0
for id in ids.reversed() { precondition(goldgramResolveRow(rows: ids, index: -1, id: id, stableId: { reads += 1; return $0 }, useIndex: true, staleLookups: &stale, firstIndices: &map) == id) }
precondition(reads == 256 && map?.count == 128)
print("M16e row resolver PASS: 774 sequences, duplicate/stale/removed parity, 128 aligned reads and 256 stale reads")
// Model only: no UIKit or clocks here.
var generation = 0
var expiryRevision: UInt64 = 0
var rebuilds = 0
func schedule() -> () -> Void {
    expiryRevision &+= 1
    let token = generation, revision = expiryRevision
    return { if generation == token && expiryRevision == revision { rebuilds += 1 } }
}
for _ in 0..<100 {
    let stale = schedule(); let current = schedule(); stale(); current()
    let cleared = schedule(); generation += 1; expiryRevision &+= 1; cleared()
}
precondition(rebuilds == 100)
for n in 0...100 {
    let found = Dictionary(uniqueKeysWithValues: (0..<n).map { ($0, $0 % 3 == 0 ? Optional($0) : nil) })
    precondition(found.values.compactMap { $0 }.min() == found.values.lazy.compactMap { $0 }.min())
    precondition(Set(found.values.filter { $0 != nil }.compactMap { $0 }) == Set(found.values.lazy.filter { $0 != nil }.compactMap { $0 }))
}
print("M16e media model PASS: 100 stale/clear cycles and 101 min/set comparisons")
"""
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "main.swift"
    path.write_text(extract("GOLDGRAM_STABLE_ROW_RESOLVER") + "\n" + extract("GOLDGRAM_BATCH_ROW_RESOLVER") + "\n" + fixture)
    exe = Path(tmp) / "fixture"
    subprocess.run(["swiftc", "-O", "-swift-version", "5", "-warnings-as-errors", str(path), "-o", str(exe)], check=True)
    subprocess.run([str(exe)], check=True)
assert "useIndex: self.rotated, staleLookups: &staleLookups, firstIndices: &firstIndices" in backend
assert backend.index("for insert in insertIndicesAndItems.sorted") < backend.index("var firstIndices: [UInt64: Int]?") < backend.index("for update in updateIndicesAndItems")
assert "updated[index] = CoreListEntryItem(stableId: update.stableId" in backend
assert "if other.stableVersion != self.stableVersion" in backend
assert "goldgramForEachNeighborPair(count: updated.count" in backend
assert "goldgramEnergyCoreListTransaction(inserts: insertIndicesAndItems.count, updates: updateIndicesAndItems.count, deletes: deleteIndices.count)" in backend
assert "expiryRevision &+= 1; expiryWork?.cancel(); expiryWork = nil" in author
assert "guard let self, self.generation == token, self.expiryRevision == revision else { return }" in author
assert "found.values.lazy.compactMap({ GoldgramMediaEntry.liveExpiry($0.message) }).min()" in author
assert "found = found.filter { !$0.value.nativeOnly || GoldgramMediaEntry.liveExpiry($0.value.message) != nil }" in author
assert "DispatchQueue.main.asyncAfter(deadline: .now() + max(0.1, Double(expiry) - Date().timeIntervalSince1970), execute: work)" in author
assert "collection.reloadData(); updateStatus(); watchTimedRows()" in author
assert "let ids = Set(found.values.lazy.filter { $0.nativeOnly }.map { $0.message.id })" in author
assert "if self.messages.count != previousCount {\n                self.messages.sort" in author
assert "if self.handingOff { self.needsReload = true }" in author
print("M16e source guards PASS")
