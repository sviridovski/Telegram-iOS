"""Regression cases for the SQL embedded in the P0 Bridge repair."""
import sqlite3
import re
from pathlib import Path
from contextlib import closing

src = Path(__file__).with_name('GoldgramHistoryStore.swift').read_text()
section = src.split('static func prependBridgeBaseline(', 1)[1].split('static func repairBridgePage(', 1)[0]
probe, shift, put = re.findall('"""(.*?)"""', section, re.S)
page = src.split('static func repairBridgePage(', 1)[1].split('"""')[1]
pending = src.split('let pendingSQL = """', 1)[1].split('"""')[0]
assert 'guard count < 249' in section and 'time > last' in section
assert src.index('try prependBridgeBaseline(db: db, scope: scope)', src.index('static func importBundle(')) < src.index('let recovered = try restoreEarlierBridgeRevision(')
key = (2,1,1)

def repair(db):
    records = db.execute(probe, key).fetchall()
    if not records or len(records)>249 or records[0][4]: return False
    last = 0
    size = 2*records[0][6]
    for i,(idx,t,kind,first,_,n,_) in enumerate(records):
        size += n
        if idx!=i or kind!=3 or not t or t<=max(first,last) or n>65536 or size>300000: return False
        last=t
    for i in reversed(range(len(records))):
        assert db.execute(shift,key+(i,)).rowcount==1
    assert db.execute(put,key).rowcount==1
    return True

def fixture():
    db=sqlite3.connect(':memory:')
    db.executescript("""
    CREATE TABLE messages(peer_kind,peer_id,message_id,is_deleted,original_observed,original_text);
    CREATE TABLE original_capture_evidence(peer_kind,peer_id,message_id,captured_at,source);
    CREATE TABLE events(peer_kind,peer_id,message_id,event_kind);
    CREATE TABLE bridge_chronology_holds_v1(peer_kind,peer_id,message_id);
    CREATE TABLE revisions(peer_kind,peer_id,message_id,version_index,observed_at,revision_provenance,content,server_edit_at,PRIMARY KEY(peer_kind,peer_id,message_id,version_index));
    INSERT INTO messages VALUES(2,1,1,0,1,'A');
    INSERT INTO original_capture_evidence VALUES(2,1,1,10,'iphone8_telethon_initial_v1');
    INSERT INTO events VALUES(2,1,1,1);
    INSERT INTO revisions VALUES(2,1,1,0,31,3,'C',30);
    INSERT INTO revisions VALUES(3,1,1,0,31,3,'other',30);
    """)
    return db

with closing(fixture()) as db:
    assert db.execute(page,(2**63-1,)).fetchone()[-1]==1
    with db:
        assert repair(db) and not repair(db)
        db.execute(shift,key+(1,))
        db.execute("INSERT INTO revisions VALUES(2,1,1,1,21,3,'B',20)")
    assert db.execute("SELECT content,server_edit_at FROM revisions WHERE peer_kind=2 ORDER BY version_index").fetchall()==[('A',None),('B',20),('C',30)]
    assert db.execute("SELECT version_index FROM revisions WHERE peer_kind=3").fetchone()==(0,)
    assert db.execute(page,(2**63-1,)).fetchone()[-1]==0
    db.execute('CREATE TABLE bridge_merge_receipts_v2(status,payload)')
    db.executemany("INSERT INTO bridge_merge_receipts_v2 VALUES('pending',?)",[(i,) for i in range(25)])
    head=db.execute(pending,(2**63-1,)).fetchall()
    tail=db.execute(pending,(head[-1][1],)).fetchall()
    assert len(head)==20 and len(tail)==5 and len(set(head+tail))==25

for statement in [
    "DELETE FROM events", "UPDATE messages SET is_deleted=1",
    "UPDATE messages SET original_observed=0", "UPDATE messages SET original_text='C'",
    "UPDATE original_capture_evidence SET source='history_snapshot'",
    "INSERT INTO bridge_chronology_holds_v1 VALUES(2,1,1)",
    "UPDATE revisions SET revision_provenance=2",
    "UPDATE revisions SET server_edit_at=NULL", "UPDATE revisions SET server_edit_at=10",
    "UPDATE revisions SET version_index=1",
    "INSERT INTO revisions VALUES(2,1,1,1,32,3,'D',30)",
    "INSERT INTO revisions VALUES(2,1,1,1,32,3,'D',29)"]:
    with closing(fixture()) as db:
        db.execute(statement)
        assert not repair(db),statement
with closing(fixture()) as db:
    db.execute("INSERT INTO revisions VALUES(2,1,1,1,41,3,'D',40)")
    db.commit()
    db.execute("CREATE TRIGGER stop BEFORE INSERT ON revisions BEGIN SELECT RAISE(ABORT,'stop'); END")
    try:
        with db: repair(db)
    except sqlite3.IntegrityError: pass
    else: raise AssertionError('missing failure')
    assert db.execute('SELECT version_index FROM revisions WHERE peer_kind=2 ORDER BY 1').fetchall()==[(0,),(1,)]
    db.execute("DROP TRIGGER stop")
    assert repair(db) and not repair(db)
    assert db.execute('SELECT content FROM revisions WHERE peer_kind=2 ORDER BY version_index').fetchall()==[('A',),('C',),('D',)]
print('P0 late baseline: SQL guard, rollback, replay, history and isolation OK')
