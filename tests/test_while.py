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

def test_basic_while(capsys):
    run_code("""
let i = 0
while i < 3:
    print(i)
    i = i + 1
""")
    assert capsys.readouterr().out.strip() == "0\n1\n2"

def test_zero_iteration(capsys):
    run_code("""
let i = 10
while i < 5:
    print(i)
""")
    assert capsys.readouterr().out.strip() == ""
