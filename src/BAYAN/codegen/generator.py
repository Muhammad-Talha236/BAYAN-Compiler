"""Stack-based bytecode generator for BAYAN three-address code."""

from dataclasses import dataclass
from typing import Any

from BAYAN.lexer.lexer import Lexer, LexicalError
from BAYAN.optimization.ir_utils import (
    parse_assignment,
    parse_call,
    parse_declaration,
    parse_end_func,
    parse_func,
    parse_goto,
    parse_if_false_goto,
    parse_label,
    parse_param,
    parse_print,
    parse_return,
)


class CodeGenError(Exception):
    """Raised when TAC cannot be lowered to BAYAN bytecode."""
    pass


@dataclass
class Instruction:
    opcode: str
    operand: Any = None

    def format(self):
        if self.operand is None:
            return self.opcode
        if self.opcode == "DECLARE" and isinstance(self.operand, tuple):
            name, var_type = self.operand
            return f"{self.opcode:<10} {name}:{var_type}"
        return f"{self.opcode:<10} {self.operand!r}" if isinstance(self.operand, str) and self.opcode == "PUSH_CONST" else f"{self.opcode:<10} {self.operand}"


class _ExpressionEmitter:
    """Precedence-climbing emitter lowering TAC expressions to stack bytecode."""

    PRECEDENCE = {
        "OR": 1,
        "AND": 2,
        "==": 3,
        "!=": 3,
        ">": 4,
        "<": 4,
        ">=": 4,
        "<=": 4,
        "+": 5,
        "-": 5,
        "*": 6,
        "/": 6,
        "%": 6,
    }

    BINARY_OPCODES = {
        "+": "ADD",
        "-": "SUB",
        "*": "MUL",
        "/": "DIV",
        "%": "MOD",
        "==": "EQ",
        "!=": "NEQ",
        ">": "GT",
        "<": "LT",
        ">=": "GE",
        "<=": "LE",
        "AND": "AND",
        "OR": "OR",
    }

    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0
        self.instructions = []

    @property
    def current(self):
        return self.tokens[self.pos]

    def advance(self):
        token = self.current
        if token.type != "EOF":
            self.pos += 1
        return token

    def emit(self):
        self.parse_expression(1)
        if self.current.type != "EOF":
            raise CodeGenError(
                f"Unexpected trailing token '{self.current.value}' in expression."
            )
        return self.instructions

    def get_operator(self):
        token = self.current
        if token.type in ("OPERATOR", "KEYWORD") and token.value in self.PRECEDENCE:
            return token.value
        return None

    def parse_expression(self, min_precedence):
        self.parse_unary()

        while True:
            op = self.get_operator()
            if op is None:
                break

            precedence = self.PRECEDENCE[op]
            if precedence < min_precedence:
                break

            self.advance()
            self.parse_expression(precedence + 1)
            self.instructions.append(Instruction(self.BINARY_OPCODES[op]))

    def parse_unary(self):
        token = self.current

        if token.type == "OPERATOR" and token.value in ("-", "+"):
            self.advance()
            self.parse_unary()
            if token.value == "-":
                self.instructions.append(Instruction("NEG"))
            return

        if token.type == "KEYWORD" and token.value == "NOT":
            self.advance()
            self.parse_unary()
            self.instructions.append(Instruction("NOT"))
            return

        self.parse_primary()

    def parse_primary(self):
        token = self.current

        if token.type == "INTEGER_LITERAL":
            self.advance()
            self.instructions.append(Instruction("PUSH_CONST", int(token.value)))
            return

        if token.type == "FLOAT_LITERAL":
            self.advance()
            self.instructions.append(Instruction("PUSH_CONST", float(token.value)))
            return

        if token.type in ("STRING_LITERAL", "CHAR_LITERAL"):
            self.advance()
            self.instructions.append(Instruction("PUSH_CONST", token.value))
            return

        if token.type == "KEYWORD" and token.value in ("TRUE", "FALSE"):
            self.advance()
            self.instructions.append(Instruction("PUSH_CONST", token.value == "TRUE"))
            return

        if token.type == "KEYWORD" and token.value in ("INT", "FLOAT"):
            target_type = token.value
            self.advance()
            if self.current.type != "DELIMITER" or self.current.value != "(":
                raise CodeGenError(f"Expected '(' after '{target_type}'.")
            self.advance()
            self.parse_expression(1)
            if self.current.type != "DELIMITER" or self.current.value != ")":
                raise CodeGenError(f"Expected ')' after {target_type} cast expression.")
            self.advance()
            self.instructions.append(
                Instruction("CAST_INT" if target_type == "INT" else "CAST_FLOAT")
            )
            return

        if token.type == "IDENTIFIER":
            self.advance()
            self.instructions.append(Instruction("LOAD", token.value))
            return

        if token.type == "DELIMITER" and token.value == "(":
            self.advance()
            self.parse_expression(1)
            if self.current.type != "DELIMITER" or self.current.value != ")":
                raise CodeGenError("Expected ')' in expression.")
            self.advance()
            return

        raise CodeGenError(
            f"Unsupported expression token '{token.value}' ({token.type})."
        )


class BytecodeGenerator:
    """Translates BAYAN three-address code into stack-based bytecode."""

    def generate(self, tac_instructions):
        bytecode = []
        label_positions = {}
        function_addresses = {}
        function_arities = {}
        in_function = None
        main_halted = False

        for raw_instruction in tac_instructions:
            instruction = raw_instruction.strip()
            if not instruction:
                continue

            func = parse_func(instruction)
            if func is not None:
                if in_function is not None:
                    raise CodeGenError(
                        f"Nested FUNC '{func[0]}' inside '{in_function}' is not supported."
                    )
                if not main_halted:
                    bytecode.append(Instruction("HALT"))
                    main_halted = True

                fn_name, params = func
                if fn_name in function_addresses:
                    raise CodeGenError(f"Duplicate function '{fn_name}'.")
                function_addresses[fn_name] = len(bytecode)
                function_arities[fn_name] = len(params)
                bytecode.append(Instruction("ENTER_FRAME", params))
                in_function = fn_name
                continue

            end_func = parse_end_func(instruction)
            if end_func is not None:
                if in_function != end_func:
                    raise CodeGenError(
                        f"Mismatched END_FUNC '{end_func}' (expected '{in_function}')."
                    )
                if not bytecode or bytecode[-1].opcode not in ("RETURN", "RETURN_VOID"):
                    bytecode.append(Instruction("RETURN_VOID"))
                in_function = None
                continue

            param_expr = parse_param(instruction)
            if param_expr is not None:
                bytecode.extend(self._emit_expression(param_expr))
                continue

            ret = parse_return(instruction)
            if ret is not None:
                if in_function is None:
                    raise CodeGenError("RETURN instruction outside function.")
                _, ret_expr = ret
                if ret_expr is None:
                    bytecode.append(Instruction("RETURN_VOID"))
                else:
                    bytecode.extend(self._emit_expression(ret_expr))
                    bytecode.append(Instruction("RETURN"))
                continue

            call = parse_call(instruction)
            if call is not None:
                target, fn_name, arity = call
                bytecode.append(Instruction("CALL", (fn_name, arity)))
                if target is not None:
                    bytecode.append(Instruction("STORE", target))
                else:
                    bytecode.append(Instruction("POP"))
                continue

            label = parse_label(instruction)
            if label is not None:
                if label in label_positions:
                    raise CodeGenError(f"Duplicate label '{label}'.")
                label_positions[label] = len(bytecode)
                continue

            goto_target = parse_goto(instruction)
            if goto_target is not None:
                bytecode.append(Instruction("JUMP", goto_target))
                continue

            if_false = parse_if_false_goto(instruction)
            if if_false is not None:
                condition, target_label = if_false
                bytecode.extend(self._emit_expression(condition))
                bytecode.append(Instruction("JUMP_IF_FALSE", target_label))
                continue

            declaration = parse_declaration(instruction)
            if declaration is not None:
                var_type, name = declaration
                bytecode.append(Instruction("DECLARE", (name, var_type)))
                continue

            printed = parse_print(instruction)
            if printed is not None:
                bytecode.extend(self._emit_expression(printed))
                bytecode.append(Instruction("PRINT"))
                continue

            assignment = parse_assignment(instruction)
            if assignment is not None:
                target, expression = assignment
                bytecode.extend(self._emit_expression(expression))
                bytecode.append(Instruction("STORE", target))
                continue

            raise CodeGenError(f"Unsupported TAC instruction: '{instruction}'")

        if in_function is not None:
            raise CodeGenError(f"Missing END_FUNC for function '{in_function}'.")

        if not main_halted:
            bytecode.append(Instruction("HALT"))

        # Resolve symbolic jump labels and function call targets.
        for instr in bytecode:
            if instr.opcode in ("JUMP", "JUMP_IF_FALSE"):
                target_label = instr.operand
                if target_label not in label_positions:
                    raise CodeGenError(
                        f"Undefined jump target label '{target_label}'."
                    )
                instr.operand = label_positions[target_label]
            elif instr.opcode == "CALL":
                if not isinstance(instr.operand, tuple) or len(instr.operand) != 2:
                    raise CodeGenError(f"Invalid CALL operand: {instr.operand!r}")
                fn_name, arity = instr.operand
                if fn_name not in function_addresses:
                    raise CodeGenError(f"Undefined function '{fn_name}'.")
                if arity != function_arities[fn_name]:
                    raise CodeGenError(
                        f"Function '{fn_name}' expects {function_arities[fn_name]} "
                        f"argument(s), got {arity}."
                    )
                instr.operand = (function_addresses[fn_name], arity)

        return bytecode

    def _emit_expression(self, expression):
        try:
            tokens = Lexer(expression).tokenize()
        except LexicalError as error:
            raise CodeGenError(f"Invalid expression '{expression}': {error}") from error

        return _ExpressionEmitter(tokens).emit()
