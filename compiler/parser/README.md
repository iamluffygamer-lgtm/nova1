# Nova Parser

This is the recursive descent parser for the Nova language. It transforms a stream of `Token` objects (emitted by the Lexer) into an Abstract Syntax Tree (AST) using the node classes defined in `compiler.ast.nodes`.

## Architecture

The parser combines two parsing techniques:
1. **Recursive Descent**: Used for structural elements like statements (if, while, for, let) and definitions (functions, classes).
2. **Pratt Parsing (Top-Down Operator Precedence)**: Used strictly for expressions to elegantly handle infix operators and precedence levels without deep nesting of recursive function calls.

## Files

* `parser.py`: The core `Parser` class.
* `errors.py`: The `ParserError` definition used for surfacing syntax errors.
* `precedence.py`: The `Precedence` binding power enum and mappings.
* `tests/test_parser.py`: Unit tests asserting AST structure correctness.

## Adding New Syntax

1. **Expressions**: 
   - Define a parsing function (`parse_xyz`).
   - Register it as a prefix or infix parser in `_register_parsers()`.
   - Update `precedence.py` if a new operator is added.
2. **Statements**:
   - Add a new `parse_xyz_statement()` method.
   - Dispatch it in `parse_statement()` based on the `TokenType`.
