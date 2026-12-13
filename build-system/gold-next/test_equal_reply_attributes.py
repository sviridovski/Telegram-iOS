"""EN05a: compile exact helper and compare field parity with old allocation."""
from pathlib import Path
import tempfile
import subprocess
root = Path(__file__).resolve().parents[2]
src = (root / "submodules/TelegramCore/Sources/State/AccountViewTracker.swift").read_text()
start = src.index("// EN05a: reuse only")
end = src.index("\npublic enum CallListViewType", start)
helper = src[start:end]
stub = """
import Foundation
struct PeerId: Equatable { let id: Int }
struct MessageId { typealias Id = Int32 }
class ReplyThreadMessageAttribute {
    let count: Int32; let latestUsers: [PeerId]; let commentsPeerId: PeerId?; let maxMessageId: MessageId.Id?; let maxReadMessageId: MessageId.Id?
    init(count: Int32, latestUsers: [PeerId], commentsPeerId: PeerId?, maxMessageId: MessageId.Id?, maxReadMessageId: MessageId.Id?) { self.count = count; self.latestUsers = latestUsers; self.commentsPeerId = commentsPeerId; self.maxMessageId = maxMessageId; self.maxReadMessageId = maxReadMessageId }
}
"""
fixture = """
final class Derived: ReplyThreadMessageAttribute {}
let a = PeerId(id: 1), b = PeerId(id: 2)
let users: [[PeerId]] = [[], [a], [b], [a,b], [b,a], [a,a]]
let peers: [PeerId?] = [nil,a,b]
let ids: [Int32?] = [nil,0,1,7]
var checks = 0
let old = ReplyThreadMessageAttribute(count: 4, latestUsers: [a,b], commentsPeerId: a, maxMessageId: 7, maxReadMessageId: 1)
for count: Int32 in [0,4,5] { for u in users { for p in peers { for m in ids { for r in ids {
    let x = goldgramNormalizedReplyAttribute(old, count: count, latestUsers: u, commentsPeerId: p, maxMessageId: m, maxReadMessageId: r)
    let expected = GGEnergyReplyFields(count: old.count, latestUsers: old.latestUsers, commentsPeerId: old.commentsPeerId, maxMessageId: old.maxMessageId, maxReadMessageId: old.maxReadMessageId) != GGEnergyReplyFields(count: count, latestUsers: u, commentsPeerId: p, maxMessageId: m, maxReadMessageId: r)
    precondition(x.changed == expected && (x.attribute === old) == !expected)
    precondition(x.attribute.count == count && x.attribute.latestUsers == u && x.attribute.commentsPeerId == p && x.attribute.maxMessageId == m && x.attribute.maxReadMessageId == r)
    checks += 1
} } } } }
let d = Derived(count: 4, latestUsers: [a,b], commentsPeerId: a, maxMessageId: 7, maxReadMessageId: 1)
let x = goldgramNormalizedReplyAttribute(d, count: 4, latestUsers: [a,b], commentsPeerId: a, maxMessageId: 7, maxReadMessageId: 1)
precondition(!x.changed && x.attribute !== d && type(of: x.attribute) == ReplyThreadMessageAttribute.self)
for _ in 0..<100 { precondition(goldgramNormalizedReplyAttribute(old, count: 4, latestUsers: [a,b], commentsPeerId: a, maxMessageId: 7, maxReadMessageId: 1).attribute === old) }
print("EN05a parity \\(checks), subclass fallback and 100 repeated replies PASS")
"""
probe = (root / "submodules/Postbox/Sources/GoldgramEnergyViewProbe.swift").read_text()
reference = probe[probe.index("public struct GGEnergyReplyFields"):probe.index("// Storage belongs")]
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "main.swift"
    path.write_text(stub + "\n" + reference + "\n" + helper + "\n" + fixture)
    exe = Path(tmp) / "replies"
    subprocess.run(["swiftc", "-O", "-swift-version", "5", "-warnings-as-errors", str(path), "-o", str(exe)], check=True)
    subprocess.run([str(exe)], check=True)
block = src[src.index("public func updateViewCountForMessageIds"):src.index("public func updateReactionsForMessageIds")]
assert "return .update(StoreMessage" in block and "return .skip" not in block
assert "if measure && normalized.changed { metadataChanged = true }" in block
assert "resultStates[messageIds[i]] = ViewCountContextState" in block
assert "attributes.append(ReplyThreadMessageAttribute(" in block
assert "resolvedMaxReadMessageId = max(previousMaxReadMessageId, repliesReadMaxIdValue)" in block
assert "attributes[j] = ViewCountMessageAttribute(count: normalized)" in block
assert "attributes[j] = ForwardCountMessageAttribute(count: Int(forwards))" in block
assert "transaction.goldgramEnergyCount(metadataChanged ? .viewsChanged : .viewsEqual)" in block
print("EN05a integration guards PASS")
