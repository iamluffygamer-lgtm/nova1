import pytest
import os
import sqlite3
from compiler.lexer.lexer import Lexer
from compiler.parser.parser import Parser
from compiler.compiler import Compiler
from vm.vm import VirtualMachine

def run_nova(code):
    lexer = Lexer(code)
    parser = Parser(lexer.tokenize())
    ast = parser.parse_program()
    compiler = Compiler()
    bytecode = compiler.compile(ast)
    vm = VirtualMachine()
    vm.load_program(bytecode)
    vm.run()
    return vm

def test_db_integration():
    db_path = "test_db.db"
    if os.path.exists(db_path):
        os.remove(db_path)

    code = """
import db

let conn = db.connect("test_db.db")
conn.execute("CREATE TABLE test(name TEXT)")
conn.execute("INSERT INTO test VALUES ('Kapil')")
let rows = conn.query("SELECT * FROM test")
let result_name = rows[0]["name"]
conn.close()
"""
    vm = run_nova(code)
    assert vm.heap.get("result_name") == "Kapil"

    if os.path.exists(db_path):
        os.remove(db_path)

def test_db_apostrophe_handling():
    db_path = "test_db_apos.db"
    if os.path.exists(db_path):
        os.remove(db_path)
    
    code = """
import db
let conn = db.connect("test_db_apos.db")
conn.execute("CREATE TABLE posts(title TEXT)")
let title = "Nova's App"
conn.execute("INSERT INTO posts(title) VALUES (?)", title)
let rows = conn.query("SELECT * FROM posts")
let result_title = rows[0]["title"]
conn.close()
"""
    vm = run_nova(code)
    assert vm.heap.get("result_title") == "Nova's App"
    if os.path.exists(db_path):
        os.remove(db_path)

def test_db_parameterized_query():
    db_path = "test_db_param.db"
    if os.path.exists(db_path):
        os.remove(db_path)
    
    code = """
import db
let conn = db.connect("test_db_param.db")
conn.execute("CREATE TABLE posts(id INTEGER, title TEXT)")
conn.execute("INSERT INTO posts(id, title) VALUES (?, ?)", 1, "Nova")
conn.execute("INSERT INTO posts(id, title) VALUES (?, ?)", 2, "Python")
let rows = conn.query("SELECT * FROM posts WHERE id = ?", 1)
let result_title = rows[0]["title"]
conn.close()
"""
    vm = run_nova(code)
    assert vm.heap.get("result_title") == "Nova"
    if os.path.exists(db_path):
        os.remove(db_path)

def test_db_sql_injection():
    db_path = "test_db_inj.db"
    if os.path.exists(db_path):
        os.remove(db_path)
    
    code = """
import db
let conn = db.connect("test_db_inj.db")
conn.execute("CREATE TABLE posts(title TEXT)")
let title = "'); DROP TABLE posts; --"
conn.execute("INSERT INTO posts(title) VALUES (?)", title)
let rows = conn.query("SELECT * FROM posts")
let result_title = rows[0]["title"]
conn.close()
"""
    vm = run_nova(code)
    # The injection should be treated as literal text
    assert vm.heap.get("result_title") == "'); DROP TABLE posts; --"
    
    # Verify table still exists in Python
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='posts'")
    assert cursor.fetchone() is not None
    conn.close()
    
    if os.path.exists(db_path):
        os.remove(db_path)
