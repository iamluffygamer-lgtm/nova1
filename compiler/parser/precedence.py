from enum import IntEnum, auto
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))
from compiler.lexer.lexer import TokenType

class Precedence(IntEnum):
    LOWEST = 1
    ASSIGN = 2      # =
    LOGICAL = 3     # and, or
    EQUALITY = 4    # ==, !=
    COMPARISON = 5  # <, >, <=, >=
    SUM = 6         # +, -
    PRODUCT = 7     # *, /, //, %
    PREFIX = 8      # -X, not X
    CALL = 9        # myFunction(X)
    INDEX = 10      # array[index], obj.property

PRECEDENCES = {
    TokenType.EQ: Precedence.ASSIGN,
    TokenType.PLUS_EQ: Precedence.ASSIGN,
    TokenType.MINUS_EQ: Precedence.ASSIGN,
    TokenType.STAR_EQ: Precedence.ASSIGN,
    TokenType.SLASH_EQ: Precedence.ASSIGN,
    TokenType.AND: Precedence.LOGICAL,
    TokenType.OR: Precedence.LOGICAL,
    TokenType.EQEQ: Precedence.EQUALITY,
    TokenType.NOTEQ: Precedence.EQUALITY,
    TokenType.LESS: Precedence.COMPARISON,
    TokenType.LESSEQ: Precedence.COMPARISON,
    TokenType.GREATER: Precedence.COMPARISON,
    TokenType.GREATEREQ: Precedence.COMPARISON,
    TokenType.PLUS: Precedence.SUM,
    TokenType.MINUS: Precedence.SUM,
    TokenType.STAR: Precedence.PRODUCT,
    TokenType.SLASH: Precedence.PRODUCT,
    TokenType.DOUBLESLASH: Precedence.PRODUCT,
    TokenType.PERCENT: Precedence.PRODUCT,
    TokenType.LPAREN: Precedence.CALL,
    TokenType.DOT: Precedence.INDEX,
    TokenType.LBRACKET: Precedence.INDEX,
}

def get_precedence(token_type: TokenType) -> Precedence:
    return PRECEDENCES.get(token_type, Precedence.LOWEST)
