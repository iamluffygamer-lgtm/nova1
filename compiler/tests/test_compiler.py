import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from compiler.lexer.lexer import Lexer
from compiler.parser.parser import Parser
from compiler.compiler import Compiler
from vm.vm import VirtualMachine
from vm.instructions import OpCode

def compile_code(code: str):
    lexer = Lexer(code)
    parser = Parser(lexer.tokenize())
    ast = parser.parse_program()
    compiler = Compiler()
    return compiler.compile(ast)

def test_math_compilation():
    code = "let x = 1 + 2 * 3"
    instructions = compile_code(code)
    # PUSH 1, PUSH 2, PUSH 3, MUL, ADD, STORE_GLOBAL 'x', HALT
    assert instructions[0].opcode == OpCode.PUSH
    assert instructions[1].opcode == OpCode.PUSH
    assert instructions[2].opcode == OpCode.PUSH
    assert instructions[3].opcode == OpCode.MUL
    assert instructions[4].opcode == OpCode.ADD
    assert instructions[5].opcode == OpCode.STORE_GLOBAL
    assert instructions[6].opcode == OpCode.HALT
    print("test_math_compilation passed")

def test_conditional_compilation():
    code = """
let x = 10
if x > 5:
    x = 100
"""
    instructions = compile_code(code)
    # Verify jumps were patched
    jmp_false = [i for i in instructions if i.opcode == OpCode.JMP_IF_FALSE][0]
    assert jmp_false.operand > 0 # Patched to point forward
    print("test_conditional_compilation passed")

def test_function_compilation():
    code = """
def add(a, b):
    return a + b
"""
    instructions = compile_code(code)
    # The last instructions should push CodeObject and MAKE_FUNCTION
    make_fn = [i for i in instructions if i.opcode == OpCode.MAKE_FUNCTION][0]
    assert make_fn.operand == "add"
    print("test_function_compilation passed")

def test_end_to_end_vm_execution():
    code = """
let x = 5
let y = 10
def get_sum(a, b):
    return a + b
let result = get_sum(x, y)
"""
    instructions = compile_code(code)
    vm = VirtualMachine()
    vm.load_program(instructions)
    vm.run()
    assert vm.heap.get("result") == 15
    print("test_end_to_end_vm_execution passed")

def test_while_loop_execution():
    code = """
let count = 3
while count > 0:
    count -= 1
"""
    instructions = compile_code(code)
    vm = VirtualMachine()
    vm.load_program(instructions)
    vm.run()
    assert vm.heap.get("count") == 0
    print("test_while_loop_execution passed")

if __name__ == "__main__":
    test_math_compilation()
    test_conditional_compilation()
    test_function_compilation()
    test_end_to_end_vm_execution()
    test_while_loop_execution()
    print("All Compiler tests passed!")
