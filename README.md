# Nova Contributor Guide

Welcome to the Nova programming language project! This README is intended for new developers joining the project, Claude AI sessions continuing development, and future contributors.

## 1. Project Overview

Nova is a modern programming language built with the following core philosophy:

*   **Simple**
*   **Powerful**
*   **Safe by Default**

**Goal:** To build a modern programming language capable of powering:
*   CLI apps
*   Web apps
*   APIs
*   AI applications
*   Future desktop apps

**Current Implementation:**
Nova is a custom language compiled to bytecode and executed on a Python Virtual Machine (VM).

---

## 2. Current Status

Here are the completed milestones for the project:

### Language
*   Variables
*   Functions
*   Arithmetic
*   Comparisons
*   Logic
*   If / Elif / Else
*   While
*   For
*   Imports
*   Classes
*   Inheritance
*   Exceptions

### Compiler
*   Lexer
*   Parser
*   AST
*   Bytecode compiler

### Runtime
*   Virtual Machine
*   Call stack
*   Globals
*   Functions

### Standard Library
*   JSON
*   Math
*   IO
*   Web
*   DB
*   Auth

### Web
*   GET routes
*   POST routes
*   Route parameters
*   Forms
*   JSON APIs

### Database
*   SQLite
*   Prepared statements

### Security
*   XSS protection
*   SQL injection protection
*   Password hashing
*   Sessions
*   Cookies

### Applications
*   Todo App
*   Blog
*   CMS

---

## 3. Repository Structure

Here is an overview of the Nova codebase structure and what each file does:

### `compiler/`
Contains the source code for the lexer, parser, AST, and bytecode compiler.
*   `lexer/` - Converts raw Nova source code into a stream of tokens.
*   `parser/` - Converts the token stream into an Abstract Syntax Tree (AST).
*   `ast/` - Defines the Abstract Syntax Tree node structures.
*   `compiler.py` - The core compiler that traverses the AST and generates bytecode instructions.
*   `symbol_table.py` - Manages scope, variable definitions, and tracking during compilation.

### `vm/`
The Python-based Virtual Machine that executes Nova bytecode.
*   `vm.py` - The core VM loop that processes instructions, manages frames, and coordinates execution.
*   `memory.py` - Manages memory allocation, object representation, and garbage collection concepts for Nova objects.
*   `instructions.py` - Defines the bytecode opcodes that the VM understands.
*   `modules.py` - Handles importing and loading standard library and user-defined modules into the VM.

### `stdlib/`
The Nova Standard Library containing built-in functionality.
*   `web.py` - Provides a built-in web server, routing, request/response handling, and HTML escaping (`web.safe_text`).
*   `db.py` - Database connectivity (SQLite) with mandatory prepared statements for SQL injection prevention.
*   `auth.py` - Session management, cookie handling, and secure password hashing.
*   `io.nova`, `json.nova`, `math.nova`, `string.nova`, `time.nova` - Standard library bindings exposing core Python functionality to the Nova language.

### `tests/`
Contains the automated test suite.
*   Unit tests for various language features (`test_if.py`, `test_while.py`, `test_classes.py`, etc.).
*   Integration tests for standard library modules (`test_web.py`, `test_db.py`, `test_auth.py`).
*   VM and Compiler tests (`test_compiler.py`, `test_vm.py`).

### `examples/`
Contains example applications built with Nova to demonstrate its capabilities.
*   `blog.nova` - A functioning blog application.
*   `cms.nova` - A complete Content Management System demonstrating routing, templating, and DB operations.
*   Various feature demos (`db_demo.nova`, `auth_demo.nova`, `json_demo.nova`, `web_hello.nova`, etc.).

### Root Files
*   `nova.py` - The main entry point to compile and run Nova programs (`python -m nova <file>`).
*   `NOVA_SPEC.md` - The language specification document.

---

## 4. Architecture

Nova follows a traditional compilation to bytecode architecture:

```mermaid
graph TD
    A[Nova Source] -->|Lexer| B[Tokens]
    B -->|Parser| C[AST]
    C -->|Compiler| D[Bytecode]
    D -->|VM| E[Runtime Execution]
```

**Architecture Layers:**
1.  **Lexer:** Reads raw text and turns it into tokens (keywords, identifiers, symbols).
2.  **Parser:** Takes tokens and builds an Abstract Syntax Tree (AST) following Nova's grammar rules.
3.  **Compiler:** Traverses the AST, performs semantic analysis (using symbol tables), and emits linear bytecode instructions.
4.  **Bytecode:** A compact representation of operations.
5.  **VM (Virtual Machine):** A stack-based machine that reads bytecode and manipulates the runtime state to perform the program's logic.

---

## 5. Current VM Design

The Nova Virtual Machine is designed as a stack-based machine.

### Core Concepts
*   **Stack:** Used for evaluating expressions and passing arguments. Operations pop arguments off the stack and push results.
*   **Frames:** Each function call creates a new Call Frame. Frames maintain local variables, the instruction pointer, and the return address.
*   **Globals:** Global state and module-level variables are maintained in a separate globals dictionary.
*   **Function Calls:** Handled by pushing arguments to the stack, invoking `CALL`, creating a new frame, and jumping execution. `RETURN` pops the frame and leaves the return value on the caller's stack.
*   **Exceptions:** Supported via `TRY_SETUP` and `TRY_END` opcodes that maintain an exception handler stack.
*   **Classes:** Represented as class objects with method dictionaries. Instances hold references to their class and instance-specific state.

### Important Opcodes
*   `LOAD_CONST`, `LOAD_NAME`, `STORE_NAME`, `LOAD_GLOBAL`, `STORE_GLOBAL`
*   `CALL_FUNCTION`, `RETURN_VALUE`
*   `JUMP_ABSOLUTE`, `POP_JUMP_IF_FALSE`
*   `BUILD_LIST`, `BUILD_MAP`
*   `LOAD_ATTR`, `STORE_ATTR`

> [!WARNING]
> The VM's core execution loop (`vm.py`), instruction definitions (`instructions.py`), and frame management **MUST NOT** be modified casually. Any changes here have profound impacts on the language's stability, backward compatibility, and performance.

---

## 6. Standard Library

### `web`
*   **Purpose:** Build web servers, handle HTTP requests, and manage routes.
*   **Public API:** `web.serve(port)`, `web.route(path, handler)`, `web.get_request()`, `web.safe_text(string)`.
*   **Example Usage:**
    ```nova
    import web
    def home() { return "Hello Web" }
    web.route("/", home)
    web.serve(8080)
    ```

### `db`
*   **Purpose:** Database interaction using SQLite with safety built-in.
*   **Public API:** `db.connect(filename)`, `db.execute(query, params)`, `db.query(query, params)`.
*   **Example Usage:**
    ```nova
    import db
    db.connect("app.db")
    db.execute("INSERT INTO users (name) VALUES (?)", ["Alice"])
    ```

### `auth`
*   **Purpose:** Secure user authentication and session management.
*   **Public API:** `auth.hash_password(pwd)`, `auth.check_password(pwd, hash)`, `auth.create_session(user_id)`.
*   **Example Usage:**
    ```nova
    import auth
    let h = auth.hash_password("secret")
    if auth.check_password("secret", h) { print("Valid!") }
    ```

### `json`
*   **Purpose:** JSON serialization and deserialization.
*   **Public API:** `json.stringify(obj)`, `json.parse(string)`.

### `math`
*   **Purpose:** Mathematical operations.
*   **Public API:** `math.random()`, `math.floor(val)`, `math.ceil(val)`.

### `io`
*   **Purpose:** File system input and output.
*   **Public API:** `io.read_file(path)`, `io.write_file(path, contents)`.

---

## 7. Security Philosophy

Nova's identity is **Simple**, **Powerful**, and **Safe by Default**.
We do not trust developers to remember to escape strings or prevent SQL injections. The language and standard library enforce security.

*   `web.safe_text()`: Provided to sanitize user input against Cross-Site Scripting (XSS).
*   **Prepared Statements:** The `db` module uses parameterized queries by default. Raw SQL concatenation is strongly discouraged and mitigated by design to prevent SQL Injection.
*   **Password Hashing:** `auth.hash_password` uses industry-standard secure hashing algorithms out of the box so developers don't invent their own insecure auth.
*   **Sessions:** Handled securely via HTTP-only cookies in the `auth` module.
*   **Ownership checks:** Applications like the CMS and Blog demonstrate checking user ownership of resources before allowing modifications.

These exist so that building a secure web application is the default path of least resistance.

---

## 8. Existing Applications

*   **Todo App:** Demonstrates basic web routing, form submission, and simple database integration.
*   **Blog:** Demonstrates more complex data models, rendering multiple views, and handling text content safely.
*   **CMS (Content Management System):** A full-featured application demonstrating authentication, sessions, route parameters, middleware patterns, and complex database relationships.

---

## 9. Contributor Rules

When contributing to Nova, adhere to the following rules:

*   **Prefer application-driven development:** Do not add language features in a vacuum.
*   **Do not add features because they look cool:** Only add features that solve a real problem.
*   **Build applications first:** Start by writing the application code you wish you could write.
*   **Let applications reveal missing framework features:** When the application code becomes painful or repetitive, *that* is the justification for a new language or stdlib feature.

**Example:**
The development of the CMS application revealed the need for:
*   String interpolation
*   Template engines
*   Middleware

---

## 10. Claude Development Rules

When modifying Nova in a Claude AI session, you must strictly follow these rules:

1.  Always specify **FILES TO MODIFY**.
2.  Always specify **FILES NOT TO MODIFY**.
3.  Define clear **SUCCESS CRITERIA**.
4.  Write or update **TESTS**.
5.  Avoid broad rewrites.
6.  Prefer minimal changes.
7.  Maintain backward compatibility.
8.  **Never rewrite the compiler, parser, or VM unless explicitly required.**

---

## 11. Current Roadmap

### Completed:
*   ✓ CMS
*   ✓ Auth
*   ✓ Route Parameters
*   ✓ Prepared Statements

### Next:
1.  String Interpolation
2.  Template Engine
3.  Middleware

### Future:
*   ORM
*   Package Manager
*   REPL
*   Better Error Messages
*   Documentation Site

### Far Future:
*   Nova → JavaScript Compiler
*   Nova UI DSL
*   Desktop Applications

---

## 12. Quick Start

### Running Nova Applications
To run a Nova program, use the python module execution syntax:
```bash
python -m nova examples/blog.nova
python -m nova examples/cms.nova
```

### Running Tests
To run the automated test suite, use pytest:
```bash
python -m pytest tests/ -v
```
