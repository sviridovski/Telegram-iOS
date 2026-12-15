"""EN11c: verify the actual rolling neighbor preparation against the old adjacency loop."""
from pathlib import Path
import tempfile
import subprocess

root = Path(__file__).resolve().parents[2]
src = (root / "submodules/TelegramUI/Components/Chat/ChatHistoryListViewBackend/Sources/CoreListChatHistoryBackend.swift").read_text()
model = src.split("// BEGIN GOLDGRAM_NEIGHBOR_PREPARATION\n", 1)[1].split("// END GOLDGRAM_NEIGHBOR_PREPARATION", 1)[0]
fixture = """
private struct Descriptor: Equatable {
    let value: Int
    let tag: Int
}
private struct Pair: Equatable {
    let previous: Descriptor?
    let next: Descriptor?
}
private func verify(_ rows: [Int]) {
    func descriptor(_ index: Int) -> Descriptor {
        return Descriptor(value: rows[index], tag: index % 7)
    }
    var reads = Array(repeating: 0, count: rows.count)
    var actual: [Pair] = []
    goldgramForEachNeighborPair(count: rows.count, descriptor: { index in
        reads[index] += 1
        return descriptor(index)
    }, apply: { index, previous, next in
        precondition(index == actual.count)
        actual.append(Pair(previous: previous, next: next))
    })
    let expected = rows.indices.map { index in
        Pair(previous: index == 0 ? nil : descriptor(index - 1), next: index == rows.count - 1 ? nil : descriptor(index + 1))
    }
    precondition(actual == expected)
    precondition(reads.allSatisfy { $0 == (rows.count > 1 ? 1 : 0) })
}
for count in 0 ... 512 {
    let rows = (0 ..< count).map { ($0 * 17 + count) % 31 }
    verify(rows)
    verify(Array(rows.reversed()))
    var edited = rows
    edited.insert(-7, at: count / 2)
    verify(edited)
    edited.remove(at: count / 2)
    if !edited.isEmpty { edited[0] = 123 }
    verify(edited)
}
print("EN11c neighbor preparation PASS: 2052 cases, parity and at most one descriptor read per row")
"""
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "main.swift"
    path.write_text(model + "\n" + fixture)
    exe = Path(tmp) / "neighbor"
    subprocess.run(["swiftc", "-O", "-swift-version", "5", "-warnings-as-errors", str(path), "-o", str(exe)], check=True)
    subprocess.run([str(exe)], check=True)

assert "if self.rotated {\n                goldgramForEachNeighborPair" in src
assert "updated[index].listItem.neighborDescriptor" in src
assert "updated[index].neighbors = ListViewItemNeighbors(previous: previous, next: next)" in src
assert "previous: index == 0 ? nil : updated[index - 1].listItem.neighborDescriptor" in src
assert "next: index == updated.count - 1 ? nil : updated[index + 1].listItem.neighborDescriptor" in src
assert src.index("for update in updateIndicesAndItems") < src.index("goldgramForEachNeighborPair(count: updated.count") < src.index("self.entries = updated")
assert "goldgramResolveRow(rows: updated" in src
assert "if other.neighbors != self.neighbors" in src
assert "if other.stableVersion != self.stableVersion" in src
print("EN11c neighbor preparation source guards PASS")
