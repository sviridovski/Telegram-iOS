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
    event_kind = 1 if category % 10 == 1 else 2
    private = category >= 10
    scopes = db.execute(block('ageRetentionSelectSQL'), (event_kind,cutoff,int(private))).fetchall()
    for scope in scopes:
        remember = block('ageRetentionRememberSQL')
        db.execute(private_sql(remember) if private else remember, (*scope,event_kind))
        db.execute(block('ageRetentionDeleteSQL'), (*scope,event_kind))
        if event_kind == 2: db.execute(block('ageRetentionFlagSQL'),scope)
        db.execute(block('ageRetentionRevisionSQL'),scope)
    return scopes

def private_sql(sql):
    return sql.replace('goldgram_age_expired_keys_v1','goldgram_age_private_expired_keys_v1').replace('peer_kind IN (1,2,3)','peer_kind IN (0)')

def age_fixture():
    db=sqlite3.connect(':memory:')
    db.execute('PRAGMA foreign_keys=ON')
    db.executescript(block('schemaV1')); db.executescript(block('schemaV2'))
    db.executescript(block('schemaAgeExpiredKeys'))
    db.executescript(private_sql(block('schemaAgeExpiredKeys')))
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


# 1.1: exact expired event identities, not broad timestamp or text filtering.
a,add=age_fixture(); other,_=age_fixture()
def remember_key(scope, key):
    return a.execute(block('ageRetentionLookupSQL'), (*scope,key)).fetchone() is not None
def sample(kind,mid,ev,src,server,key,ts=30):
    a.execute('INSERT INTO events(peer_kind,peer_id,message_id,event_kind,source,server_time,event_key,observed_at) VALUES(?,?,?,?,?,?,?,?)',
              (kind,81,mid,ev,src,server,key,ts))
for kind,mid in [(2,200),(2,201),(3,200),(0,200)]:
    add(kind,mid,[])
s=(2,81,200,1); d=(2,81,200,2)
sample(2,200,1,'goldgram_native_live_v2',100,'native.edit.2.81.200.old')
sample(2,200,1,'goldgram_native_live_v2',None,'native.edit.2.81.200.unknown')
sample(2,200,1,'telegram_edit_update',100,'goldgram.edit.2.81.200.1')
sample(2,200,1,'goldgram_iphone8_bridge_v1',100,'iphone8.merge.v2.old')
sample(2,200,2,'goldgram_native_retained_v1',None,'native.delete.2.81.200')
sample(2,200,2,'goldgram_iphone8_bridge_v1',None,'iphone8.delete.v2.old')
sample(2,201,1,'goldgram_native_live_v2',100,'native.edit.2.81.201.old',100)
sample(3,200,1,'goldgram_native_live_v2',100,'native.edit.3.81.200.old',100)
sample(0,200,1,'goldgram_native_live_v2',100,'native.edit.0.81.200.old')
a.commit()
a.execute('BEGIN IMMEDIATE')
assert (2,81,200) in aged(a,1,100)
assert remember_key(s,'native.edit.2.81.200.old')
a.rollback()
assert not remember_key(s,'native.edit.2.81.200.old')
assert a.execute("SELECT COUNT(*) FROM events WHERE event_key='native.edit.2.81.200.old'").fetchone()[0]==1
a.execute('BEGIN IMMEDIATE')
assert (2,81,200) in aged(a,1,100)
assert (2,81,200) in aged(a,3,100)
a.commit()
assert remember_key(s,'native.edit.2.81.200.old')
assert remember_key(s,'iphone8.merge.v2.old')
assert remember_key(d,'native.delete.2.81.200')
assert remember_key(d,'iphone8.delete.v2.old')
assert not remember_key(s,'native.edit.2.81.200.unknown')
assert not remember_key(s,'goldgram.edit.2.81.200.1')
assert not remember_key(s,'native.edit.2.81.200.new')
assert not remember_key(d,'native.edit.2.81.200.old')
assert not remember_key((3,81,200,1),'native.edit.2.81.200.old')
assert not remember_key((2,81,201,1),'native.edit.2.81.200.old')
assert not remember_key((0,81,200,1),'native.edit.0.81.200.old')
assert not remember_key((2,81,201,1),'native.edit.2.81.201.old')
assert other.execute(block('ageRetentionLookupSQL'),(*s,'native.edit.2.81.200.old')).fetchone() is None
# The exact-identity lookup leaves new events, including new transitions
# for a previously expired scope, eligible for the existing writer.
sample(2,200,1,'goldgram_native_live_v2',200,'native.edit.2.81.200.new',200)
assert not remember_key(s,'native.edit.2.81.200.new')
assert a.execute("SELECT COUNT(*) FROM events WHERE event_key='native.edit.2.81.200.new'").fetchone()[0]==1
a.execute('DELETE FROM messages WHERE peer_kind=2 AND peer_id=81 AND message_id=200')
assert not remember_key(s,'native.edit.2.81.200.old')
assert not remember_key(d,'native.delete.2.81.200')
assert a.execute('PRAGMA foreign_key_check').fetchall()==[]
print('Goldgram age retention 1.1: atomic exact expiry receipts, rollback, private/fresh/unknown/legacy exclusions, new event and account isolation, cascade OK')


# 1.2: opt-in private and public modes never cross scope/category.
a,add=age_fixture()
add(0,300,[(2,10)],deleted=1)
add(0,301,[(1,100)])
add(0,302,[(1,10),(2,100)],deleted=1)
add(3,300,[(2,10)],deleted=1)
a.execute("INSERT INTO events(peer_kind,peer_id,message_id,event_kind,source,server_time,event_key,observed_at) VALUES(0,81,1,1,'goldgram_native_live_v2',5,'native.edit.private.old',10)")
a.commit()
a.execute('BEGIN IMMEDIATE')
assert (0,81,1) not in aged(a,1,100)
assert (0,81,300) not in aged(a,3,100)
assert a.execute('SELECT is_deleted FROM messages WHERE peer_kind=0 AND message_id=300').fetchone()==(1,)
assert aged(a,11,100)==[(0,81,1)]
assert a.execute(private_sql(block('ageRetentionLookupSQL')),(0,81,1,1,'native.edit.private.old')).fetchone()==(1,)
assert a.execute(block('ageRetentionLookupSQL'),(0,81,1,1,'native.edit.private.old')).fetchone() is None
assert aged(a,13,100)==[(0,81,300)]
assert a.execute('SELECT is_deleted FROM messages WHERE peer_kind=0 AND message_id=302').fetchone()==(1,)
a.rollback()
assert a.execute(private_sql(block('ageRetentionLookupSQL')),(0,81,1,1,'native.edit.private.old')).fetchone() is None
assert a.execute('SELECT is_deleted FROM messages WHERE peer_kind=0 AND message_id=300').fetchone()==(1,)
a.execute('BEGIN IMMEDIATE')
assert aged(a,11,100)==[(0,81,1)]
assert aged(a,13,100)==[(0,81,300)]
a.commit()
assert a.execute('SELECT is_deleted FROM messages WHERE peer_kind=3 AND message_id=300').fetchone()==(1,)
assert a.execute('PRAGMA foreign_key_check').fetchall()==[]
a.execute('DELETE FROM messages WHERE peer_kind=0 AND peer_id=81 AND message_id=1')
assert a.execute(private_sql(block('ageRetentionLookupSQL')),(0,81,1,1,'native.edit.private.old')).fetchone() is None
print('Goldgram age retention 1.2: independent private/public modes, exact cutoff, mixed age, private replay receipts and rollback OK')
