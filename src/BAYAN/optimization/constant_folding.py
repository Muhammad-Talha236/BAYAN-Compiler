"""Constant folding for BAYAN three-address-code instructions."""

import operator

from BAYAN.lexer.lexer import Lexer, LexicalError

from .ir_utils import parse_assignment


class ConstantFoldingError(Exception):
    """Raised when constant folding fails."""
    pass


class _ConstantExprEvaluator:
    """Precedence-climbing evaluator for BAYAN constant expressions."""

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

    ARITH_OPS = {
        "+": operator.add,
        "-": operator.sub,
        "*": operator.mul,
        "/": operator.truediv,
        "%": operator.mod,
    }

    REL_OPS = {
        ">": operator.gt,
        "<": operator.lt,
        ">=": operator.ge,
        "<=": operator.le,
    }

    NUMERIC_TYPES = {"INT", "FLOAT"}

    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    @property
    def current(self):
        return self.tokens[self.pos]

    def advance(self):
        token = self.current
        if token.type != "EOF":
            self.pos += 1
        return token

    def evaluate(self):
        result = self.parse_expression(1)
        if result is None or self.current.type != "EOF":
            return None
        return result

    def get_operator(self):
        token = self.current
        if token.type in ("OPERATOR", "KEYWORD") and token.value in self.PRECEDENCE:
            return token.value
        return None

    def parse_expression(self, min_precedence):
        left = self.parse_unary()
        if left is None:
            return None

        while True:
            op = self.get_operator()
            if op is None:
                break

            precedence = self.PRECEDENCE[op]
            if precedence < min_precedence:
                break

            self.advance()
            right = self.parse_expression(precedence + 1)
            if right is None:
                return None

            left = self.apply_binary(left, op, right)
            if left is None:
                return None

        return left

    def parse_unary(self):
        token = self.current

        if token.type == "OPERATOR" and token.value in ("-", "+"):
            self.advance()
            operand = self.parse_unary()
            if operand is None:
                return None
            val, z_type = operand
            if z_type not in self.NUMERIC_TYPES:
                return None
            return (-val if token.value == "-" else +val, z_type)

        if token.type == "KEYWORD" and token.value == "NOT":
            self.advance()
            operand = self.parse_unary()
            if operand is None:
                return None
            val, z_type = operand
            if z_type != "BOOL":
                return None
            return (not val, "BOOL")

        return self.parse_primary()

    def parse_primary(self):
        token = self.current

        if token.type == "INTEGER_LITERAL":
            self.advance()
            return (int(token.value), "INT")

        if token.type == "FLOAT_LITERAL":
            self.advance()
            return (float(token.value), "FLOAT")

        if token.type == "STRING_LITERAL":
            self.advance()
            return (token.value, "STRING")

        if token.type == "CHAR_LITERAL":
            self.advance()
            return (token.value, "CHAR")

        if token.type == "KEYWORD" and token.value in ("TRUE", "FALSE"):
            self.advance()
            return (token.value == "TRUE", "BOOL")

        if token.type == "KEYWORD" and token.value in ("INT", "FLOAT"):
            target_type = token.value
            self.advance()
            if self.current.type != "DELIMITER" or self.current.value != "(":
                return None
            self.advance()
            inner = self.parse_expression(1)
            if inner is None:
                return None
            if self.current.type != "DELIMITER" or self.current.value != ")":
                return None
            self.advance()
            inner_val, inner_type = inner
            if inner_type not in self.NUMERIC_TYPES:
                return None
            if target_type == "INT":
                return (int(inner_val), "INT")
            return (float(inner_val), "FLOAT")

        if token.type == "DELIMITER" and token.value == "(":
            self.advance()
            inner = self.parse_expression(1)
            if inner is None:
                return None
            if self.current.type != "DELIMITER" or self.current.value != ")":
                return None
            self.advance()
            return inner

        return None

    def apply_binary(self, left, op, right):
        l_val, l_type = left
        r_val, r_type = right

        if op in self.ARITH_OPS:
            if l_type not in self.NUMERIC_TYPES or r_type not in self.NUMERIC_TYPES:
                return None
            if op == "%":
                if l_type != "INT" or r_type != "INT":
                    return None
                if r_val == 0:
                    raise ZeroDivisionError
                return (l_val % r_val, "INT")
            if op == "/":
                if r_val == 0:
                    raise ZeroDivisionError
                return (l_val / r_val, "FLOAT")
            res_type = "FLOAT" if "FLOAT" in (l_type, r_type) else "INT"
            return (self.ARITH_OPS[op](l_val, r_val), res_type)

        if op in ("AND", "OR"):
            if l_type != "BOOL" or r_type != "BOOL":
                return None
            res = (l_val and r_val) if op == "AND" else (l_val or r_val)
            return (res, "BOOL")

        if op in ("==", "!="):
            compatible = (
                l_type == r_type
                or (l_type in self.NUMERIC_TYPES and r_type in self.NUMERIC_TYPES)
            )
            if not compatible:
                return None
            res = (l_val == r_val) if op == "==" else (l_val != r_val)
            return (res, "BOOL")

        if op in self.REL_OPS:
            if l_type not in self.NUMERIC_TYPES or r_type not in self.NUMERIC_TYPES:
                return None
            return (self.REL_OPS[op](l_val, r_val), "BOOL")

        return None


class ConstantFolding:
    def optimize(self, instructions):
        optimized_instructions = []
        for instruction in instructions:
            optimized_instructions.append(
                self.optimize_instruction(instruction)
            )
        return optimized_instructions

    def optimize_instruction(self, instruction):
        instruction = instruction.strip()

        assignment = parse_assignment(instruction)
        if assignment is None:
            return instruction

        left, right = assignment

        try:
            result = self.evaluate_constant_expression(right)
            if result is None:
                return instruction
            return f"{left} = {result}"
        except (ValueError, TypeError, ZeroDivisionError, OverflowError):
            return instruction

    def evaluate_constant_expression(self, expression):
        try:
            tokens = Lexer(expression).tokenize()
        except LexicalError:
            return None

        if any(token.type == "IDENTIFIER" for token in tokens):
            return None

        evaluated = _ConstantExprEvaluator(tokens).evaluate()
        if evaluated is None:
            return None

        value, z_type = evaluated
        if z_type == "BOOL":
            return "TRUE" if value else "FALSE"
        if z_type in ("INT", "FLOAT"):
            return str(value)
        return None
