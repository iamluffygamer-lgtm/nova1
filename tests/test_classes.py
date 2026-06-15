import sys
import os
import pytest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from compiler.lexer.lexer import Lexer
from compiler.parser.parser import Parser
from compiler.compiler import Compiler
from vm.vm import VirtualMachine

def run_code(code: str):
    lexer = Lexer(code)
    parser = Parser(lexer.tokenize())
    ast = parser.parse_program()
    compiler = Compiler()
    instructions = compiler.compile(ast)
    vm = VirtualMachine()
    vm.load_program(instructions)
    vm.run()

def test_basic_instantiation(capsys):
    run_code("""
class Dog:
    def init(name):
        this.name = name

    def bark():
        print(this.name + " says woof")

let d = Dog("Rex")
d.bark()
""")
    assert capsys.readouterr().out.strip() == "Rex says woof"

def test_attribute_access(capsys):
    run_code("""
class Dog:
    def init(name):
        this.name = name

let d = Dog("Buddy")
print(d.name)
""")
    assert capsys.readouterr().out.strip() == "Buddy"

def test_attribute_mutation(capsys):
    run_code("""
class Counter:
    def init():
        this.count = 0
    def increment():
        this.count = this.count + 1
    def value():
        print(this.count)

let c = Counter()
c.increment()
c.increment()
c.value()
""")
    assert capsys.readouterr().out.strip() == "2"

def test_inheritance_resolution(capsys):
    run_code("""
class Dog:
    def init(name):
        this.name = name
    def bark():
        print(this.name + " says woof")

class Puppy extends Dog:
    def speak():
        print("Yip!")

let p = Puppy("Pip")
p.bark()
p.speak()
""")
    # Let's ensure this matches the spec perfectly.
    out = capsys.readouterr().out.strip()
    assert out == "Pip says woof\nYip!"
