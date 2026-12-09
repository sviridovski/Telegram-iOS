#!/usr/bin/env python3
"""Goldgram #72: real read-only archive SQL, category scoping and uncertainty."""
from pathlib import Path
import re
import sqlite3

src = Path(__file__).with_name("GoldgramHistoryStore.swift").read_text()
def sql(name):
    match = re.search(r"private static let " + name + r' = """\n(.*?)\n    """', src, re.S)
    assert match, name
    return match.group(1)

def schema(name):
    match = re.search(r"private static let " + name + r' = """\n(.*?)\n    """', src, re.S)
    assert match, name
    return match.group(1)

assert '@objc(GoldgramArchiveReader)' in src
assert "SQLITE_OPEN_READONLY" in src
assert 'GoldgramHistoryStore.enqueueArchiveWork' in src
assert 'MxLastKnownUserId' in src  # explicitly rejected in the data contract
assert "observed ? text(stmt, 3) : NSNull()" in src
assert "query_only = ON" in src

def setup():
    db = sqlite3.connect(":memory:")
    db.executescript(schema("schemaV1"))
    db.executescript(schema("schemaV2"))
    db.execute("PRAGMA user_version = 2")
    return db

a, b = setup(), setup()
for db in (a, b):
    for kind, peer in ((0, 10), (1, 20), (2, 20), (3, 20)):
        db.execute("INSERT INTO dialogs(peer_kind,peer_id) VALUES (?,?)", (kind, peer))
        db.execute("""INSERT INTO messages
            (peer_kind,peer_id,message_id,original_text,original_observed,first_seen_at,last_seen_at)
            VALUES (?,?,7,'Начало',1,100,200)""", (kind, peer))
        db.execute("""INSERT INTO events
            (peer_kind,peer_id,message_id,event_kind,source,event_key,observed_at)
            VALUES (?,?,7,1,'goldgram_native_live_v2',?,200)""", (kind, peer, f"test-{kind}-{peer}"))
a.execute("""INSERT INTO revisions
    (peer_kind,peer_id,message_id,version_index,content,observed_at)
    VALUES (0,10,7,0,'Начало',100)""")
a.execute("""INSERT INTO revisions
    (peer_kind,peer_id,message_id,version_index,content,observed_at)
    VALUES (0,10,7,1,'Редакция',200)""")
b.execute("UPDATE messages SET original_text = 'Другой аккаунт' WHERE peer_kind=0")

dialog_sql = sql("dialogsSQL")
message_sql = sql("messagesSQL")
def dialogs(db, kinds, limit=30, offset=0):
    return db.execute(dialog_sql, (*kinds, limit, offset)).fetchall()
def messages(db, kind, peer, limit=30, offset=0):
    return db.execute(message_sql, (kind, peer, limit, offset)).fetchall()

assert [(r[0], r[1]) for r in dialogs(a, (0,0))] == [(0,10)]
assert {r[0] for r in dialogs(a, (1,2))} == {1,2}
assert [(r[0],r[1]) for r in dialogs(a, (3,3))] == [(3,20)]
assert len(dialogs(a,(1,2), limit=1)) == 1
assert len(dialogs(a,(1,2), limit=1, offset=1)) == 1
assert messages(a, 0, 10)[0][10:13] == ("Редакция", 2, "Начало")
assert messages(a, 1, 20)[0][0:3] == (1,20,7)
assert messages(a, 2, 20)[0][0:3] == (2,20,7)
assert messages(b,0,10)[0][3] == "Другой аккаунт"
assert messages(a,0,10)[0][3] == "Начало"
# #139: a catch-up record without a verified original must be hidden by
# #138's archive filter, but the underlying SQLite evidence stays untouched.
a.execute("UPDATE messages SET original_observed=0 WHERE peer_kind=0")
assert messages(a,0,10) == []
assert dialogs(a,(0,0)) == []
assert a.execute("""SELECT original_text, original_observed FROM messages
    WHERE peer_kind=0 AND peer_id=10 AND message_id=7""").fetchone() == ("Начало", 0)
# If a genuine baseline is later confirmed, it becomes visible without
# recreating the archive or changing another account's history.
a.execute("UPDATE messages SET original_observed=1 WHERE peer_kind=0")
assert messages(a,0,10)[0][4] == 1
assert dialogs(a,(0,0))[0][2] == 1
assert messages(b,0,10)[0][3] == "Другой аккаунт"
print("Goldgram #139 reader: scoped, paginated, verified originals only, durable hidden records OK")


# #254: exercise the actual local-search SQL template extracted from Swift.
# Python's Unicode normalization stands in for the Foundation scalar here;
# the production callback is separately compiled by the existing Swift CI.
import unicodedata

def fold(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.casefold())
                   if not unicodedata.combining(c))

def contains(body, needle):
    return int(body is not None and needle is not None and fold(needle) in fold(body))

local = src.split("private static func readLocalSearch(", 1)[1].split("private static func read(", 1)[0]
template = re.search(r'let sql = """\n(.*?)\n        """', local, re.S).group(1)
original_match = re.search(r'let originalMatch = "(.*?)"', local).group(1)
revision_match = re.search(r'let revisionMatch = """\n(.*?)\n        """', local, re.S).group(1)
edit_pred = sql("fastEditPredicate")
delete_pred = sql("fastDeleteEventPredicate")
visible_code = src.split("private static var fastVisiblePredicate:", 1)[1].split("private static var fastSelectColumns:", 1)[0]
has_body = re.search(r'let hasBody = """\n(.*?)\n        """', visible_code, re.S).group(1)
reliable = re.search(r'let reliable = """\n(.*?)\n        """', visible_code, re.S).group(1)
reliable = reliable.replace(r"\(fastDeleteEventPredicate)", delete_pred)
visible = f"({has_body} AND {reliable} AND (m.is_deleted=1 OR {delete_pred} OR {edit_pred}))"
projection = message_sql.split("FROM messages m\n", 1)[0]
newest = "COALESCE((SELECT MAX(e.observed_at) FROM events e WHERE e.peer_kind=m.peer_kind AND e.peer_id=m.peer_id AND e.message_id=m.message_id), m.last_seen_at)"
deleted = f"(m.is_deleted=1 OR {delete_pred})"

def search(db, needle="", scope=(), event=0, since=0, author=None, limit=30, offset=0, fast=False, sent_date=False, message_id=None, until=0, sort_mode=0):
    db.create_function("goldgram_contains_v1", 2, contains, deterministic=True)
    source = ("goldgram_ui_fast_rows_v1 f JOIN messages m ON m.peer_kind=f.peer_kind AND m.peer_id=f.peer_id AND m.message_id=f.message_id"
              if fast else "messages m")
    where = ["f.visible=1" if fast else visible, "m.peer_kind IN (0,1,2,3)",
             f"(terms.needle='' OR {original_match} OR EXISTS (SELECT 1 FROM revisions sr WHERE {revision_match}))"]
    params = [needle]
    if scope:
        where.append("(" + " OR ".join("(m.peer_kind=? AND m.peer_id=?)" for _ in scope) + ")")
        params += [v for pair in scope for v in pair]
    if message_id is not None:
        where.append("m.message_id=?")
        params.append(message_id)
    if event == 1:
        where.append("f.edited=1" if fast else edit_pred)
    if event == 2:
        where.append("f.deleted=1" if fast else deleted)
    date = "f.newest_at" if fast else newest
    if since:
        where.append(("m.sent_at" if sent_date else date) + ">=?")
        params.append(since)
    if until:
        where.append(("m.sent_at" if sent_date else date) + "<=?")
        params.append(until)
    if author:
        where.append("m.sender_kind=? AND m.sender_id=?")
        params += list(author)
    ordering = ("(m.sent_at IS NULL OR m.sent_at<=0) ASC, m.sent_at " + ("ASC" if sort_mode == 2 else "DESC")) if sort_mode in (1, 2) else date + " DESC"
    query = template
    for key, value in {
        r"\(projection[0])": projection, r"\(originalMatch)": original_match,
        r"\(revisionMatch)": revision_match, r"\(source)": source,
        r'\(predicates.joined(separator: " AND "))': " AND ".join(where), r"\(ordering)": ordering
    }.items():
        assert key in query, key
        query = query.replace(key, value)
    assert r"\(" not in query, query
    return db.execute(query, (*params, limit + 1, offset)).fetchall()

# Real fixtures: original, intermediate-only match, latest text, deletion,
# another peer kind with same raw author ID, hidden unverified edit and account.
a.execute("UPDATE messages SET sender_kind=0,sender_id=42 WHERE peer_kind=0")
a.execute("UPDATE messages SET sender_kind=3,sender_id=42 WHERE peer_kind=3")
a.execute("UPDATE messages SET original_observed=0 WHERE peer_kind=1")
a.execute("UPDATE messages SET is_deleted=1 WHERE peer_kind=2")
a.execute("""INSERT INTO events(peer_kind,peer_id,message_id,event_kind,source,event_key,observed_at)
             VALUES (2,20,7,2,'goldgram_native_live_v2','test-delete-254',500)""")
a.execute("""INSERT INTO revisions(peer_kind,peer_id,message_id,version_index,content,observed_at)
             VALUES (0,10,7,2,'Ещё 100%_ готово',300),(0,10,7,3,'Финал',400)""")
a.execute("""INSERT INTO events(peer_kind,peer_id,message_id,event_kind,source,event_key,observed_at)
             VALUES (0,10,7,1,'goldgram_native_live_v2','test-edit-254',400)""")
a.execute("""CREATE TABLE goldgram_ui_fast_rows_v1(
             peer_kind INTEGER,peer_id INTEGER,message_id INTEGER,
             visible INTEGER,edited INTEGER,deleted INTEGER,newest_at INTEGER)""")
a.execute(f"""INSERT INTO goldgram_ui_fast_rows_v1
              SELECT m.peer_kind,m.peer_id,m.message_id,
              CASE WHEN {visible} THEN 1 ELSE 0 END,
              CASE WHEN {edit_pred} THEN 1 ELSE 0 END,
              CASE WHEN {deleted} THEN 1 ELSE 0 END,{newest} FROM messages m""")
a.execute("PRAGMA query_only=ON")
before = a.total_changes

def ids(rows):
    return [tuple(row[:3]) for row in rows]

for fast in (False, True):
    matches = search(a, "ЕЩЕ 100%_", fast=fast)
    assert ids(matches) == [(0,10,7)] and matches[0][18] == "Ещё 100%_ готово"
    assert matches[0][10] == "Финал", "intermediate match must not replace latest text"
    assert search(a, "100%X", fast=fast) == [], "literal wildcard characters"
    assert ids(search(a, "начало", author=(0,42), fast=fast)) == [(0,10,7)]
    assert ids(search(a, "начало", author=(3,42), fast=fast)) == [(3,20,7)]
    assert ids(search(a, event=2, fast=fast)) == [(2,20,7)]
    assert ids(search(a, event=1, since=400, fast=fast)) == [(2,20,7),(0,10,7)]
    assert ids(search(a, scope=((3,20),), fast=fast)) == [(3,20,7)]
    assert ids(search(a, scope=((0,10),(3,20)), fast=fast)) == [(0,10,7),(3,20,7)]
    assert (1,20,7) not in ids(search(a, fast=fast)), "hidden unverified edit"
    assert ids(search(a, fast=fast, limit=1)) == [(2,20,7),(0,10,7)]
    assert ids(search(a, fast=fast, limit=1, offset=1)) == [(0,10,7),(3,20,7)]
assert search(b, "ЕЩЕ 100%_") == [], "account A content cannot appear in B"
assert a.total_changes == before, "search must not mutate archive"
print("Goldgram #254 search: fast/fallback SQL, Unicode literal, intermediate match, filters, paging and account isolation OK")


# #255: unified mode uses send time consistently, while standalone archive
# retains its event-time filter. Unknown send time must not match a date.
a.execute("PRAGMA query_only=OFF")
a.execute("UPDATE messages SET sent_at=150 WHERE peer_kind=0")
a.execute("UPDATE messages SET sent_at=450 WHERE peer_kind=2")
a.execute("UPDATE messages SET sent_at=NULL WHERE peer_kind=3")
a.execute("PRAGMA query_only=ON")
for fast in (False, True):
    assert ids(search(a, since=400, sent_date=True, fast=fast)) == [(2,20,7)]
    assert ids(search(a, since=400, sent_date=False, fast=fast)) == [(2,20,7),(0,10,7)]
assert '@_cdecl("goldgram_unified_search_v1")' in src
assert "sentDateFilter: true, completion: finish" in src
native = (Path(__file__).resolve().parents[2] / "submodules/ChatListUI/Sources/GoldgramAuthorSearch.swift").read_text()
assert "case 2, 3: namespace = Namespaces.Peer.CloudChannel" in native
assert "Set(remoteRows.keys).union(localRows.keys)" in native
assert "allowed.contains(message.id.peerId)" in native
assert "message.author?.id == requestedAuthor" in native
assert "presentGhostPickerFromController" in native and "Добавить исключение?" in native
assert "goldgram_unified_search_v1" in native and "goldgram_unified_metadata_v1" in native
print("Goldgram #255 unified search: sent-date and event-date separation, unknown dates, identity and bridge guards OK")


# #257: bookmarked exact identity must never resolve another dialog with
# the same message ID, including basic-group/channel namespace collision.
for fast in (False, True):
    assert ids(search(a, scope=((0,10),), message_id=7, fast=fast)) == [(0,10,7)]
    assert ids(search(a, scope=((2,20),(3,20)), message_id=7, fast=fast)) == [(2,20,7),(3,20,7)]
    assert search(a, scope=((1,20),), message_id=7, fast=fast) == []
    assert search(a, scope=((0,10),), message_id=999, fast=fast) == []
assert 'predicates.append("m.message_id=?")' in src
assert "scope.allSatisfy" in src
print("Goldgram #257 exact visible archive lookup: peer namespace, message ID and hidden-row guards OK")


# #259: inclusive sent-time upper bound; unknown dates excluded on bounds
# and sorted after known dates. Existing event-time ordering is unchanged.
for fast in (False, True):
    assert ids(search(a, since=150, until=150, sent_date=True, sort_mode=1, fast=fast)) == [(0,10,7)]
    assert ids(search(a, since=151, until=450, sent_date=True, sort_mode=2, fast=fast)) == [(2,20,7)]
    assert ids(search(a, sort_mode=2, fast=fast)) == [(0,10,7),(2,20,7),(3,20,7)]
    assert ids(search(a, sort_mode=1, fast=fast)) == [(2,20,7),(0,10,7),(3,20,7)]
print("Goldgram #259 date range and ordered archive pages OK")

# Archive Reliability 2.0: foreground lifecycle wiring, not a new polling loop.
binding = src.split('public func goldgramBindActiveAccountV1(', 1)[1].split('// Goldgram #75', 1)[0]
assert binding.index('GoldgramArchiveReader.updateSelectedAccount(id)') < binding.index('GoldgramLiveBridge.shared.selectedAccountDidBind(id)')
bridge = src.split('final class GoldgramLiveBridge:', 1)[1]
selected = bridge.split('func selectedAccountDidBind(', 1)[1].split('@objc private func activated()', 1)[0]
assert 'guard account == max(0, id)' in selected
assert 'running != account || !isEnabled(account: running)' in selected
assert selected.index('stop()') < selected.index('guard account > 0, isEnabled(account: account)')
assert selected.index('UIApplication.shared.applicationState == .active') < selected.index('start(account: account)')
assert 'guard runningAccount != account || timer == nil else { return }' in selected
assert 'poll()' not in selected and 'renewSession' not in selected
activation = bridge.split('@objc private func activated()', 1)[1].split('func pollNow()', 1)[0]
assert 'selectedAccountDidBind(GoldgramArchiveReader.activeAccountId()?.int64Value ?? 0)' in activation
assert 'poll()' in activation
assert bridge.count('repeating: .seconds(12)') == 1
poll = bridge.split('private func poll()', 1)[1].split('func urlSession(', 1)[0]
assert 'isEnabled(account: account)' in poll
assert poll.index('self.isEnabled(account: account)') < poll.index('GoldgramHistoryStore.importPhone8Bundle')
assert 'self.runToken == ticket' in poll
stop = bridge.split('func stop()', 1)[1].split('func disable(', 1)[0]
assert 'runToken &+= 1' in stop and 'timer?.cancel()' in stop and 'session?.invalidateAndCancel()' in stop
assert 'Cursor' not in stop and 'removeObject' not in stop
print("Goldgram Archive Reliability: account binding / foreground / existing timer source guards passed")


# Bridge Routing 2.0: source guards and real pure Swift policy fixture.
routes = src.split("enum GoldgramLiveRoutePolicy {", 1)[1].split("final class GoldgramLiveBridge:", 1)[0]
assert 'static func validated(' in routes
assert 'Set(enabled).count == enabled.count' in routes
assert 'index >= 2' in routes
assert 'String(p) == String(parts[1])' in routes
assert 'remoteRetryAt[$0]' in routes
assert 'wifi && now >= localRetryAt' in routes
assert 'routesV2' in bridge and 'manualRouteV2' in bridge
assert 'return ["", "", "", ""]' in bridge
assert 'storeManualHost(routes[0], account: account)' in bridge
route_save = bridge.split('func saveRoutes(', 1)[1].split('func selectManualRoute(', 1)[0]
assert 'activeAccountId()?.int64Value == account' in route_save
assert 'GoldgramLiveRoutePolicy.validated(inputs)' in route_save
assert 'Cursor' not in route_save and 'storeSecret' not in route_save
refresh = bridge.split('private func refreshRoute(', 1)[1].split('func saveRoutes(', 1)[0]
assert 'if !certificateBlocked' in refresh and 'rateLimitedUntil = ' not in refresh
assert 'stop()' not in refresh
manual = bridge.split('func selectManualRoute(', 1)[1].split('func setAutomaticRouting(', 1)[0]
assert 'supportedHost(host, account: account)' in manual
assert 'defaults.set(false, forKey: key(account, "automaticRoute"))' in manual
assert 'https://\\(host)/v1/events' in poll
assert 'supportedHost(host, account: account)' in poll
assert 'completionHandler(nil)' in bridge
assert 'rateLimitedUntil, now + 2' in bridge
assert bridge.index('if pinMismatch {') < bridge.index('remoteRetryAt[attemptedHost] = now + 120')
screen = Path(__file__).with_name("GoldgramArchiveScreen.swift").read_text()
assert 'Настроить адреса и порты' in screen and 'Выбрать маршрут вручную' in screen
assert 'Подтвердить адреса' in screen
import shutil
import subprocess
import tempfile
swiftc = shutil.which("swiftc")
if swiftc:
    fixture = r'''
import Foundation
enum GoldgramLiveRoutePolicy {
''' + routes + r'''
let p = GoldgramLiveRoutePolicy.self
let r = p.defaults(lan: "192.168.1.102")
precondition(p.validated(r) == r)
precondition(p.endpoint("192.168.1.102:9000", local: true) == "192.168.1.102:9000")
precondition(p.endpoint("8.8.8.8:8443", local: false) == "8.8.8.8:8443")
for bad in ["https://8.8.8.8", "8.8.8.8:0", "8.8.8.8:65536", "8.8.8.8/path", "127.0.0.1", "8.8.8.8:abc", "08.8.8.8", "8.8.8.8@x"] {
    precondition(p.endpoint(bad, local: false) == nil)
}
precondition(p.validated([r[0], r[1], "", ""]) != nil)
precondition(p.validated([r[0], r[1], r[1], ""]) == nil)
precondition(p.validated([r[1], r[0], "", ""]) == nil)
precondition(p.selectedHost(wifi: true, routes: r, now: 10, localRetryAt: 0, remoteRetryAt: [:]) == r[0])
precondition(p.selectedHost(wifi: false, routes: r, now: 10, localRetryAt: 0, remoteRetryAt: [:]) == r[1])
precondition(p.selectedHost(wifi: true, routes: r, now: 10, localRetryAt: 120, remoteRetryAt: [r[1]: 120]) == r[2])
precondition(p.selectedHost(wifi: false, routes: r, now: 10, localRetryAt: 0, remoteRetryAt: [r[1]: 120, r[2]: 120]) == r[3])
let retired = [r[0], r[1], r[2], ""]
precondition(p.selectedHost(wifi: false, routes: retired, now: 10, localRetryAt: 0, remoteRetryAt: [r[1]: 120]) == r[2])
print("Goldgram Bridge Routing: pure Swift policy tests passed")
'''
    with tempfile.TemporaryDirectory() as td:
        source = Path(td) / "main.swift"
        source.write_text(fixture)
        binary = Path(td) / "route_test"
        subprocess.run([swiftc, str(source), "-o", str(binary)], check=True)
        subprocess.run([str(binary)], check=True)
else:
    print("Goldgram Bridge Routing: swiftc unavailable; pure Swift test not run")
print("Goldgram Bridge Routing: source guards passed")


# Archive Reliability 2.0b: local content-free diagnostics, no transport changes.
health = src.split("// BEGIN GOLDGRAM_LIVE_HEALTH_V1\n", 1)[1].split("// END GOLDGRAM_LIVE_HEALTH_V1", 1)[0]
assert 'private var health = GoldgramLiveHealth()' in bridge
assert 'health = GoldgramLiveHealth()' in stop
assert 'health.begin(routeSlot: routeSettings(account: account).firstIndex(of: host))' in poll
assert poll.index('self.runToken == ticket') < poll.index('self.health.receivedValidPayload()')
assert poll.index('self.health.receivedValidPayload()') < poll.index('func commitCursor')
assert poll.index('self.health.finish(.rejected') < poll.index('self.defaults.set(nextEdits')
assert poll.index('self.defaults.set(nextProofs') < poll.index('self.health.finish(.accepted')
assert 'invalidPayload: true' in poll
assert 'if inFlight { health.finish(.interrupted' in bridge
assert 'self.health.finish(.interrupted' in poll
status_fn = bridge.split('private func status(_ new: String)', 1)[1].split('func statusForAccount(', 1)[0]
assert status_fn.index('lastStatus = new') < status_fn.index('DispatchQueue.main.async')
assert 'self.runToken == ticket, self.runningAccount == account' in status_fn
health_report = bridge.split('func healthReport(account: Int64)', 1)[1].split('private func poll()', 1)[0]
assert 'activeAccountId()?.int64Value == account' in health_report
assert 'runningAccount == account' in health_report
assert 'poll()' not in health_report and 'dataTask' not in health_report and 'readSecret' not in health_report
assert 'statusForAccount(account)' in screen
assert 'Диагностика Live' in screen and 'bridge.healthReport(account: account)' in screen
assert 'bridge.lastStatus' not in screen
if swiftc:
    fixture = "import Foundation\n" + health + r'''
let h0 = GoldgramLiveHealth()
var h = h0
precondition(h.attempts == 0 && h.phase == .idle && h.lastAcceptedAt == nil)
precondition(h.report(now: 0).contains("ещё не подтверждён"))
h.finish(.accepted, now: 1)
precondition(h.accepted == 0 && h.phase == .idle)
h.begin(routeSlot: 0)
h.begin(routeSlot: 3)
precondition(h.attempts == 1 && h.routeSlot == 0 && h.phase == .network)
h.finish(.accepted, now: 2)
precondition(h.accepted == 0 && h.phase == .network)
h.receivedValidPayload()
h.receivedValidPayload()
precondition(h.validated == 1 && h.phase == .importing)
h.finish(.accepted, now: 10)
h.finish(.accepted, now: 11)
precondition(h.accepted == 1 && h.lastAcceptedAt == 10 && h.phase == .accepted)
precondition(h.report(now: 13).contains("3 с назад"))
h.begin(routeSlot: 1)
h.receivedValidPayload()
h.finish(.rejected, now: 20)
precondition(h.rejected == 1 && h.lastAcceptedAt == 10 && h.phase == .rejected)
h.begin(routeSlot: 2)
h.finish(.httpFailure, now: 21)
precondition(h.httpFailures == 1 && h.routeSlot == 2)
h.begin(routeSlot: 3)
h.finish(.transportFailure, now: 22)
precondition(h.transportFailures == 1 && h.routeSlot == 3)
h.begin(routeSlot: 9)
h.finish(.invalidPayload, now: 23)
precondition(h.invalidPayloads == 1 && h.routeSlot == nil)
h.begin(routeSlot: nil)
h.finish(.interrupted, now: 24)
precondition(h.interrupted == 1)
h.begin(routeSlot: 1)
h.receivedValidPayload()
h.finish(.interrupted, now: 25)
precondition(h.interrupted == 2 && h.validated == 3 && h.attempts == 7)
h.finish(.accepted, now: 26)
precondition(h.accepted == 1 && h.lastAcceptedAt == 10)
h = GoldgramLiveHealth()
precondition(h.phase == .idle && h.attempts == 0 && h.lastAcceptedAt == nil && h.routeSlot == nil)
print("Goldgram Live health: state transitions passed")
'''
    with tempfile.TemporaryDirectory() as td:
        source = Path(td) / "main.swift"
        source.write_text(fixture)
        binary = Path(td) / "live_health_test"
        subprocess.run([swiftc, str(source), "-o", str(binary)], check=True)
        subprocess.run([str(binary)], check=True)
else:
    print("Goldgram Live health: swiftc unavailable; pure Swift test not run")
print("Goldgram Archive Reliability 2.0b: local health source guards passed")


# Archive Reliability 2.0c: recover only stale HTTPS on actual foreground return.
resume_policy = src.split("// BEGIN GOLDGRAM_LIVE_RESUME_POLICY_V1\n", 1)[1].split("// END GOLDGRAM_LIVE_RESUME_POLICY_V1", 1)[0]
background_fn = bridge.split('@objc private func enteredBackground()', 1)[1].split('private func retirePinnedSessionForForegroundRecovery()', 1)[0]
resume_fn = bridge.split('private func recoverStaleForegroundRequest(', 1)[1].split('// Called by authenticated account publication', 1)[0]
retire_fn = bridge.split('private func retirePinnedSessionForForegroundRecovery()', 1)[1].split('private func recoverStaleForegroundRequest(', 1)[0]
assert 'UIApplication.didEnterBackgroundNotification' in bridge
assert 'backgroundedAt = Date()' in background_fn and 'poll()' not in background_fn and 'renewSession()' not in background_fn
assert 'backgroundedAt = nil' in stop and 'foregroundRecoveries = 0' in stop
assert 'health.phase == .network' in resume_fn
assert 'max(retryNotBefore, rateLimitedUntil)' in resume_fn
assert 'certificateBlocked: certificateBlocked' in resume_fn
assert 'activeAccountId()?.int64Value == account' in resume_fn
assert 'isEnabled(account: account)' in resume_fn and 'GoldgramSQLiteCaptureEnabled' in resume_fn
assert retire_fn.index('pinLock.lock()') < retire_fn.index('guard !pinRejected') < retire_fn.index('activePinnedSession = nil')
assert resume_fn.index('retirePinnedSessionForForegroundRecovery()') < resume_fn.index('renewSession()')
assert 'defaults.set(' not in resume_fn and 'stop()' not in resume_fn and 'poll()' not in resume_fn
assert activation.index('selectedAccountDidBind(') < activation.index('recoverStaleForegroundRequest(') < activation.index('poll()')
assert 'backgroundedAt = nil' in activation
assert 'Восстановлений HTTPS после фона:' in health_report
assert bridge.count('repeating: .seconds(12)') == 1
if swiftc:
    fixture = "import Foundation\n" + resume_policy + r'''
let p = GoldgramLiveResumePolicy.self
func renew(_ elapsed: TimeInterval = 45, _ busy: Bool = true, _ network: Bool = true, _ blocked: Bool = false, _ backoff: TimeInterval = 0) -> Bool {
    p.shouldRenew(backgroundSeconds: elapsed, inFlight: busy, awaitingHTTPS: network, certificateBlocked: blocked, backoffRemaining: backoff)
}
precondition(renew())
precondition(renew(1800))
precondition(renew(14400))
precondition(!renew(44.99))
precondition(!renew(-1))
precondition(!renew(.nan))
precondition(!renew(.infinity))
precondition(!renew(1800, false))
precondition(!renew(1800, true, false))
precondition(!renew(1800, true, true, true))
precondition(!renew(1800, true, true, false, 1))
precondition(renew(1800, true, true, false, -1))
precondition(!renew(1800, true, true, false, .nan))
precondition(!renew(1800, true, true, false, .infinity))
print("Goldgram Live foreground recovery: 14 checks passed")
'''
    with tempfile.TemporaryDirectory() as td:
        source = Path(td) / "main.swift"
        source.write_text(fixture)
        binary = Path(td) / "live_resume_test"
        subprocess.run([swiftc, str(source), "-o", str(binary)], check=True)
        subprocess.run([str(binary)], check=True)
print("Goldgram Archive Reliability 2.0c: foreground recovery source guards passed")
