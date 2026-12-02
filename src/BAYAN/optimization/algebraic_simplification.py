"""Algebraic simplification for BAYAN three-address-code instructions."""

import ast

from .ir_utils import (
    is_identifier,
    parse_assignment,
    parse_declaration,
    parse_func,
    parse_print,
)


class AlgebraicSimplification:
    def optimize(self, instructions):
        optimized = []
        declared_types = {}

        for original in instructions:
            instruction = original.strip()

            declaration = parse_declaration(instruction)
            if declaration:
                var_type, name = declaration
                declared_types[name] = var_type
                optimized.append(instruction)
                continue

            func = parse_func(instruction)
            if func is not None:
                _, params = func
                for param_name, param_type in params:
                    declared_types[param_name] = param_type
                optimized.append(instruction)
                continue

            if parse_print(instruction) is not None:
                optimized.append(instruction)
                continue

            assignment = parse_assignment(instruction)
            if assignment is None:
                optimized.append(instruction)
                continue

            target, expression = assignment
            simplified = self.simplify_expression(expression, declared_types)
            optimized.append(f"{target} = {simplified}")

        return optimized

    def simplify_expression(self, expression, declared_types=None):
        expr = expression.strip()

        bool_simplified = self._simplify_boolean(expr)
        if bool_simplified is not None:
            return bool_simplified

        try:
            node = ast.parse(expr, mode="eval").body
        except SyntaxError:
            return expr

        if isinstance(node, ast.BinOp):
            arith_simplified = self._simplify_binary_arithmetic(node, declared_types or {})
            if arith_simplified is not None:
                return arith_simplified

        return expr

    def _simplify_boolean(self, expr):
        if expr == "NOT TRUE":
            return "FALSE"
        if expr == "NOT FALSE":
            return "TRUE"

        for operator in (" AND ", " OR "):
            if expr.count(operator) != 1:
                continue

            left, right = [part.strip() for part in expr.split(operator, 1)]
            if not (self._is_bool_operand(left) and self._is_bool_operand(right)):
                continue

            if operator == " AND ":
                if left == "FALSE" or right == "FALSE":
                    return "FALSE"
                if left == "TRUE":
                    return right
                if right == "TRUE":
                    return left

            if operator == " OR ":
                if left == "TRUE" or right == "TRUE":
                    return "TRUE"
                if left == "FALSE":
                    return right
                if right == "FALSE":
                    return left

        return None

    def _is_bool_operand(self, token):
        return token in ("TRUE", "FALSE") or is_identifier(token)

    def _simplify_binary_arithmetic(self, node, declared_types):
        left_str = self._operand_str(node.left)
        right_str = self._operand_str(node.right)

        if isinstance(node.op, ast.Add):
            if self._is_int_zero(node.right) and left_str is not None:
                return left_str
            if self._is_int_zero(node.left) and right_str is not None:
                return right_str

        elif isinstance(node.op, ast.Sub):
            if self._is_int_zero(node.right) and left_str is not None:
                return left_str
            if self._is_int_zero(node.left) and isinstance(node.right, ast.Name):
                return f"- {node.right.id}"
            if (
                isinstance(node.left, ast.Name)
                and isinstance(node.right, ast.Name)
                and node.left.id == node.right.id
            ):
                var_type = declared_types.get(node.left.id)
                if var_type == "FLOAT":
                    return "0.0"
                if var_type == "INT":
                    return "0"

        elif isinstance(node.op, ast.Mult):
            if self._is_int_one(node.right) and left_str is not None:
                return left_str
            if self._is_int_one(node.left) and right_str is not None:
                return right_str
            if self._is_zero(node.right) and left_str is not None:
                if isinstance(node.right.value, float):
                    return "0.0"
                if isinstance(node.left, ast.Name):
                    var_type = declared_types.get(node.left.id)
                    if var_type == "FLOAT":
                        return "0.0"
                    if var_type == "INT":
                        return "0"
            if self._is_zero(node.left) and right_str is not None:
                if isinstance(node.left.value, float):
                    return "0.0"
                if isinstance(node.right, ast.Name):
                    var_type = declared_types.get(node.right.id)
                    if var_type == "FLOAT":
                        return "0.0"
                    if var_type == "INT":
                        return "0"

        elif isinstance(node.op, ast.Div):
            if (
                self._is_one(node.right)
                and isinstance(node.left, ast.Name)
                and declared_types.get(node.left.id) == "FLOAT"
            ):
                return node.left.id

        return None

    def _is_zero(self, node):
        return (
            isinstance(node, ast.Constant)
            and type(node.value) in (int, float)
            and node.value == 0
        )

    def _is_int_zero(self, node):
        return (
            isinstance(node, ast.Constant)
            and type(node.value) is int
            and node.value == 0
        )

    def _is_one(self, node):
        return (
            isinstance(node, ast.Constant)
            and type(node.value) in (int, float)
            and node.value == 1
        )

    def _is_int_one(self, node):
        return (
            isinstance(node, ast.Constant)
            and type(node.value) is int
            and node.value == 1
        )

    def _operand_str(self, node):
        if isinstance(node, ast.Name) and node.id not in ("TRUE", "FALSE"):
            return node.id
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return repr(node.value)
        if (
            isinstance(node, ast.UnaryOp)
            and isinstance(node.op, ast.USub)
            and isinstance(node.operand, ast.Constant)
            and type(node.operand.value) in (int, float)
        ):
            return f"-{node.operand.value}"
        return None
