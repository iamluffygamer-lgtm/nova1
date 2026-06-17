from compiler.lexer.lexer import Lexer
from compiler.parser.parser import Parser
from compiler.compiler import Compiler

code = """
def greet(req):
    let name = req.params["name"]
"""
ast = Parser(Lexer(code).tokenize()).parse_program()
compiler = Compiler()
bytecode = compiler.compile(ast)
print(bytecode[1].operand.instructions)
print("PARAM_NAMES:", bytecode[1].operand.param_names)
