import sqlite3, os, time

DB_FILE = os.getenv("EMAIL_DB_FILE", "emails.db")

def _init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS drafts (
            draft_id TEXT PRIMARY KEY,
            subject TEXT,
            to_email TEXT,
            body TEXT,
            state TEXT,
            created_at INTEGER,
            updated_at INTEGER
        )
    """)
    conn.commit()
    conn.close()

_init_db()

def upsert_draft(draft_id, subject, to_email, body, state):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    now = int(time.time())
    c.execute("""
        INSERT INTO drafts (draft_id, subject, to_email, body, state, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(draft_id) DO UPDATE SET
          subject=excluded.subject,
          to_email=excluded.to_email,
          body=excluded.body,
          state=excluded.state,
          updated_at=?
    """, (draft_id, subject, to_email, body, state, now, now, now))
    conn.commit()
    conn.close()

def get_draft(draft_id):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT * FROM drafts WHERE draft_id=?", (draft_id,))
    row = c.fetchone()
    conn.close()
    return row

def update_state(draft_id, new_state, ts=None):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    ts = ts or int(time.time())
    c.execute("UPDATE drafts SET state=?, updated_at=? WHERE draft_id=?", (new_state, ts, draft_id))
    conn.commit()
    conn.close()

def list_by_state(state):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT draft_id, subject, to_email, body, state FROM drafts WHERE state=?", (state,))
    rows = c.fetchall()
    conn.close()
    return [{
        "draft_id": r[0],
        "subject": r[1],
        "to_email": r[2],
        "body": r[3],
        "state": r[4]
    } for r in rows]
