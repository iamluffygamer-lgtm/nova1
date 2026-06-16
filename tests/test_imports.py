import pytest
from compiler.lexer.lexer import Lexer
from compiler.parser.parser import Parser
from compiler.compiler import Compiler
from vm.vm import VirtualMachine

def run_code(code: str, capsys):
    lexer = Lexer(code)
    parser = Parser(lexer.tokenize())
    ast = parser.parse_program()
    compiler = Compiler()
    instructions = compiler.compile(ast)
    vm = VirtualMachine()
    vm.load_program(instructions)
    vm.run()
    return capsys.readouterr().out.strip()

def test_math_import(capsys):
    code = """
import math
print(math.sqrt(25))
    """
    out = run_code(code, capsys)
    assert out == "5.0"

def test_from_math_import(capsys):
    code = """
from math import sqrt
print(sqrt(49))
    """
    out = run_code(code, capsys)
    assert out == "7.0"

def test_from_math_import_alias(capsys):
    code = """
from math import sqrt as root
print(root(81))
    """
    out = run_code(code, capsys)
    assert out == "9.0"

def test_json_import(capsys):
    code = """
import json
let data = json.parse("{\\"name\\":\\"Kapil\\"}")
print(data["name"])
    """
    out = run_code(code, capsys)
    assert out == "Kapil"
