import unittest
import textwrap
from compiler.compiler import Compiler, InterpolationError
from compiler.lexer.lexer import Lexer
from compiler.parser.parser import Parser
from vm.vm import VirtualMachine

class TestStringInterpolation(unittest.TestCase):
    def run_code(self, source: str):
        lexer = Lexer(textwrap.dedent(source).strip() + "\n")
        parser = Parser(lexer.tokenize())
        program = parser.parse_program()
        
        compiler = Compiler()
        compiler.compile(program)
        
        vm = VirtualMachine()
        vm.load_program(compiler.instructions)
        vm.run()
        return vm.heap.get("result")

    def test_basic_interpolation(self):
        source = """
        let name = "Alice"
        let result = "Hello {name}"
        """
        result = self.run_code(source)
        self.assertEqual(result, "Hello Alice")

    def test_numeric_conversion(self):
        source = """
        let score = 100
        let result = "Score: {score}"
        """
        result = self.run_code(source)
        self.assertEqual(result, "Score: 100")

    def test_bool_conversion(self):
        source = """
        let is_active = True
        let result = "Active: {is_active}"
        """
        result = self.run_code(source)
        self.assertEqual(result, "Active: True")

    def test_expression_interpolation(self):
        source = """
        let x = 5
        let result = "Result: {x + 5}"
        """
        result = self.run_code(source)
        self.assertEqual(result, "Result: 10")

    def test_multiple_interpolations(self):
        source = """
        let a = 1
        let b = 2
        let result = "{a} + {b} = {a + b}"
        """
        result = self.run_code(source)
        self.assertEqual(result, "1 + 2 = 3")

    def test_escaped_braces(self):
        source = """
        let x = 42
        let result = "{{ {x} }}"
        """
        result = self.run_code(source)
        self.assertEqual(result, "{ 42 }")

    def test_unterminated_error(self):
        source = """
        "Hello {"
        """
        with self.assertRaises(InterpolationError) as context:
            self.run_code(source)
        self.assertIn("Unterminated interpolation expression", str(context.exception))

    def test_empty_error(self):
        source = """
        "Hello {}"
        """
        with self.assertRaises(InterpolationError) as context:
            self.run_code(source)
        self.assertIn("Empty interpolation expression", str(context.exception))

    def test_parser_error_in_interpolation(self):
        source = """
        "Hello {x + }"
        """
        with self.assertRaises(InterpolationError) as context:
            self.run_code(source)
        self.assertIn("Parser error from interpolation parser", str(context.exception))

    def test_single_closing_brace_error(self):
        source = """
        "Hello }"
        """
        with self.assertRaises(InterpolationError) as context:
            self.run_code(source)
        self.assertIn("Single '}' is not allowed", str(context.exception))

    def test_complex_nested_expression(self):
        source = """
        let x = 5
        let result = "Nested { ((x+1)*2) } works!"
        """
        result = self.run_code(source)
        self.assertEqual(result, "Nested 12 works!")

if __name__ == '__main__':
    unittest.main()
