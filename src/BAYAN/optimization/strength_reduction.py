"""Strength reduction for ZUBAAN three-address-code instructions."""

import ast

from .ir_utils import parse_assignment, parse_declaration, parse_print


class StrengthReduction:
    """Replace expensive operations with equivalent cheaper TAC operations."""

    EXACT_BINARY_RECIPROCALS = {
        2: "0.5",
        4: "0.25",
        8: "0.125",
    }

    def optimize(self, instructions):
        optimized = []

        for original in instructions:
            instruction = original.strip()

            if parse_declaration(instruction) or parse_print(instruction) is not None:
                optimized.append(instruction)
                continue

            assignment = parse_assignment(instruction)
            if assignment is None:
                optimized.append(instruction)
                continue

            target, expression = assignment
            reduced = self.reduce_expression(expression)
            optimized.append(f"{target} = {reduced}")

        return optimized

    def reduce_expression(self, expression):
        expr = expression.strip()

        try:
            node = ast.parse(expr, mode="eval").body
        except SyntaxError:
            return expr

        if not isinstance(node, ast.BinOp):
            return expr

        # x * 2 or 2 * x -> x + x (integer 2 only, preserving INT/FLOAT type)
        if isinstance(node.op, ast.Mult):
            if self._is_int_two(node.right) and self._is_var(node.left):
                return f"{node.left.id} + {node.left.id}"
            if self._is_int_two(node.left) and self._is_var(node.right):
                return f"{node.right.id} + {node.right.id}"

        # x / 2 -> x * 0.5, x / 4 -> x * 0.25, x / 8 -> x * 0.125
        # (exact IEEE-754 reciprocals; '/' in ZUBAAN always yields FLOAT)
        if isinstance(node.op, ast.Div) and self._is_var(node.left):
            reciprocal = self._exact_reciprocal(node.right)
            if reciprocal is not None:
                return f"{node.left.id} * {reciprocal}"

        return expr

    def _is_var(self, node):
        return isinstance(node, ast.Name) and node.id not in ("TRUE", "FALSE")

    def _is_int_two(self, node):
        return (
            isinstance(node, ast.Constant)
            and type(node.value) is int
            and node.value == 2
        )

    def _exact_reciprocal(self, node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            for divisor, reciprocal in self.EXACT_BINARY_RECIPROCALS.items():
                if node.value == divisor:
                    return reciprocal
        return None
