"""
Nova VM — Instruction Set  (NOVA_SPEC_v2 §VM)
=============================================
Every opcode documents its stack effect as:
    ( before -- after )
where the rightmost item is the top of stack (TOS).

Instruction format in a bytecode stream:
    [ OpCode (1 byte) | operand (optional, Python object) ]

Operands are stored inline in the Instruction namedtuple — there is no
separate constant pool in v1.  That is a v2 optimisation.
"""

from __future__ import annotations
from enum import Enum, auto
from typing import Any, NamedTuple, Optional


# ---------------------------------------------------------------------------
# Instruction container
# ---------------------------------------------------------------------------

class Instruction(NamedTuple):
    """A single decoded instruction ready for the execution loop."""
    opcode: "OpCode"
    operand: Any = None          # None for zero-operand instructions

    def __repr__(self) -> str:
        if self.operand is not None:
            return f"{self.opcode.name}({self.operand!r})"
        return self.opcode.name


# ---------------------------------------------------------------------------
# Opcode Enum
# ---------------------------------------------------------------------------

class OpCode(Enum):
    """
    Nova VM opcode definitions.

    Stack-effect notation
    ─────────────────────
      ( a b -- c )   means: pop b then a, push c
      ( -- v )        means: push v  (no pops)
      ( v -- )        means: pop v   (no pushes)
      ( -- )          means: no stack change  (side-effect only)
      TOS             = top of stack
    """

    # ── Stack manipulation ──────────────────────────────────────────────────

    PUSH = auto()
    """PUSH(value)  ( -- value )
    Push a constant literal onto the stack.
    Operand: the constant value (int, float, str, bool, None).
    """

    POP = auto()
    """POP  ( value -- )
    Discard the top-of-stack value.
    """

    DUP = auto()
    """DUP  ( value -- value value )
    Duplicate the top-of-stack value.
    """

    SWAP = auto()
    """SWAP  ( a b -- b a )
    Swap the top two stack values.
    """

    # ── Variable access ─────────────────────────────────────────────────────

    LOAD = auto()
    """LOAD(name)  ( -- value )
    Push the value of local variable `name` from the current frame.
    Operand: variable name (str).
    Raises: NameError if `name` is not defined in the current scope.
    """

    STORE = auto()
    """STORE(name)  ( value -- )
    Pop TOS and store it as local variable `name` in the current frame.
    Operand: variable name (str).
    """

    LOAD_GLOBAL = auto()
    """LOAD_GLOBAL(name)  ( -- value )
    Push the value of global variable `name` from the global frame.
    Operand: variable name (str).
    Raises: NameError if `name` is not in globals.
    """

    STORE_GLOBAL = auto()
    """STORE_GLOBAL(name)  ( value -- )
    Pop TOS and store it as global variable `name`.
    Operand: variable name (str).
    """

    # ── Arithmetic ──────────────────────────────────────────────────────────

    ADD = auto()
    """ADD  ( a b -- a+b )
    Pop b and a, push a + b.
    Works for int, float, and str (concatenation).
    """

    SUB = auto()
    """SUB  ( a b -- a-b )
    Pop b and a, push a - b.
    """

    MUL = auto()
    """MUL  ( a b -- a*b )
    Pop b and a, push a * b.
    """

    DIV = auto()
    """DIV  ( a b -- a/b )
    Pop b and a, push a / b  (always float).
    Raises: NovaRuntimeError on division by zero.
    """

    FLOORDIV = auto()
    """FLOORDIV  ( a b -- a//b )
    Pop b and a, push floor(a / b)  (integer division).
    Raises: NovaRuntimeError on division by zero.
    """

    MOD = auto()
    """MOD  ( a b -- a%b )
    Pop b and a, push a modulo b.
    Raises: NovaRuntimeError on modulo by zero.
    """

    POW = auto()
    """POW  ( a b -- a**b )
    Pop b and a, push a raised to the power b.
    """

    NEG = auto()
    """NEG  ( a -- -a )
    Negate TOS (unary minus).
    """

    # ── Comparison ──────────────────────────────────────────────────────────

    CMP_EQ = auto()
    """CMP_EQ  ( a b -- bool )
    Pop b and a, push True if a == b else False.
    """

    CMP_NEQ = auto()
    """CMP_NEQ  ( a b -- bool )
    Pop b and a, push True if a != b else False.
    """

    CMP_LT = auto()
    """CMP_LT  ( a b -- bool )
    Pop b and a, push True if a < b else False.
    """

    CMP_LTE = auto()
    """CMP_LTE  ( a b -- bool )
    Pop b and a, push True if a <= b else False.
    """

    CMP_GT = auto()
    """CMP_GT  ( a b -- bool )
    Pop b and a, push True if a > b else False.
    """

    CMP_GTE = auto()
    """CMP_GTE  ( a b -- bool )
    Pop b and a, push True if a >= b else False.
    """

    # ── Logic ───────────────────────────────────────────────────────────────

    AND = auto()
    """AND  ( a b -- bool )
    Pop b and a, push (a and b).  Short-circuit NOT implemented at bytecode
    level — the compiler must emit JMP_IF_FALSE for short-circuit evaluation.
    """

    OR = auto()
    """OR  ( a b -- bool )
    Pop b and a, push (a or b).
    """

    NOT = auto()
    """NOT  ( a -- bool )
    Pop a, push (not a).
    """

    # ── Control flow ────────────────────────────────────────────────────────

    JMP = auto()
    """JMP(target)  ( -- )
    Unconditional jump.  Sets ip = target.
    Operand: absolute instruction index (int).
    """

    JMP_IF_FALSE = auto()
    """JMP_IF_FALSE(target)  ( condition -- )
    Pop condition.  If falsy, jump to target; otherwise continue.
    Operand: absolute instruction index (int).
    """

    JMP_IF_TRUE = auto()
    """JMP_IF_TRUE(target)  ( condition -- )
    Pop condition.  If truthy, jump to target; otherwise continue.
    Operand: absolute instruction index (int).
    """

    # ── Functions ───────────────────────────────────────────────────────────

    CALL = auto()
    """CALL(argc)  ( func arg1 … argN -- return_value )
    Pop argc arguments, then pop the callable.  Push a new Frame and
    transfer control.  When the callee executes RETURN, the return value
    is pushed here.
    Operand: number of arguments (int).
    """

    RETURN = auto()
    """RETURN  ( value -- )  [in callee frame]
    Pop value from the callee stack, tear down the current frame, and push
    value onto the caller's stack.  If the call stack is empty, the VM halts
    with this value as the program result.
    """

    RETURN_NONE = auto()
    """RETURN_NONE  ( -- )
    Shorthand for pushing None and returning.  Used for void functions.
    """

    MAKE_FUNCTION = auto()
    """MAKE_FUNCTION(name)  ( code_obj -- function )
    Pop a CodeObject from the stack, wrap it in a NovaFunction bound to
    the current frame's local scope (closure), and push the function.
    Operand: function name (str), used for display/debugging.
    """

    MAKE_CLASS = auto()
    """MAKE_CLASS(name)  ( superclass method_dict -- class_obj )
    Pop a dict mapping method names to CodeObjects, then pop superclass (or None).
    Wrap it in a NovaClass and push it.
    Operand: class name (str).
    """

    # ── Object / attribute access ────────────────────────────────────────────

    GET_ATTR = auto()
    """GET_ATTR(attr_name)  ( obj -- value )
    Pop obj, push obj.<attr_name>.
    Operand: attribute name (str).
    Raises: NovaAttributeError if attr not found.
    """

    SET_ATTR = auto()
    """SET_ATTR(attr_name)  ( obj value -- )
    Pop value and obj, set obj.<attr_name> = value.
    Operand: attribute name (str).
    """

    # ── Collections ──────────────────────────────────────────────────────────

    BUILD_LIST = auto()
    """BUILD_LIST(n)  ( v1 v2 … vN -- list )
    Pop N values (v1 pushed first, vN is TOS), build a list, push it.
    Operand: number of elements (int).
    """

    BUILD_DICT = auto()
    """BUILD_DICT(n)  ( k1 v1 k2 v2 … kN vN -- dict )
    Pop 2*N values (keys and values interleaved, key pushed before value),
    build a dict, push it.
    Operand: number of key-value pairs (int).
    """

    GET_SUBSCR = auto()
    """GET_SUBSCR  ( collection index -- value )
    Pop index and collection, push collection[index].
    Raises: NovaIndexError / NovaKeyError on bad index.
    """

    SET_SUBSCR = auto()
    """SET_SUBSCR  ( collection index value -- )
    Pop value, index, collection.  Perform collection[index] = value.
    """

    # ── Exception handling ────────────────────────────────────────────────────

    THROW = auto()
    """THROW  ( exception -- )
    Pop an exception object and raise it.  The VM unwinds the call stack
    looking for a matching CATCH handler.
    """

    SETUP_TRY = auto()
    """SETUP_TRY(handler_ip)  ( -- )
    Register a try-block: if an exception is raised while this is active,
    jump to handler_ip.
    Operand: instruction index of the first CATCH handler (int).
    """

    POP_TRY = auto()
    """POP_TRY  ( -- )
    Remove the innermost try-block registration (normal exit from try body).
    """

    MATCH_EXCEPTION = auto()
    """MATCH_EXCEPTION(type_name)  ( exception -- exception bool )
    Peek at the current exception; push True if it is an instance of
    type_name, False otherwise.  Does NOT consume the exception.
    Operand: exception class name (str).
    """

    GET_EXCEPTION = auto()
    """GET_EXCEPTION  ( -- exception )
    Push the currently active exception object onto the stack.
    Used to bind the exception to the 'as e' alias in catch blocks.
    """

    # ── I/O (stdlib bridge) ───────────────────────────────────────────────────

    PRINT = auto()
    """PRINT(n)  ( v1 … vN -- )
    Pop N values and print them space-separated followed by a newline.
    Operand: number of values to print (int, default 1).
    Maps to std.io.print() from the stdlib.
    """

    # ── Program control ───────────────────────────────────────────────────────

    HALT = auto()
    """HALT  ( -- )
    Stop VM execution immediately.  The top of the global stack (if any)
    is treated as the program's exit value.
    """


# ---------------------------------------------------------------------------
# Helpers used by the bytecode emitter (compiler Phase 3)
# ---------------------------------------------------------------------------

#: Opcodes that require an operand
OPERAND_REQUIRED: frozenset[OpCode] = frozenset({
    OpCode.PUSH,
    OpCode.LOAD, OpCode.STORE,
    OpCode.LOAD_GLOBAL, OpCode.STORE_GLOBAL,
    OpCode.JMP, OpCode.JMP_IF_FALSE, OpCode.JMP_IF_TRUE,
    OpCode.CALL,
    OpCode.MAKE_FUNCTION,
    OpCode.MAKE_CLASS,
    OpCode.GET_ATTR, OpCode.SET_ATTR,
    OpCode.BUILD_LIST, OpCode.BUILD_DICT,
    OpCode.SETUP_TRY,
    OpCode.MATCH_EXCEPTION,
    OpCode.PRINT,
})

#: Opcodes that alter the instruction pointer
BRANCH_OPS: frozenset[OpCode] = frozenset({
    OpCode.JMP,
    OpCode.JMP_IF_FALSE,
    OpCode.JMP_IF_TRUE,
    OpCode.CALL,
    OpCode.RETURN,
    OpCode.RETURN_NONE,
    OpCode.HALT,
})
