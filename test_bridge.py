from compiler.lexer.lexer import Lexer
from compiler.parser.parser import Parser
from compiler.compiler import Compiler
from vm.vm import VirtualMachine

code = """
def add(a, b):
    return a + b
"""
lexer = Lexer(code)
tokens = lexer.tokenize()
parser = Parser(tokens)
ast = parser.parse_program()
compiler = Compiler()
bytecode = compiler.compile(ast)
vm = VirtualMachine()
vm.load_program(bytecode)
vm.run()

# Now test the bridge
fn = vm.heap.get('add')
result = vm.call_nova_function(fn, [3, 4])
assert result == 7, f"Expected 7, got {result}"
print("VM bridge works")
