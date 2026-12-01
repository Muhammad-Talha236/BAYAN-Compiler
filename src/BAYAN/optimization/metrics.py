"""Static TAC comparison and optimization metrics for ZUBAAN."""

from dataclasses import dataclass, field
from typing import Dict


@dataclass
class PassStats:
    name: str
    instructions_changed: int = 0
    instructions_eliminated: int = 0


@dataclass
class OptimizationMetrics:
    original_count: int
    optimized_count: int
    instructions_eliminated: int
    reduction_percentage: float
    iterations: int
    pass_stats: Dict[str, PassStats] = field(default_factory=dict)

    def format_report(self):
        lines = [
            f"Original TAC instructions  : {self.original_count}",
            f"Optimized TAC instructions : {self.optimized_count}",
            f"Instructions eliminated    : {self.instructions_eliminated}",
            f"Static instruction reduction: {self.reduction_percentage:.2f}%",
            f"Optimizer iterations       : {self.iterations}",
        ]
        if self.pass_stats:
            lines.append("Per-pass activity (static TAC):")
            for name, stats in self.pass_stats.items():
                lines.append(
                    f"  - {name}: changed={stats.instructions_changed}, "
                    f"eliminated={stats.instructions_eliminated}"
                )
        return "\n".join(lines)


def count_instruction_changes(before, after):
    """Count modified or removed lines between two IR sequences."""
    if len(before) == len(after):
        return sum(1 for a, b in zip(before, after) if a != b)
    # When instructions are removed (e.g., DCE), count removed + any modified kept lines.
    removed = max(0, len(before) - len(after))
    after_iter = iter(after)
    current_after = next(after_iter, None)
    matched = 0
    for item in before:
        if current_after is not None and item == current_after:
            matched += 1
            current_after = next(after_iter, None)
    return max(removed, len(before) - matched)


def compare_tac(original, optimized, iterations=1, pass_stats=None):
    original_count = len(original)
    optimized_count = len(optimized)
    eliminated = original_count - optimized_count
    reduction = (
        round((eliminated / original_count) * 100, 2)
        if original_count > 0
        else 0.0
    )
    return OptimizationMetrics(
        original_count=original_count,
        optimized_count=optimized_count,
        instructions_eliminated=eliminated,
        reduction_percentage=reduction,
        iterations=iterations,
        pass_stats=dict(pass_stats) if pass_stats else {},
    )
