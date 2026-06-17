from .instructions import OpCode, Instruction
from .memory import (
    Frame, ValueStack, Heap, CodeObject, NovaFunction, NovaClass,
    NovaInstance, NovaBoundMethod, NovaModule, NovaError,
    NovaRuntimeError, NovaAttributeError, NovaStackOverflow,
    NovaStackUnderflow, NovaNameError, NovaZeroDivisionError,
    NovaIndexError, NovaKeyError, NOVA_EXCEPTION_TYPES, ExceptionState
)
from .modules import ModuleLoader

class VirtualMachine:
    """The Nova Virtual Machine executor."""
    def __init__(self):
        self.call_stack = []
        self.heap = Heap()
        self.heap.set("len", len)
        self.is_halted = False
        self.active_exception = None
        
        for name, cls in NOVA_EXCEPTION_TYPES.items():
            self.heap.set(name, cls)
        
        self.module_loader = ModuleLoader(self)
        self.heap.set("__import__", self.module_loader.import_module)

    def load_program(self, instructions):
        code_obj = CodeObject("<main>", instructions)
        main_frame = Frame(code_obj)
        self.call_stack.append(main_frame)

    @property
    def current_frame(self):
        return self.call_stack[-1] if self.call_stack else None

    def _handle_exception(self, exc: NovaError) -> bool:
        """
        Unwind the call stack looking for a handler.
        Returns True if a handler was found (execution continues at handler_ip).
        Returns False if unhandled (VM should halt with error).
        """
        self.active_exception = ExceptionState(exception=exc)

        # Search current frame first, then caller frames
        while self.call_stack:
            frame = self.call_stack[-1]
            if frame.try_stack:
                handler_ip = frame.try_stack.pop()
                frame.ip = handler_ip
                return True
            # No handler in this frame — pop it and keep unwinding
            self.call_stack.pop()

        return False  # unhandled

    def _run_frame(self, frame: Frame) -> None:
        """
        Execute instructions in a single frame until RETURN or HALT.
        The existing run() loop should call this internally.
        All exception handling stays exactly as-is.
        """
        while not self.is_halted and frame in self.call_stack:
            current = self.current_frame
            instr = current.fetch()
            if instr is None:
                break
            try:
                self.execute_instruction(instr, current)
            except NovaError as e:
                if not self._handle_exception(e):
                    raise

    def call_nova_function(self, fn, args: list) -> any:
        """
        Call a NovaFunction or NovaBoundMethod from Python code.
        """
        # 1. Create a new Frame for the function's CodeObject
        code = fn.code if isinstance(fn, NovaFunction) else fn.code
        if isinstance(code, NovaFunction):
            code = code.code
        frame = Frame(code)
        frame.is_bridge = True

        # 2. Bind args to fn.code.param_names in frame.locals
        for param_name, value in zip(code.param_names, args):
            frame.locals[param_name] = value

        if isinstance(fn, NovaFunction):
            frame.locals.update(fn.closure_env)

        # 3. If fn is a NovaBoundMethod, inject 'this' into frame.locals
        if isinstance(fn, NovaBoundMethod):
            frame.locals['this'] = fn.instance

        # 4. Push the frame onto self.call_stack
        self.call_stack.append(frame)

        # 5. Call self._run_frame(frame)
        was_halted = self.is_halted
        self.is_halted = False
        try:
            self._run_frame(frame)
        finally:
            self.is_halted = was_halted

        # 6. Pop the frame (handled by RETURN usually, but safe to check)
        if frame in self.call_stack:
            self.call_stack.remove(frame)

        # 7. Return frame.return_value
        return frame.return_value

    def run(self):
        """Execute the loaded program."""
        while not self.is_halted and self.current_frame:
            self._run_frame(self.current_frame)

        # Return TOS from the main frame if it halted or finished naturally
        if self.call_stack:
            frame = self.call_stack[-1]
            if not frame.stack.is_empty():
                return frame.stack.pop()
        return None

    def execute_instruction(self, instr: Instruction, frame: Frame):
        op = instr.opcode
        val = instr.operand
        stack = frame.stack

        # ── Stack manipulation ──────────────────────────────────────────────────
        if op == OpCode.PUSH:
            stack.push(val)
        elif op == OpCode.POP:
            stack.pop()
        elif op == OpCode.DUP:
            v = stack.peek()
            stack.push(v)
        elif op == OpCode.SWAP:
            a = stack.pop()
            b = stack.pop()
            stack.push(a)
            stack.push(b)

        # ── Variable access ─────────────────────────────────────────────────────
        elif op == OpCode.LOAD:
            if val not in frame.locals:
                raise NameError(f"Local variable '{val}' not defined")
            stack.push(frame.locals[val])
        elif op == OpCode.STORE:
            frame.locals[val] = stack.pop()
        elif op == OpCode.LOAD_GLOBAL:
            stack.push(self.heap.get(val))
        elif op == OpCode.STORE_GLOBAL:
            self.heap.set(val, stack.pop())

        # ── Arithmetic ──────────────────────────────────────────────────────────
        elif op == OpCode.ADD:
            a = stack.pop()
            b = stack.pop()
            stack.push(b + a)
        elif op == OpCode.SUB:
            a = stack.pop()
            b = stack.pop()
            stack.push(b - a)
        elif op == OpCode.MUL:
            a = stack.pop()
            b = stack.pop()
            stack.push(b * a)
        elif op == OpCode.DIV:
            a = stack.pop()
            b = stack.pop()
            if a == 0:
                raise NovaZeroDivisionError("Division by zero")
            stack.push(b / a)
        elif op == OpCode.FLOORDIV:
            a = stack.pop()
            b = stack.pop()
            if a == 0:
                raise NovaZeroDivisionError("Division by zero")
            stack.push(b // a)
        elif op == OpCode.MOD:
            a = stack.pop()
            b = stack.pop()
            if a == 0:
                raise NovaZeroDivisionError("Modulo by zero")
            stack.push(b % a)
        elif op == OpCode.POW:
            a = stack.pop()
            b = stack.pop()
            stack.push(b ** a)
        elif op == OpCode.NEG:
            a = stack.pop()
            stack.push(-a)

        # ── Comparison ──────────────────────────────────────────────────────────
        elif op == OpCode.CMP_EQ:
            a = stack.pop()
            b = stack.pop()
            stack.push(b == a)
        elif op == OpCode.CMP_NEQ:
            a = stack.pop()
            b = stack.pop()
            stack.push(b != a)
        elif op == OpCode.CMP_LT:
            a = stack.pop()
            b = stack.pop()
            stack.push(b < a)
        elif op == OpCode.CMP_LTE:
            a = stack.pop()
            b = stack.pop()
            stack.push(b <= a)
        elif op == OpCode.CMP_GT:
            a = stack.pop()
            b = stack.pop()
            stack.push(b > a)
        elif op == OpCode.CMP_GTE:
            a = stack.pop()
            b = stack.pop()
            stack.push(b >= a)

        # ── Logic ───────────────────────────────────────────────────────────────
        elif op == OpCode.AND:
            a = stack.pop()
            b = stack.pop()
            stack.push(b and a)
        elif op == OpCode.OR:
            a = stack.pop()
            b = stack.pop()
            stack.push(b or a)
        elif op == OpCode.NOT:
            a = stack.pop()
            stack.push(not a)

        # ── Control flow ────────────────────────────────────────────────────────
        elif op == OpCode.JMP:
            frame.ip = val
        elif op == OpCode.JMP_IF_FALSE:
            cond = stack.pop()
            if not cond:
                frame.ip = val
        elif op == OpCode.JMP_IF_TRUE:
            cond = stack.pop()
            if cond:
                frame.ip = val

        # ── Functions ───────────────────────────────────────────────────────────
        elif op == OpCode.MAKE_FUNCTION:
            code_obj = stack.pop()
            func = NovaFunction(val, code_obj, frame.locals.copy())
            stack.push(func)
        elif op == OpCode.MAKE_CLASS:
            method_dict = stack.pop()
            superclass = stack.pop()
            klass = NovaClass(val, method_dict, superclass)
            stack.push(klass)
        elif op == OpCode.CALL:
            argc = val
            args = stack.pop_n(argc)
            func = stack.pop()

            if isinstance(func, NovaFunction):
                new_frame = Frame(func.code)
                for param_name, arg in zip(func.code.param_names, args):
                    new_frame.locals[param_name] = arg
                new_frame.locals.update(func.closure_env)
                self.call_stack.append(new_frame)
            elif isinstance(func, NovaClass):
                instance = NovaInstance(klass=func, attributes={})
                stack.push(instance)
                
                init_code = None
                current = func
                while current:
                    if 'init' in current.methods:
                        init_code = current.methods['init']
                        break
                    current = current.superclass

                if init_code:
                    if isinstance(init_code, NovaFunction):
                        init_code = init_code.code
                    new_frame = Frame(init_code)
                    new_frame.locals['this'] = instance
                    for param_name, arg in zip(init_code.param_names, args):
                        new_frame.locals[param_name] = arg
                    # Mark the frame so RETURN doesn't push its return value
                    new_frame.is_init = True
                    self.call_stack.append(new_frame)
            elif isinstance(func, NovaBoundMethod):
                code = func.code
                if isinstance(code, NovaFunction):
                    code = code.code
                new_frame = Frame(code)
                new_frame.locals['this'] = func.instance
                for param_name, arg in zip(code.param_names, args):
                    new_frame.locals[param_name] = arg
                self.call_stack.append(new_frame)
            else:
                result = func(*args)
                stack.push(result)

        elif op == OpCode.RETURN:
            ret_val = stack.pop()
            frame.return_value = ret_val
            self.call_stack.pop()
            if getattr(frame, 'is_init', False):
                pass # Don't push anything, instance is already on caller stack
            elif getattr(frame, 'is_bridge', False):
                pass # Return directly to bridge logic
            elif self.call_stack:
                self.call_stack[-1].stack.push(ret_val)
            else:
                self.is_halted = True
                stack.push(ret_val)
        
        elif op == OpCode.RETURN_NONE:
            frame.return_value = None
            self.call_stack.pop()
            if getattr(frame, 'is_init', False):
                pass
            elif getattr(frame, 'is_bridge', False):
                pass
            elif self.call_stack:
                self.call_stack[-1].stack.push(None)
            else:
                self.is_halted = True
                stack.push(None)

        # ── Collections & Attributes ─────────────────────────────────────────────
        elif op == OpCode.GET_SUBSCR:
            index = stack.pop()
            collection = stack.pop()
            try:
                stack.push(collection[index])
            except IndexError:
                raise NovaIndexError(f"List index out of range: {index}")
            except KeyError:
                raise NovaKeyError(f"Dict key not found: {index}")
            
        elif op == OpCode.GET_ATTR:
            obj = stack.pop()
            if isinstance(obj, NovaInstance) or isinstance(obj, NovaModule):
                stack.push(obj.get_attr(val))
            elif isinstance(obj, NovaError):
                if hasattr(obj, val):
                    stack.push(getattr(obj, val))
                else:
                    raise NovaAttributeError(f"'{obj.nova_type}' object has no attribute '{val}'")
            elif hasattr(obj, val) and not val.startswith('_'):
                attr = getattr(obj, val)
                stack.push(attr)
            else:
                raise NovaAttributeError(f"Cannot GET_ATTR '{val}' on type {type(obj).__name__}")
                
        elif op == OpCode.SET_ATTR:
            value = stack.pop()
            obj = stack.pop()
            if isinstance(obj, NovaInstance):
                obj.attributes[val] = value
            elif isinstance(obj, dict):
                obj[val] = value
            else:
                raise NovaAttributeError(f"Cannot SET_ATTR '{val}' on type {type(obj).__name__}")

        # ── Exception Handling ──────────────────────────────────────────────────
        elif op == OpCode.SETUP_TRY:
            frame.try_stack.append(val)
            
        elif op == OpCode.POP_TRY:
            if frame.try_stack:
                frame.try_stack.pop()
                
        elif op == OpCode.MATCH_EXCEPTION:
            exc = self.active_exception.exception if self.active_exception else None
            target_class = NOVA_EXCEPTION_TYPES.get(val, NovaError)
            result = isinstance(exc, target_class)
            stack.push(result)
            
        elif op == OpCode.GET_EXCEPTION:
            if self.active_exception:
                stack.push(self.active_exception.exception)
            else:
                stack.push(None)
                
        elif op == OpCode.THROW:
            value = stack.pop()
            if isinstance(value, NovaError):
                exc = value
            elif isinstance(value, str):
                exc = NovaRuntimeError(value)
            else:
                exc = NovaRuntimeError(str(value))
                
            if not self._handle_exception(exc):
                raise exc

        # ── Program control ─────────────────────────────────────────────────────
        elif op == OpCode.HALT:
            self.is_halted = True
            
        elif op == OpCode.PRINT:
            argc = val
            args = [stack.pop() for _ in range(argc)]
            args.reverse()
            print(*args)
            
        else:
            raise NotImplementedError(f"OpCode {op} not implemented")
