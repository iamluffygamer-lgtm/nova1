import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from typing import List, Any
from compiler.lexer.lexer import TokenType
from compiler.ast.nodes import (
    Program, Statement, Expression, Identifier, Literal, UnaryOp, BinaryOp, 
    MemberAccess, Subscript, FunctionCall, Assignment, IfStmt, WhileStmt, ForStmt, 
    ReturnStmt, LetStmt, ConstStmt, ExprStatement, Block, FunctionDef, ClassDef, 
    PassStmt, Parameter, ImportStmt, FromImportStmt, TryCatchStmt, ThrowStmt
)
from vm.instructions import OpCode, Instruction
from vm.memory import CodeObject, NOVA_EXCEPTION_TYPES
from compiler.symbol_table import SymbolTable, ScopeLevel

class CompilerError(Exception):
    pass

class InterpolationError(CompilerError):
    pass

class Compiler:
    def __init__(self, symbol_table: SymbolTable = None):
        self.instructions: List[Instruction] = []
        self.symbol_table = symbol_table if symbol_table is not None else SymbolTable()

    def compile(self, node: Any) -> List[Instruction]:
        if isinstance(node, Program):
            for stmt in node.statements:
                self.compile(stmt)
            self.emit(OpCode.HALT)
            
        elif isinstance(node, Block):
            for stmt in node.statements:
                self.compile(stmt)

        elif isinstance(node, ExprStatement):
            self.compile(node.expr)
            self.emit(OpCode.POP)

        elif isinstance(node, LetStmt) or isinstance(node, ConstStmt):
            self.symbol_table.define(node.name.name)
            if node.initializer:
                self.compile(node.initializer)
            else:
                self.emit(OpCode.PUSH, None)
                
            scope = self.symbol_table.resolve(node.name.name)
            if scope == ScopeLevel.GLOBAL:
                self.emit(OpCode.STORE_GLOBAL, node.name.name)
            else:
                self.emit(OpCode.STORE, node.name.name)

        elif isinstance(node, Assignment):
            if isinstance(node.target, MemberAccess):
                if node.operator.type != TokenType.EQ:
                    raise NotImplementedError("Compound assignment on MemberAccess not implemented")
                self.compile(node.target.object)
                self.compile(node.value)
                self.emit(OpCode.SET_ATTR, node.target.member.name)
            else:
                if node.operator.type != TokenType.EQ:
                    # Handle +=, -= etc by loading existing value first
                    op_map = {
                        TokenType.PLUS_EQ: OpCode.ADD,
                        TokenType.MINUS_EQ: OpCode.SUB,
                        TokenType.STAR_EQ: OpCode.MUL,
                        TokenType.SLASH_EQ: OpCode.DIV,
                    }
                    # Load
                    name = node.target.name
                    scope = self.symbol_table.resolve(name)
                    if scope == ScopeLevel.GLOBAL:
                        self.emit(OpCode.LOAD_GLOBAL, name)
                    elif scope == ScopeLevel.LOCAL:
                        self.emit(OpCode.LOAD, name)
                    else:
                        raise CompilerError(f"Undefined variable '{name}'")
                    
                    # Compile right-hand side
                    self.compile(node.value)
                    # Math
                    self.emit(op_map[node.operator.type])
                else:
                    self.compile(node.value)
                    
                # Store
                name = node.target.name
                scope = self.symbol_table.resolve(name)
                if scope == ScopeLevel.GLOBAL:
                    self.emit(OpCode.STORE_GLOBAL, name)
                elif scope == ScopeLevel.LOCAL:
                    self.emit(OpCode.STORE, name)
                else:
                    raise CompilerError(f"Undefined variable '{name}'")

        elif isinstance(node, IfStmt):
            self.compile(node.condition)
            jump_if_false_idx = self.emit(OpCode.JMP_IF_FALSE, 0)
            
            self.compile(node.then_block)
            jump_end_idx = self.emit(OpCode.JMP, 0)
            
            self.patch_jump(jump_if_false_idx, len(self.instructions))
            
            end_jumps = [jump_end_idx]
            
            for elif_cond, elif_body in getattr(node, 'elif_branches', []):
                self.compile(elif_cond)
                elif_jump_false = self.emit(OpCode.JMP_IF_FALSE, 0)
                self.compile(elif_body)
                end_jumps.append(self.emit(OpCode.JMP, 0))
                self.patch_jump(elif_jump_false, len(self.instructions))
                
            if node.else_block:
                self.compile(node.else_block)
                
            for j in end_jumps:
                self.patch_jump(j, len(self.instructions))

        elif isinstance(node, WhileStmt):
            loop_start = len(self.instructions)
            self.compile(node.condition)
            exit_placeholder = self.emit(OpCode.JMP_IF_FALSE, 0)
            
            self.compile(node.body)
            self.emit(OpCode.JMP, loop_start)
            
            self.patch_jump(exit_placeholder, len(self.instructions))

        elif isinstance(node, ForStmt):
            self.emit(OpCode.PUSH, 0)
            idx_name = f"__for_idx_{len(self.instructions)}__"
            self.emit(OpCode.STORE, idx_name)
            
            iter_name = f"__for_iter_{len(self.instructions)}__"
            self.compile(node.iterable)
            self.emit(OpCode.STORE, iter_name)
            
            loop_start = len(self.instructions)
            self.emit(OpCode.LOAD, idx_name)
            
            self.emit(OpCode.LOAD_GLOBAL, "len")
            self.emit(OpCode.LOAD, iter_name)
            self.emit(OpCode.CALL, 1)
            
            self.emit(OpCode.CMP_LT)
            exit_placeholder = self.emit(OpCode.JMP_IF_FALSE, 0)
            
            self.emit(OpCode.LOAD, iter_name)
            self.emit(OpCode.LOAD, idx_name)
            self.emit(OpCode.GET_SUBSCR)
            scope = self.symbol_table.resolve(node.identifier.name)
            if scope is None:
                self.symbol_table.define(node.identifier.name)
                scope = self.symbol_table.resolve(node.identifier.name)
            if scope == ScopeLevel.GLOBAL:
                self.emit(OpCode.STORE_GLOBAL, node.identifier.name)
            else:
                self.emit(OpCode.STORE, node.identifier.name)
            
            self.compile(node.body)
            
            self.emit(OpCode.LOAD, idx_name)
            self.emit(OpCode.PUSH, 1)
            self.emit(OpCode.ADD)
            self.emit(OpCode.STORE, idx_name)
            self.emit(OpCode.JMP, loop_start)
            
            self.patch_jump(exit_placeholder, len(self.instructions))

        elif isinstance(node, FunctionDef):
            func_compiler = Compiler(SymbolTable(self.symbol_table))
            
            param_names = []
            for i, param in enumerate(node.parameters):
                func_compiler.symbol_table.define(param.name.name)
                param_names.append(param.name.name)
                
            func_compiler.compile(node.body)
            
            # Ensure every function returns safely
            if not func_compiler.instructions or func_compiler.instructions[-1].opcode != OpCode.RETURN:
                func_compiler.emit(OpCode.RETURN_NONE)
                
            code_obj = CodeObject(node.name.name, func_compiler.instructions, len(node.parameters), param_names)
            
            self.emit(OpCode.PUSH, code_obj)
            self.emit(OpCode.MAKE_FUNCTION, node.name.name)
            
            self.symbol_table.define(node.name.name)
            scope = self.symbol_table.resolve(node.name.name)
            if scope == ScopeLevel.GLOBAL:
                self.emit(OpCode.STORE_GLOBAL, node.name.name)
            else:
                self.emit(OpCode.STORE, node.name.name)

        elif isinstance(node, ClassDef):
            self.emit(OpCode.PUSH, {})
            self.emit(OpCode.STORE, '__methods__')
            
            for method in node.body.statements:
                if isinstance(method, FunctionDef):
                    func_compiler = Compiler(SymbolTable(self.symbol_table))
                    param_names = []
                    for i, param in enumerate(method.parameters):
                        func_compiler.symbol_table.define(param.name.name)
                        param_names.append(param.name.name)
                    func_compiler.symbol_table.define('this') # For method body to resolve 'this'
                    func_compiler.compile(method.body)
                    if not func_compiler.instructions or func_compiler.instructions[-1].opcode != OpCode.RETURN:
                        func_compiler.emit(OpCode.RETURN_NONE)
                    
                    code_obj = CodeObject(method.name.name, func_compiler.instructions, len(method.parameters), param_names)
                    self.emit(OpCode.LOAD, '__methods__')
                    self.emit(OpCode.PUSH, code_obj)
                    self.emit(OpCode.MAKE_FUNCTION, method.name.name)
                    # SET_ATTR expects: obj, value. So dict then function.
                    self.emit(OpCode.SET_ATTR, method.name.name)

            if node.superclass:
                self.emit(OpCode.LOAD_GLOBAL, node.superclass.name)
            else:
                self.emit(OpCode.PUSH, None)
                
            self.emit(OpCode.LOAD, '__methods__')
            self.emit(OpCode.MAKE_CLASS, node.name.name)
            
            self.symbol_table.define(node.name.name)
            scope = self.symbol_table.resolve(node.name.name)
            if scope == ScopeLevel.GLOBAL:
                self.emit(OpCode.STORE_GLOBAL, node.name.name)
            else:
                self.emit(OpCode.STORE, node.name.name)

        elif isinstance(node, ImportStmt):
            self.emit(OpCode.LOAD_GLOBAL, '__import__')
            self.emit(OpCode.PUSH, node.module_name.name)
            self.emit(OpCode.CALL, 1)
            
            self.symbol_table.define(node.module_name.name)
            scope = self.symbol_table.resolve(node.module_name.name)
            if scope == ScopeLevel.GLOBAL:
                self.emit(OpCode.STORE_GLOBAL, node.module_name.name)
            else:
                self.emit(OpCode.STORE, node.module_name.name)

        elif isinstance(node, FromImportStmt):
            self.emit(OpCode.LOAD_GLOBAL, '__import__')
            self.emit(OpCode.PUSH, node.module_name.name)
            self.emit(OpCode.CALL, 1)
            self.emit(OpCode.GET_ATTR, node.imported_name.name)
            
            target_name = node.alias.name if node.alias else node.imported_name.name
            self.symbol_table.define(target_name)
            scope = self.symbol_table.resolve(target_name)
            if scope == ScopeLevel.GLOBAL:
                self.emit(OpCode.STORE_GLOBAL, target_name)
            else:
                self.emit(OpCode.STORE, target_name)

        elif isinstance(node, TryCatchStmt):
            catch_label_placeholder = len(self.instructions)
            self.emit(OpCode.SETUP_TRY, 0)
            
            self.compile(node.try_block)
            
            self.emit(OpCode.POP_TRY)
            
            end_jumps = []
            end_jumps.append(len(self.instructions))
            self.emit(OpCode.JMP, 0)
            
            # Patch SETUP_TRY to point to the catch handler
            self.patch_jump(catch_label_placeholder, len(self.instructions))
            
            if node.catch_type:
                self.emit(OpCode.MATCH_EXCEPTION, node.catch_type.name)
                
                unhandled_jump_placeholder = len(self.instructions)
                self.emit(OpCode.JMP_IF_FALSE, 0)
                
                self.symbol_table = SymbolTable(self.symbol_table)
                if node.catch_name:
                    self.emit(OpCode.GET_EXCEPTION)
                    self.symbol_table.define(node.catch_name.name)
                    scope = self.symbol_table.resolve(node.catch_name.name)
                    if scope == ScopeLevel.GLOBAL:
                        self.emit(OpCode.STORE_GLOBAL, node.catch_name.name)
                    else:
                        self.emit(OpCode.STORE, node.catch_name.name)
                        
                self.compile(node.catch_block)
                self.symbol_table = self.symbol_table.parent
                
                end_jumps.append(len(self.instructions))
                self.emit(OpCode.JMP, 0)
                
                # Unhandled exceptions jump here
                self.patch_jump(unhandled_jump_placeholder, len(self.instructions))
                if node.finally_block:
                    self.compile(node.finally_block)
                self.emit(OpCode.GET_EXCEPTION)
                self.emit(OpCode.THROW)
                
            else:
                if node.catch_block:
                    # Catch-all
                    self.symbol_table = SymbolTable(self.symbol_table)
                    self.compile(node.catch_block)
                    self.symbol_table = self.symbol_table.parent
                    end_jumps.append(len(self.instructions))
                    self.emit(OpCode.JMP, 0)
                else:
                    # No catch block at all
                    if node.finally_block:
                        self.compile(node.finally_block)
                    self.emit(OpCode.GET_EXCEPTION)
                    self.emit(OpCode.THROW)
                
            for j in end_jumps:
                self.patch_jump(j, len(self.instructions))
                
            if node.finally_block:
                self.compile(node.finally_block)

        elif isinstance(node, ThrowStmt):
            self.compile(node.exception)
            self.emit(OpCode.THROW)

        elif isinstance(node, ReturnStmt):
            if node.value:
                self.compile(node.value)
                self.emit(OpCode.RETURN)
            else:
                self.emit(OpCode.RETURN_NONE)

        elif isinstance(node, Literal):
            if isinstance(node.value, str) and ('{' in node.value or '}' in node.value):
                self.compile_interpolated_string(node.value)
            else:
                self.emit(OpCode.PUSH, node.value)

        elif isinstance(node, Identifier):
            scope = self.symbol_table.resolve(node.name)
            if scope == ScopeLevel.GLOBAL:
                self.emit(OpCode.LOAD_GLOBAL, node.name)
            elif scope == ScopeLevel.LOCAL:
                self.emit(OpCode.LOAD, node.name)
            else:
                # Fallback check for builtins like 'print'
                if node.name in ["print", "len"]:
                    self.emit(OpCode.LOAD_GLOBAL, node.name)
                elif node.name == "this":
                    # Let it pass as local LOAD for methods
                    self.emit(OpCode.LOAD, "this")
                elif node.name in NOVA_EXCEPTION_TYPES:
                    self.emit(OpCode.LOAD_GLOBAL, node.name)
                else:
                    raise CompilerError(f"Undefined variable '{node.name}'")

        elif isinstance(node, MemberAccess):
            self.compile(node.object)
            self.emit(OpCode.GET_ATTR, node.member.name)

        elif isinstance(node, Subscript):
            self.compile(node.collection)
            self.compile(node.index)
            self.emit(OpCode.GET_SUBSCR, None)

        elif isinstance(node, UnaryOp):
            self.compile(node.operand)
            if node.operator.type == TokenType.NOT:
                self.emit(OpCode.NOT)
            elif node.operator.type == TokenType.MINUS:
                self.emit(OpCode.NEG)

        elif isinstance(node, BinaryOp):
            if node.operator.type == TokenType.AND:
                self.compile(node.left)
                self.emit(OpCode.DUP)
                end_idx = self.emit(OpCode.JMP_IF_FALSE, 0)
                self.emit(OpCode.POP)
                self.compile(node.right)
                self.patch_jump(end_idx, len(self.instructions))
            elif node.operator.type == TokenType.OR:
                self.compile(node.left)
                self.emit(OpCode.DUP)
                end_idx = self.emit(OpCode.JMP_IF_TRUE, 0)
                self.emit(OpCode.POP)
                self.compile(node.right)
                self.patch_jump(end_idx, len(self.instructions))
            else:
                self.compile(node.left)
                self.compile(node.right)
                
                op_map = {
                    TokenType.PLUS: OpCode.ADD,
                    TokenType.MINUS: OpCode.SUB,
                    TokenType.STAR: OpCode.MUL,
                    TokenType.SLASH: OpCode.DIV,
                    TokenType.DOUBLESLASH: OpCode.FLOORDIV,
                    TokenType.PERCENT: OpCode.MOD,
                    TokenType.EQEQ: OpCode.CMP_EQ,
                    TokenType.NOTEQ: OpCode.CMP_NEQ,
                    TokenType.LESS: OpCode.CMP_LT,
                    TokenType.LESSEQ: OpCode.CMP_LTE,
                    TokenType.GREATER: OpCode.CMP_GT,
                    TokenType.GREATEREQ: OpCode.CMP_GTE,
                }
                self.emit(op_map[node.operator.type])

        elif isinstance(node, FunctionCall):
            if isinstance(node.callee, Identifier) and node.callee.name == "print":
                for arg in node.arguments:
                    self.compile(arg)
                self.emit(OpCode.PRINT, len(node.arguments))
                self.emit(OpCode.PUSH, None)
            else:
                self.compile(node.callee)
                for arg in node.arguments:
                    self.compile(arg)
                self.emit(OpCode.CALL, len(node.arguments))

        return self.instructions

    def emit(self, opcode: OpCode, operand: Any = None) -> int:
        idx = len(self.instructions)
        self.instructions.append(Instruction(opcode, operand))
        return idx

    def patch_jump(self, idx: int, target: int):
        instr = self.instructions[idx]
        self.instructions[idx] = Instruction(instr.opcode, target)

    def compile_interpolated_string(self, text: str):
        parts = []
        i = 0
        while i < len(text):
            if text[i] == '{':
                if i + 1 < len(text) and text[i+1] == '{':
                    parts.append('{')
                    i += 2
                    continue
                
                start = i + 1
                end = start
                nested = 0
                in_string = False
                quote_char = None
                triple = False
                
                while end < len(text):
                    ch = text[end]
                    if not in_string:
                        if ch in ("'", '"'):
                            in_string = True
                            quote_char = ch
                            if text[end:end+3] == ch*3:
                                triple = True
                                end += 2
                        elif ch == '{':
                            nested += 1
                        elif ch == '}':
                            if nested > 0:
                                nested -= 1
                            else:
                                break
                    else:
                        if ch == '\\':
                            end += 1
                        elif ch == quote_char:
                            if triple:
                                if text[end:end+3] == ch*3:
                                    in_string = False
                                    triple = False
                                    end += 2
                            else:
                                in_string = False
                    end += 1
                    
                if end >= len(text):
                    raise InterpolationError("Unterminated interpolation expression")
                    
                snippet = text[start:end].strip()
                if not snippet:
                    raise InterpolationError("Empty interpolation expression")
                
                from compiler.lexer.lexer import Lexer, LexerError
                from compiler.parser.parser import Parser
                try:
                    lexer = Lexer(snippet)
                    tokens = lexer.tokenize()
                    parser = Parser(tokens)
                    expr = parser.parse_expression(0)
                except Exception as e:
                    raise InterpolationError(f"Parser error from interpolation parser: {e}")
                
                parts.append(expr)
                i = end + 1
            elif text[i] == '}':
                if i + 1 < len(text) and text[i+1] == '}':
                    parts.append('}')
                    i += 2
                else:
                    raise InterpolationError("Single '}' is not allowed")
            else:
                start = i
                while i < len(text) and text[i] not in ('{', '}'):
                    i += 1
                parts.append(text[start:i])
                
        # Emit bytecode
        first = True
        for p in parts:
            if isinstance(p, str):
                if not p:
                    continue
                if first:
                    self.emit(OpCode.PUSH, p)
                    first = False
                else:
                    self.emit(OpCode.PUSH, p)
                    self.emit(OpCode.ADD)
            else:
                if first:
                    self.emit(OpCode.PUSH, "")
                    first = False
                
                self.emit(OpCode.PUSH, "{}")
                self.emit(OpCode.GET_ATTR, "format")
                self.compile(p)
                self.emit(OpCode.CALL, 1)
                
                self.emit(OpCode.ADD)
