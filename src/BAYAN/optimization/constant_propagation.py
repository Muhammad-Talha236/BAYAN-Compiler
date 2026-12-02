"""Constant propagation for BAYAN three-address-code instructions."""

from .ir_utils import (
    parse_assignment, parse_declaration, parse_func, parse_print,
    parse_if_false_goto, parse_param, parse_return, is_control_flow,
    is_literal, substitute_names
)


class ConstantPropagation:
    def optimize(self, instructions):
        constants = {}
        declared_types = {}
        optimized = []

        for original in instructions:
            instruction = original.strip()

            declaration = parse_declaration(instruction)
            if declaration:
                var_type, name = declaration
                declared_types[name] = var_type
                constants.pop(name, None)
                optimized.append(instruction)
                continue

            printed = parse_print(instruction)
            if printed is not None:
                optimized.append("PRINT " + substitute_names(printed, constants))
                continue

            param = parse_param(instruction)
            if param is not None:
                optimized.append("PARAM " + substitute_names(param, constants))
                continue

            ret = parse_return(instruction)
            if ret is not None:
                _, ret_expr = ret
                if ret_expr is not None:
                    optimized.append("RETURN " + substitute_names(ret_expr, constants))
                else:
                    optimized.append("RETURN")
                constants.clear()
                continue

            if_false = parse_if_false_goto(instruction)
            if if_false is not None:
                condition, label = if_false
                substituted = substitute_names(condition, constants)
                optimized.append(f"IF_FALSE {substituted} GOTO {label}")
                constants.clear()
                continue

            if is_control_flow(instruction):
                constants.clear()
                func = parse_func(instruction)
                if func is not None:
                    _, params = func
                    for param_name, param_type in params:
                        declared_types[param_name] = param_type
                optimized.append(instruction)
                continue

            assignment = parse_assignment(instruction)
            if assignment is None:
                optimized.append(instruction)
                continue

            target, expression = assignment
            expression = substitute_names(expression, constants)
            optimized.append(f"{target} = {expression}")

            # A previous value for the destination is no longer valid.
            constants.pop(target, None)

            # Record only direct constant assignments. Expressions are left
            # for Constant Folding, keeping the passes independent.
            if is_literal(expression):
                propagated_value = expression
                target_type = declared_types.get(target)
                compact = expression.replace(" ", "")
                if (
                    target_type == "FLOAT"
                    and compact.lstrip("+-").isdigit()
                ):
                    propagated_value = str(float(compact))
                elif target_type == "INT" and not compact.lstrip("+-").isdigit():
                    try:
                        propagated_value = str(int(float(compact)))
                    except ValueError:
                        pass
                constants[target] = propagated_value

        return optimized
