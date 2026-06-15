import sys
import os

from compiler.lexer.lexer import Lexer
from compiler.parser.parser import Parser
from compiler.compiler import Compiler

def dump_bytecode(code):
    lexer = Lexer(code)
    parser = Parser(lexer.tokenize())
    ast = parser.parse_program()
    compiler = Compiler()
    bytecode = compiler.compile(ast)
    for i, instr in enumerate(bytecode):
        print(f"{i:02d} {instr}")

print("=== STEP 2: IF/ELIF/ELSE ===")
dump_bytecode("""
let score = 95
if score > 90:
    print("A")
elif score > 80:
    print("B")
else:
    print("C")
""")

print("\n=== STEP 3: WHILE LOOP ===")
dump_bytecode("""
let i = 0
while i < 5:
    print(i)
    i = i + 1
""")

print("\n=== STEP 4: FOR LOOP ===")
dump_bytecode("""
let items = 0
let item = 0
for item in items:
    print(item)
""")

print("\n=== STEP 5: LOGIC ===")
dump_bytecode("""
let x = 1
let y = 0
x and y
x or y
not x
""")
