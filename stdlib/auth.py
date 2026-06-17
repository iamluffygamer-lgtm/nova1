import sqlite3
import hashlib
import os
import hmac
import secrets

DB_FILE = "nova_auth.db"
SALT_LENGTH = 32

_session_store: dict[str, int] = {}

def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("""
    CREATE TABLE IF NOT EXISTS nova_users (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        username    TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        created_at  TEXT DEFAULT (datetime('now'))
    )
    """)
    c.execute("""
    CREATE TABLE IF NOT EXISTS nova_sessions (
        session_id  TEXT PRIMARY KEY,
        user_id     INTEGER NOT NULL,
        created_at  TEXT DEFAULT (datetime('now')),
        FOREIGN KEY (user_id) REFERENCES nova_users(id)
    )
    """)
    conn.commit()
    conn.close()

def load_sessions():
    init_db()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT session_id, user_id FROM nova_sessions")
    for row in c.fetchall():
        _session_store[row[0]] = row[1]
    conn.close()

load_sessions()


from flask import request

def hash_password(password: str) -> str:
    salt = os.urandom(SALT_LENGTH).hex()
    hashed = hashlib.sha256((salt + password).encode()).hexdigest()
    return f"{salt}:{hashed}"

def verify_password(password: str, stored: str) -> bool:
    salt, hashed = stored.split(":", 1)
    check = hashlib.sha256((salt + password).encode()).hexdigest()
    return hmac.compare_digest(check, hashed)

def generate_session_id() -> str:
    return secrets.token_urlsafe(32)

def register(username, password):
    if not username or len(password) < 8:
        return {"ok": False, "error": "Invalid username or short password"}
    
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT id FROM nova_users WHERE username = ?", (username,))
    if c.fetchone():
        conn.close()
        return {"ok": False, "error": "Username taken"}
        
    phash = hash_password(password)
    c.execute("INSERT INTO nova_users (username, password_hash) VALUES (?, ?)", (username, phash))
    conn.commit()
    conn.close()
    return {"ok": True}

def login(username, password):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT id, password_hash FROM nova_users WHERE username = ?", (username,))
    row = c.fetchone()
    conn.close()
    
    if not row:
        return {"ok": False, "error": "Invalid credentials"}
        
    user_id, phash = row
    if not verify_password(password, phash):
        return {"ok": False, "error": "Invalid credentials"}
        
    return {"ok": True, "user_id": user_id}

def set_session(response, user_id):
    sid = generate_session_id()
    _session_store[sid] = user_id
    
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("INSERT INTO nova_sessions (session_id, user_id) VALUES (?, ?)", (sid, user_id))
    conn.commit()
    conn.close()
    
    response.set_cookie("nova_session", sid)
    return response

def logged_in(req):
    sid = req.cookies.get("nova_session")
    if not sid:
        return False
    return sid in _session_store

def current_user(req):
    sid = req.cookies.get("nova_session")
    if not sid or sid not in _session_store:
        return None
        
    user_id = _session_store[sid]
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT id, username, created_at FROM nova_users WHERE id = ?", (user_id,))
    row = c.fetchone()
    conn.close()
    
    if row:
        return {"id": row[0], "username": row[1], "created_at": row[2]}
    return None

def clear_session(response, req=None):
    # Depending on test environment, flask.request may not be available outside app context
    try:
        sid = request.cookies.get("nova_session")
    except Exception:
        sid = None

    if not sid and req is not None:
        sid = req.cookies.get("nova_session")

    if sid:
        if sid in _session_store:
            del _session_store[sid]
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute("DELETE FROM nova_sessions WHERE session_id = ?", (sid,))
        conn.commit()
        conn.close()
    response.clear_cookie("nova_session")
    return response

def register_form():
    return '''<form method="POST" action="/register">
    <input name="username" placeholder="Username" required>
    <input name="password" type="password" placeholder="Password" required>
    <button type="submit">Register</button>
  </form>'''

def login_form():
    return '''<form method="POST" action="/login">
    <input name="username" placeholder="Username" required>
    <input name="password" type="password" placeholder="Password" required>
    <button type="submit">Login</button>
  </form>'''

