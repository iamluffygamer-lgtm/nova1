import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from typing import List, Callable, Dict, Optional, Tuple
from compiler.lexer.lexer import Token, TokenType
from compiler.ast.nodes import (
    Program, Statement, Expression, Identifier, Literal, UnaryOp, BinaryOp, 
    MemberAccess, Subscript, FunctionCall, Assignment, IfStmt, WhileStmt, ForStmt, 
    ReturnStmt, LetStmt, ConstStmt, ExprStatement, Block, FunctionDef, 
    ClassDef, PassStmt, Parameter, TypeHint, ImportStmt, FromImportStmt,
    TryCatchStmt, ThrowStmt
)
from compiler.parser.errors import ParserError
from compiler.parser.precedence import Precedence, get_precedence

class Parser:
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.pos = 0
        self.prefix_parse_fns: Dict[TokenType, Callable[[], Expression]] = {}
        self.infix_parse_fns: Dict[TokenType, Callable[[Expression], Expression]] = {}
        self._register_parsers()

    def _register_parsers(self):
        # Prefix
        self.prefix_parse_fns[TokenType.IDENTIFIER] = self.parse_identifier
        self.prefix_parse_fns[TokenType.THIS] = self.parse_identifier
        self.prefix_parse_fns[TokenType.SUPER] = self.parse_identifier
        self.prefix_parse_fns[TokenType.INTEGER] = self.parse_literal
        self.prefix_parse_fns[TokenType.FLOAT] = self.parse_literal
        self.prefix_parse_fns[TokenType.STRING] = self.parse_literal
        self.prefix_parse_fns[TokenType.TRUE] = self.parse_boolean
        self.prefix_parse_fns[TokenType.FALSE] = self.parse_boolean
        self.prefix_parse_fns[TokenType.NONE] = self.parse_none
        self.prefix_parse_fns[TokenType.MINUS] = self.parse_prefix_expression
        self.prefix_parse_fns[TokenType.NOT] = self.parse_prefix_expression
        self.prefix_parse_fns[TokenType.LPAREN] = self.parse_grouped_expression

        # Infix
        infixes = [
            TokenType.PLUS, TokenType.MINUS, TokenType.STAR, TokenType.SLASH, 
            TokenType.DOUBLESLASH, TokenType.PERCENT, TokenType.EQEQ, TokenType.NOTEQ,
            TokenType.LESS, TokenType.LESSEQ, TokenType.GREATER, TokenType.GREATEREQ,
            TokenType.AND, TokenType.OR
        ]
        for tt in infixes:
            self.infix_parse_fns[tt] = self.parse_infix_expression
        
        self.infix_parse_fns[TokenType.LPAREN] = self.parse_call_expression
        self.infix_parse_fns[TokenType.DOT] = self.parse_member_access
        self.infix_parse_fns[TokenType.LBRACKET] = self.parse_subscript_expression

    # ── Helpers ──────────────────────────────────────────────────────────────

    def current_token(self) -> Token:
        if self.pos >= len(self.tokens):
            return self.tokens[-1]
        return self.tokens[self.pos]

    def peek_token(self) -> Token:
        idx = self.pos + 1
        if idx >= len(self.tokens):
            return self.tokens[-1]
        return self.tokens[idx]

    def advance(self):
        if self.pos < len(self.tokens):
            self.pos += 1

    def expect_peek(self, t: TokenType) -> bool:
        if self.peek_token().type == t:
            self.advance()
            return True
        else:
            self.error_expected(t)
            return False

    def expect_current(self, t: TokenType) -> bool:
        if self.current_token().type == t:
            self.advance()
            return True
        else:
            self.error_expected(t)
            return False
            
    def consume_newlines(self):
        while self.current_token().type == TokenType.NEWLINE:
            self.advance()

    def error_expected(self, t: TokenType):
        tok = self.current_token()
        if tok.type != TokenType.EOF:
            # Look at peek if we used expect_peek
            # To be simple:
            pass
        raise ParserError(tok.line, tok.column, t.name, tok.type.name)

    # ── Program / Statements ──────────────────────────────────────────────────

    def parse_program(self) -> Program:
        statements = []
        while self.current_token().type != TokenType.EOF:
            self.consume_newlines()
            if self.current_token().type == TokenType.EOF:
                break
            stmt = self.parse_statement()
            if stmt:
                statements.append(stmt)
            self.consume_newlines()
        return Program(statements)

    def parse_statement(self) -> Optional[Statement]:
        tt = self.current_token().type
        if tt == TokenType.LET:
            return self.parse_let_statement()
        elif tt == TokenType.CONST:
            return self.parse_const_statement()
        elif tt == TokenType.RETURN:
            return self.parse_return_statement()
        elif tt == TokenType.IF:
            return self.parse_if_statement()
        elif tt == TokenType.WHILE:
            return self.parse_while_statement()
        elif tt == TokenType.FOR:
            return self.parse_for_statement()
        elif tt == TokenType.DEF:
            return self.parse_function_def()
        elif tt == TokenType.CLASS:
            return self.parse_class_def()
        elif tt == TokenType.PASS:
            return self.parse_pass_statement()
        elif tt == TokenType.IMPORT:
            return self.parse_import_stmt()
        elif tt == TokenType.FROM:
            return self.parse_from_import_stmt()
        elif tt == TokenType.TRY:
            return self.parse_try_statement()
        elif tt == TokenType.THROW:
            return self.parse_throw_statement()
        else:
            return self.parse_expression_or_assignment()

    def parse_try_statement(self) -> TryCatchStmt:
        self.advance() # consume 'try'
        try_block = self.parse_block()
        
        catch_type = None
        catch_name = None
        catch_block = None
        
        if self.current_token().type == TokenType.CATCH:
            self.advance() # consume 'catch'
            # catch TYPE as e
            catch_type_tok = self.current_token()
            self.expect_current(TokenType.IDENTIFIER)
            catch_type = Identifier(catch_type_tok.value, catch_type_tok)
            
            if self.current_token().type == TokenType.AS:
                self.advance() # consume 'as'
                catch_name_tok = self.current_token()
                self.expect_current(TokenType.IDENTIFIER)
                catch_name = Identifier(catch_name_tok.value, catch_name_tok)
                
            catch_block = self.parse_block()
            
        finally_block = None
        if self.current_token().type == TokenType.FINALLY:
            self.advance() # consume 'finally'
            finally_block = self.parse_block()
            
        return TryCatchStmt(try_block, catch_type, catch_name, catch_block, finally_block)

    def parse_throw_statement(self) -> ThrowStmt:
        tok = self.current_token()
        self.advance() # consume 'throw'
        expr = self.parse_expression(Precedence.LOWEST)
        return ThrowStmt(tok, expr)

    def parse_let_statement(self) -> LetStmt:
        kw = self.current_token()
        self.advance() # consume 'let'
        
        name_tok = self.current_token()
        if not self.expect_current(TokenType.IDENTIFIER): return None
        name = Identifier(name_tok.value, name_tok)
        
        # Type hint is optional
        type_hint = None
        # ... simplified for Phase 1 since requirement is `let x = 10`
        
        initializer = None
        if self.current_token().type == TokenType.EQ:
            self.advance()
            initializer = self.parse_expression(Precedence.LOWEST)
            
        return LetStmt(kw, name, type_hint, initializer)

    def parse_const_statement(self) -> ConstStmt:
        kw = self.current_token()
        self.advance() # consume 'const'
        
        name_tok = self.current_token()
        self.expect_current(TokenType.IDENTIFIER)
        name = Identifier(name_tok.value, name_tok)
        
        self.expect_current(TokenType.EQ)
        initializer = self.parse_expression(Precedence.LOWEST)
        return ConstStmt(kw, name, None, initializer)

    def parse_return_statement(self) -> ReturnStmt:
        kw = self.current_token()
        self.advance()
        
        value = None
        if self.current_token().type not in (TokenType.NEWLINE, TokenType.EOF, TokenType.DEDENT):
            value = self.parse_expression(Precedence.LOWEST)
        return ReturnStmt(kw, value)

    def parse_pass_statement(self) -> PassStmt:
        tok = self.current_token()
        self.advance()
        return PassStmt(tok)

    def parse_expression_or_assignment(self) -> Statement:
        expr = self.parse_expression(Precedence.LOWEST)
        
        if self.current_token().type in (TokenType.EQ, TokenType.PLUS_EQ, TokenType.MINUS_EQ, TokenType.STAR_EQ, TokenType.SLASH_EQ):
            op = self.current_token()
            self.advance()
            val = self.parse_expression(Precedence.LOWEST)
            return Assignment(expr, op, val)
            
        return ExprStatement(expr)

    def parse_block(self) -> Block:
        self.expect_current(TokenType.COLON)
        self.expect_current(TokenType.NEWLINE)
        self.expect_current(TokenType.INDENT)
        
        statements = []
        while self.current_token().type not in (TokenType.DEDENT, TokenType.EOF):
            self.consume_newlines()
            if self.current_token().type == TokenType.DEDENT:
                break
            stmt = self.parse_statement()
            if stmt:
                statements.append(stmt)
            self.consume_newlines()
            
        self.expect_current(TokenType.DEDENT)
        return Block(statements)

    def parse_if_statement(self) -> IfStmt:
        self.advance() # consume 'if'
        condition = self.parse_expression(Precedence.LOWEST)
        then_block = self.parse_block()
        
        elif_branches = []
        while self.current_token().type == TokenType.ELIF:
            self.advance()
            elif_cond = self.parse_expression(Precedence.LOWEST)
            elif_block = self.parse_block()
            elif_branches.append((elif_cond, elif_block))
            
        else_block = None
        if self.current_token().type == TokenType.ELSE:
            self.advance()
            else_block = self.parse_block()
            
        return IfStmt(condition, then_block, elif_branches, else_block)

    def parse_while_statement(self) -> WhileStmt:
        self.advance() # consume 'while'
        condition = self.parse_expression(Precedence.LOWEST)
        body = self.parse_block()
        return WhileStmt(condition, body)

    def parse_for_statement(self) -> ForStmt:
        self.advance() # consume 'for'
        name_tok = self.current_token()
        self.expect_current(TokenType.IDENTIFIER)
        ident = Identifier(name_tok.value, name_tok)
        
        self.expect_current(TokenType.IN)
        iterable = self.parse_expression(Precedence.LOWEST)
        body = self.parse_block()
        return ForStmt(ident, iterable, body)

    def parse_function_def(self) -> FunctionDef:
        self.advance() # consume 'def'
        name_tok = self.current_token()
        if name_tok.type == TokenType.INIT:
            self.advance()
        else:
            self.expect_current(TokenType.IDENTIFIER)
        name = Identifier(name_tok.value, name_tok)
        
        self.expect_current(TokenType.LPAREN)
        parameters = []
        if self.current_token().type != TokenType.RPAREN:
            parameters = self.parse_parameters()
        self.expect_current(TokenType.RPAREN)
        
        # simplified return type hint parsing
        if self.current_token().type == TokenType.ARROW:
            self.advance()
            self.advance() # consume type hint
            
        body = self.parse_block()
        return FunctionDef(name, parameters, None, body, False)

    def parse_parameters(self) -> List[Parameter]:
        params = []
        name_tok = self.current_token()
        self.expect_current(TokenType.IDENTIFIER)
        params.append(Parameter(Identifier(name_tok.value, name_tok), None))
        
        while self.current_token().type == TokenType.COMMA:
            self.advance()
            name_tok = self.current_token()
            self.expect_current(TokenType.IDENTIFIER)
            params.append(Parameter(Identifier(name_tok.value, name_tok), None))
            
        return params

    def parse_class_def(self) -> ClassDef:
        self.advance() # class
        name_tok = self.current_token()
        self.expect_current(TokenType.IDENTIFIER)
        name = Identifier(name_tok.value, name_tok)
        
        superclass = None
        if self.current_token().type == TokenType.EXTENDS:
            self.advance()
            super_tok = self.current_token()
            self.expect_current(TokenType.IDENTIFIER)
            superclass = Identifier(super_tok.value, super_tok)
            
        body = self.parse_block()
        return ClassDef(name, superclass, [], body)

    def parse_import_stmt(self) -> ImportStmt:
        tok = self.current_token()
        self.advance() # consume 'import'
        name_tok = self.current_token()
        self.expect_current(TokenType.IDENTIFIER)
        return ImportStmt(Identifier(name_tok.value, name_tok), tok)

    def parse_from_import_stmt(self) -> FromImportStmt:
        tok = self.current_token()
        self.advance() # consume 'from'
        
        mod_tok = self.current_token()
        self.expect_current(TokenType.IDENTIFIER)
        module_name = Identifier(mod_tok.value, mod_tok)
        
        self.expect_current(TokenType.IMPORT)
        
        name_tok = self.current_token()
        self.expect_current(TokenType.IDENTIFIER)
        imported_name = Identifier(name_tok.value, name_tok)
        
        alias = None
        if self.current_token().type == TokenType.AS:
            self.advance() # consume 'as'
            alias_tok = self.current_token()
            self.expect_current(TokenType.IDENTIFIER)
            alias = Identifier(alias_tok.value, alias_tok)
            
        return FromImportStmt(module_name, imported_name, alias, tok)

    # ── Expressions (Pratt Parser) ──────────────────────────────────────────

    def parse_expression(self, precedence: Precedence) -> Expression:
        prefix = self.prefix_parse_fns.get(self.current_token().type)
        if not prefix:
            raise ParserError(self.current_token().line, self.current_token().column, "expression", self.current_token().type.name)
            
        left_exp = prefix()
        
        while not self.current_token().type in (TokenType.NEWLINE, TokenType.EOF, TokenType.COLON) and precedence < get_precedence(self.current_token().type):
            infix = self.infix_parse_fns.get(self.current_token().type)
            if not infix:
                return left_exp
            left_exp = infix(left_exp)
            
        return left_exp

    def parse_identifier(self) -> Expression:
        tok = self.current_token()
        self.advance()
        return Identifier(tok.value, tok)

    def parse_literal(self) -> Expression:
        tok = self.current_token()
        self.advance()
        val = tok.value
        if tok.type == TokenType.INTEGER: val = int(val)
        elif tok.type == TokenType.FLOAT: val = float(val)
        return Literal(val, tok)

    def parse_boolean(self) -> Expression:
        tok = self.current_token()
        self.advance()
        return Literal(tok.type == TokenType.TRUE, tok)

    def parse_none(self) -> Expression:
        tok = self.current_token()
        self.advance()
        return Literal(None, tok)

    def parse_prefix_expression(self) -> Expression:
        tok = self.current_token()
        self.advance()
        operand = self.parse_expression(Precedence.PREFIX)
        return UnaryOp(tok, operand)

    def parse_grouped_expression(self) -> Expression:
        self.advance() # consume '('
        exp = self.parse_expression(Precedence.LOWEST)
        self.expect_current(TokenType.RPAREN)
        return exp

    def parse_infix_expression(self, left: Expression) -> Expression:
        tok = self.current_token()
        precedence = get_precedence(tok.type)
        self.advance()
        right = self.parse_expression(precedence)
        return BinaryOp(left, tok, right)

    def parse_call_expression(self, callee: Expression) -> Expression:
        self.advance() # consume '('
        args = []
        if self.current_token().type != TokenType.RPAREN:
            args.append(self.parse_expression(Precedence.LOWEST))
            while self.current_token().type == TokenType.COMMA:
                self.advance()
                args.append(self.parse_expression(Precedence.LOWEST))
        self.expect_current(TokenType.RPAREN)
        return FunctionCall(callee, args)

    def parse_member_access(self, object: Expression) -> Expression:
        self.advance() # consume '.'
        tok = self.current_token()
        self.expect_current(TokenType.IDENTIFIER)
        return MemberAccess(object, Identifier(tok.value, tok))

    def parse_subscript_expression(self, collection: Expression) -> Expression:
        self.advance() # consume '['
        index = self.parse_expression(Precedence.LOWEST)
        self.expect_current(TokenType.RBRACKET)
        return Subscript(collection, index)
