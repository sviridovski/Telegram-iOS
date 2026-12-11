#!/usr/bin/env python3
"""Execute the shipped clear SQL, including cascades, rollback and account scope."""
from pathlib import Path
import re
import sqlite3

root = Path(__file__).parent
source = (root/'GoldgramHistoryStore.swift').read_text()
def block(name):
    m = re.search(r'private static let '+name+r' = """\n(.*?)\n    """', source, re.S)
    assert m, name
    return m.group(1)
def setup():
    db = sqlite3.connect(':memory:')
    db.execute('PRAGMA foreign_keys=ON')
    db.executescript(block('schemaV1'))
    db.executescript(block('schemaV2'))
    db.execute('PRAGMA user_version=2')
    for kind in range(4):
        db.execute('INSERT INTO dialogs(peer_kind,peer_id) VALUES(?,81)',(kind,))
        db.execute('INSERT INTO messages(peer_kind,peer_id,message_id,first_seen_at,last_seen_at,original_text) VALUES(?,81,9,1,2,?)',(kind,'original'))
        db.execute('INSERT INTO revisions(peer_kind,peer_id,message_id,version_index,content,observed_at) VALUES(?,81,9,0,?,1)',(kind,'original'))
        db.execute('INSERT INTO events(peer_kind,peer_id,message_id,event_kind,source,event_key,observed_at) VALUES(?,81,9,1,?,?,2)',(kind,'test',str(kind)))
    db.execute("INSERT INTO unresolved_deletions VALUES('pending',9,2)")
    db.execute('INSERT INTO retention_settings VALUES(0,7)')
    db.commit()
    return db

a,b=setup(),setup()
# Execute statements inside the same explicit transaction as Swift, not
# executescript (which would implicitly commit and invalidate rollback testing).
def clear(db):
    for sql in block('clearHistorySQL').split(';'):
        if sql.strip(): db.execute(sql)
a.execute('BEGIN IMMEDIATE')
clear(a)
a.rollback()
assert a.execute('SELECT COUNT(*) FROM messages').fetchone()[0] == 4
a.execute('BEGIN IMMEDIATE')
clear(a)
a.commit()
for table in ('dialogs','messages','revisions','events','unresolved_deletions'):
    assert a.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0] == 0, table
assert b.execute('SELECT COUNT(*) FROM messages').fetchone()[0] == 4
assert a.execute('SELECT retention_days FROM retention_settings').fetchone()[0] == 7
assert a.execute('PRAGMA user_version').fetchone()[0] == 2
assert a.execute('PRAGMA foreign_key_check').fetchall() == []
# The same writer connection is still usable after clearing.
a.execute('INSERT INTO dialogs(peer_kind,peer_id) VALUES(3,81)')
a.execute('INSERT INTO messages(peer_kind,peer_id,message_id,first_seen_at,last_seen_at) VALUES(3,81,10,3,3)')
a.commit()
assert a.execute('SELECT message_id FROM messages').fetchall() == [(10,)]
print('Goldgram #79: clear transaction/cascades/rollback/isolation/retention and subsequent writes OK')

# Age-retention uses the shipped SQL, existing schema and one transaction.
# All timestamps below are synthetic; exact cutoff is kept.
def aged(db, category, cutoff):
    event_kind = 1 if category == 1 else 2
    scopes = db.execute(block('ageRetentionSelectSQL'), (event_kind,cutoff)).fetchall()
    for scope in scopes:
        db.execute(block('ageRetentionDeleteSQL'), (*scope,event_kind))
        if category == 3: db.execute(block('ageRetentionFlagSQL'),scope)
        db.execute(block('ageRetentionRevisionSQL'),scope)
    return scopes

def age_fixture():
    db=sqlite3.connect(':memory:')
    db.execute('PRAGMA foreign_keys=ON')
    db.executescript(block('schemaV1')); db.executescript(block('schemaV2'))
    def add(kind,mid,events,revs=(10,20),deleted=0,known=1):
        db.execute('INSERT OR IGNORE INTO dialogs(peer_kind,peer_id) VALUES(?,81)',(kind,))
        db.execute('INSERT INTO messages(peer_kind,peer_id,message_id,first_seen_at,last_seen_at,original_observed,original_text,is_deleted) VALUES(?,?,?,1,2,?,?,?)',(kind,81,mid,known,'base' if known else None,deleted))
        for i,t in enumerate(revs):
            db.execute('INSERT INTO revisions(peer_kind,peer_id,message_id,version_index,content,observed_at) VALUES(?,?,?,?,?,?)',(kind,81,mid,i,'base' if i==0 else 'edit',t))
        for i,(event,t) in enumerate(events):
            db.execute('INSERT INTO events(peer_kind,peer_id,message_id,event_kind,source,event_key,observed_at) VALUES(?,?,?,?,?,?,?)',(kind,81,mid,event,'fixture',f'{kind}:{mid}:{i}',t))
    add(0,1,[(1,10)]); add(1,2,[(1,10)]); add(2,3,[(1,10),(1,100)])
    add(3,4,[(1,10)],(10,100)); add(3,5,[(1,10),(2,20)],deleted=1)
    add(2,6,[(2,10)],deleted=1); add(3,7,[(2,10)],deleted=1,known=0)
    add(3,8,[],deleted=1); add(3,9,[(1,0),(1,10)]); add(3,10,[(1,10)],(0,20))
    add(3,11,[(1,99)]); add(3,12,[(1,100)])
    db.execute("INSERT INTO unresolved_deletions VALUES('ambiguous',9,2)")
    db.commit(); return db,add

a,add=age_fixture(); b,_=age_fixture()
a.execute('BEGIN IMMEDIATE')
assert {x[2] for x in aged(a,1,100)}=={2,5,11}
assert a.execute('SELECT COUNT(*) FROM revisions WHERE message_id=5').fetchone()[0]==2
assert a.execute('SELECT COUNT(*) FROM revisions WHERE message_id=2').fetchone()[0]==1
a.rollback()
assert a.execute('SELECT COUNT(*) FROM events WHERE message_id=2').fetchone()[0]==1
a.execute('BEGIN IMMEDIATE')
assert {x[2] for x in aged(a,1,100)}=={2,5,11}
assert {x[2] for x in aged(a,3,100)}=={5,6,7}
a.commit()
assert a.execute('SELECT is_deleted FROM messages WHERE message_id=8').fetchone()[0]==1
assert a.execute('SELECT COUNT(*) FROM revisions WHERE message_id=7').fetchone()[0]==2
assert a.execute('SELECT COUNT(*) FROM revisions WHERE message_id=5').fetchone()[0]==1
assert {x[0] for x in a.execute('SELECT message_id FROM events')}=={1,3,4,9,10,12}
assert a.execute('SELECT COUNT(*) FROM unresolved_deletions').fetchone()[0]==1
assert b.execute('SELECT COUNT(*) FROM events WHERE message_id=2').fetchone()[0]==1
assert a.execute('PRAGMA foreign_key_check').fetchall()==[]
for i in range(100,160): add(3,i,[(1,20)])
assert len(aged(a,1,100))==24
assert len(aged(a,1,100))==24
assert len(aged(a,1,100))==12
assert len(aged(a,1,100))==0
print('Goldgram age retention: exact cutoff, private/ambiguous/mixed scopes, category overlap, baselines, rollback, account isolation and bounded batches OK')
