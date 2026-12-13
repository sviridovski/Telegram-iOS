"""Exercise actual production shadow and stale-row resolver on portable fixtures."""
from pathlib import Path
import tempfile
import subprocess

root = Path(__file__).resolve().parents[2]
node = (root / "submodules/TelegramUI/Sources/ChatHistoryListNode.swift").read_text()
backend = (root / "submodules/TelegramUI/Components/Chat/ChatHistoryListViewBackend/Sources/CoreListChatHistoryBackend.swift").read_text()
def extract(source, marker):
    return source.split("// BEGIN " + marker + "\n", 1)[1].split("// END " + marker, 1)[0].replace("private func", "func", 1)
fixture = """
struct Row: Equatable { let id: Int; let value: Int }
func rows(_ ids: [Int]) -> [Row] { ids.map { Row(id: $0, value: 0) } }
func shadow(_ a: [Row], _ b: [Row]) -> (examined: Int, candidates: Int)? {
    goldgramHistoryShadow(previous: a, current: b, stableId: { $0.id })
}
let a = rows([1, 2, 3, 4, 5])
precondition(shadow(a, a)!.candidates == 5)
for i in a.indices {
    var b = a
    b[i] = Row(id: b[i].id, value: 1)
    let protected = (i == 0 || i == a.count - 1) ? 2 : 3
    precondition(shadow(a, b)!.candidates == a.count - protected)
}
precondition(shadow(a, rows([1, 3, 2, 4, 5])) == nil)
precondition(shadow(a, rows([1, 2, 3, 4])) == nil)
precondition(shadow(rows([1, 1]), rows([1, 1])) == nil)
precondition(shadow([], []) == nil)
precondition(shadow(rows(Array(0..<129)), rows(Array(0..<129))) == nil)
for size in 1...128 {
    let list = rows(Array(0..<size))
    precondition(shadow(list, list)!.examined == size)
    precondition(shadow(list, list)!.candidates == size)
    for i in list.indices {
        let shifted = rows([-1]) + list
        precondition(goldgramResolveRow(rows: list, index: i, id: i, stableId: { $0.id }) == i)
        precondition(goldgramResolveRow(rows: shifted, index: i, id: i, stableId: { $0.id }) == i + 1)
        precondition(goldgramResolveRow(rows: list, index: -1, id: i, stableId: { $0.id }) == i)
        precondition(goldgramResolveRow(rows: list, index: size, id: -1, stableId: { $0.id }) == nil)
    }
}
var poll = rows([100, 1, 2, 3, 4])
let i = goldgramResolveRow(rows: poll, index: 0, id: 1, stableId: { $0.id })!
poll[i] = Row(id: 1, value: 42)
precondition(i == 1 && poll[0].id == 100 && poll[0].value == 0 && poll[1].value == 42)
poll.remove(at: 1)
precondition(goldgramResolveRow(rows: poll, index: 1, id: 1, stableId: { $0.id }) == nil)
print("EN11b shadow and stale-row resolver PASS")
"""
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "main.swift"
    path.write_text(extract(node, "GOLDGRAM_HISTORY_SHADOW_MODEL") + "\n" + extract(backend, "GOLDGRAM_STABLE_ROW_RESOLVER") + "\n" + fixture)
    exe = Path(tmp) / "shadow"
    subprocess.run(["swiftc", "-O", "-swift-version", "5", "-warnings-as-errors", str(path), "-o", str(exe)], check=True)
    subprocess.run([str(exe)], check=True)
assert "allUpdated: !isSavedMusic || forceUpdateAll" in node
assert "if shadowGeneration != 0" in node
assert "GGEnergyUIProbe.recordHistoryShadow(generation: shadowGeneration" in node
assert node.count("if let historyView = self.listedHistoryView") == 2
assert "self.listView.opaqueTransactionState as? ChatHistoryTransactionOpaqueState" in node
assert "guard let index = goldgramResolveRow(rows: updated" in backend
assert "resolvedResize = (index, anchor)" in backend
assert "keepingEdge(of: resize.index, anchor: resize.anchor)" in backend
print("EN11b integration guards PASS")
