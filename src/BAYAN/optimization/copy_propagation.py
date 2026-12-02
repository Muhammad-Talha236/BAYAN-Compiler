"""Copy propagation for BAYAN three-address-code instructions."""

from .ir_utils import (
    parse_assignment, parse_declaration, parse_func, parse_print,
    parse_if_false_goto, parse_param, parse_return, is_control_flow,
    is_identifier, substitute_names
)


class CopyPropagation:
    def optimize(self, instructions):
        copies = {}
        declared_types = {}
        optimized = []

        def resolve(name):
            seen = set()
            while name in copies and name not in seen:
                seen.add(name)
                name = copies[name]
            return name

        def invalidate(destination):
            # Remove aliases that directly or transitively depend on destination.
            changed = True
            while changed:
                changed = False
                for alias, source in list(copies.items()):
                    if alias == destination or source == destination or resolve(source) == destination:
                        del copies[alias]
                        changed = True

        for original in instructions:
            instruction = original.strip()

            declaration = parse_declaration(instruction)
            if declaration:
                var_type, name = declaration
                declared_types[name] = var_type
                invalidate(name)
                optimized.append(instruction)
                continue

            printed = parse_print(instruction)
            if printed is not None:
                optimized.append("PRINT " + substitute_names(
                    printed, {key: resolve(value) for key, value in copies.items()}
                ))
                continue

            param = parse_param(instruction)
            if param is not None:
                replacements = {key: resolve(value) for key, value in copies.items()}
                optimized.append("PARAM " + substitute_names(param, replacements))
                continue

            ret = parse_return(instruction)
            if ret is not None:
                _, ret_expr = ret
                if ret_expr is not None:
                    replacements = {key: resolve(value) for key, value in copies.items()}
                    optimized.append("RETURN " + substitute_names(ret_expr, replacements))
                else:
                    optimized.append("RETURN")
                copies.clear()
                continue

            if_false = parse_if_false_goto(instruction)
            if if_false is not None:
                condition, label = if_false
                replacements = {key: resolve(value) for key, value in copies.items()}
                substituted = substitute_names(condition, replacements)
                optimized.append(f"IF_FALSE {substituted} GOTO {label}")
                copies.clear()
                continue

            if is_control_flow(instruction):
                copies.clear()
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
            replacements = {key: resolve(value) for key, value in copies.items()}
            expression = substitute_names(expression, replacements)

            invalidate(target)
            optimized.append(f"{target} = {expression}")

            if is_identifier(expression) and expression != target:
                resolved_source = resolve(expression)
                target_type = declared_types.get(target)
                source_type = declared_types.get(resolved_source)
                if (
                    target_type not in ("INT", "FLOAT")
                    or source_type == target_type
                ):
                    copies[target] = resolved_source

        return optimized
