import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..')))

from compiler.lexer.lexer import Lexer, TokenType
from compiler.parser.parser import Parser
from compiler.parser.errors import ParserError
from compiler.ast.nodes import (
    BinaryOp, LetStmt, Assignment, IfStmt, FunctionDef, Identifier, ExprStatement, FunctionCall, WhileStmt
)

def parse_code(code: str):
    lexer = Lexer(code)
    tokens = lexer.tokenize()
    parser = Parser(tokens)
    return parser.parse_program()

def test_expressions():
    code = "x + y * z"
    prog = parse_code(code)
    stmt = prog.statements[0]
    assert isinstance(stmt, ExprStatement)
    assert isinstance(stmt.expr, BinaryOp)
    assert stmt.expr.operator.type == TokenType.PLUS
    assert isinstance(stmt.expr.right, BinaryOp)
    assert stmt.expr.right.operator.type == TokenType.STAR
    print("test_expressions passed")

def test_let_statement():
    code = "let x = 10"
    prog = parse_code(code)
    stmt = prog.statements[0]
    assert isinstance(stmt, LetStmt)
    assert stmt.name.name == "x"
    assert stmt.initializer.value == 10
    print("test_let_statement passed")

def test_assignment():
    code = "x += 1"
    prog = parse_code(code)
    stmt = prog.statements[0]
    assert isinstance(stmt, Assignment)
    assert stmt.operator.type == TokenType.PLUS_EQ
    assert stmt.target.name == "x"
    assert stmt.value.value == 1
    print("test_assignment passed")

def test_function_call():
    code = "print(x, 10)"
    prog = parse_code(code)
    stmt = prog.statements[0]
    assert isinstance(stmt.expr, FunctionCall)
    assert len(stmt.expr.arguments) == 2
    assert stmt.expr.callee.name == "print"
    print("test_function_call passed")

def test_if_statement():
    code = """
if True:
    pass
elif False:
    pass
else:
    pass
"""
    prog = parse_code(code)
    stmt = prog.statements[0]
    assert isinstance(stmt, IfStmt)
    assert stmt.condition.value is True
    assert len(stmt.elif_branches) == 1
    assert stmt.else_block is not None
    print("test_if_statement passed")

def test_while_statement():
    code = """
while x > 0:
    x -= 1
"""
    prog = parse_code(code)
    stmt = prog.statements[0]
    assert isinstance(stmt, WhileStmt)
    assert isinstance(stmt.condition, BinaryOp)
    assert len(stmt.body.statements) == 1
    print("test_while_statement passed")

def test_function_def():
    code = """
def add(a, b):
    return a + b
"""
    prog = parse_code(code)
    stmt = prog.statements[0]
    assert isinstance(stmt, FunctionDef)
    assert stmt.name.name == "add"
    assert len(stmt.parameters) == 2
    assert stmt.parameters[0].name.name == "a"
    print("test_function_def passed")

def test_error_handling():
    code = "let = 10"
    try:
        prog = parse_code(code)
        assert False, "Expected ParserError"
    except ParserError as e:
        assert e.expected == "IDENTIFIER"
        assert e.actual == "EQ"
    print("test_error_handling passed")

if __name__ == "__main__":
    test_expressions()
    test_let_statement()
    test_assignment()
    test_function_call()
    test_if_statement()
    test_while_statement()
    test_function_def()
    test_error_handling()
    print("All Parser tests passed!")
