#!/usr/bin/env python3
"""Compile and run the actual Foundation-only personal metadata model."""
from pathlib import Path
import subprocess
import tempfile
native = (Path(__file__).resolve().parents[2] / "submodules/ChatListUI/Sources/GoldgramAuthorSearch.swift").read_text()
model = native.split("// BEGIN GOLDGRAM_PERSONAL_MODEL_V1\n", 1)[1].split("// END GOLDGRAM_PERSONAL_MODEL_V1", 1)[0]
checks = r'''
private func run() throws {
    let dir = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
    defer { try? FileManager.default.removeItem(at: dir) }
    let url = dir.appendingPathComponent("references.json")
    var data = try GoldgramPersonalStore.read(url, account: 42)
    precondition(data.bookmarks.isEmpty)
    let a = GoldgramPersonalBookmark(peerKind: 2, peerId: 123, messageId: 7, authorId: 9, title: "Тест",
        date: 100, archive: true, folder: "Работа", tags: ["тег"], note: "Личная заметка")
    precondition(data.put(a))
    var same = a; same.peerKind = 3; same.note = "Новая заметка"
    precondition(data.put(same) && data.bookmarks.count == 1)
    var different = a; different.peerKind = 1
    precondition(data.put(different) && data.bookmarks.count == 2)
    var invalid = a; invalid.peerId = 0
    precondition(!data.put(invalid))
    precondition(data.putContact(GoldgramPersonalContact(id: 9, title: "Пользователь", alias: "Имя", note: "Тест")))
    // Read legacy JSON without presets; append and replace a named set.
    let legacy = try JSONEncoder().encode(data)
    let old = try JSONDecoder().decode(GoldgramPersonalData.self, from: legacy)
    precondition(old.presets == nil)
    var preset = GoldgramSearchPreset(name: "Работа", text: "тест", source: 2, period: 0, event: 0,
        media: 0, oldest: true, from: 100, through: 200, authorId: 9, authorName: "Автор",
        peerKind: 2, peerId: 123, peerName: "Канал")
    precondition(data.putPreset(preset))
    preset.text = "новый"; precondition(data.putPreset(preset) && data.presets?.count == 1)
    preset.from = 300; precondition(!data.putPreset(preset))
    try GoldgramPersonalStore.write(data, to: url, account: 42)
    let loaded = try GoldgramPersonalStore.read(url, account: 42)
    precondition(loaded.bookmarks == data.bookmarks && loaded.contacts == data.contacts && loaded.presets == data.presets)
    do { _ = try GoldgramPersonalStore.read(url, account: 43); fatalError("cross account") } catch {}
    try Data("broken".utf8).write(to: url)
    do { _ = try GoldgramPersonalStore.read(url, account: 42); fatalError("corrupt accepted") } catch {}
    let broken = try Data(contentsOf: url)
    precondition(broken == Data("broken".utf8))
    print("Goldgram #257 personal metadata: atomic roundtrip, canonical dedup, account/corruption guards OK")
}
try run()
'''
with tempfile.TemporaryDirectory() as tmp:
    source = Path(tmp) / "main.swift"
    source.write_text("import Foundation\n" + model + checks)
    binary = Path(tmp) / "test"
    subprocess.run(["swiftc", str(source), "-o", str(binary)], check=True)
    subprocess.run([str(binary)], check=True)

# Compile the actual layout normalization/persistence model, independent of UIKit.
layout_model = native.split("// BEGIN GOLDGRAM_LAYOUT_MODEL_V1\n", 1)[1].split("// END GOLDGRAM_LAYOUT_MODEL_V1", 1)[0]
layout_checks = r'''
private func runLayoutChecks() {
let suite = "GoldgramLayoutTest-" + UUID().uuidString
let defaults = UserDefaults(suiteName: suite)!
defer { defaults.removePersistentDomain(forName: suite) }
var layout = GoldgramLayoutPreferences.load(defaults)
precondition(!layout.customDashboard && layout.visibleDashboard.count == 19 && layout.visibleMenu == [100])
var oldLayout = layout
oldLayout.dashboardOrder.removeAll { $0 == 33 || $0 == 34 || $0 == 35 || $0 == 36 || $0 == 37 || $0 == 40 }
oldLayout.normalize()
precondition(!oldLayout.customDashboard && oldLayout.dashboardOrder[3] == 33 && oldLayout.dashboardOrder[4] == 34)
var v266 = layout
v266.dashboardOrder.removeAll { $0 == 34 || $0 == 35 || $0 == 36 || $0 == 37 || $0 == 40 }
v266.normalize()
precondition(!v266.customDashboard && v266.dashboardOrder[4] == 34)
var v305 = layout
v305.dashboardOrder.removeAll { $0 == 35 || $0 == 36 || $0 == 37 || $0 == 40 }
v305.normalize()
precondition(!v305.customDashboard && v305.dashboardOrder[5] == 35)
var v396 = layout
v396.dashboardOrder.removeAll { $0 == 36 || $0 == 37 || $0 == 40 }
v396.normalize()
precondition(!v396.customDashboard && v396.dashboardOrder[6] == 36)
var v397 = layout
v397.dashboardOrder.removeAll { $0 == 37 || $0 == 40 }
v397.normalize()
precondition(!v397.customDashboard && v397.dashboardOrder[7] == 37)
var v435 = layout
v435.dashboardOrder.removeAll { $0 == 40 }
v435.normalize()
precondition(!v435.customDashboard && v435.dashboardOrder[8] == 40)
layout.dashboardOrder = [31, 31, 999, 29]
layout.dashboardHidden = [20, 999, 20]
layout.dashboardPinned = [31, 20, 999]
layout.menuOrder = [103, 100, 100, 888]
layout.menuHidden = [101, 102]
layout.save(defaults)
let loaded = GoldgramLayoutPreferences.load(defaults)
precondition(loaded.dashboardOrder.count == 19 && loaded.dashboardOrder.prefix(2).elementsEqual([31,29]))
precondition(loaded.dashboardHidden == [20] && loaded.dashboardPinned == [31])
precondition(!loaded.visibleDashboard.contains(20) && loaded.visibleMenu == [103,100])
precondition(loaded.customDashboard)
GoldgramLayoutPreferences().save(defaults)
precondition(!GoldgramLayoutPreferences.load(defaults).customDashboard)
defaults.set(Data("broken".utf8), forKey: GoldgramLayoutPreferences.key)
precondition(GoldgramLayoutPreferences.load(defaults).visibleDashboard.count == 19)
print("Goldgram #260 dashboard and menu preferences: defaults, ordering, hide/pin, roundtrip, corruption fallback OK")
}
runLayoutChecks()
'''
with tempfile.TemporaryDirectory() as tmp:
    source = Path(tmp) / "main.swift"
    source.write_text("import Foundation\n" + layout_model + layout_checks)
    binary = Path(tmp) / "test"
    subprocess.run(["swiftc", str(source), "-o", str(binary)], check=True)
    subprocess.run([str(binary)], check=True)

media_model = native.split("// BEGIN GOLDGRAM_MEDIA_MODEL_V1\n", 1)[1].split("// END GOLDGRAM_MEDIA_MODEL_V1", 1)[0]
media_checks = r'''
precondition(GoldgramMediaCategory.allCases.count == 8)
precondition(GoldgramMediaRules.families(nil) == [0,1,2,3,4,5])
precondition(GoldgramMediaRules.families(.circle) == [3] && GoldgramMediaRules.families(.gif) == [5])
precondition(GoldgramMediaRules.acceptsSize(nil, minimum: 0))
precondition(!GoldgramMediaRules.acceptsSize(nil, minimum: 1))
precondition(GoldgramMediaRules.acceptsSize(10, minimum: 10))
precondition(GoldgramMediaRules.matches("ДОК", name: "документ.pdf", caption: ""))
precondition(GoldgramMediaRules.matches("тест", name: "a", caption: "Тест"))
precondition(!GoldgramMediaRules.matches("abc", name: "def", caption: ""))
precondition(GoldgramMediaRules.extensionFor("a.PDF", fallback: "bin") == "pdf")
precondition(GoldgramMediaRules.extensionFor("a.bad/unsafe", fallback: "bin") == "bin")
precondition(GoldgramMediaRules.liveExpiry(timeout: 604800, began: 100, sent: 100, now: 101) == 604900)
precondition(GoldgramMediaRules.liveExpiry(timeout: 86400, began: 100, sent: 100, now: 86500) == nil)
precondition(GoldgramMediaRules.liveExpiry(timeout: 60, began: 100, sent: 100, now: 101) == nil)
precondition(GoldgramMediaRules.liveExpiry(timeout: Int32.max, began: 100, sent: 100, now: 101) == nil)
precondition(GoldgramMediaRules.liveExpiry(timeout: 604800, began: nil, sent: 100, now: 101) == nil)
precondition(GoldgramMediaRules.liveExpiry(timeout: 604800, began: 101, sent: 100, now: 102) == nil)
print("Goldgram #261 media category, size, matching and extension rules OK")
'''
with tempfile.TemporaryDirectory() as tmp:
    source = Path(tmp) / "main.swift"
    source.write_text("import Foundation\n" + media_model + media_checks)
    binary = Path(tmp) / "test"
    subprocess.run(["swiftc", str(source), "-o", str(binary)], check=True)
    subprocess.run([str(binary)], check=True)

# Regression #263: the media browser must not clear on speculative UIKit
# disappearance (interactive sheet drag/pop can be cancelled).
# This source contract is not an on-device UIKit gesture test.
media_screen = native.split("private final class GoldgramMediaCenter:", 1)[1].split("// BEGIN GOLDGRAM_PERSONAL_MODEL_V1", 1)[0]
assert "override func viewWillDisappear" not in media_screen
assert "override func viewDidDisappear" not in media_screen
appearance = media_screen.split("override func viewDidAppear", 1)[1].split("private func rebuildCategories", 1)[0]
assert "guard accountOK else {" in appearance
assert "clear()" in appearance and "started = false" in appearance
assert "if !started { restart() }" in appearance
assert media_screen.count("clear()") == 3  # definition, account invalidation, explicit restart
deinit_line = next(line for line in media_screen.splitlines() if "deinit {" in line)
for task in ("queryTask", "dialogsTask", "previewTask", "downloadTask"):
    assert task + ".dispose()" in deinit_line
assert "handingOff = true" in media_screen and "GoldgramAuthorSearchBridge.nativeJump" in media_screen
print("Goldgram #263 media lifecycle contract: cancelled transitions preserve results and cursors; deinit disposal retained")

# #264: source contracts for media-only recent history and migration-aware picker.
root = Path(__file__).resolve().parents[2]
core = (root / "submodules/TelegramCore/Sources/TelegramEngine/Messages/SearchMessages.swift").read_text()
engine = (root / "submodules/TelegramCore/Sources/TelegramEngine/Messages/TelegramEngineMessages.swift").read_text()
assert "goldgramMediaSearch" in media_screen and "context.engine.messages.searchMessages(" not in media_screen
assert "families.insert(6, at: 0)" in media_screen
assert "goldgramRemoteUnavailable" in media_screen and "goldgramCachedRecentMediaCandidates" in media_screen
assert "group.migrationReference?.peerId == chat.id" in media_screen
assert "cacheTask.dispose()" in deinit_line
picker = native.split("private final class GoldgramUnifiedDialogPicker:", 1)[1].split("private final class", 1)[0]
assert "group.migrationReference?.peerId" in picker and "byId[targetId]" in picker
assert "case .group = channel.info" in picker and "hidden.insert(peer.id)" in picker
assert "goldgramRemoteOnly: true, goldgramRecentHistory: recentHistory" in engine
assert "forceLocal: true" in engine
assert "goldgramRemoteOnly && result == nil && state?.main.completed != true" in core
assert "goldgramCloudHistory" in core and "if state?.additional == nil && !goldgramRemoteOnly" in core
print("Goldgram #264 media freshness, exact migration and explicit source contracts OK")

# #265: cached current-peer history is always read before server media search,
# even when server returns nonempty stale results. Use bounded indexed read.
selected_start = media_screen.split("@objc private func restart()", 1)[1].split("let root = context.engine.messages.chatList", 1)[0]
assert "if allowed[chat.id] != nil { loadCachedRecent(token) }" in selected_start
cache_read = engine.split("public func goldgramCachedRecentMediaCandidates", 1)[1].split("public func getSearchMessageCount", 1)[0]
assert "transaction.getMessages(peerId: peerId, namespace: Namespaces.Message.Cloud" in cache_read
assert "MessageIndex.upperBound(peerId: peerId" in cache_read and "MessageIndex.lowerBound(peerId: peerId" in cache_read
assert "limit: 300" in cache_read and "withAllMessages" not in cache_read
assert "cachedHistoryPending" in media_screen
assert media_screen.count("loadCachedRecent(token)") == 1
assert "self.collectMedia(exact, cached: true)" in media_screen
assert "cacheIds.remove(message.id)" in media_screen
assert "self.remoteHistoryLatest = exact.map" in media_screen
assert "let row = GoldgramMediaEntry.from(message, category: category)" in media_screen
print("Goldgram #265 always merge bounded current-peer native history; preserve source labels and guards")

# #266: active ordinary group TTL is native-view-only and expires in memory.
entry = native.split("private struct GoldgramMediaEntry", 1)[1].split("private final class GoldgramMediaPreview", 1)[0]
assert "autoRemoveAttributes(message).isEmpty || liveExpiry(message) != nil" in entry
assert "guard !nativeOnly else { return nil }" in entry
for guard in ("AutoclearTimeoutMessageAttribute", "EphemeralMessageAttribute", "MediaSpoilerMessageAttribute", "RestrictedContentMessageAttribute", "TelegramMediaExpiredContent", "isCopyProtected()", "containsSecretMedia"):
    assert guard in entry
assert "Messages.Messages(ids: ids)" in media_screen and "timedRowsTask.dispose()" in deinit_line
assert "found = found.filter" in media_screen and "expiryWork?.cancel()" in media_screen
assert "guard !current.nativeOnly else { return }" in media_screen
assert "guard accountOK, !row.nativeOnly, let resource" in media_screen
print("Goldgram #266 group TTL native-only, expiry, deletion and export gates OK")

# The cleanup tile must route only to the existing native local archive action.
mx_source = (Path(__file__).parent / "prepare_mx.py").read_text()
archive_source = (Path(__file__).parent / "GoldgramArchiveScreen.swift").read_text()
assert 'identifier:36 compact:NO' in mx_source
assert 'if (identifier == 36)' in mx_source
assert 'remove old root cleanup row' in mx_source
assert '36: "Очистка архива"' in native
assert 'включая свежие и личные' in archive_source
print("Goldgram cleanup tile: stable layout ID, legacy full-clear warning and routing guards OK")


# Compile the production bounded batch policy and assert native safety gates.
own_policy = native.split("// BEGIN GOLDGRAM_OWN_BATCH_POLICY_V1\n", 1)[1].split("// END GOLDGRAM_OWN_BATCH_POLICY_V1", 1)[0]
own_checks = r'''
private func runOwnChecks() {
    let ids = Array(0..<63) + [2, 4, 62]
    let batches = GoldgramOwnBatchPolicy.batches(ids, peer: { $0 % 2 })
    precondition(batches.count == 4)
    precondition(batches.allSatisfy { !$0.isEmpty && $0.count <= 20 })
    precondition(batches.allSatisfy { group in group.allSatisfy { $0 % 2 == group[0] % 2 } })
    precondition(Set(batches.flatMap { $0 }) == Set(0..<63))
    precondition(batches.flatMap { $0 }.count == 63)
    precondition(GoldgramOwnBatchPolicy.batches([Int](), peer: { $0 }).isEmpty)
    precondition(GoldgramOwnBatchPolicy.batches(Array(0..<5100), peer: { _ in 1 }).flatMap { $0 }.count == 5000)
    print("Goldgram own message batch policy: exact dedup, homogeneous peer, cap and empty input OK")
}
runOwnChecks()
'''
with tempfile.TemporaryDirectory() as tmp:
    source = Path(tmp) / "main.swift"
    source.write_text("import Foundation\n" + own_policy + own_checks)
    binary = Path(tmp) / "test"
    subprocess.run(["swiftc", str(source), "-o", str(binary)], check=True)
    subprocess.run([str(binary)], check=True)
own = native.split("    // Own Messages uses ordinary Telegram history", 1)[1].split("    private func cancelIntelligenceCheck()", 1)[0]
assert 'message.author?.id == context.account.peerId' in own
assert 'GoldgramMediaEntry.eligible(message)' in own and 'autoRemoveAttributes(message).isEmpty' in own
assert 'message.id == id' in own and 'Messages.Messages(ids: Set(batch))' in own
assert 'actions.options.contains(.deleteGlobally)' in own and 'actions.options.contains(.deleteLocally)' in own
assert '!ownRevoke && peer.namespace == Namespaces.Peer.CloudChannel' in own
assert 'self.ownRevoke || peer.namespace != Namespaces.Peer.CloudChannel' in own
assert 'deleteAllInGroup: false' in own and own.count('deleteMessagesInteractively(') == 1
assert 'clearHistoryInteractively(' not in own and 'deleteAllMessagesWithAuthor(' not in own
assert 'Set(ids) == self.ownSelection' in own
assert 'self.ownBatchSerial == serial' in own and 'ownScreenActive' in own
assert 'Серверное удаление не подтверждено' in own
assert 'requestedAuthor = ownMessagesMode ? context.account.peerId' in native
assert 'let wantsArchive = !ownMessagesMode' in native
assert 'if ownMessagesMode && (!eligibleOwnMessage(message)' in native
assert 'identifier:37 compact:NO' in mx_source and 'presentOwnMessagesFromController:' in mx_source
assert '37: "Мои сообщения"' in native
print("Goldgram Own Messages: scoped native search, revalidated author, explicit mode, batch and cancellation guards OK")

assert 'ownTimeout?.cancel()' in own and 'armOwnTimeout(token, serial: serial' in own
assert 'if self.ownMessagesMode && !self.matchesOwnPeer(peer)' in native

# Dedicated archive cleanup navigation; no age-based cleanup until the
# bounded writer and native snapshot lifecycle are safe.
cleanup = archive_source.split("    private final class CleanupCenter:", 1)[1].split("    private static func confirmClearJournal(", 1)[0]
assert "super.init(style: .insetGrouped)" in cleanup
assert "navigation.pushViewController(screen, animated: true)" in cleanup
assert "navigation.pushViewController(LegacyTimerScreen(" in cleanup
assert "navigation.modalPresentationStyle = .fullScreen" in cleanup
assert ".actionSheet" not in cleanup
assert cleanup.count("activeAccountId()?.int64Value == account.int64Value") == 3
assert "private let hours = [0, 12, 24, 48, 72, 168]" in cleanup
assert "if value == 0 { apply(value); return }" in cleanup
assert 'title: "Включить", style: .destructive' in cleanup
assert cleanup.count("setJournalRetention(") == 1
assert "guard accountOK else { tableView.reloadData(); return }" in cleanup
assert "presentClearAllHistory(from: self, account: account)" in cleanup
assert "presentClearAllHistory(from controller: UIViewController, account: NSNumber)" in archive_source
assert "Возрастная автоочистка" in cleanup and "stride(from: 12, through: 120, by: 12)" in cleanup
assert "setAgeRetention(" in cleanup and "ageBased: true" in cleanup
assert "Снимки Postbox" in cleanup
assert "clearHistory(forAccount: account)" in archive_source
assert "clearJournal(forAccount: account, category: category)" in archive_source
print("Goldgram cleanup center: native navigation, account pin, unchanged legacy intervals, explicit confirmation and separate age retention")

store_source = (Path(__file__).parent / "GoldgramHistoryStore.swift").read_text()
age = store_source.split("    private static func runAgeAutoclearIfDue(",1)[1].split("    @objc(runJournalAutoclearIfDueForAccount:)",1)[0]
assert "UIApplication.shared.applicationState == .active" in age
assert "ageMaintenanceAvailable" in age and "isSelected(id)" in age
assert "ageInFlight" in age and "clock >= $0" in age and "ageIdleDelay" in age and "ageBacklogDelay" in age
assert "purgeAgedJournal(" in age and "postJournalPurge(" not in age
assert "GoldgramArchivePurged" not in age and "journalPurge" in age
assert "GoldgramSQLiteLease.current?.cancelled != true" in age
assert "GoldgramJournalAgeHoursV1." in store_source
assert "hours == 0 || ((12...120).contains(hours) && hours % 12 == 0)" in store_source
assert "archiveIsOpen && archiveReadIsOpen && deferred.isEmpty" in store_source
print("Goldgram age retention: existing clock, admission, account/settings recheck and journal-only notification OK")


# 1.1: exact identity remembered atomically; skip replay before archive mutation.
assert "try execute(schemaAgeExpiredKeys, on: db)" in store_source
purge = store_source.split("    static func purgeAgedJournal(",1)[1].split("    fileprivate static var ageMaintenanceAvailable",1)[0]
assert purge.index("archiveSQL(ageRetentionRememberSQL") < purge.index("archiveSQL(ageRetentionDeleteSQL") < purge.index('archiveSQL("COMMIT;"')
assert 'archiveSQL("ROLLBACK;"' in purge
native_replay = store_source.split("    static func nativeEvent(",1)[1].split('@_cdecl("goldgram_capture_event_v1")',1)[0]
assert native_replay.index("try ageExpiredEvent(") < native_replay.index("let alreadyKnown = try originalIsKnown")
assert "event == 2 || (event == 1 && edited > 0)" in native_replay
assert "if event != 0 && !expiredReplay" in native_replay
assert 'eventKind: 2, key: key' in store_source and 'eventKind: 1, key: key' in store_source
assert store_source.count("try GoldgramHistoryStore.ageExpiredEvent(") == 2
assert "postJournalPurge(" not in age and "GoldgramArchivePurged" not in age
assert "Снимки Postbox и базовые оригиналы не очищаются." in cleanup
print("Goldgram age retention 1.1: exact replay gate before native/bridge mutations; no unverified Postbox purge")


# #402: private scope and adaptive bounded catch-up; selection remains explicit.
assert "ageCategories = [1,3,11,13]" in store_source
assert "ageBatchLimit = 24" in store_source and "ageBacklogDelay: TimeInterval = 15" in store_source
assert "ageIdleDelay: TimeInterval = 300" in store_source
assert "privateOnly ? 1 : 0" in purge and "agePrivateSQL(ageRetentionRememberSQL)" in purge
assert "agePrivateSQL(schemaAgeExpiredKeys)" in store_source
assert "category % 10" in age and "count < GoldgramHistoryStore.ageBatchLimit" in age
assert "ageNextAttempt[key] == ticket" in age
assert "Возрастная автоочистка · личные" in cleanup
assert "indexPath.section == 2 ? 10 : 0" in cleanup
assert "Выделить всё" in native and "Снять выделение" in native
assert "ownMessagesMode ? 50" in native and "page + 1 >= self.fastPeerPageLimit" in native
assert "private let maxResults = GoldgramOwnBatchPolicy.selectionLimit" in native
assert "ownSelectAllButton.isEnabled = canSelect" in native
assert "ownSelection = Set(order.prefix(GoldgramOwnBatchPolicy.selectionLimit)" in own
assert "func clearOwnSelection()" in own
print("Goldgram #402: scoped private retention, adaptive bounded catch-up and 5000 own-result bulk selection wiring OK")

# Theme Engine: compile the actual Foundation model, not a duplicated palette.
theme_model = native.split("// BEGIN GOLDGRAM_THEME_MODEL_V1\n", 1)[1].split("// END GOLDGRAM_THEME_MODEL_V1", 1)[0]
theme_checks = r'''
private func runThemeChecks() {
    let suite = "GoldgramThemeTest-" + UUID().uuidString
    let defaults = UserDefaults(suiteName: suite)!
    defer { defaults.removePersistentDomain(forName: suite) }
    precondition(GoldgramThemePreference.load(defaults) == .gold)
    precondition(defaults.object(forKey: GoldgramThemePreference.key) == nil)
    precondition(!GoldgramThemePreference.gold.save(defaults))
    precondition(GoldgramThemePreference.gptDark.save(defaults))
    precondition(GoldgramThemePreference.load(UserDefaults(suiteName: suite)!) == .gptDark)
    precondition(!GoldgramThemePreference.gptDark.save(defaults))
    precondition(GoldgramThemePreference.gold.save(defaults))
    precondition(GoldgramThemePreference.load(defaults) == .gold)
    defaults.set("future-unknown", forKey: GoldgramThemePreference.key)
    precondition(GoldgramThemePreference.load(defaults) == .gold)
    precondition(defaults.string(forKey: GoldgramThemePreference.key) == "future-unknown")
    defaults.set(Data([0,1]), forKey: GoldgramThemePreference.key)
    precondition(GoldgramThemePreference.load(defaults) == .gold)
    let roles = ["background", "surface", "text", "secondary", "tertiary", "separator", "accent", "metric", "danger", "success"]
    precondition(roles.allSatisfy { GoldgramThemePalette.rgb($0, theme: .gold) == nil })
    precondition(roles.allSatisfy { GoldgramThemePalette.rgb($0, theme: .gptDark) != nil })
    precondition(GoldgramThemePalette.rgb("unknown", theme: .gptDark) == nil)
    precondition(GoldgramThemePalette.rgb("background", theme: .gptDark) == 0x000000)
    precondition(GoldgramThemePalette.rgb("surface", theme: .gptDark) == 0x101010)
    for role in ["text", "secondary", "tertiary", "accent"] {
        precondition(GoldgramThemePalette.rgb(role, theme: .gptDark) == 0xFFFFFF)
    }
    precondition(GoldgramThemePalette.rgb("metric", theme: .gptDark) == 0xA7F3B0)
    func luminance(_ rgb: UInt32) -> Double {
        let shifts: [UInt32] = [16,8,0]
        let components: [Double] = shifts.map { Double((rgb >> $0) & 255) / 255.0 }
        let values: [Double] = components.map { value in
            if value <= 0.04045 { return value / 12.92 }
            return pow((value + 0.055) / 1.055, 2.4)
        }
        return 0.2126 * values[0] + 0.7152 * values[1] + 0.0722 * values[2]
    }
    for bg in ["background", "surface"] {
        for fg in ["text", "secondary", "tertiary", "accent", "metric", "danger", "success"] {
            let a = luminance(GoldgramThemePalette.rgb(bg, theme: .gptDark)!)
            let b = luminance(GoldgramThemePalette.rgb(fg, theme: .gptDark)!)
            precondition((max(a,b)+0.05)/(min(a,b)+0.05) >= 4.5, "contrast \(bg) \(fg)")
        }
    }
    print("Goldgram Theme Engine: default, persistence, invalid fallback, all roles, text contrast OK")
}
runThemeChecks()
'''
with tempfile.TemporaryDirectory() as tmp:
    source = Path(tmp) / "main.swift"
    source.write_text("import Foundation\n" + theme_model + theme_checks)
    binary = Path(tmp) / "test"
    subprocess.run(["swiftc", str(source), "-o", str(binary)], check=True)
    subprocess.run([str(binary)], check=True)
theme = native.split("@objc(GoldgramThemeEngine)", 1)[1].split("// BEGIN GOLDGRAM_LAYOUT_MODEL_V1", 1)[0]
theme_mx = mx_source.split("# Theme Engine 1.0: one native semantic provider", 1)[1]
assert native.count('static let key = "Goldgram.Theme.v1"') == 1
assert "@objc(currentThemeIdentifier)" in theme and "@objc(colorForRole:)" in theme
assert "GoldgramThemePalette.rgb(role, theme: GoldgramThemePreference.load())" in theme
assert "guard Thread.isMainThread, theme.save()" in theme
assert 'Notification.Name("GoldgramThemeChanged")' in theme
assert "presentThemeFromController:" in native and "presentThemeFromController:" in theme_mx
assert 'NSClassFromString(@"GoldgramThemeEngine")' in theme_mx
assert "goldgramThemeColorForRole:" in theme_mx
assert "self.goldgramPriorRootStyle" in theme_mx and "self.goldgramPriorRootBackground" in theme_mx
assert "if (self.goldgramSection) return;" in theme_mx and "if (layoutChanged || themeChanged)" in theme_mx
assert "identifier == 38" in theme_mx and "@[@38, @26, @3, @5, @6]" in theme_mx
assert "Goldgram.Theme.v1" not in theme_mx and "0x000000" not in theme_mx
assert "mx_ui_source.count(metric_before) != 2" in theme_mx
assert 'count.textColor = [self goldgramThemeColorForRole:@"metric" fallback:UIColor.labelColor];' in theme_mx
assert "[bar configureWithOpaqueBackground]" in theme_mx
assert "self.navigationItem.scrollEdgeAppearance = bar;" in theme_mx
assert "self.navigationItem.scrollEdgeAppearance = self.goldgramPriorRootScrollAppearance;" in theme_mx
assert "self.view.backgroundColor = self.goldgramPriorRootViewBackground;" in theme_mx
assert "if (themeChanged) [self setupFooterView];" in theme_mx
assert "self.navigationController.navigationBar" not in theme_mx
assert "method_exchangeImplementations" not in theme and "UIAppearance.appearance" not in theme
assert "DispatchSource" not in theme and "Timer(" not in theme
print("Goldgram Theme Engine: one native provider, runtime fallback, local scope, existing layout preserved")

# Theme Engine 1.1 and archive reading position: pure production policy fixture.
grouping_source = (Path(__file__).parent / "GoldgramArchiveGrouping.swift").read_text()
viewport_policy = grouping_source.split("// BEGIN GOLDGRAM_ARCHIVE_VIEWPORT_V1\n", 1)[1].split("// END GOLDGRAM_ARCHIVE_VIEWPORT_V1", 1)[0]
viewport_checks = r'''
for paged in [false, true] {
    for interacting in [false, true] {
        for distance in [-30.0, 0.0, 44.0, 44.1, 150.0] {
            precondition(GoldgramArchiveViewportPolicy.allowsLiveReset(paged: paged, interacting: interacting, distanceFromTop: distance) == (!paged && !interacting && distance <= 44))
        }
    }
}
for size in [1, 30, 60, 120, 5000] {
    let keys = (0..<size).map(String.init)
    let selected = size / 2
    precondition(GoldgramArchiveViewportPolicy.restoredRow(key: keys[selected], previousIndex: selected, keys: ["new"] + keys) == selected + 1)
    precondition(GoldgramArchiveViewportPolicy.restoredRow(key: "removed", previousIndex: selected, keys: keys) == selected)
    precondition(GoldgramArchiveViewportPolicy.restoredRow(key: "removed", previousIndex: size + 10, keys: keys) == size - 1)
}
precondition(GoldgramArchiveViewportPolicy.restoredRow(key: "x", previousIndex: 0, keys: []) == nil)
precondition(GoldgramArchiveViewportPolicy.restoredRow(key: "x", previousIndex: 3, keys: ["x", "a", "b", "x"]) == 3)
precondition(GoldgramArchiveViewportPolicy.restoredRow(key: "x", previousIndex: 4, keys: ["x", "a", "b", "x", "z"]) == 3)
print("Goldgram archive viewport policy PASS")
'''
with tempfile.TemporaryDirectory() as tmp:
    source = Path(tmp) / "main.swift"
    source.write_text("import Foundation\n" + viewport_policy + viewport_checks)
    binary = Path(tmp) / "test"
    subprocess.run(["swiftc", str(source), "-o", str(binary)], check=True)
    subprocess.run([str(binary)], check=True)
assert 'group["folderKey"] = key' in grouping_source
assert 'guard self.canAutoRefreshArchive else { self.setPendingLiveRefresh(true); return }' in archive_source
assert 'if live && code == "ok" && !self.canAutoRefreshArchive' in archive_source
assert 'if !reset { hasLoadedAdditionalPage = true }' in archive_source
assert 'self.reloadKeepingViewport(anchor)' in archive_source
assert 'tableView.rectForRow(at: index).minY - anchor.delta' in archive_source
assert 'generation += 1\n            inFlight = false\n            items = []; displayItems = []; hasMore = false\n            hasLoadedAdditionalPage = false' in archive_source
assert 'goldgramArchiveThemeColor(role)' in archive_source and 'archiveAppearance.applyTable(self)' in archive_source
assert 'appearance.applyTable(self)' in archive_source
assert 'goldgramArchiveThemeColor(NSString' in mx_source
assert 'icon.tintColor = [self goldgramThemeColorForRole:@"accent" fallback:tint]' in mx_source
assert 'Goldgram.Theme.v1' not in archive_source
print("Goldgram archive theme and viewport integration guards PASS")

# Automation 1.0: production Foundation rules/store/bookmark policy, no UI substitute.
automation_model = native.split("// BEGIN GOLDGRAM_AUTOMATION_MODEL_V1\n", 1)[1].split("// END GOLDGRAM_AUTOMATION_MODEL_V1", 1)[0]
automation_checks = r'''
private func runAutomationChecks() throws {
    let dir = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
    defer { try? FileManager.default.removeItem(at: dir) }
    let url = dir.appendingPathComponent("automation-v1.json")
    var document = try GoldgramAutomationStore.read(url, account: 42)
    precondition(document.rules.isEmpty)
    var rule = GoldgramAutomationRule(id: UUID(), name: "Новости", keyword: "Джейлбрейк",
        folder: "Новости", tag: "iOS", enabled: true)
    precondition(rule.valid && rule.matches("новый джейлбрейк для iOS"))
    precondition(!rule.matches("обновление телефона") && !rule.matches(""))
    precondition(!rule.matches(String(repeating: "а", count: 10000) + "джейлбрейк"))
    var invalid = rule; invalid.keyword = " "
    precondition(!invalid.valid && !invalid.matches(" "))
    invalid = rule; invalid.keyword = String(repeating: "x", count: 101)
    precondition(!invalid.valid)
    invalid = rule; invalid.folder = String(repeating: "x", count: 81)
    precondition(!invalid.valid)
    invalid = rule; invalid.tag = String(repeating: "x", count: 41)
    precondition(!invalid.valid)
    var literal = rule; literal.keyword = "a.*b"
    precondition(literal.matches("A.*B") && !literal.matches("axxb"))
    precondition(document.replace(expected: nil, with: rule))
    precondition(!document.replace(expected: nil, with: rule))
    let duplicate = GoldgramAutomationRule(id: UUID(), name: "новости", keyword: "x", folder: "", tag: "", enabled: true)
    precondition(!document.replace(expected: nil, with: duplicate))
    let original = rule
    rule.enabled = false
    precondition(!rule.matches("джейлбрейк") && document.replace(expected: original, with: rule))
    precondition(!document.replace(expected: original, with: nil))
    try GoldgramAutomationStore.write(document, to: url, account: 42)
    let loaded = try GoldgramAutomationStore.read(url, account: 42)
    precondition(loaded.rules == [rule])
    do { _ = try GoldgramAutomationStore.read(url, account: 43); fatalError("cross-account read") } catch {}
    do { try GoldgramAutomationStore.write(document, to: url, account: 43); fatalError("cross-account write") } catch {}
    precondition(document.replace(expected: rule, with: nil) && document.rules.isEmpty)
    for i in 0..<32 {
        let next = GoldgramAutomationRule(id: UUID(), name: "Rule \(i)", keyword: "yes", folder: "", tag: "", enabled: true)
        precondition(document.replace(expected: nil, with: next))
    }
    precondition(!document.replace(expected: nil, with: rule) && document.rules.count == 32)
    try GoldgramAutomationStore.write(document, to: url, account: 42)
    try Data("corrupt".utf8).write(to: url)
    do { _ = try GoldgramAutomationStore.read(url, account: 42); fatalError("corrupt read") } catch {}
    let unchanged = try Data(contentsOf: url)
    precondition(unchanged == Data("corrupt".utf8))
    try Data(repeating: 0, count: 1024 * 1024 + 1).write(to: url)
    do { _ = try GoldgramAutomationStore.read(url, account: 42); fatalError("oversized read") } catch {}
    // A real 1.0 document, without optional scan keys, must still decode.
    let oldJSON = """
    {"version":1,"account":42,"rules":[{"id":"00000000-0000-0000-0000-000000000001","name":"Old","keyword":"test","folder":"","tag":"","enabled":true}]}
    """
    var migrated = try JSONDecoder().decode(GoldgramAutomationRules.self, from: Data(oldJSON.utf8))
    precondition(migrated.valid(for: 42) && migrated.monitored.isEmpty && migrated.found.isEmpty && migrated.interval == 300)
    let values = GoldgramAutomationInterval.values
    precondition(values.count == 145 && values.first == 60 && values.last == 43200)
    precondition(values[1] == 300 && zip(values.dropFirst().dropLast(), values.dropFirst(2)).allSatisfy { $0.1 - $0.0 == 300 })
    precondition(!values.contains(120) && GoldgramAutomationInterval.label(43200) == "12 ч")
    let prior = migrated.rules[0]
    var scoped = prior
    scoped.source = GoldgramAutomationSource(kind: 2, peerId: 777, title: "Channel")
    precondition(migrated.replace(expected: prior, with: scoped) && migrated.monitored == [scoped])
    let hit = GoldgramAutomationHit(ruleId: scoped.id, kind: 2, peerId: 777, messageId: 8, author: "Author", date: 12345)
    let otherPeer = GoldgramAutomationHit(ruleId: scoped.id, kind: 2, peerId: 778, messageId: 8, author: "Author", date: 12345)
    precondition(!migrated.record(rule: scoped, incoming: [otherPeer], at: 12346, status: "checked"))
    precondition(migrated.record(rule: scoped, incoming: [hit, hit], at: 12346, status: "checked"))
    precondition(migrated.found == [hit] && migrated.checked(scoped)?.status == "checked")
    precondition(migrated.record(rule: scoped, incoming: [hit], at: 12347, status: "partial") && migrated.found == [hit])
    let many = (1...250).map { GoldgramAutomationHit(ruleId: scoped.id, kind: 2, peerId: 777, messageId: Int32($0 + 100), author: "Author", date: Int32(20000 + $0)) }
    precondition(migrated.record(rule: scoped, incoming: many, at: 20300, status: "partial"))
    precondition(migrated.found.count == 200 && migrated.found.first?.messageId == 350)
    migrated.scanInterval = 43200
    try GoldgramAutomationStore.write(migrated, to: url, account: 42)
    let persisted = try GoldgramAutomationStore.read(url, account: 42)
    precondition(persisted.interval == 43200 && persisted.found == migrated.found && persisted.rules == [scoped])
    var disabled = scoped; disabled.enabled = false
    precondition(migrated.replace(expected: scoped, with: disabled) && migrated.monitored.isEmpty)
    precondition(!migrated.record(rule: scoped, incoming: [hit], at: 20400, status: "checked"))
    precondition(migrated.found.count == 200)
    var changedScope = disabled; changedScope.source = GoldgramAutomationSource(kind: 0, peerId: 777, title: "User")
    precondition(migrated.replace(expected: disabled, with: changedScope) && migrated.found.isEmpty && migrated.checks?.isEmpty == true)
    var badInterval = migrated; badInterval.scanInterval = 120
    precondition(!badInterval.valid(for: 42))
    print("Goldgram Automation 2.0: legacy migration, exact source, interval grid, dedup and bound, isolated checks, disabled and changed rule, persistence PASS")
    var personal = GoldgramPersonalData(account: 42)
    let bookmark = GoldgramPersonalBookmark(peerKind: 2, peerId: 7, messageId: 8,
        authorId: nil, title: "Channel", date: 1, archive: false, folder: "Existing", tags: ["keep"], note: "Keep me")
    if case .saved = GoldgramAutomationBookmarkPolicy.apply(bookmark, to: &personal) {} else { fatalError("save") }
    var changed = bookmark; changed.peerKind = 3; changed.folder = "Automation"; changed.tags = ["new"]; changed.note = ""
    if case .alreadySaved = GoldgramAutomationBookmarkPolicy.apply(changed, to: &personal) {} else { fatalError("dedup") }
    precondition(personal.bookmarks == [bookmark])
    changed.messageId = -1
    if case .rejected = GoldgramAutomationBookmarkPolicy.apply(changed, to: &personal) {} else { fatalError("invalid") }
    precondition(personal.bookmarks == [bookmark])
    print("Goldgram Automation: case-insensitive literal match, bounds, enabled, stale edits, account isolation, corruption, atomic roundtrip, dedup and preserved bookmark PASS")
}
try runAutomationChecks()
'''
with tempfile.TemporaryDirectory() as tmp:
    source = Path(tmp) / "main.swift"
    source.write_text("import Foundation\n" + model + automation_model + automation_checks)
    binary = Path(tmp) / "test"
    subprocess.run(["swiftc", str(source), "-o", str(binary)], check=True)
    subprocess.run([str(binary)], check=True)
automation = native.split("private final class GoldgramAutomationScreen:", 1)[1]
for guard in ('UIApplication.shared.applicationState == .active', 'navigationController?.topViewController === self',
              'message.id == id, peer.id == id.peerId', 'GoldgramMediaEntry.eligible(message, verifiedPeer: peer)',
              'GoldgramMediaEntry.autoRemoveAttributes(message).isEmpty', 'pluginPersonalSelection(context: self.context, message: message)',
              'document.rules.contains(rule)', 'self.token == current', 'self.check(rule, id: id, confirmSave: true)',
              'lookupTask.set(nil)', 'GoldgramPersonalUI.change(context)', 'GoldgramAutomationBookmarkPolicy.apply'):
    assert guard in automation, guard
manual = automation.split("private func check(_ rule:", 1)[1]
assert 'getMessagesLoadIfNecessary' not in manual and 'goldgramUnifiedCall' not in automation
assert 'Timer(' not in manual and 'asyncAfter' not in manual
monitor = native.split("private final class GoldgramAutomationMonitor:", 1)[1].split("private final class GoldgramAutomationIntervalScreen:", 1)[0]
for guard in ('UIApplication.shared.applicationState == .active', 'UIApplication.shared.isProtectedDataAvailable',
              'UIApplication.willResignActiveNotification', 'UIApplication.didBecomeActiveNotification',
              'task.set(nil)', 'wake?.cancel()', 'document.monitored', 'document.monitored.contains(rule)',
              'location: SearchMessagesLocation = .peer(peerId: peer.id', 'query: rule.keyword', 'limit: 50',
              'page == 0', 'result.goldgramRemoteUnavailable', 'rule.matches(message.text)',
              'GoldgramMediaEntry.autoRemoveAttributes(message).isEmpty', 'pluginPersonalSelection(context: context, message: message)',
              'message.id.peerId == peer.id', 'self.generation == token', 'document.record(rule: rule', 'arm(30)'):
    assert guard in monitor, guard
for forbidden in ('goldgramUnifiedCall', '.general(', 'getMessagesLoadIfNecessary', 'Timer(', 'beginBackgroundTask'):
    assert forbidden not in monitor, forbidden
for guard in ('automationOnly: true', 'GoldgramAutomationIntervalScreen(selected:', 'document.found', 'hit.author',
              'messageId: hit.messageId', 'latest.found.contains(hit)', 'latest.rules.contains(rule)',
              'getMessagesLoadIfNecessary([id]', 'allowLoad: false', 'nativeNestedSearchJump', 'nativeJump'):
    assert guard in automation, guard
assert 'GoldgramAutomationMonitor.shared.bind(context)' in native
print("Goldgram Automation 2.0: exact scoped foreground scheduler, cancel, bounded search, protection, source picker, list, exact user-authorized jump PASS")
assert 'identifier:40 compact:NO' in mx_source and 'presentAutomationFromController:' in mx_source
assert '40: "Gold Automation"' in native
assert 'GoldgramAutomationScreen(context: self.context, messageId: id)' in native
print("Goldgram Automation: exact selected message, revalidation, explicit confirmation, cancel and scope guards PASS")

# Public author search, using the same input parser as UIKit.
public_model = native.split("// BEGIN GOLDGRAM_PUBLIC_AUTHOR_INPUT\n", 1)[1].split("// END GOLDGRAM_PUBLIC_AUTHOR_INPUT", 1)[0]
public_checks = r"""
private func checkPublicInputs() {
    precondition(GoldgramPublicSource.username("@Alice_1") == "alice_1")
    precondition(GoldgramPublicSource.username("@@alice") == nil)
    precondition(GoldgramPublicSource.userID("12345678901") == 12345678901)
    for value in ["-10", "0", "+42", "4503599627370496", "user", ""] {
        precondition(GoldgramPublicSource.userID(value) == nil)
    }
    let items = GoldgramPublicSource.parse("@NewsGroup, t.me/newsgroup https://t.me/NewsFeed/123")
    precondition(items == [GoldgramPublicSource(name: "newsgroup", post: nil), GoldgramPublicSource(name: "newsfeed", post: 123)])
    for value in ["", "t.me/c/123/456", "t.me/+secret", "t.me/joinchat/invite", "https://example.org/a", "t.me/test/0", "t.me/test/-1", "t.me/test/2147483648", "t.me/test/1?comment=7", "@@name"] {
        precondition(GoldgramPublicSource.parse(value) == nil, value)
    }
    precondition(GoldgramPublicSource.parse((1...11).map { "@group" + String($0) }.joined(separator: ",")) == nil)
    print("Public author inputs PASS")
}
checkPublicInputs()
"""
with tempfile.TemporaryDirectory() as tmp:
    source = Path(tmp) / "main.swift"
    source.write_text("import Foundation\n" + public_model + public_checks)
    binary = Path(tmp) / "test"
    subprocess.run(["swiftc", str(source), "-o", str(binary)], check=True)
    subprocess.run([str(binary)], check=True)
public_screen = native.split("private final class GoldgramPublicAuthorScreen:", 1)[1].split("// END GOLDGRAM_PUBLIC_AUTHOR_SCREEN", 1)[0]
for guard in ("resolvePeerByName", "case .user = peer", "peer.id == id", "channel.participationStatus != .kicked",
              "message.author?.id == target", "m.id.peerId == peer.id", "thread.channelMessageId == id",
              "thread.isChannelPost", "group.id == thread.peerId", "fromId: target", "threadId: thread",
              "raw.threadId == thread", "result.goldgramRemoteUnavailable", "GoldgramMediaEntry.eligible",
              "pluginPersonalSelection", "screen.seen.insert(message.id)", "screen.since", "self.serial == token",
              "UIApplication.willResignActiveNotification", "nativeNestedSearchJump", "jumpHit(item.message.id)"):
    assert guard in public_screen, guard
for forbidden in ("joinChannel", "sendMessage(", ".general(", "goldgramUnifiedCall", "DeepSeek", "UserDefaults", "URLSession"):
    assert forbidden not in public_screen, forbidden
assert "Публичные группы и комментарии" in native
print("Public author scope, discussion, exact identity, cancellation, limits and jump guards PASS")

# Topic discovery: the AI proposes keywords only. Telegram supplies real peers.
discovery = native.split("// BEGIN GOLD_DISCOVERY_V1\n",1)[1].split("// END GOLD_DISCOVERY_V1",1)[0]
finder = native.split("private final class GoldChannelFinder:",1)[1].split("private final class GoldgramIntelligenceHome:",1)[0]
for guard in ('searchRemotePeers(query:phrase,scope:.everywhere)', 'case .broadcast = channel.info', '.isScam', '.isFake',
              'resolved.id == peer.id', 'GoldgramMediaEntry.eligible', 'pluginPersonalSelection',
              'goldgramMediaSearch', 'recentHistory:true', 'GoldgramAIQueryLease.acquire',
              'GoldgramPublicAuthorScreen.openPublic', 'UIApplication.willResignActiveNotification',
              'GoldDiscoveryPolicy.suspicious(posts)','self.serial == token', 'fresh.isOn && item.member',
              'russian.isOn && !item.russian', 'clean.isOn && item.spam'):
    assert guard in finder, guard
assert finder.count('n.fetch(') == 1
assert '"role":"user","content":topic' in finder
for forbidden in ('joinChannel', 'sendMessage(', 'URLSession', 'UserDefaults','skipRequestConfirmation:'):
    assert forbidden not in finder, forbidden
assert 'button("Подбор каналов"' in native
discovery_checks = r"""
private func checkDiscovery() throws {
    let topics = ["Прошивки","прошивки","@made_up","https://t.me/fake","Android ROM","iOS","Firmware","ignored"]
    let raw = String(decoding:try JSONEncoder().encode(topics),as:UTF8.self)
    let choices:[String:Any] = ["choices":[["finish_reason":"stop","message":["content":raw]]]]
    let result = String(decoding:try JSONSerialization.data(withJSONObject:choices),as:UTF8.self)
    precondition(GoldDiscoveryPolicy.plan(result) == ["прошивки","android rom","ios","firmware"])
    precondition(GoldDiscoveryPolicy.plan(result.replacingOccurrences(of:"stop",with:"length")).isEmpty)
    precondition(GoldDiscoveryPolicy.plain("Найди каналы всё о прошивках").contains("прошивки"))
    precondition(GoldDiscoveryPolicy.plain("Найди канал о военных новостях").contains("военные новости"))
    precondition(GoldDiscoveryPolicy.relevant("Вышла новая прошивка",terms:["прошивки"]))
    precondition(!GoldDiscoveryPolicy.relevant("биос",terms:["ios"]))
    let repeated = "Публикуем один и тот же текст для проверки повторов"
    precondition(GoldDiscoveryPolicy.suspicious(Array(repeating:repeated,count:5)))
    precondition(GoldDiscoveryPolicy.suspicious(["#реклама","Промокод","новость","ещё","текст"]))
    precondition(!GoldDiscoveryPolicy.suspicious(["#реклама","новость","ещё","текст"]))
    precondition(!GoldDiscoveryPolicy.russian(["iOS","Short"]))
    precondition(!GoldDiscoveryPolicy.languagePass(1,1))
    precondition(!GoldDiscoveryPolicy.languagePass(1,3))
    precondition(GoldDiscoveryPolicy.languagePass(2,3))
    print("Gold channel discovery planning, relevance, filters PASS")
}
try checkDiscovery()
"""
with tempfile.TemporaryDirectory() as tmp:
    source = Path(tmp) / "main.swift"
    source.write_text("import Foundation\nimport NaturalLanguage\n" + discovery + discovery_checks)
    binary = Path(tmp) / "test"
    subprocess.run(["swiftc", str(source), "-o", str(binary)], check=True)
    subprocess.run([str(binary)], check=True)

# Help topics have one direct, read-only navigation target per article.
import re
guide = native.split('private final class GoldgramHelpScreen:',1)[1].split('@objc(GoldgramAuthorSearchBridge)',1)[0]
routes = native.split('@objc(presentHelpFromController:open:)',1)[1].split('@objc(presentMediaCenterFromController:)',1)[0]
assert 'presentHelpFromController:open:' in mx_source and 'identifier:41] atIndex:0' in mx_source
assert 'goldgramOpenSection:identifier from:presenter' in mx_source and 'open(help, id)' in routes
assert 'isCurrentAccount(context)' in routes and 'weak help' in routes
ids = [int(x) for x in re.findall(r'Entry\(\.panel\((\d+)\)', guide)]
assert sorted(ids) == [0,3,4,5,6,20,21,22,23,24,25,26,27,28,29,30,31,32,33,34,35,36,37,38,39,40]
deep = re.findall(r'Entry\(\.(\w+),', guide)
assert sorted(deep) == sorted('discovery author channel compare comments model studio assistant memory detective radar time os universe mind internet'.split())
assert all('case .' + key + ':' in routes for key in deep)
assert 'words.allSatisfy' in guide and 'visibleGroups[indexPath.section].entries[indexPath.row]' in guide
assert 'open?(entry.target)' in guide and 'UserDefaults' not in guide
print('Goldgram Help: 26 dashboard targets and 16 direct links PASS')

# Gold research policies are the production implementations, compiled without UIKit.
research = native.split('// BEGIN GOLD_RESEARCH_V1\n',1)[1].split('// END GOLD_RESEARCH_V1',1)[0]
research_screen = native.split('private final class GoldResearchScreen:',1)[1].split('// MARK: - Goldgram Help',1)[0]
for mode in ('memory','detective','radar','time'):
    assert f'Entry(.{mode},' in guide
    assert f'case .{mode}: screen = GoldResearchScreen(context:context,mode:.{mode})' in routes
    assert f'researchButton(.{mode})' in native
for guard in ('GoldgramMediaEntry.eligible','GoldgramMediaEntry.autoRemoveAttributes','pluginPersonalSelection',
              'GoldgramIntelligenceEntry.rejection','goldgramAIAllowed','GoldgramAIQueryLease.acquire',
              'self.request == key','self.epoch == generation','GoldgramArchiveChanged','journalPurge',
              'GoldgramUnifiedIdentity.message(record) == id','self.active','completeFileProtection',
              'UIApplication.didEnterBackgroundNotification','GoldgramPersonalStore.url(account:accountId)',
              'GoldgramPublicAuthorScreen.openPublic','GoldgramIntelligenceScreen(context:context,ids:ids'):
    assert guard in research_screen, guard
for bad in ('joinChannel','sendMessage(','URLSession','skipRequestConfirmation','UserDefaults','sqlite3_'):
    assert bad not in research_screen
assert research_screen.count('.fetch(') == 1
assert '"role":"user","content":query' in research_screen
machine = research_screen.split('private func archive()',1)[1]
assert 'goldgram_personal_revisions_v1' in machine and 'goldgram_unified_search_v1' in machine
assert '.fetch(' not in machine and 'latestText' not in machine
research_cases = r'''
private func checkResearch() {
    typealias R = GoldResearch
    let words = R.words("Когда Вологда мост и МОСТ, где Вологда?")
    precondition(words == ["вологда","мост"])
    let a = Set(["one","two","three","four","five","six"])
    precondition(R.similar(a,a))
    precondition(!R.similar(a,Set(["one","two"])))
    func row(_ channel:Int64,_ time:Int64) -> R.Sample {
        R.Sample(source:channel,date:time,words:words)
    }
    func scan(_ values:[R.Sample]) -> [R.Burst] {
        R.bursts(values,now:100,window:10,minimum:3)
    }
    let fresh = [row(1,100),row(1,98),row(2,91)]
    precondition(scan(fresh).count == 1 && scan(fresh)[0].channels == 2)
    precondition(scan([row(1,99),row(1,97),row(1,94)]).isEmpty)
    precondition(scan([row(1,100),row(2,98),row(2,90),row(2,101)]).isEmpty)
    precondition(scan(fresh + [row(1,90),row(1,81)]).isEmpty)
    precondition(scan(fresh + [row(1,90),row(2,80)])[0].earlier == 1)
    let versions = [R.Revision(at:10,text:"before"),R.Revision(at:20,text:"after")]
    let s = R.Snapshot(sent:10,deleted:true,deletion:30,versions:versions,incomplete:false)
    precondition(s.state(at:9) == nil)
    precondition(s.state(at:10)?.1 == "before" && s.state(at:19)?.1 == "before")
    precondition(s.state(at:20)?.1 == "after" && s.state(at:30)?.0 == "Удалено к этому моменту")
    let gap = R.Snapshot(sent:1,deleted:false,deletion:0,versions:versions,incomplete:true)
    precondition(gap.state(at:5)?.0 == "Версия неизвестна")
    precondition(gap.state(at:20)?.0.contains("Неполная") == true)
}
checkResearch()
'''
with tempfile.TemporaryDirectory() as tmp:
    source = Path(tmp) / 'main.swift'
    binary = Path(tmp) / 'research'
    source.write_text("import Foundation\n" + research + research_cases)
    subprocess.run(["swiftc", str(source), "-o", str(binary)], check=True)
    subprocess.run([str(binary)], check=True)
print("Gold research navigation and privacy guards PASS")

# Evolution: check the shipped routes and compile the actual Foundation model.
evo = native.split('// BEGIN GOLD_EVOLUTION_MODEL\n',1)[1].split('// END GOLD_EVOLUTION_MODEL',1)[0]
desktop = native.split('private final class GoldDeskScreen:',1)[1].split('private final class GoldUniverseOptions:',1)[0]
universe = native.split('private final class GoldUniverseScreen:',1)[1].split('// BEGIN GOLD_RESEARCH_V1',1)[0]
for item in ('os','universe','mind','internet'):
    assert f'Entry(.{item},' in guide and f'case .{item}:' in routes
assert 'presentEvolutionFromController:open:' in mx_source and 'identifier:42 compact:NO' in mx_source
for marker in ('beginInteractiveMovementForItem','desk.wide','store.value.desks','store.manager().makeStudio()',
               'GoldgramFinanceLedger.totals','GoldgramAutomationStore.read','GoldUniverseScreen(store:store)'):
    assert marker in desktop, marker
for marker in ('GoldgramMediaEntry.eligible','GoldgramMediaEntry.autoRemoveAttributes','pluginPersonalSelection',
               'GoldgramIntelligenceEntry.rejection','.Spoiler','GoldDiscoveryPolicy.promo',
               'goldgramHistoryCursor','GoldgramIntelligenceScreen(context:', 'goldgramAIAllowed(account:',
               'self.serial == key','UIApplication.didEnterBackgroundNotification','GoldgramPublicAuthorScreen.openPublic',
               'ProcessInfo.processInfo.isLowPowerModeEnabled','ViewCountMessageAttribute','peer.id == id',
               'owner.seen.insert','done.insert','self.aiKey == key','UIApplication.didReceiveMemoryWarningNotification'):
    assert marker in universe, marker
for marker in ('joinChannel','sendMessage(','URLSession','skipRequestConfirmation','UserDefaults','sqlite3_','Timer('):
    assert marker not in universe, marker
assert 'main.messages.suffix(1)' in core and 'public var goldgramHistoryCursor' in core
mind = native.split('private final class GoldMindScreen:',1)[1].split('// BEGIN GOLD_EVOLUTION_MODEL',1)[0]
for item in ('GoldgramAIQueryLease.acquire', 'GoldgramAIQueryLease.release', 'goldgramAIAllowed(account:',
             'Rules.webSources(result)', 'webSearch:web', '.completeFileProtection', 'stop()', 'loaded.account == book.account'):
    assert item in mind, item
assert mind.count('self.editLibraryFile(name,') == 3
assert 'editor(name,text) { [weak self] value in' in mind
assert 'UIDocumentPickerViewController(documentTypes:' not in mind
assert 'UIDocumentPickerViewController(forOpeningContentTypes:types,asCopy:true)' in mind
assert 'personalConsent:{ direct && valid() }' in mind and 'webConsent:' not in mind
assert 'let direct = !web && !sensitive' in mind and 'var ask = false' in mind
for marker in ('GoldWorkspace.command(draft)', 'Data(contentsOf:url) == data', 'checkpoint(item,in:&next)', 'thread.webSearchEnabled != true', 'ou.run(presenter:self'):
    assert marker in mind, marker
for marker in ('GoldWorkspaceOU.drawer(', 'GoldWorkspaceOU.message(', 'GoldWorkspace.limit', 'pageCursor', 'pageData(page,root:',
               'let recentTurns = recent(d,automatic:adaptive,limit:pref.contextPairs)', 'adaptiveMind:adaptive', 'self.ou.run(presenter:self', 'options.ou ? "ou" : "ds"',
               'NLEmbedding.sentenceEmbedding', 'workspaceStudio(self.draft)', 'self.workEpoch == key', 'value.account == book.account'):
    assert marker in mind, marker
# G05.2 limits ordinary history to turns after the last project reply.
history = mind.split('let recentTurns = recent(d,automatic:adaptive,limit:pref.contextPairs)', 1)[1].split('let depth =', 1)[0]
assert 'let boundary = d.projectReplies?.last?.position ?? 0' in history
assert 'thread.turns = Array(recentTurns.suffix(max(0,turnCount(d)-boundary)))' in history
for marker in ('source.archive.readPage(ref)', 'self.ou.sourceBook()?.index.revision', 'item.count', 'local.pendingText = draft',
               'd.mixed != true', 'GoldWorkspace.terms(turn.answer)', 'self.workEpoch == key', 'trustRecall', 'StylePage(style:.insetGrouped)',
               'PHPickerConfiguration()', 'photo:photo', 'mindPhoto:photo', 'existing.id', 'self.reset(d.id)'):
    assert marker in mind, marker
assert "UIAlertController" not in mind.split("private func choose(_ title:",1)[1].split("private func edit(_ title:",1)[0]
for marker in ('guard ready, active,!temporary', 'value.united = nil', 'value.summaries?[key]?.auto = false',
               'if temporary {', 'book.dialogs = [item]', 'if !web && !temporary', 'case -1: self.balances()',
               'value.waiting >= 4', 'let initial = auto ? value.live : value.progress', 'pair.thumbnail == nil',
               'Rules.Document.requiresConfirmation(text)', 'self.memoryKey == scope', 'self.memo.auto',
               'let other = united ?', 'self.acceptBatch(part,facts', 'c.titleLineBreakMode = .byWordWrapping'):
    assert marker in mind, marker
assert 'Self.gold' not in mind and 'GoldMindScreen.gold' not in mind
pair = mind.split('private func startPair(',1)[1]
assert pair.index('if search && links.isEmpty') < pair.index('self.ou.run(')
assert 'history:[]' in pair and 'providerNote' not in pair and 'markdown(' not in pair
evo += native.split('// BEGIN GOLD_WORKSPACE_MODEL',1)[1].split('// END GOLD_WORKSPACE_MODEL',1)[0]
assert 'Архив изменился. Обновите срез.' not in native
assert store_source.count('"journalScopes":') == 2
assert purge.index('archiveSQL("COMMIT;"') < purge.index('didCommit(scopes)')
handler = native.split('private func archiveChanged(_ note:Notification)',1)[1].split('private func cancel()',1)[0]
for marker in ('self.accountId == account', 'self.snapshotIDs', 'self.invalidated', 'contentOffset'):
    assert marker in handler
assert 'self.when =' not in handler and 'self.end =' not in handler
assert 'self.clear()' not in handler and 'self.cancel()' not in handler
evo += native.split('// BEGIN GOLD_SNAPSHOT_POLICY',1)[1].split('// END GOLD_SNAPSHOT_POLICY',1)[0]
evo += native.split('// BEGIN GOLD_MIND_POLICY',1)[1].split('// END GOLD_MIND_POLICY',1)[0]
evo += native.split('// BEGIN GOLD_DEVELOPER_POLICY',1)[1].split('// END GOLD_DEVELOPER_POLICY',1)[0]
assert 'if candidates.isEmpty && known.isEmpty' in native and 'return true' in native.split('if candidates.isEmpty && known.isEmpty',1)[1].split('}',1)[0]
for guard457 in ('"force":false','guard latest == expected', 'guard completeListing', 'ou.run(presenter:self', 'Rules.request(thread:thread', 'self.publish(changes,message)', 'self.lease == slot','Goldgram.GitHub.v1','self.staged.removeAll()', 'key.read()', 'name:"head_sha"', 'GoldDeveloper(account:page.account'):
    assert guard457 in native, guard457
evo_checks = r'''
private func checkEvolution() throws {
    let ids = (1...30).map { "channel/\($0)" }
    precondition(GoldSnapshotPolicy.affected(ids,removed:["other/5"],account:1,owner:1).isEmpty)
    precondition(GoldSnapshotPolicy.affected(ids,removed:["channel/5"],account:2,owner:1).isEmpty)
    let affected = GoldSnapshotPolicy.affected(ids,removed:["channel/5","channel/30"],account:1,owner:1)
    precondition(affected == [4,29])
    var kept = ids
    for i in affected.reversed() { kept.remove(at:i) }
    precondition(kept.count == 28 && kept[4] == "channel/6" && kept.last == "channel/29")
    precondition(GoldMindPolicy.intent("Проверь новость") == "Gold Detective")
    precondition(GoldMindPolicy.intent("Найди каналы") == "Подбор каналов")
    precondition(GoldMindPolicy.instruction(source:1,period:2,date:Date()).contains("site:github.com"))
    typealias Dev457 = GoldDeveloperPolicy
    let deep45 = Dev457.Choice(ou:false,model:"deepseek-v4-pro",effort:nil)
    let names45 = ["deepseek-v4-pro","deepseek-flash"]
    let quick45 = Dev457.choose("Что это?",deep45,names45,[])
    precondition(quick45.model == "deepseek-flash" && quick45.effort == .instant && !quick45.ou)
    let hard45 = Dev457.choose("Сделай рефакторинг",deep45,names45,[])
    precondition(hard45.model == "deepseek-v4-pro" && hard45.effort == .max)
    let id45 = "deepseek-v4.1-flash-1214-uncensored"
    let ou45 = Dev457.Choice(ou:true,model:id45,effort:nil)
    let chosen45 = Dev457.choose("Исправь поиск",ou45,[],[id45,id45+"-thinking"])
    precondition(chosen45.ou && chosen45.model == id45+"-thinking" && chosen45.effort == .high)
    precondition(Dev457.Verdict.parse("ok") == nil)
    precondition(Dev457.Verdict.parse(#"{"approved":false,"summary":"ошибка"}"#)?.approved == false)
    precondition(Dev457.Verdict.parse(#"{"approved":true,"summary":"проверено"}"#)?.approved == true)
    let sample46 = String(repeating:"я🍎\n",count:2500)
    let pieces46 = Dev457.chunks(sample46)!
    precondition(pieces46.count > 1 && pieces46.joined() == sample46 && pieces46.allSatisfy { $0.utf8.count <= 7000 })
    precondition(Dev457.chunks(String(repeating:"x",count:56001)) == nil)
    let point47 = Dev457.Point(branch:"main",commit:"b",parent:"a",tree:"abc")
    precondition(point47.matches("main","b","a","abc"))
    precondition(!point47.matches("main","c","a","abc"))
    precondition(!point47.matches("other","b","a","abc"))
    precondition(!point47.matches("main","b","a","def"))
    precondition(Dev457.cacheLabel([:]) == "нет данных")
    precondition(Dev457.cacheLabel(["prompt_cache_hit_tokens":12,"prompt_tokens":10]) == "нет данных")
    precondition(Dev457.cacheLabel(["prompt_cache_hit_tokens":3,"prompt_tokens":8]) == "3 из 8 токенов")
    var quota44 = Dev457.Meter()
    quota44.limit = 1
    precondition(quota44.reserve(10))
    precondition(!quota44.reserve(10))
    let persisted44 = try JSONEncoder().encode(quota44)
    var restored44 = try JSONDecoder().decode(Dev457.Meter.self,from:persisted44)
    precondition(!restored44.reserve(10) && restored44.reserve(11))
    restored44.limit = 0
    precondition(!restored44.reserve(12))
    precondition(Dev457.sourceAllowed("Sources/Model.swift"))
    precondition(!Dev457.sourceAllowed(".github/workflows/build.yml"))
    precondition(!Dev457.sourceAllowed("secrets/test.py"))
    let ref43 = String(repeating:"a",count:40)
    let run43:[String:Any] = ["workflow_id":362456059,"id":123,"head_branch":Dev457.sourceBranch,"name":"Gold Next CI","head_sha":ref43]
    precondition(Dev457.watchdog(Dev457.home,Dev457.sourceBranch,ref43,run43) == "/watch https://github.com/sviridovski/Telegram-iOS/actions/runs/123")
    precondition(Dev457.watchdog("other/project",Dev457.sourceBranch,ref43,run43) == nil)
    precondition(Dev457.watchdog(Dev457.home,Dev457.docsBranch,ref43,run43) == nil)
    precondition(Dev457.watchdog(Dev457.home,Dev457.sourceBranch,"stale",run43) == nil)
    var job43:[String:Any] = ["status":"completed","conclusion":"failure","steps":[[String:Any]]()]
    precondition(!Dev457.unassigned(job43))
    job43["runner_id"] = NSNull()
    job43["runner_name"] = NSNull()
    precondition(Dev457.unassigned(job43))
    job43["steps"] = [["started_at":"2026","conclusion":"failure"]]
    precondition(!Dev457.unassigned(job43))
    job43["steps"] = [[String:Any]]()
    job43["runner_id"] = 10
    precondition(!Dev457.unassigned(job43))
    let baseDepth = "deepseek-v4.1-flash-1214-uncensored"
    precondition(GoldReasoningDepth.high.variant(baseDepth) == baseDepth+"-thinking")
    precondition(GoldReasoningDepth.instant.variant(baseDepth+"-thinking") == baseDepth)
    precondition(GoldReasoningDepth.max.variant("custom") == "custom")
    precondition(GoldReasoningDepth.key("1",true,"x") != GoldReasoningDepth.key("1",false,"x"))
    precondition(GoldReasoningDepth.direct("original",nil) == "original")
    for d in GoldReasoningDepth.allCases {
        for ou in [true,false] {
            let data = d.apply(Data(#"{"model":"deepseek-v4.1-flash-1214-uncensored","stream":true,"reasoning_effort":"high"}"#.utf8),ou:ou)!
            let obj = try JSONSerialization.jsonObject(with:data) as! [String:Any]
            precondition(obj["stream"] as? Bool == true)
            precondition((obj["reasoning_effort"] as? String) == (d == .instant ? nil : d.rawValue.lowercased()))
            let thinking = (obj["thinking"] as? [String:String])?["type"]
            precondition(thinking == (ou ? nil : (d == .instant ? "disabled" : "enabled")))
        }
    }
    precondition(Dev457.newPath("docs/goldgram/Notes.md","docs/",["docs/goldgram"]))
    precondition(!Dev457.newPath("docs/goldgram/Notes.md","docs/",["docs/goldgram","docs/goldgram/notes.md"]))
    precondition(!Dev457.newPath("docs/goldgram/../Notes.md","docs/",["docs/goldgram"]))
    precondition(!Dev457.newPath("submodules/A/Test.swift","",[]))
    var journal42 = Dev457.Journal()
    precondition(!journal42.autoDocs && journal42.files == 10 && journal42.calls == 5)
    journal42.level = 1
    precondition(journal42.files == 30 && journal42.calls == 15)
    journal42.level = 2
    precondition(journal42.files == 100 && journal42.calls == 40)
    journal42.level = 3
    journal42.custom = 1000
    precondition(journal42.calls == 200)
    journal42.add("CI ok")
    journal42.add("CI ok")
    journal42.add("github_pat_0123456789example")
    precondition(journal42.events == ["CI ok"])
    let encoded42 = try JSONEncoder().encode(journal42)
    let decoded42 = try JSONDecoder().decode(Dev457.Journal.self,from:encoded42)
    precondition(decoded42.events == journal42.events)
    precondition(decoded42.points == nil && decoded42.dual == nil && decoded42.smart == nil)
    journal42.points = [point47]
    journal42.smart = true
    journal42.dual = true
    let data47 = try JSONEncoder().encode(journal42)
    let journal47 = try JSONDecoder().decode(Dev457.Journal.self,from:data47)
    precondition(journal47.points?.first?.commit == "b" && journal47.smart == true && journal47.dual == true)
    precondition(Dev457.clip("Бро🍎",6) == "Бро")
    precondition(Dev457.matches("swift Swift CHAT",["swift","chat","other"]) == 2)
    let first42 = Dev457.checkpoint("# Heading\nKeep","Alpha",true)!
    let second42 = Dev457.checkpoint(first42,"Beta",true)!
    precondition(second42.hasSuffix("Keep") && second42.contains("Beta") && !second42.contains("Alpha"))
    precondition(Dev457.checkpoint(first42,"Beta",false)!.contains("Alpha"))
    precondition(Dev457.checkpoint("","Beta",true) == nil)
    precondition(Dev457.checkpoint(first42,"<!-- gold-developer-end -->",true) == nil)
    precondition(Dev457.route("Бро, на чём остановились?") == "resume")
    precondition(Dev457.route("Покажи статус сборки") == "ci")
    precondition(Dev457.route("Добавь кнопку") == "edit")
    precondition(Dev457.route("Что делает функция?") == "read")
    let devFiles = ["one","two"].map { Dev457.File(path:$0+".swift",mode:"100644",original:$0,text:$0) }
    let devReply = #"{"summary":"ok","edits":[{"file":0,"before":"one","after":"1"},{"file":1,"before":"two","after":"2"}]}"#
    precondition(Dev457.applyPlan(devReply,devFiles,["one","two"])?.1.map { $0.text } == ["1","2"])
    precondition(Dev457.applyPlan(devReply,devFiles,["one","hidden"]) == nil)
    precondition(Dev457.applyPlan(devReply,devFiles,["one"]) == nil)
    let duplicate = Dev457.File(path:"a.swift",mode:"100644",original:"one one",text:"one one")
    precondition(Dev457.applyPlan(devReply,[duplicate,devFiles[1]],["one","two"]) == nil)
    precondition(Dev457.excerpt("привет",[],5).utf8.count <= 5)
    let diagnosis = Dev457.diagnose("time /Users/runner/work/Telegram-iOS/Telegram-iOS/submodules/A/File.swift:42:9: error: missing argument")
    precondition(diagnosis.1?.path == "submodules/A/File.swift" && diagnosis.1?.line == 42)
    precondition(Dev457.diagnose("##[error]Internal Server Error").1 == nil)
    precondition(Dev457.diagnose("../secret.swift:5: error: bad").1 == nil)
    precondition(Dev457.diagnose("A.swift:0: error: bad").1 == nil)
    precondition(Dev457.package("Swiftgram-13.2-gold-next-Mx-1.0.0"))
    precondition(!Dev457.package("Swiftgram-dSYMs-abc") && !Dev457.package("goldgram-ci-native-1"))
    let sampleCI:NSString = "🍎\r\nб\nc"
    precondition(Dev457.window(sampleCI,2)?.length == sampleCI.length)
    precondition(Dev457.window(sampleCI,4) == nil)
    precondition(Dev457.repo("owner/project") && !Dev457.repo("host/owner/project"))
    precondition(Dev457.branch("fix/issue-12") && !Dev457.branch("../main"))
    precondition(!Dev457.safe("dir/.env.local") && !Dev457.safe("dir/../key"))
    let file457 = Dev457.File(path:"Sources/A.swift",mode:"100755",original:"a\nb",text:"a\nc")
    precondition(Dev457.tree([file457])?.first?["mode"] == "100755")
    precondition(Dev457.tree([file457,file457]) == nil)
    precondition(Dev457.diff(file457).contains("- b\n+ c"))
    precondition(Dev457.replacement(#"{"replacement":"ABC"}"#) == "ABC")
    precondition(Dev457.replacement("bad JSON") == nil)
    precondition(Dev457.replacement(#"{"replacement":"github_pat_0123456789example"}"#) == nil)
    precondition(GoldWorkspace.limit == 268435456)
    var summary452 = GoldWorkspace.Memory()
    let record452 = GoldWorkspace.Memory.Proposal(section:"Поездки",subject:"Маршрут",text:"Север")
    precondition(summary452.merge(record452,manual:false))
    precondition(summary452.context("Маршрут поездки",limit:200).contains("Север"))
    precondition(summary452.context("Музыка",limit:200).isEmpty)
    precondition(summary452.context("Маршрут",limit:3).isEmpty)
    precondition(summary452.merge(.init(section:"Поездки",subject:"маршрут",text:"Восток"),manual:true))
    precondition(!summary452.merge(record452,manual:false))
    precondition(summary452.entries.count == 1 && summary452.entries[0].history.count == 1)
    summary452.forget(summary452.entries[0].id)
    let storage452 = try JSONEncoder().encode(summary452)
    var saved452 = try JSONDecoder().decode(GoldWorkspace.Memory.self,from:storage452)
    precondition(saved452.entries.isEmpty && !saved452.merge(record452,manual:false))
    precondition(saved452.merge(record452,manual:true))
    precondition(!saved452.merge(.init(section:"",subject:"",text:""),manual:false))
    precondition(GoldWorkspace.continuation("Бро, продолжаем обсуждать Поездку!") == "поездку")
    precondition(GoldWorkspace.continuation("Продолжим: Ёж 42") == "еж 42")
    precondition(GoldWorkspace.continuation("Не продолжим пока") == nil)
    precondition(GoldWorkspace.resolve("еж 42 дальше",["еж","еж 42"]) == "еж 42")
    precondition(GoldWorkspace.resolve("ежик",["еж"]) == nil)
    precondition(GoldWorkspace.continuation("/topic О море") == "о море")
    precondition(GoldWorkspace.matchesKey("еж 42 дальше","еж 42"))
    precondition(!GoldWorkspace.matchesKey("еж 423","еж 42"))
    precondition(GoldWorkspace.clipped("Я🌍!",5) == "Я")
    precondition(GoldWorkspace.clipped("Я🌍!",6) == "Я🌍")
    precondition(GoldWorkspace.topic("Бро, начинаем говорить о путешествиях") == "о путешествиях")
    precondition(GoldWorkspace.terms("путешествиях").contains("путеш"))
    precondition(!GoldWorkspace.terms("о машинах").isDisjoint(with:GoldWorkspace.terms("автомобиль")))
    precondition(GoldWorkspace.terms("привет давай поговорим").isEmpty)
    precondition(GoldWorkspace.terms(String(repeating:"текст ",count:200)+"телескоп").contains("телес"))
    precondition(GoldWorkspace.remember("Запомни, что ответ нужен краткий") == "ответ нужен краткий")
    precondition(GoldWorkspace.remember("Как запомнить пароль?") == nil)
    var directory = GoldWorkspace.Folder()
    let lastID = UUID()
    for i in 1...8 { directory.checkpoint(id:lastID,title:"A",model:"OU",question:"Q",answer:"A",count:i) }
    let disk = try JSONEncoder().encode(directory)
    let decoded = try JSONDecoder().decode(GoldWorkspace.Folder.self,from:disk)
    precondition(decoded.last == lastID && decoded.documents["START_HERE.md"]?.count == 5)
    precondition(decoded.documents["START_HERE.md"]?.last?.version == 8)
    precondition(GoldWorkspace.name("../file") == nil && GoldWorkspace.name("notes") == "notes.md")
    precondition(GoldWorkspace.command("Сохрани всё") == "save" && GoldWorkspace.command("/continue") == "resume")
    precondition(GoldWorkspace.command("Привет") == nil && GoldWorkspace.lengths.count == 4)
    typealias E = GoldEvolution
    var state = E.Settings(account:123)
    precondition(state.valid && state.desks.count == 2)
    state.desks[0].tiles.reverse()
    state.desks[0].wide.insert(.plugins)
    state.page = 1
    state.interests = ["космос"]
    let encoded = try JSONEncoder().encode(state)
    let restored = try JSONDecoder().decode(E.Settings.self,from:encoded)
    precondition(restored.page == 1 && restored.desks[0].wide.contains(.plugins) && restored.interests == ["космос"])
    state.desks[0].tiles.append(.plugins)
    precondition(!state.valid)
    state = restored
    for i in 1...300 {
        state.visit(.init(channel:5,message:Int32(i),date:Double(i)))
        state.vote("p\(i)",words:["космос","\(i)"],positive:false)
    }
    precondition(state.valid && state.visits.count == 240 && state.hidden.count == 240 && state.feedback.count <= 256)
    state.visit(.init(channel:5,message:299,date:999))
    precondition(state.visits.count == 240 && state.visits.first?.key == "5/299")
    state.history = false
    state.visit(.init(channel:6,message:299,date:1000))
    precondition(state.visits.first?.key == "5/299")
    func score(_ mode:Int,_ time:Int32,_ views:Int?,_ interest:Int,_ repeats:Int) -> Double {
        E.rank(mode:mode,date:time,views:views,interest:interest,preference:0,seen:false,repeats:repeats)
    }
    precondition(score(0,100,1,1,0) > score(0,200,100,0,0))
    precondition(score(1,100,120,0,0) > score(1,200,nil,1,0))
    precondition(score(2,200,0,0,0) > score(2,100,100,1,0))
    precondition(score(3,100,0,0,10) > score(3,200,100,1,100))
}
try checkEvolution()
'''
with tempfile.TemporaryDirectory() as tmp:
    source = Path(tmp) / 'main.swift'
    binary = Path(tmp) / 'evolution'
    source.write_text("import Foundation\n" + evo + evo_checks)
    subprocess.run(["swiftc", str(source), "-o", str(binary)], check=True)
    subprocess.run([str(binary)], check=True)
print("Goldgram Evolution source guards PASS")
