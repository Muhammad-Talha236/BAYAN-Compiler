"""Stack-based Virtual Machine for executing BAYAN bytecode."""

from BAYAN.optimization.ir_utils import is_temporary

from .generator import Instruction


class ZubaanRuntimeError(Exception):
    """Raised when BAYAN bytecode execution encounters a runtime error."""
    pass


class ZubaanVM:
    """Executes BAYAN stack-based bytecode instructions."""

    def __init__(self, max_steps=100_000):
        self.max_steps = max_steps
        self.stack = []
        self.memory = {}
        self.types = {}
        self.global_memory = self.memory
        self.global_types = self.types
        self.call_stack = []
        self.pending_args = []
        self.ip = 0
        self.output = []

    def execute(self, bytecode, max_steps=None):
        self.stack = []
        self.memory = {}
        self.types = {}
        self.global_memory = self.memory
        self.global_types = self.types
        self.call_stack = []
        self.pending_args = []
        self.ip = 0
        self.output = []

        if not bytecode:
            raise ZubaanRuntimeError("Empty bytecode program (missing HALT).")

        step_limit = self.max_steps if max_steps is None else max_steps
        steps = 0

        while self.ip < len(bytecode):
            steps += 1
            if step_limit is not None and steps > step_limit:
                raise ZubaanRuntimeError(
                    f"Execution step limit ({step_limit}) exceeded (possible infinite loop)."
                )

            instr = bytecode[self.ip]
            if not isinstance(instr, Instruction):
                raise ZubaanRuntimeError(f"Invalid instruction at ip={self.ip}: {instr!r}")

            self.ip += 1
            opcode = instr.opcode

            if opcode == "HALT":
                return list(self.output)

            if opcode == "DECLARE":
                self._exec_declare(instr.operand)
            elif opcode == "PUSH_CONST":
                if instr.operand is None:
                    raise ZubaanRuntimeError(f"Invalid PUSH_CONST operand: {instr.operand!r}")
                self.stack.append(instr.operand)
            elif opcode == "LOAD":
                self._exec_load(instr.operand)
            elif opcode == "STORE":
                self._exec_store(instr.operand)
            elif opcode == "NEG":
                val = self._pop()
                self._require_numeric(val, "NEG")
                self.stack.append(-val)
            elif opcode == "NOT":
                val = self._pop()
                self._require_bool(val, "NOT")
                self.stack.append(not val)
            elif opcode == "CAST_INT":
                val = self._pop()
                self._require_numeric(val, "CAST_INT")
                self.stack.append(int(val))
            elif opcode == "CAST_FLOAT":
                val = self._pop()
                self._require_numeric(val, "CAST_FLOAT")
                self.stack.append(float(val))
            elif opcode in ("ADD", "SUB", "MUL", "DIV", "MOD"):
                self._exec_arithmetic(opcode)
            elif opcode in ("AND", "OR"):
                self._exec_logical(opcode)
            elif opcode in ("EQ", "NEQ"):
                self._exec_equality(opcode)
            elif opcode in ("GT", "LT", "GE", "LE"):
                self._exec_relational(opcode)
            elif opcode == "JUMP":
                self.ip = self._validate_jump_target(instr.operand, len(bytecode))
            elif opcode == "JUMP_IF_FALSE":
                cond = self._pop()
                self._require_bool(cond, "JUMP_IF_FALSE")
                target = self._validate_jump_target(instr.operand, len(bytecode))
                if not cond:
                    self.ip = target
            elif opcode == "ENTER_FRAME":
                self._exec_enter_frame(instr.operand)
            elif opcode == "CALL":
                self._exec_call(instr.operand, len(bytecode))
            elif opcode == "RETURN":
                ret_val = self._pop()
                self._exec_return(ret_val)
            elif opcode == "RETURN_VOID":
                self._exec_return(None)
            elif opcode == "POP":
                self._pop()
            elif opcode == "PRINT":
                val = self._pop()
                self.output.append(self._format_output(val))
            else:
                raise ZubaanRuntimeError(f"Unknown opcode '{opcode}' at ip={self.ip - 1}.")

        raise ZubaanRuntimeError("Program ended without HALT instruction.")

    def _pop(self):
        if not self.stack:
            raise ZubaanRuntimeError(f"Stack underflow at ip={self.ip - 1}.")
        return self.stack.pop()

    def _require_numeric(self, value, op):
        if type(value) not in (int, float):
            raise ZubaanRuntimeError(
                f"Operator '{op}' requires numeric operand, got {type(value).__name__}."
            )

    def _require_bool(self, value, op):
        if type(value) is not bool:
            raise ZubaanRuntimeError(
                f"Operator '{op}' requires BOOL operand, got {type(value).__name__}."
            )

    SUPPORTED_TYPES = {"INT", "FLOAT", "BOOL", "STRING", "CHAR"}

    def _exec_declare(self, operand):
        if not isinstance(operand, tuple) or len(operand) != 2:
            raise ZubaanRuntimeError(f"Invalid DECLARE operand: {operand!r}")
        name, var_type = operand
        if not isinstance(name, str) or not name:
            raise ZubaanRuntimeError(f"Invalid variable name in DECLARE: {name!r}")
        if var_type not in self.SUPPORTED_TYPES:
            raise ZubaanRuntimeError(f"Unsupported type '{var_type}' in DECLARE.")
        self.types[name] = var_type
        self.memory[name] = None

    def _exec_load(self, name):
        if name in self.memory:
            value = self.memory[name]
        elif self.call_stack and name in self.global_memory:
            value = self.global_memory[name]
        else:
            raise ZubaanRuntimeError(f"Undeclared variable '{name}'.")
        if value is None:
            raise ZubaanRuntimeError(f"Variable '{name}' used before initialization.")
        self.stack.append(value)

    def _exec_store(self, name):
        if not isinstance(name, str) or not name:
            raise ZubaanRuntimeError(f"Invalid STORE target: {name!r}")

        if is_temporary(name) or name in self.memory:
            value = self._pop()
            declared_type = self.types.get(name)
            if declared_type is not None:
                value = self._coerce_for_type(value, declared_type, name)
            self.memory[name] = value
            return

        if self.call_stack and name in self.global_memory:
            value = self._pop()
            declared_type = self.global_types.get(name)
            if declared_type is not None:
                value = self._coerce_for_type(value, declared_type, name)
            self.global_memory[name] = value
            return

        raise ZubaanRuntimeError(f"Cannot assign to undeclared variable '{name}'.")

    def _exec_call(self, operand, code_len):
        if not isinstance(operand, tuple) or len(operand) != 2:
            raise ZubaanRuntimeError(f"Invalid CALL operand: {operand!r}")
        target_ip, arity = operand
        self._validate_jump_target(target_ip, code_len)
        if type(arity) is not int or arity < 0:
            raise ZubaanRuntimeError(f"Invalid CALL arity: {arity!r}")

        args = []
        for _ in range(arity):
            args.append(self._pop())
        args.reverse()

        self.call_stack.append((self.ip, self.memory, self.types))
        self.memory = {}
        self.types = {}
        self.pending_args = args
        self.ip = target_ip

    def _exec_enter_frame(self, params):
        if not isinstance(params, list):
            raise ZubaanRuntimeError(f"Invalid ENTER_FRAME operand: {params!r}")
        if len(self.pending_args) != len(params):
            raise ZubaanRuntimeError(
                f"Argument count mismatch: expected {len(params)}, got {len(self.pending_args)}."
            )
        for (p_name, p_type), arg_val in zip(params, self.pending_args):
            if p_type not in self.SUPPORTED_TYPES:
                raise ZubaanRuntimeError(f"Unsupported parameter type '{p_type}'.")
            self.types[p_name] = p_type
            self.memory[p_name] = self._coerce_for_type(arg_val, p_type, p_name)
        self.pending_args = []

    def _exec_return(self, value):
        if not self.call_stack:
            raise ZubaanRuntimeError("RETURN executed with empty call stack.")
        return_ip, saved_memory, saved_types = self.call_stack.pop()
        self.memory = saved_memory
        self.types = saved_types
        self.ip = return_ip
        self.stack.append(value)

    def _coerce_for_type(self, value, target_type, name):
        if target_type == "INT":
            if type(value) not in (int, float):
                raise ZubaanRuntimeError(
                    f"Type mismatch: Cannot assign {type(value).__name__} to INT variable '{name}'."
                )
            return int(value)
        if target_type == "FLOAT":
            if type(value) not in (int, float):
                raise ZubaanRuntimeError(
                    f"Type mismatch: Cannot assign {type(value).__name__} to FLOAT variable '{name}'."
                )
            return float(value)
        if target_type == "BOOL":
            if type(value) is not bool:
                raise ZubaanRuntimeError(
                    f"Type mismatch: Cannot assign {type(value).__name__} to BOOL variable '{name}'."
                )
            return value
        if target_type == "STRING":
            if type(value) is not str:
                raise ZubaanRuntimeError(
                    f"Type mismatch: Cannot assign {type(value).__name__} to STRING variable '{name}'."
                )
            return value
        if target_type == "CHAR":
            if type(value) is not str or len(value) != 1:
                raise ZubaanRuntimeError(
                    f"Type mismatch: Cannot assign {value!r} to CHAR variable '{name}'."
                )
            return value
        raise ZubaanRuntimeError(f"Unsupported variable type '{target_type}'.")

    def _exec_arithmetic(self, opcode):
        right = self._pop()
        left = self._pop()
        self._require_numeric(left, opcode)
        self._require_numeric(right, opcode)

        if opcode == "ADD":
            self.stack.append(left + right)
        elif opcode == "SUB":
            self.stack.append(left - right)
        elif opcode == "MUL":
            self.stack.append(left * right)
        elif opcode == "DIV":
            if right == 0:
                raise ZubaanRuntimeError("Division by zero.")
            self.stack.append(left / right)
        elif opcode == "MOD":
            if type(left) is not int or type(right) is not int:
                raise ZubaanRuntimeError("Modulo operator '%' requires INT operands.")
            if right == 0:
                raise ZubaanRuntimeError("Modulo by zero.")
            self.stack.append(left % right)

    def _exec_logical(self, opcode):
        right = self._pop()
        left = self._pop()
        self._require_bool(left, opcode)
        self._require_bool(right, opcode)
        self.stack.append((left and right) if opcode == "AND" else (left or right))

    def _exec_equality(self, opcode):
        right = self._pop()
        left = self._pop()
        compatible = (
            type(left) is type(right)
            or (type(left) in (int, float) and type(right) in (int, float))
        )
        if not compatible:
            raise ZubaanRuntimeError(
                f"Cannot compare {type(left).__name__} and {type(right).__name__} with '{opcode}'."
            )
        self.stack.append((left == right) if opcode == "EQ" else (left != right))

    def _exec_relational(self, opcode):
        right = self._pop()
        left = self._pop()
        self._require_numeric(left, opcode)
        self._require_numeric(right, opcode)

        if opcode == "GT":
            self.stack.append(left > right)
        elif opcode == "LT":
            self.stack.append(left < right)
        elif opcode == "GE":
            self.stack.append(left >= right)
        elif opcode == "LE":
            self.stack.append(left <= right)

    def _validate_jump_target(self, target, code_len):
        if type(target) is not int or target < 0 or target >= code_len:
            raise ZubaanRuntimeError(
                f"Invalid jump target {target!r} at ip={self.ip - 1}."
            )
        return target

    def _format_output(self, value):
        if type(value) is bool:
            return "TRUE" if value else "FALSE"
        return str(value)
