import sys
import os
import pytest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from compiler.lexer.lexer import Lexer
from compiler.parser.parser import Parser
from compiler.compiler import Compiler
from vm.vm import VirtualMachine
from vm.memory import NovaZeroDivisionError, NovaIndexError, NovaKeyError, NovaRuntimeError, NovaValueError, NovaTypeError

def run_code(code: str, env: dict = None):
    lexer = Lexer(code)
    parser = Parser(lexer.tokenize())
    ast = parser.parse_program()
    compiler = Compiler()
    if env:
        for k in env.keys():
            compiler.symbol_table.define(k)
    instructions = compiler.compile(ast)
    vm = VirtualMachine()
    if env:
        for k, v in env.items():
            vm.heap.set(k, v)
    vm.load_program(instructions)
    vm.run()

def test_catch_math_error(capsys):
    run_code("""
try:
    let x = 10 / 0
catch ZeroDivisionError:
    print("Caught division by zero")
""")
    out, _ = capsys.readouterr()
    assert "Caught division by zero" in out

def test_catch_list_index(capsys):
    run_code("""
try:
    print(a[5])
catch IndexError:
    print("Caught index error")
""", env={"a": [1, 2]})
    out, _ = capsys.readouterr()
    assert "Caught index error" in out

def test_catch_dict_key(capsys):
    run_code("""
try:
    print(d["b"])
catch KeyError:
    print("Caught key error")
""", env={"d": {"a": 1}})
    out, _ = capsys.readouterr()
    assert "Caught key error" in out

def test_catch_custom_throw(capsys):
    run_code("""
try:
    throw ValueError("oops")
catch ValueError as e:
    print("Caught custom:")
    print(e.message)
""")
    out, _ = capsys.readouterr()
    assert "Caught custom:" in out
    assert "oops" in out

def test_catch_mismatch_bubbles():
    with pytest.raises(NovaTypeError):
        run_code("""
try:
    throw TypeError("x")
catch ValueError:
    print("Should not catch")
""")

def test_finally_runs_on_success(capsys):
    run_code("""
try:
    print("success")
finally:
    print("finally ran")
""")
    out, _ = capsys.readouterr()
    assert "success" in out
    assert "finally ran" in out

def test_finally_runs_on_throw(capsys):
    run_code("""
try:
    try:
        throw ValueError("error")
    finally:
        print("finally ran")
catch ValueError:
    print("caught")
""")
    out, _ = capsys.readouterr()
    assert "finally ran" in out
    assert "caught" in out

def test_exception_message_accessible(capsys):
    run_code("""
try:
    throw ValueError("bad input")
catch ValueError as e:
    print(e.message)
""")
    out, _ = capsys.readouterr()
    assert "bad input" in out
