import sys
from compiler.lexer.lexer import Lexer
from compiler.parser.parser import Parser
from compiler.compiler import Compiler
from vm.vm import VirtualMachine

code = '''
import json
let data = json.parse("{\\"name\\":\\"Kapil\\"}")
print(data["name"])
'''
lexer = Lexer(code)
parser = Parser(lexer.tokenize())
ast = parser.parse_program()

compiler = Compiler()
instructions = compiler.compile(ast)

vm = VirtualMachine()
vm.load_program(instructions)
vm.run()
