import contextlib
import json
import os
import sqlite3
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]

def now():
    return datetime.now(timezone.utc).isoformat()

@contextlib.contextmanager
def connect():
    path = Path(os.getenv("DATABASE_PATH", str(ROOT / "data/agent.db")))
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()

def init():
    with connect() as c:
        c.executescript("""
        PRAGMA journal_mode = WAL;
        CREATE TABLE IF NOT EXISTS workspaces(
          owner TEXT PRIMARY KEY, data TEXT NOT NULL, revision INTEGER NOT NULL, updated TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS conversations(
          id TEXT PRIMARY KEY, owner TEXT NOT NULL, title TEXT NOT NULL, created TEXT NOT NULL, updated TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS messages(
          id TEXT PRIMARY KEY, conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
          role TEXT NOT NULL, body TEXT NOT NULL, meta TEXT NOT NULL, created TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS feedback(
          message_id TEXT PRIMARY KEY REFERENCES messages(id) ON DELETE CASCADE,
          sentiment TEXT NOT NULL, created TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS conv_owner ON conversations(owner,updated);
        CREATE INDEX IF NOT EXISTS messages_conv ON messages(conversation_id,created);
        """)

def create(owner):
    cid = uuid4().hex
    with connect() as c:
        c.execute("INSERT INTO conversations VALUES (?,?,?,?,?)", (cid, owner,"New conversation",now(),now()))
    return cid

def owns(owner,cid):
    with connect() as c:
        return bool(c.execute("SELECT 1 FROM conversations WHERE id=? AND owner=?",(cid,owner)).fetchone())

def list_conversations(owner):
    with connect() as c:
        return [dict(r) for r in c.execute("SELECT id,title,created,updated FROM conversations WHERE owner=? ORDER BY updated DESC",(owner,))]

def remove(owner,cid):
    with connect() as c:
        return c.execute("DELETE FROM conversations WHERE id=? AND owner=?",(cid,owner)).rowcount

def messages(owner,cid):
    with connect() as c:
        rows=c.execute("""SELECT m.*, f.sentiment AS feedback FROM messages m
          JOIN conversations v ON v.id=m.conversation_id
          LEFT JOIN feedback f ON f.message_id=m.id WHERE v.owner=? AND v.id=? ORDER BY m.created,m.rowid""",(owner,cid))
        return [dict(r)|{"meta":json.loads(r["meta"])} for r in rows]

def save_exchange(owner,cid,question,answer,meta):
    with connect() as c:
        row=c.execute("SELECT title FROM conversations WHERE id=? AND owner=?",(cid,owner)).fetchone()
        if not row: raise ValueError("Conversation not found")
        for role,body,detail in (("user",question,{}),("assistant",answer,meta)):
            c.execute("INSERT INTO messages VALUES(?,?,?,?,?,?)",(uuid4().hex,cid,role,body,json.dumps(detail),now()))
        title = (question[:53]+"…" if len(question)>53 else question) if row["title"]=="New conversation" else row["title"]
        c.execute("UPDATE conversations SET title=?,updated=? WHERE id=?",(title,now(),cid))

def feedback(owner,cid,mid,sentiment):
    with connect() as c:
        row=c.execute("""SELECT 1 FROM messages m JOIN conversations v ON v.id=m.conversation_id
             WHERE m.id=? AND m.role='assistant' AND v.id=? AND v.owner=?""",(mid,cid,owner)).fetchone()
        if not row: return False
        c.execute("INSERT INTO feedback VALUES(?,?,?) ON CONFLICT(message_id) DO UPDATE SET sentiment=excluded.sentiment,created=excluded.created",(mid,sentiment,now()))
        return True

def analytics(owner):
    data=[]
    for conv in list_conversations(owner):
        ms=messages(owner,conv["id"])
        replies=[m for m in ms if m["role"]=="assistant"]
        data.append(conv|{"messages":len(ms),"replies":replies})
    return data

def workspace(owner):
    with connect() as c:
        row=c.execute("SELECT data,revision FROM workspaces WHERE owner=?",(owner,)).fetchone()
        return (json.loads(row["data"]),row["revision"]) if row else ({},0)

def save_workspace(owner,data,expected):
    with connect() as c:
        c.execute("BEGIN IMMEDIATE")
        current=c.execute("SELECT revision FROM workspaces WHERE owner=?",(owner,)).fetchone()
        if (current["revision"] if current else 0)!=expected:return False
        c.execute("INSERT INTO workspaces(owner,data,revision,updated) VALUES(?,?,?,?) ON CONFLICT(owner) DO UPDATE SET data=excluded.data,revision=excluded.revision,updated=excluded.updated",(owner,json.dumps(data,ensure_ascii=False),expected+1,now()))
        return True

def reset_workspace(owner):
    with connect() as c:
        c.execute("DELETE FROM workspaces WHERE owner=?",(owner,))
