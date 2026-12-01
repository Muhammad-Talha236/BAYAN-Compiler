"""Common subexpression elimination for ZUBAAN three-address code."""

from .ir_utils import (
    parse_assignment, parse_declaration, parse_print,
    is_control_flow, expression_key, expression_names
)


class CommonSubexpressionElimination:
    def optimize(self, instructions):
        available = {}
        optimized = []

        def invalidate(destination):
            for key, (result_name, dependencies) in list(available.items()):
                if result_name == destination or destination in dependencies:
                    del available[key]

        for original in instructions:
            instruction = original.strip()

            declaration = parse_declaration(instruction)
            if declaration:
                _, name = declaration
                invalidate(name)
                optimized.append(instruction)
                continue

            printed = parse_print(instruction)
            if printed is not None:
                optimized.append(instruction)
                continue

            if is_control_flow(instruction):
                available.clear()
                optimized.append(instruction)
                continue

            assignment = parse_assignment(instruction)
            if assignment is None:
                optimized.append(instruction)
                continue

            target, expression = assignment
            key = expression_key(expression)
            dependencies = expression_names(expression)

            # Invalidate old values before assigning to the destination.
            invalidate(target)

            if key is not None and key in available:
                reusable, _ = available[key]
                optimized.append(f"{target} = {reusable}")
                continue

            optimized.append(f"{target} = {expression}")

            # If target is itself an operand, the expression no longer has
            # the same value after assignment (e.g. a = a + 1).
            if key is not None and target not in dependencies:
                available[key] = (target, dependencies)

        return optimized


# Short alias for convenient imports.
CommonSubexpression = CommonSubexpressionElimination
