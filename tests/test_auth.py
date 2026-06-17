import pytest
import sqlite3
import os

from stdlib.auth import (
    hash_password, verify_password, generate_session_id,
    register, login, set_session, logged_in, current_user,
    clear_session, _session_store, DB_FILE, init_db
)
from stdlib.web import NovaResponse, NovaRequest, redirect
from unittest.mock import Mock, patch

@pytest.fixture(autouse=True)
def clean_db():
    # Clean the database before and after each test
    init_db()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("DELETE FROM nova_sessions")
    c.execute("DELETE FROM nova_users")
    conn.commit()
    conn.close()
    _session_store.clear()
    yield
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("DELETE FROM nova_sessions")
    c.execute("DELETE FROM nova_users")
    conn.commit()
    conn.close()
    _session_store.clear()

def test_password_hashing():
    hash1 = hash_password("secret")
    assert verify_password("secret", hash1) == True
    assert verify_password("wrong", hash1) == False

def test_registration_succeeds():
    result = register("kapil", "password123")
    assert result["ok"] == True

def test_duplicate_username_rejected():
    register("kapil", "password123")
    result = register("kapil", "other123")
    assert result["ok"] == False
    assert "error" in result

def test_short_password_rejected():
    result = register("kapil", "abc")
    assert result["ok"] == False

def test_login_succeeds():
    register("kapil", "password123")
    result = login("kapil", "password123")
    assert result["ok"] == True
    assert "user_id" in result

def test_login_fails_wrong_password():
    register("kapil", "password123")
    result = login("kapil", "wrongpass")
    assert result["ok"] == False

def test_session_created_after_login():
    register("kapil", "password123")
    result = login("kapil", "password123")
    res = NovaResponse("", 200)
    set_session(res, result["user_id"])
    
    # Verify _cookies_to_set
    assert len(res._cookies_to_set) == 1
    cookie_name, session_id = res._cookies_to_set[0]
    assert cookie_name == "nova_session"
    assert session_id in _session_store
    assert _session_store[session_id] == result["user_id"]

def test_web_redirect_returns_302():
    res = redirect("/login")
    assert res.status == 302
    assert res.headers["Location"] == "/login"

def test_cookies_set_on_response():
    res = NovaResponse("", 200)
    res.set_cookie("nova_session", "abc123")
    assert res._cookies_to_set == [("nova_session", "abc123")]
