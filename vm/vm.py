from .instructions import OpCode, Instruction
from .memory import Frame, ValueStack, Heap, CodeObject, NovaFunction, NovaRuntimeError, NovaClass, NovaInstance, NovaBoundMethod, NovaAttributeError, NovaModule
from .modules import ModuleLoader

class VirtualMachine:
    """The Nova Virtual Machine executor."""
    def __init__(self):
        self.call_stack = []
        self.heap = Heap()
        self.heap.set("len", len)
        self.is_halted = False
        
        self.module_loader = ModuleLoader()
        self.heap.set("__import__", self.module_loader.import_module)

    def load_program(self, instructions):
        code_obj = CodeObject("<main>", instructions)
        main_frame = Frame(code_obj)
        self.call_stack.append(main_frame)

    @property
    def current_frame(self):
        return self.call_stack[-1] if self.call_stack else None

    def run(self):
        """Execute the loaded program."""
        while not self.is_halted and self.current_frame:
            frame = self.current_frame
            instr = frame.fetch()
            if instr is None:
                break
            self.execute_instruction(instr, frame)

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
                raise NovaRuntimeError("Division by zero")
            stack.push(b / a)
        elif op == OpCode.FLOORDIV:
            a = stack.pop()
            b = stack.pop()
            if a == 0:
                raise NovaRuntimeError("Division by zero")
            stack.push(b // a)
        elif op == OpCode.MOD:
            a = stack.pop()
            b = stack.pop()
            if a == 0:
                raise NovaRuntimeError("Modulo by zero")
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
                for i, arg in enumerate(args):
                    new_frame.locals[f"arg{i}"] = arg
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
                    for i, arg in enumerate(args):
                        new_frame.locals[f"arg{i}"] = arg
                    # Mark the frame so RETURN doesn't push its return value
                    new_frame.is_init = True
                    self.call_stack.append(new_frame)
            elif isinstance(func, NovaBoundMethod):
                code = func.code
                if isinstance(code, NovaFunction):
                    code = code.code
                new_frame = Frame(code)
                new_frame.locals['this'] = func.instance
                for i, arg in enumerate(args):
                    new_frame.locals[f"arg{i}"] = arg
                self.call_stack.append(new_frame)
            else:
                result = func(*args)
                stack.push(result)

        elif op == OpCode.RETURN:
            ret_val = stack.pop()
            self.call_stack.pop()
            if getattr(frame, 'is_init', False):
                pass # Don't push anything, instance is already on caller stack
            elif self.call_stack:
                self.call_stack[-1].stack.push(ret_val)
            else:
                self.is_halted = True
                stack.push(ret_val)
        
        elif op == OpCode.RETURN_NONE:
            self.call_stack.pop()
            if getattr(frame, 'is_init', False):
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
            stack.push(collection[index])
            
        elif op == OpCode.GET_ATTR:
            obj = stack.pop()
            if isinstance(obj, NovaInstance) or isinstance(obj, NovaModule):
                stack.push(obj.get_attr(val))
            else:
                raise NovaAttributeError(f"Cannot GET_ATTR '{val}' on type {type(obj)}")
                
        elif op == OpCode.SET_ATTR:
            value = stack.pop()
            obj = stack.pop()
            if isinstance(obj, NovaInstance):
                obj.attributes[val] = value
            elif isinstance(obj, dict):
                obj[val] = value
            else:
                raise NovaAttributeError(f"Cannot SET_ATTR '{val}' on type {type(obj)}")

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
