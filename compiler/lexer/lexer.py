"""
Nova Language Lexer — v2
Spec reference: NOVA_SPEC_v2.md (Section 12: Lexer Token Reference)

Fixed from v1:
  BUG-01  self.source was overwritten per line, destroying the original source
  BUG-02  tokenize_number accepted multiple dots (e.g. "3.14.15")
  BUG-03  Missing v2 keywords: let, const, init, void
  BUG-04  Missing compound assignment tokens: +=, -=, *=, /=
  BUG-05  Unused 'import re' removed
  BUG-06  paren_level declared but never used — multiline expressions in parens
          now correctly suppress NEWLINE/INDENT/DEDENT emission
  BUG-07  tokenize_string ignored escape sequences (\n, \t, \\, \", \')
  BUG-08  Numeric underscores not supported (e.g. 1_000_000)
  BUG-09  PERCENT (%) token was missing
  BUG-10  DOUBLESTAR (**) and DOUBLESLASH (//) tokens were missing
"""

from enum import Enum, auto
from dataclasses import dataclass
from typing import List


# ---------------------------------------------------------------------------
# Token Types
# ---------------------------------------------------------------------------

class TokenType(Enum):
    # --- Keywords (Section 1 of spec) ---
    # Control Flow
    IF = auto(); ELIF = auto(); ELSE = auto()
    FOR = auto(); WHILE = auto()
    BREAK = auto(); CONTINUE = auto(); IN = auto()

    # Declarations
    DEF = auto(); CLASS = auto(); INTERFACE = auto(); PASS = auto()
    LET = auto(); CONST = auto()            # FIX BUG-03: added

    # OOP
    EXTENDS = auto(); IMPLEMENTS = auto()
    THIS = auto(); SUPER = auto()
    INIT = auto()                           # FIX BUG-03: added

    # Functions
    RETURN = auto(); ASYNC = auto(); AWAIT = auto()

    # Exceptions
    TRY = auto(); CATCH = auto(); FINALLY = auto(); THROW = auto()

    # Modules
    IMPORT = auto(); FROM = auto(); AS = auto()

    # Logic & Values
    AND = auto(); OR = auto(); NOT = auto(); IS = auto()
    TRUE = auto(); FALSE = auto(); NONE = auto()

    # Types
    VOID = auto()                           # FIX BUG-03: added

    # --- Literals & Identifiers ---
    IDENTIFIER = auto()
    INTEGER = auto()                        # separated from FLOAT for parser clarity
    FLOAT = auto()
    STRING = auto()

    # --- Operators ---
    PLUS = auto()           # +
    MINUS = auto()          # -
    STAR = auto()           # *
    SLASH = auto()          # /
    PERCENT = auto()        # %      FIX BUG-09
    DOUBLESTAR = auto()     # **     FIX BUG-10
    DOUBLESLASH = auto()    # //     FIX BUG-10

    # Comparison
    EQEQ = auto()           # ==
    NOTEQ = auto()          # !=
    LESS = auto()           # <
    LESSEQ = auto()         # <=
    GREATER = auto()        # >
    GREATEREQ = auto()      # >=

    # Assignment
    EQ = auto()             # =
    PLUS_EQ = auto()        # +=     FIX BUG-04
    MINUS_EQ = auto()       # -=     FIX BUG-04
    STAR_EQ = auto()        # *=     FIX BUG-04
    SLASH_EQ = auto()       # /=     FIX BUG-04

    # Punctuation
    ARROW = auto()          # ->
    LPAREN = auto()         # (
    RPAREN = auto()         # )
    LBRACKET = auto()       # [
    RBRACKET = auto()       # ]
    LBRACE = auto()         # {
    RBRACE = auto()         # }
    COLON = auto()          # :
    COMMA = auto()          # ,
    DOT = auto()            # .
    QUESTION = auto()       # ?

    # --- Structural ---
    NEWLINE = auto()
    INDENT = auto()
    DEDENT = auto()
    EOF = auto()


# ---------------------------------------------------------------------------
# Keyword Map  (FIX BUG-03: added let, const, init, void)
# ---------------------------------------------------------------------------

KEYWORDS: dict[str, TokenType] = {
    'if': TokenType.IF,           'elif': TokenType.ELIF,       'else': TokenType.ELSE,
    'for': TokenType.FOR,         'while': TokenType.WHILE,     'break': TokenType.BREAK,
    'continue': TokenType.CONTINUE, 'in': TokenType.IN,
    'def': TokenType.DEF,         'class': TokenType.CLASS,     'interface': TokenType.INTERFACE,
    'pass': TokenType.PASS,       'let': TokenType.LET,         'const': TokenType.CONST,
    'extends': TokenType.EXTENDS, 'implements': TokenType.IMPLEMENTS,
    'this': TokenType.THIS,       'super': TokenType.SUPER,     'init': TokenType.INIT,
    'return': TokenType.RETURN,   'async': TokenType.ASYNC,     'await': TokenType.AWAIT,
    'try': TokenType.TRY,         'catch': TokenType.CATCH,     'finally': TokenType.FINALLY,
    'throw': TokenType.THROW,
    'import': TokenType.IMPORT,   'from': TokenType.FROM,       'as': TokenType.AS,
    'and': TokenType.AND,         'or': TokenType.OR,           'not': TokenType.NOT,
    'is': TokenType.IS,
    'True': TokenType.TRUE,       'False': TokenType.FALSE,     'None': TokenType.NONE,
    'void': TokenType.VOID,
}

# Escape sequence table used by tokenize_string  (FIX BUG-07)
ESCAPE_SEQUENCES: dict[str, str] = {
    'n': '\n', 't': '\t', 'r': '\r',
    '\\': '\\', "'": "'", '"': '"',
    '0': '\0',
}


# ---------------------------------------------------------------------------
# Token dataclass
# ---------------------------------------------------------------------------

@dataclass
class Token:
    type: TokenType
    value: str
    line: int
    column: int

    def __repr__(self) -> str:
        return f"Token({self.type.name}, {self.value!r}, {self.line}:{self.column})"


# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------

class LexerError(Exception):
    """Raised when the lexer encounters invalid input."""
    pass


# ---------------------------------------------------------------------------
# Lexer
# ---------------------------------------------------------------------------

class Lexer:
    """
    Tokenises Nova source code into a flat list of Tokens.

    Design notes
    ─────────────
    • Works character-by-character over the raw source string.
      (FIX BUG-01: no longer splits by line and overwrites self.source)
    • INDENT/DEDENT tokens are emitted by tracking an indent stack, but only
      when paren_level == 0 (FIX BUG-06: multiline expressions inside parens
      do not emit structural whitespace tokens).
    • NEWLINE tokens are only emitted for non-blank, non-comment lines while
      paren_level == 0.
    """

    def __init__(self, source: str):
        self.source: str = source           # FIX BUG-01: never overwrite this
        self.pos: int = 0
        self.line: int = 1
        self.column: int = 1
        self.tokens: List[Token] = []
        self.indent_stack: List[int] = [0]
        self.paren_level: int = 0           # FIX BUG-06: now actually used

    # ------------------------------------------------------------------
    # Primitives
    # ------------------------------------------------------------------

    def _current_char(self) -> str:
        return self.source[self.pos] if self.pos < len(self.source) else '\0'

    def _peek_next(self) -> str:
        """One character of lookahead."""
        nxt = self.pos + 1
        return self.source[nxt] if nxt < len(self.source) else '\0'

    def _advance(self) -> str:
        """Return current char and move forward, updating line/col."""
        ch = self._current_char()
        if ch == '\n':
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        self.pos += 1
        return ch

    def _make_token(self, tt: TokenType, value: str, col: int) -> Token:
        return Token(tt, value, self.line, col)

    def _emit(self, tt: TokenType, value: str, col: int) -> None:  # noqa: E501
        self.tokens.append(Token(tt, value, self.line, col))

    # ------------------------------------------------------------------
    # Public entry point
    # ------------------------------------------------------------------

    def tokenize(self) -> List[Token]:
        """Tokenise the entire source and return the token list."""
        self._process_indentation_at_line_start()   # handle first-line indent

        while self._current_char() != '\0':
            ch = self._current_char()

            # ── Newline ────────────────────────────────────────────────
            if ch == '\n':
                self._handle_newline()
                continue

            # ── Whitespace (non-newline) ───────────────────────────────
            if ch in (' ', '\t', '\r'):
                self._advance()
                continue

            # ── Comment ───────────────────────────────────────────────
            if ch == '#':
                self._skip_comment()
                continue

            # ── Identifier / Keyword ──────────────────────────────────
            if ch.isalpha() or ch == '_':
                self._tokenize_identifier()
                continue

            # ── Number ────────────────────────────────────────────────
            if ch.isdigit():
                self._tokenize_number()
                continue

            # ── String ────────────────────────────────────────────────
            if ch in ('"', "'"):
                self._tokenize_string()
                continue

            # ── Operators & Punctuation ───────────────────────────────
            self._tokenize_operator()

        # Flush any remaining open indentation levels
        while len(self.indent_stack) > 1:
            self.indent_stack.pop()
            self._emit(TokenType.DEDENT, '', 1)

        self._emit(TokenType.EOF, '', self.column)
        return self.tokens

    # ------------------------------------------------------------------
    # Newline & indentation handling  (FIX BUG-01, BUG-06)
    # ------------------------------------------------------------------

    def _handle_newline(self) -> None:
        """
        Consume a newline. If we're not inside parentheses/brackets (paren_level
        == 0), emit NEWLINE and process the indentation of the next line.
        """
        self._advance()  # consume '\n'

        # Skip blank lines and comment-only lines
        saved_pos = self.pos
        col_start = self.column
        spaces = 0
        while self._current_char() in (' ', '\t'):
            spaces += (4 if self._current_char() == '\t' else 1)  # tab = 4 spaces
            self._advance()

        next_ch = self._current_char()
        if next_ch in ('\n', '\0', '#'):
            # blank / comment line — skip entirely, don't emit NEWLINE
            if next_ch == '#':
                self._skip_comment()
            return

        # Real line — emit NEWLINE only outside parens  (FIX BUG-06)
        if self.paren_level == 0:
            self._emit(TokenType.NEWLINE, '\n', col_start)
            self._process_indentation(spaces)

    def _process_indentation_at_line_start(self) -> None:
        """Handle the indentation of the very first line (usually 0)."""
        spaces = 0
        while self._current_char() in (' ', '\t'):
            spaces += (4 if self._current_char() == '\t' else 1)
            self._advance()
        # First line must be at indent 0; anything else is an error
        if spaces != 0:
            raise LexerError(f"Unexpected indentation at line {self.line}")

    def _process_indentation(self, spaces: int) -> None:
        """Emit INDENT or DEDENT tokens based on the indentation change."""
        if spaces > self.indent_stack[-1]:
            self.indent_stack.append(spaces)
            self._emit(TokenType.INDENT, '', 1)
        elif spaces < self.indent_stack[-1]:
            while spaces < self.indent_stack[-1]:
                self.indent_stack.pop()
                self._emit(TokenType.DEDENT, '', 1)
            if spaces != self.indent_stack[-1]:
                raise LexerError(
                    f"Indentation error at line {self.line}: "
                    f"unindent does not match any outer indentation level"
                )

    # ------------------------------------------------------------------
    # Token helpers
    # ------------------------------------------------------------------

    def _skip_comment(self) -> None:
        """Consume characters until end of line."""
        while self._current_char() not in ('\n', '\0'):
            self._advance()

    def _tokenize_identifier(self) -> None:
        """Identifier or keyword."""
        start_col = self.column
        val: list[str] = []
        while self._current_char().isalnum() or self._current_char() == '_':
            val.append(self._advance())
        word = ''.join(val)
        tt = KEYWORDS.get(word, TokenType.IDENTIFIER)
        self._emit(tt, word, start_col)

    def _tokenize_number(self) -> None:
        """
        Integer or float literal.

        Supports:
          • Plain integers:        42
          • Underscore separators: 1_000_000   (FIX BUG-08)
          • Float:                 3.14
          • Scientific notation:   1e10, 1.5e-3

        Rejects double-dot floats like 3.14.15  (FIX BUG-02)
        """
        start_col = self.column
        val: list[str] = []
        is_float = False

        while True:
            ch = self._current_char()
            if ch.isdigit():
                val.append(self._advance())
            elif ch == '_' and val and self.source[self.pos - 1].isdigit():
                # FIX BUG-08: allow underscores between digits, not at start
                self._advance()  # consume underscore but don't add to val
            elif ch == '.' and not is_float and self._peek_next().isdigit():
                # FIX BUG-02: only allow ONE dot, and only if followed by a digit
                is_float = True
                val.append(self._advance())
            elif ch in ('e', 'E') and val:
                # scientific notation
                is_float = True
                val.append(self._advance())
                if self._current_char() in ('+', '-'):
                    val.append(self._advance())
            else:
                break

        raw = ''.join(val)
        tt = TokenType.FLOAT if is_float else TokenType.INTEGER
        self._emit(tt, raw, start_col)

    def _tokenize_string(self) -> None:
        """
        String literal. Handles:
          • Single and double quotes
          • Escape sequences: \\n \\t \\r \\\\ \\' \\"  (FIX BUG-07)
          • Triple-quoted strings (multiline): \"\"\" ... \"\"\"
        """
        start_col = self.column
        quote = self._advance()          # consume opening quote
        val: list[str] = []

        # Check for triple-quote
        triple = False
        if self._current_char() == quote and self._peek_next() == quote:
            self._advance(); self._advance()  # consume 2nd and 3rd opening quotes
            triple = True

        while True:
            ch = self._current_char()
            if ch == '\0':
                raise LexerError(f"Unterminated string starting at line {self.line}")

            if triple:
                # End on three consecutive matching quotes
                if ch == quote and self._peek_next() == quote:
                    peek2 = self.source[self.pos + 2] if self.pos + 2 < len(self.source) else '\0'
                    if peek2 == quote:
                        self._advance(); self._advance(); self._advance()
                        break
            else:
                if ch == '\n':
                    raise LexerError(f"Unterminated string at line {self.line} (use triple quotes for multiline strings)")
                if ch == quote:
                    self._advance()
                    break

            # FIX BUG-07: process escape sequences
            if ch == '\\':
                self._advance()  # consume backslash
                esc = self._advance()
                val.append(ESCAPE_SEQUENCES.get(esc, '\\' + esc))
            else:
                val.append(self._advance())

        self._emit(TokenType.STRING, ''.join(val), start_col)

    def _tokenize_operator(self) -> None:
        """
        All operators and punctuation.

        Multi-char operators checked first (longest match wins):
          **  //  ==  !=  <=  >=  ->  +=  -=  *=  /=

        Single-char operators and punctuation follow.
        """
        start_col = self.column
        ch = self._current_char()
        nx = self._peek_next()

        # ── Two-character operators (FIX BUG-04, BUG-09, BUG-10) ──────
        two = ch + nx
        TWO_CHAR: dict[str, TokenType] = {
            '**': TokenType.DOUBLESTAR,     # FIX BUG-10
            '//': TokenType.DOUBLESLASH,    # FIX BUG-10
            '==': TokenType.EQEQ,
            '!=': TokenType.NOTEQ,
            '<=': TokenType.LESSEQ,
            '>=': TokenType.GREATEREQ,
            '->': TokenType.ARROW,
            '+=': TokenType.PLUS_EQ,        # FIX BUG-04
            '-=': TokenType.MINUS_EQ,       # FIX BUG-04
            '*=': TokenType.STAR_EQ,        # FIX BUG-04
            '/=': TokenType.SLASH_EQ,       # FIX BUG-04
        }
        if two in TWO_CHAR:
            self._advance(); self._advance()
            self._emit(TWO_CHAR[two], two, start_col)
            return

        # ── Single-character operators ─────────────────────────────────
        ONE_CHAR: dict[str, TokenType] = {
            '+': TokenType.PLUS,
            '-': TokenType.MINUS,
            '*': TokenType.STAR,
            '/': TokenType.SLASH,
            '%': TokenType.PERCENT,         # FIX BUG-09
            '=': TokenType.EQ,
            '<': TokenType.LESS,
            '>': TokenType.GREATER,
            '(': TokenType.LPAREN,
            ')': TokenType.RPAREN,
            '[': TokenType.LBRACKET,
            ']': TokenType.RBRACKET,
            '{': TokenType.LBRACE,
            '}': TokenType.RBRACE,
            ':': TokenType.COLON,
            ',': TokenType.COMMA,
            '.': TokenType.DOT,
            '?': TokenType.QUESTION,
        }
        if ch in ONE_CHAR:
            self._advance()
            tt = ONE_CHAR[ch]
            self._emit(tt, ch, start_col)

            # FIX BUG-06: track paren / bracket nesting level
            if ch in ('(', '[', '{'):
                self.paren_level += 1
            elif ch in (')', ']', '}'):
                self.paren_level = max(0, self.paren_level - 1)
            return

        self._advance()  # consume the bad char so we don't loop forever
        raise LexerError(
            f"Unexpected character '{ch}' at line {self.line}, col {start_col}"
        )
