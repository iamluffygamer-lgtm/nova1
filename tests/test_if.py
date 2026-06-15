import sys
import os
import pytest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from compiler.lexer.lexer import Lexer
from compiler.parser.parser import Parser
from compiler.compiler import Compiler
from vm.vm import VirtualMachine

def run_code(code: str):
    lexer = Lexer(code)
    parser = Parser(lexer.tokenize())
    ast = parser.parse_program()
    compiler = Compiler()
    instructions = compiler.compile(ast)
    vm = VirtualMachine()
    vm.load_program(instructions)
    vm.run()

def test_basic_if(capsys):
    run_code("""
let x = 10
if x > 5:
    print("yes")
""")
    assert capsys.readouterr().out.strip() == "yes"

def test_if_else(capsys):
    run_code("""
let x = 2
if x > 5:
    print("yes")
else:
    print("no")
""")
    assert capsys.readouterr().out.strip() == "no"

def test_if_elif_else(capsys):
    run_code("""
let x = 5
if x > 10:
    print("10")
elif x > 3:
    print("3")
else:
    print("0")
""")
    assert capsys.readouterr().out.strip() == "3"

def test_nested_if(capsys):
    run_code("""
let x = 10
if x > 5:
    if x == 10:
        print("exact")
""")
    assert capsys.readouterr().out.strip() == "exact"
