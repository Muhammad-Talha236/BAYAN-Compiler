"""Conservative dead temporary elimination for ZUBAAN three-address code."""

from .ir_utils import (
    parse_assignment, parse_declaration, parse_print,
    parse_if_false_goto, parse_param, parse_return, parse_call,
    expression_names, is_temporary
)


class DeadCodeElimination:
    def optimize(self, instructions):
        live = set()
        kept_reversed = []

        for original in reversed(instructions):
            instruction = original.strip()

            printed = parse_print(instruction)
            if printed is not None:
                live.update(expression_names(printed))
                kept_reversed.append(instruction)
                continue

            if_false = parse_if_false_goto(instruction)
            if if_false is not None:
                condition, _ = if_false
                live.update(expression_names(condition))
                kept_reversed.append(instruction)
                continue

            param = parse_param(instruction)
            if param is not None:
                live.update(expression_names(param))
                kept_reversed.append(instruction)
                continue

            ret = parse_return(instruction)
            if ret is not None:
                _, ret_expr = ret
                if ret_expr is not None:
                    live.update(expression_names(ret_expr))
                kept_reversed.append(instruction)
                continue

            call = parse_call(instruction)
            if call is not None:
                target, _, _ = call
                if target is not None:
                    live.discard(target)
                kept_reversed.append(instruction)
                continue

            assignment = parse_assignment(instruction)
            if assignment is not None:
                target, expression = assignment

                # Only compiler-generated temporaries are removed. User
                # variable assignments are retained conservatively.
                if is_temporary(target) and target not in live:
                    continue

                live.discard(target)
                live.update(expression_names(expression))
                kept_reversed.append(instruction)
                continue

            # Declarations and unknown instructions are preserved.
            kept_reversed.append(instruction)

        return list(reversed(kept_reversed))
