"""Optimization pipeline for ZUBAAN intermediate code."""

from .algebraic_simplification import AlgebraicSimplification
from .constant_propagation import ConstantPropagation
from .constant_folding import ConstantFolding
from .copy_propagation import CopyPropagation
from .common_subexpression import CommonSubexpressionElimination
from .dead_code import DeadCodeElimination
from .metrics import PassStats, compare_tac, count_instruction_changes
from .strength_reduction import StrengthReduction


class Optimizer:
    def __init__(self, max_iterations=5):
        self.max_iterations = max_iterations
        self.constant_propagation = ConstantPropagation()
        self.constant_folding = ConstantFolding()
        self.algebraic_simplification = AlgebraicSimplification()
        self.strength_reduction = StrengthReduction()
        self.copy_propagation = CopyPropagation()
        self.common_subexpression = CommonSubexpressionElimination()
        self.dead_code = DeadCodeElimination()

    def optimize(self, instructions):
        """Run passes until the IR stops changing or max_iterations is reached."""
        optimized, _ = self.optimize_with_metrics(instructions)
        return optimized

    def optimize_with_metrics(self, instructions):
        """Run passes and return (optimized_instructions, OptimizationMetrics)."""
        original = [instr.strip() for instr in instructions]
        current = list(original)

        passes = [
            ("ConstantPropagation", self.constant_propagation),
            ("ConstantFolding", self.constant_folding),
            ("AlgebraicSimplification", self.algebraic_simplification),
            ("StrengthReduction", self.strength_reduction),
            ("CopyPropagation", self.copy_propagation),
            ("CommonSubexpressionElimination", self.common_subexpression),
            ("DeadCodeElimination", self.dead_code),
        ]
        stats = {name: PassStats(name=name) for name, _ in passes}
        iterations_run = 0

        for _ in range(self.max_iterations):
            previous = list(current)
            iterations_run += 1

            for name, optimization_pass in passes:
                before_pass = list(current)
                current = optimization_pass.optimize(current)
                changed = count_instruction_changes(before_pass, current)
                eliminated = max(0, len(before_pass) - len(current))
                stats[name].instructions_changed += changed
                stats[name].instructions_eliminated += eliminated

            if current == previous:
                break

        metrics = compare_tac(
            original=original,
            optimized=current,
            iterations=iterations_run,
            pass_stats=stats,
        )
        return current, metrics
