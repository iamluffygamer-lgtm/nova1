import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from vm.instructions import OpCode, Instruction
from vm.vm import VirtualMachine, CodeObject

def test_basic_arithmetic():
    # Program: (5 + 3) * 2
    instructions = [
        Instruction(OpCode.PUSH, 5),
        Instruction(OpCode.PUSH, 3),
        Instruction(OpCode.ADD),
        Instruction(OpCode.PUSH, 2),
        Instruction(OpCode.MUL),
        Instruction(OpCode.HALT)
    ]
    vm = VirtualMachine()
    vm.load_program(instructions)
    result = vm.run()
    assert result == 16, f"Expected 16, got {result}"
    print("test_basic_arithmetic passed")

def test_conditional_loop():
    # Program: Counting down from 3
    # 0: PUSH 3
    # 1: STORE "i"
    # 2: LOAD "i"       <- loop start
    # 3: PUSH 0
    # 4: CMP_GT
    # 5: JMP_IF_FALSE 11
    # 6: LOAD "i"
    # 7: PUSH 1
    # 8: SUB
    # 9: STORE "i"
    # 10: JMP 2
    # 11: LOAD "i"      <- loop end
    # 12: HALT
    instructions = [
        Instruction(OpCode.PUSH, 3),
        Instruction(OpCode.STORE, "i"),
        Instruction(OpCode.LOAD, "i"),        # 2
        Instruction(OpCode.PUSH, 0),
        Instruction(OpCode.CMP_GT),           # 4
        Instruction(OpCode.JMP_IF_FALSE, 11), # 5
        Instruction(OpCode.LOAD, "i"),
        Instruction(OpCode.PUSH, 1),
        Instruction(OpCode.SUB),
        Instruction(OpCode.STORE, "i"),
        Instruction(OpCode.JMP, 2),           # 10
        Instruction(OpCode.LOAD, "i"),        # 11
        Instruction(OpCode.HALT)
    ]
    vm = VirtualMachine()
    vm.load_program(instructions)
    result = vm.run()
    assert result == 0, f"Expected 0, got {result}"
    print("test_conditional_loop passed")

def test_function_call():
    # Subroutine: subtract 2
    # 0: LOAD "arg0"
    # 1: PUSH 2
    # 2: SUB
    # 3: RETURN
    sub_instr = [
        Instruction(OpCode.LOAD, "arg0"),
        Instruction(OpCode.PUSH, 2),
        Instruction(OpCode.SUB),
        Instruction(OpCode.RETURN)
    ]
    sub_code = CodeObject("sub_two", sub_instr, 1, ["arg0"])

    # Main program:
    # 0: PUSH <sub_code>
    # 1: MAKE_FUNCTION "sub_two"
    # 2: STORE "sub_two"
    # 3: LOAD "sub_two"
    # 4: PUSH 10
    # 5: CALL 1
    # 6: HALT
    instructions = [
        Instruction(OpCode.PUSH, sub_code),
        Instruction(OpCode.MAKE_FUNCTION, "sub_two"),
        Instruction(OpCode.STORE, "sub_two"),
        Instruction(OpCode.LOAD, "sub_two"),
        Instruction(OpCode.PUSH, 10),
        Instruction(OpCode.CALL, 1),
        Instruction(OpCode.HALT)
    ]
    vm = VirtualMachine()
    vm.load_program(instructions)
    result = vm.run()
    assert result == 8, f"Expected 8, got {result}"
    print("test_function_call passed")

if __name__ == "__main__":
    test_basic_arithmetic()
    test_conditional_loop()
    test_function_call()
    print("All VM tests passed!")
