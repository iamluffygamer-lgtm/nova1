import sys, os
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))
from compiler.lexer.lexer import Lexer
code = """
try:
    let a = [1, 2]
    print(a[5])
catch IndexError:
    print("Caught index error")
"""
lexer = Lexer(code)
for t in lexer.tokenize():
    print(t)
