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
    return capsys.readouterr().out.replace('\r\n', '\n').strip()

def test_io_import(capsys, tmp_path):
    import os
    test_file = os.path.join(tmp_path, "test.txt").replace("\\", "/")
    code = f"""
import io
io.write("{test_file}", "Hello from IO")
print(io.read("{test_file}"))
    """
    out = run_code(code, capsys)
    assert out == "Hello from IO"

def test_string_import(capsys):
    code = """
import string
print(string.upper("hello"))
print(string.split("a,b,c", ","))
    """
    out = run_code(code, capsys)
    assert out == "HELLO\n['a', 'b', 'c']"
