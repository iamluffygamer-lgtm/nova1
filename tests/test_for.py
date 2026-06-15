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

def test_for_loop_list(capsys):
    # Wait, nova doesn't have a list literal yet? 
    # Let me check if BUILD_LIST is used in parser. 
    # The spec did not ask to implement list literals. 
    # I can test with a string! Strings have len() and subscripting in Python!
    run_code("""
let items = "abc"
let item = ""
for item in items:
    print(item)
""")
    out = capsys.readouterr().out.strip()
    assert out == "a\nb\nc"
