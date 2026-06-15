# Nova Language Specification v2.0

> **Status:** Implementation-Ready  
> **Target Runtime:** Python 3.11+  
> **File Extension:** `.nv`  
> **This document is the single source of truth for the Nova compiler, VM, and tooling.**

---

## What Changed from v1

| Area | v1 | v2 Decision |
|---|---|---|
| Constructors | `__init__` (ambiguous) | `def init()` — clean Nova keyword |
| `this` | Implicit, unconfirmed | **Implicit** — always available inside class methods |
| Access modifiers | Undecided | `_` prefix = private, no new keywords |
| Memory management | Undecided | Delegates to Python GC; `__del__` not supported |
| Class syntax | Mixed (`class Shape(Drawable)` vs `extends`) | Unified: always use `extends` / `implements` |
| `void` return type | Used but never defined | Added `void` as a built-in type keyword |

---

## 1. Keyword List (36 total, under 40 limit)

| Category | Keywords |
|:---|:---|
| **Control Flow** | `if`, `elif`, `else`, `for`, `while`, `break`, `continue`, `in` |
| **Declarations** | `def`, `class`, `interface`, `let`, `const` |
| **OOP** | `extends`, `implements`, `this`, `super`, `init` |
| **Functions** | `return`, `async`, `await` |
| **Exceptions** | `try`, `catch`, `finally`, `throw` |
| **Modules** | `import`, `from`, `as` |
| **Logic & Values** | `and`, `or`, `not`, `is`, `True`, `False`, `None` |
| **Types** | `pass`, `void` |

> **Why `let` and `const`?**  
> These make variable intent explicit — `let` for mutable, `const` for immutable. This is critical for the type checker and makes Nova more readable than Python's implicit mutability.

---

## 2. Grammar (EBNF)

Nova uses **significant whitespace** (indentation-based blocks). The lexer must emit `INDENT` and `DEDENT` tokens.

```ebnf
program        = { statement } EOF ;

statement      = simple_stmt | compound_stmt ;

simple_stmt    = ( assign_stmt
                 | let_stmt
                 | const_stmt
                 | expr_stmt
                 | return_stmt
                 | throw_stmt
                 | import_stmt
                 | break_stmt
                 | continue_stmt
                 | pass_stmt ) NEWLINE ;

compound_stmt  = if_stmt | while_stmt | for_stmt | try_stmt
                 | func_def | class_def | interface_def ;

suite          = NEWLINE INDENT { statement } DEDENT ;

(* Variable declarations *)
let_stmt       = "let" IDENT [ ":" type_hint ] "=" expr ;
const_stmt     = "const" IDENT [ ":" type_hint ] "=" expr ;
assign_stmt    = expr ( "=" | "+=" | "-=" | "*=" | "/=" ) expr ;

(* Control flow *)
if_stmt        = "if" expr ":" suite
                 { "elif" expr ":" suite }
                 [ "else" ":" suite ] ;
while_stmt     = "while" expr ":" suite ;
for_stmt       = "for" IDENT "in" expr ":" suite ;
try_stmt       = "try" ":" suite
                 { "catch" type_hint [ "as" IDENT ] ":" suite }
                 [ "finally" ":" suite ] ;

(* Definitions *)
func_def       = [ "async" ] "def" IDENT "(" [ params ] ")" [ "->" type_hint ] ":" suite ;
params         = param { "," param } ;
param          = IDENT [ ":" type_hint ] [ "=" expr ] ;

class_def      = "class" IDENT
                 [ "extends" IDENT ]
                 [ "implements" IDENT { "," IDENT } ]
                 ":" suite ;

interface_def  = "interface" IDENT
                 [ "extends" IDENT { "," IDENT } ]
                 ":" suite ;

(* Constructor — special form inside class body only *)
init_def       = "def" "init" "(" [ params ] ")" ":" suite ;

(* Types *)
type_hint      = IDENT [ "[" type_hint { "," type_hint } "]" ] [ "?" ] ;

(* Import *)
import_stmt    = "import" dotted_name
               | "from" dotted_name "import" IDENT [ "as" IDENT ] ;
dotted_name    = IDENT { "." IDENT } ;

(* Literals *)
literal        = INTEGER | FLOAT | STRING | "True" | "False" | "None" ;
```

---

## 3. Type System

Nova uses **gradual typing**. Omitting a type annotation defaults to `Any`. The type checker enforces annotated types at compile time; unannotated code is allowed to pass through.

### 3.1 Primitives

| Type | Description |
|---|---|
| `int` | Arbitrary-precision integer |
| `float` | IEEE 754 double-precision |
| `bool` | `True` or `False` |
| `str` | Immutable UTF-8 string |
| `bytes` | Mutable raw byte array |
| `void` | No return value (functions only) |
| `Any` | Opt-out of type checking |

### 3.2 Generic Collections

| Type | Description |
|---|---|
| `list[T]` | Ordered, mutable, dynamic array |
| `dict[K, V]` | Hash map |
| `set[T]` | Unordered, unique values |
| `tuple[T1, T2]` | Fixed-size, heterogeneous, immutable |

### 3.3 Nullability

Types are **non-nullable by default**. Append `?` to make a type optional:

```
str?         # nullable string (str or None)
list[int]?   # nullable list of ints
```

This maps to `Optional[T]` in Python at runtime.

### 3.4 Type Checking Rules

1. If both sides of an assignment are annotated, types must be compatible.
2. `Any` is compatible with every type.
3. Function return types are checked at every `return` statement.
4. Passing a nullable (`T?`) where a non-nullable (`T`) is required is a **type error**.

---

## 4. Variable Declarations

```nova
let x: int = 5          # mutable
const PI: float = 3.14  # immutable — reassignment is a compile error
y = 10                  # implicit let (allowed, type is Any)
```

The compiler should warn on implicit declarations when `--strict` mode is enabled.

---

## 5. Class & Interface Design

### 5.1 Rules

- Classes support **single inheritance** only (`extends`).
- Classes may **implement multiple interfaces** (`implements`).
- Interfaces may **extend multiple interfaces**.
- All interface methods are abstract by default.
- `this` is implicit inside all instance methods.
- Constructors use `def init()` — not `__init__`.
- `super.init()` calls the parent constructor.
- Private members use `_` prefix (convention, not enforced by the compiler in v1).

### 5.2 Example

```nova
interface Drawable:
    def draw() -> void:
        pass

interface Resizable:
    def resize(scale: float) -> void:
        pass

class Shape:
    x: int = 0
    y: int = 0

    def init(x: int, y: int):
        this.x = x
        this.y = y

    def _validate() -> bool:   # private by convention
        return this.x >= 0 and this.y >= 0


class Circle extends Shape implements Drawable, Resizable:
    radius: float

    def init(x: int, y: int, radius: float):
        super.init(x, y)
        this.radius = radius

    def draw() -> void:
        print("Drawing circle at", this.x, this.y)

    def resize(scale: float) -> void:
        this.radius = this.radius * scale
```

### 5.3 Field Declarations

Fields are declared in the class body with an optional default:

```nova
class Config:
    host: str = "localhost"
    port: int = 8080
    debug: bool? = None
```

---

## 6. Module & Import System

Files are modules. Directories containing `__init__.nv` are packages.

```nova
import math
from networking.http import request as http_req
from .utils import helper         # relative import
from collections import list as NList
```

### Resolution Order

1. Built-in stdlib (`std.*`)
2. Project-local packages (relative to project root)
3. Installed packages (Nova package manager cache)

---

## 7. Error Handling

Nova uses `try / catch / finally` and `throw`. All exceptions are **unchecked** (no forced declaration like Java's `throws`).

```nova
class ConfigError extends NovaError:
    def init(msg: str):
        super.init(msg)

def read_config(path: str) -> str:
    try:
        let f = open(path)
        return f.read()
    catch FileNotFoundError as e:
        throw ConfigError("Config file missing: " + path)
    finally:
        print("read_config finished")
```

### Built-in Exception Hierarchy

```
NovaError
├── TypeError
├── ValueError
├── IndexError
├── KeyError
├── FileNotFoundError
├── IOError
├── RuntimeError
└── NotImplementedError
```

All user-defined exceptions must extend `NovaError` or one of its subclasses.

---

## 8. Async / Concurrency Model

Nova uses a **single-threaded event loop** (maps to Python `asyncio`). There is no multi-threading in v1.

```nova
async def fetch(url: str) -> str:
    let response = await http_get(url)
    return response.body

async def main():
    let data = await fetch("https://api.example.com/data")
    print(data)
```

### Rules

- `await` can only be used inside an `async def`.
- `async def` returns an implicit `Promise[T]` (wraps the return type).
- The entry point `main()` may be `async` — the runtime handles the event loop.

---

## 9. Standard Library (stdlib) — v1 Scope

These modules must exist before the compiler is considered functional:

| Module | Contents |
|---|---|
| `std.io` | `print()`, `input()`, `open()`, file read/write |
| `std.math` | `abs()`, `sqrt()`, `floor()`, `ceil()`, `pow()`, `PI`, `E` |
| `std.string` | `len()`, `split()`, `join()`, `trim()`, `upper()`, `lower()` |
| `std.list` | `map()`, `filter()`, `reduce()`, `sort()`, `reverse()` |
| `std.error` | `NovaError` and all built-in exception types |
| `std.type` | `type()`, `isinstance()`, `cast()` |

---

## 10. Compiler Flags

| Flag | Effect |
|---|---|
| `--strict` | Warn on missing type annotations |
| `--no-warn` | Suppress all warnings |
| `--emit-ast` | Dump the AST to stdout as JSON |
| `--emit-bytecode` | Dump Nova bytecode before execution |
| `--debug` | Enable VM debug tracing |

---

## 11. Open Decisions (Deferred to v2)

These are **intentionally out of scope** for the first compiler build:

1. **Access modifiers as keywords** (`public`, `private`, `protected`) — deferred; use `_` prefix for now.
2. **Generics on user-defined classes** — e.g., `class Stack[T]:` — deferred to v2.
3. **Decorators** — `@annotation` syntax — deferred to v2.
4. **Operator overloading** — deferred to v2.
5. **LLVM native compilation** — deferred; v1 targets Nova VM only.
6. **Multi-threading** — deferred; v1 is single-threaded async only.

---

## 12. Lexer Token Reference

This table is the authoritative input for writing the lexer.

| Token Type | Examples / Pattern |
|---|---|
| `INTEGER` | `0`, `42`, `1_000_000` |
| `FLOAT` | `3.14`, `0.5`, `1e10` |
| `STRING` | `"hello"`, `'world'`, `"""multi"""` |
| `IDENT` | `[a-zA-Z_][a-zA-Z0-9_]*` |
| `KEYWORD` | See Section 1 |
| `OP` | `+`, `-`, `*`, `/`, `%`, `**`, `//` |
| `COMPARE` | `==`, `!=`, `<`, `>`, `<=`, `>=` |
| `ASSIGN` | `=`, `+=`, `-=`, `*=`, `/=` |
| `ARROW` | `->` |
| `COLON` | `:` |
| `COMMA` | `,` |
| `DOT` | `.` |
| `LPAREN` / `RPAREN` | `(` / `)` |
| `LBRACKET` / `RBRACKET` | `[` / `]` |
| `NEWLINE` | `\n` (significant) |
| `INDENT` | Increase in indentation level |
| `DEDENT` | Decrease in indentation level |
| `COMMENT` | `# ...` to end of line (discarded) |
| `EOF` | End of file |

---

*Nova Language Specification v2.0 — ready for Compiler Phase 1 (Lexer + Parser + AST)*