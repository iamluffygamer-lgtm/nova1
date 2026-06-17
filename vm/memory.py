"""
Nova VM — Memory Model  (NOVA_SPEC_v2 §VM)
==========================================
Answers the open question from the implementation plan:

  "Should we assume all values are standard Python objects, or implement
   custom wrapped types?"

  Decision for v1: Native Python objects (int, float, str, bool, None,
  list, dict) are used directly.  This keeps the VM simple and leverages
  Python's own GC — exactly as NOVA_SPEC_v2 §11 prescribes.
  Custom NovObject wrappers are deferred to v2 when OOP instances need
  their own attribute tables.

Components
──────────
  ValueStack    — operand stack for one call frame
  CallStack     — stack of active Frames
  Frame         — one activation record (local vars + ip + code)
  Heap          — global object store for long-lived objects
  CodeObject    — compiled bytecode for a function or top-level block
  NovaFunction  — a CodeObject bound to a closure environment
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, List, Dict, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from .instructions import Instruction


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

MAX_STACK_DEPTH: int = 512      # operand stack limit per frame
MAX_CALL_DEPTH: int  = 256      # call stack (recursion) limit


# ---------------------------------------------------------------------------
# Exceptions
# ---------------------------------------------------------------------------

class NovaError(Exception):
    """Base class for all Nova runtime exceptions."""
    def __init__(self, message: str = "", nova_type: str = "NovaError"):
        super().__init__(message)
        self.message = message
        self.nova_type = nova_type   # used by MATCH_EXCEPTION

class NovaTypeError(NovaError):
    def __init__(self, msg=""): super().__init__(msg, "TypeError")

class NovaValueError(NovaError):
    def __init__(self, msg=""): super().__init__(msg, "ValueError")

class NovaIndexError(NovaError):
    def __init__(self, msg=""): super().__init__(msg, "IndexError")

class NovaKeyError(NovaError):
    def __init__(self, msg=""): super().__init__(msg, "KeyError")

class NovaFileNotFoundError(NovaError):
    def __init__(self, msg=""): super().__init__(msg, "FileNotFoundError")

class NovaIOError(NovaError):
    def __init__(self, msg=""): super().__init__(msg, "IOError")

class NovaRuntimeError(NovaError):
    def __init__(self, msg=""): super().__init__(msg, "RuntimeError")

class NovaNotImplementedError(NovaError):
    def __init__(self, msg=""): super().__init__(msg, "NotImplementedError")

class NovaZeroDivisionError(NovaError):
    def __init__(self, msg=""): super().__init__(msg, "ZeroDivisionError")

class NovaCallDepthError(NovaRuntimeError):
    """Call stack exceeded MAX_CALL_DEPTH."""

class NovaStackOverflow(NovaRuntimeError):
    pass

class NovaStackUnderflow(NovaRuntimeError):
    pass

class NovaNameError(NovaRuntimeError):
    pass

class NovaAttributeError(NovaRuntimeError):
    pass

class NovaCallDepthError(NovaRuntimeError):
    """Call stack exceeded MAX_CALL_DEPTH."""

NOVA_EXCEPTION_TYPES: Dict[str, type] = {
    "NovaError":           NovaError,
    "TypeError":           NovaTypeError,
    "ValueError":          NovaValueError,
    "IndexError":          NovaIndexError,
    "KeyError":            NovaKeyError,
    "FileNotFoundError":   NovaFileNotFoundError,
    "IOError":             NovaIOError,
    "RuntimeError":        NovaRuntimeError,
    "NotImplementedError": NovaNotImplementedError,
    "ZeroDivisionError":   NovaZeroDivisionError,
}

@dataclass
class ExceptionState:
    exception: NovaError
    handled: bool = False
# ---------------------------------------------------------------------------
# CodeObject  — the compiled representation of a function or module
# ---------------------------------------------------------------------------

@dataclass
class CodeObject:
    """
    Immutable compiled bytecode unit.

    Attributes
    ──────────
    name        : Human-readable name (function name or '<module>').
    instructions: Flat list of Instruction objects in execution order.
    arity       : Number of formal parameters (0 for top-level code).
    param_names : Ordered list of parameter names (matched to call args).
    """
    name: str
    instructions: List["Instruction"]
    arity: int = 0
    param_names: List[str] = field(default_factory=list)

    def __repr__(self) -> str:
        return f"<CodeObject '{self.name}' arity={self.arity} instructions={len(self.instructions)}>"

    def disassemble(self) -> str:
        """Return a human-readable disassembly (useful with --emit-bytecode flag)."""
        lines = [f"=== {self.name} ==="]
        for idx, instr in enumerate(self.instructions):
            lines.append(f"  {idx:04d}  {instr!r}")
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# NovaFunction  — a CodeObject + closure
# ---------------------------------------------------------------------------

@dataclass
class NovaFunction:
    """
    A callable Nova function.

    Wraps a CodeObject and captures the enclosing scope for closures
    (v1: closures capture by reference to the enclosing Frame's locals).
    """
    name: str
    code: CodeObject
    closure_env: Dict[str, Any] = field(default_factory=dict)

    def __repr__(self) -> str:
        return f"<function {self.name}>"

    def __call__(self, *args: Any) -> Any:
        # Direct Python calling is not supported; use the VM's CALL opcode.
        raise NovaRuntimeError(
            f"NovaFunction '{self.name}' must be called through the VM, not directly from Python."
        )


# ---------------------------------------------------------------------------
# ValueStack  — the operand stack for a single call frame
# ---------------------------------------------------------------------------

class ValueStack:
    """
    A bounded LIFO stack for VM operands.

    Raises NovaStackOverflow / NovaStackUnderflow on limit violations
    so that buggy bytecode cannot corrupt the interpreter.
    """

    def __init__(self, limit: int = MAX_STACK_DEPTH) -> None:
        self._data: List[Any] = []
        self._limit = limit

    # ── Core operations ────────────────────────────────────────────────────

    def push(self, value: Any) -> None:
        """Push one value. Raises NovaStackOverflow if at capacity."""
        if len(self._data) >= self._limit:
            raise NovaStackOverflow(
                f"Stack overflow: depth reached {self._limit}"
            )
        self._data.append(value)

    def pop(self) -> Any:
        """Pop and return TOS. Raises NovaStackUnderflow on empty stack."""
        if not self._data:
            raise NovaStackUnderflow("Stack underflow: pop from empty stack")
        return self._data.pop()

    def peek(self, offset: int = 0) -> Any:
        """Return a value without removing it. offset=0 is TOS, 1 is TOS-1, …"""
        idx = -(1 + offset)
        try:
            return self._data[idx]
        except IndexError:
            raise NovaStackUnderflow(f"Stack underflow: peek at offset {offset} on stack of size {len(self._data)}")

    def pop_n(self, n: int) -> List[Any]:
        """Pop n values and return them in push order (oldest first)."""
        if len(self._data) < n:
            raise NovaStackUnderflow(
                f"Stack underflow: tried to pop {n} values from stack of size {len(self._data)}"
            )
        if n == 0:
            return []
        values = self._data[-n:]
        del self._data[-n:]
        return values   # [first_pushed, …, last_pushed]

    # ── Convenience ───────────────────────────────────────────────────────

    def dup(self) -> None:
        """Duplicate TOS."""
        self.push(self.peek())

    def swap(self) -> None:
        """Swap TOS and TOS-1."""
        a = self.pop()
        b = self.pop()
        self.push(a)
        self.push(b)

    def is_empty(self) -> bool:
        return len(self._data) == 0

    def __len__(self) -> int:
        return len(self._data)

    def __repr__(self) -> str:
        return f"ValueStack({self._data!r})"


# ---------------------------------------------------------------------------
# Frame  — one activation record on the call stack
# ---------------------------------------------------------------------------

@dataclass
class Frame:
    """
    One call frame in the Nova call stack.

    Each function call creates a new Frame. The Frame owns its local
    variable table and the instruction pointer for the function's
    CodeObject.

    Attributes
    ──────────
    code         : The CodeObject being executed.
    ip           : Instruction pointer — index into code.instructions.
    locals       : Local variable table for this activation.
    stack        : Operand stack local to this frame.
    return_value : Set by RETURN before this frame is torn down.
    try_stack    : Stack of (handler_ip) for active try-blocks.
    caller_frame : Back-pointer to the frame that called us (None for top).
    """
    code: CodeObject
    ip: int = 0
    locals: Dict[str, Any] = field(default_factory=dict)
    stack: ValueStack = field(default_factory=ValueStack)
    return_value: Any = None
    try_stack: List[int] = field(default_factory=list)   # list of handler_ip
    caller_frame: Optional["Frame"] = field(default=None, repr=False)
    is_bridge: bool = False

    def fetch(self) -> Optional["Instruction"]:
        """
        Fetch the instruction at ip and advance ip by 1.
        Returns None if we have run off the end of the code object.
        """
        if self.ip >= len(self.code.instructions):
            return None
        instr = self.code.instructions[self.ip]
        self.ip += 1
        return instr

    def jump(self, target: int) -> None:
        """Set ip to target (for JMP / JMP_IF_FALSE etc.)."""
        if target < 0 or target > len(self.code.instructions):
            raise NovaRuntimeError(
                f"Invalid jump target {target} in '{self.code.name}' "
                f"(valid range 0–{len(self.code.instructions)})"
            )
        self.ip = target

    def resolve(self, name: str) -> Any:
        """
        Look up a variable name in local scope.
        Raises NovaNameError if not found.
        """
        if name in self.locals:
            return self.locals[name]
        raise NovaNameError(f"Name '{name}' is not defined")

    def __repr__(self) -> str:
        return f"<Frame '{self.code.name}' ip={self.ip} locals={list(self.locals.keys())}>"


# ---------------------------------------------------------------------------
# Heap  — global object store
# ---------------------------------------------------------------------------

class Heap:
    """
    Global heap for Nova runtime objects.

    In v1 this is simply a dict mapping string keys to Python objects.
    It serves as the global variable namespace and as a store for
    long-lived objects (class definitions, module-level values).

    GC strategy (v1): entirely delegated to Python's reference-counting GC.
    Objects are removed from the heap by the program itself (del statement,
    scope exit) or when the VM shuts down.  Finaliser semantics (__del__)
    are not supported in v1 — see NOVA_SPEC_v2 §8 Open Decisions.
    """

    def __init__(self) -> None:
        self._store: Dict[str, Any] = {}

    def set(self, name: str, value: Any) -> None:
        self._store[name] = value

    def get(self, name: str) -> Any:
        if name not in self._store:
            raise NovaNameError(f"Global name '{name}' is not defined")
        return self._store[name]

    def has(self, name: str) -> bool:
        return name in self._store

    def delete(self, name: str) -> None:
        self._store.pop(name, None)

    def snapshot(self) -> Dict[str, Any]:
        """Return a shallow copy of the heap (useful for test assertions)."""
        return dict(self._store)

    def __repr__(self) -> str:
        return f"Heap({list(self._store.keys())})"

# ---------------------------------------------------------------------------
# Object-Oriented System
# ---------------------------------------------------------------------------

@dataclass
class NovaClass:
    name: str
    methods: Dict[str, CodeObject]
    superclass: Optional["NovaClass"] = None

@dataclass
class NovaInstance:
    klass: NovaClass
    attributes: Dict[str, Any] = field(default_factory=dict)

    def get_attr(self, name: str) -> Any:
        # 1. Check instance attributes
        if name in self.attributes:
            return self.attributes[name]
        
        # 2 & 3 & Step 6 Inheritance. Check methods on class and superclasses
        current = self.klass
        while current:
            if name in current.methods:
                return NovaBoundMethod(self, current.methods[name])
            current = current.superclass
            
        # 4. Raise error
        raise NovaAttributeError(f"'{self.klass.name}' object has no attribute '{name}'")

@dataclass
class NovaBoundMethod:
    instance: NovaInstance
    code: CodeObject

@dataclass
class NovaModule:
    name: str
    attributes: Dict[str, Any]

    def get_attr(self, name: str) -> Any:
        if name in self.attributes:
            return self.attributes[name]
        raise NovaAttributeError(f"module '{self.name}' has no attribute '{name}'")
