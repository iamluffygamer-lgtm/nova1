import sys
import os

# Ensure the project root is in the Python path
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from compiler.lexer.lexer import Lexer
from compiler.parser.parser import Parser
from compiler.compiler import Compiler
from vm.vm import VirtualMachine

def run_code(code: str):
    try:
        # 1. Lex
        lexer = Lexer(code)
        tokens = lexer.tokenize()
        
        # 2. Parse
        parser = Parser(tokens)
        ast = parser.parse_program()
        
        # 3. Compile
        compiler = Compiler()
        instructions = compiler.compile(ast)
        
        # 4. Execute
        vm = VirtualMachine()
        vm.load_program(instructions)
        vm.run()
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        # Run a file
        filepath = sys.argv[1]
        with open(filepath, "r") as f:
            source = f.read()
        run_code(source)
    else:
        # Run the inline example
        print("Running inline example:")
        example_code = """
let x = 10
print(x)
"""
        run_code(example_code)
        
        print("\nUsage: python nova.py <filename.nv>")
