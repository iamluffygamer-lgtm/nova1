from dataclasses import dataclass
from typing import List, Optional, Any, Tuple
from compiler.lexer.lexer import Token

class ASTNode:
    """Base class for all AST nodes."""
    pass

class Statement(ASTNode):
    """Base class for all statements."""
    pass

class Expression(ASTNode):
    """Base class for all expressions."""
    pass

@dataclass
class Program(ASTNode):
    statements: List[Statement]

# ---------------------------------------------------------------------------
# Expressions
# ---------------------------------------------------------------------------

@dataclass
class Literal(Expression):
    value: Any
    token: Token

@dataclass
class Identifier(Expression):
    name: str
    token: Token

@dataclass
class BinaryOp(Expression):
    left: Expression
    operator: Token
    right: Expression

@dataclass
class UnaryOp(Expression):
    operator: Token
    operand: Expression

@dataclass
class MemberAccess(Expression):
    object: Expression
    member: Identifier

@dataclass
class Subscript(Expression):
    collection: Expression
    index: Expression

@dataclass
class FunctionCall(Expression):
    callee: Expression
    arguments: List[Expression]

# ---------------------------------------------------------------------------
# Statements
# ---------------------------------------------------------------------------

@dataclass
class ExprStatement(Statement):
    expr: Expression

@dataclass
class PassStmt(Statement):
    token: Token

@dataclass
class ReturnStmt(Statement):
    keyword: Token
    value: Optional[Expression]

@dataclass
class ThrowStmt(Statement):
    keyword: Token
    exception: Expression

@dataclass
class Assignment(Statement):
    target: Expression
    operator: Token
    value: Expression

@dataclass
class Block(Statement):
    statements: List[Statement]

@dataclass
class IfStmt(Statement):
    condition: Expression
    then_block: Block
    elif_branches: List[Tuple[Expression, Block]]
    else_block: Optional[Block]

@dataclass
class WhileStmt(Statement):
    condition: Expression
    body: Block

@dataclass
class ForStmt(Statement):
    identifier: Identifier
    iterable: Expression
    body: Block

# ---------------------------------------------------------------------------
# Declarations & Types
# ---------------------------------------------------------------------------

@dataclass
class TypeHint(ASTNode):
    name: Identifier
    type_args: List['TypeHint']
    is_optional: bool

@dataclass
class Parameter(ASTNode):
    name: Identifier
    type_hint: Optional[TypeHint]
    default_value: Optional[Expression] = None

@dataclass
class FunctionDef(Statement):
    name: Identifier
    parameters: List[Parameter]
    return_type: Optional[TypeHint]
    body: Block
    is_async: bool

@dataclass
class LetStmt(Statement):
    keyword: Token
    name: Identifier
    type_hint: Optional[TypeHint]
    initializer: Optional[Expression]

@dataclass
class ConstStmt(Statement):
    keyword: Token
    name: Identifier
    type_hint: Optional[TypeHint]
    initializer: Expression

@dataclass
class ClassDef(Statement):
    name: Identifier
    superclass: Optional[Identifier]
    interfaces: List[Identifier]
    body: Block

@dataclass
class InterfaceDef(Statement):
    name: Identifier
    interfaces: List[Identifier]
    body: Block

@dataclass
class TryCatchStmt(Statement):
    try_block: Block
    catch_type: Any # TypeHint is not in scope here but Any works
    catch_name: Optional[Identifier]
    catch_block: Block
    finally_block: Optional[Block]

@dataclass
class ImportStmt(Statement):
    module_name: Identifier
    token: Token

@dataclass
class FromImportStmt(Statement):
    module_name: Identifier
    imported_name: Identifier
    alias: Optional[Identifier]
    token: Token
