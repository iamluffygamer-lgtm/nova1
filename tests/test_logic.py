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

def test_logic_and(capsys):
    run_code("""
let x = True
let y = False
if x and y:
    print("yes")
else:
    print("no")
""")
    assert capsys.readouterr().out.strip() == "no"

def test_logic_or(capsys):
    run_code("""
let x = False
let y = True
if x or y:
    print("yes")
else:
    print("no")
""")
    assert capsys.readouterr().out.strip() == "yes"

def test_logic_not(capsys):
    run_code("""
let x = False
if not x:
    print("yes")
""")
    assert capsys.readouterr().out.strip() == "yes"

def test_short_circuit_and(capsys):
    # x is evaluated to False. y / x should not evaluate (would cause ZeroDivisionError)
    run_code("""
let x = 0
let y = 10
if x and (y / x > 0):
    print("yes")
else:
    print("no")
""")
    assert capsys.readouterr().out.strip() == "no"
