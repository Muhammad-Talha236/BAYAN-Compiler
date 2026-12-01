from .algebraic_simplification import AlgebraicSimplification
from .constant_folding import ConstantFolding, ConstantFoldingError
from .constant_propagation import ConstantPropagation
from .copy_propagation import CopyPropagation
from .common_subexpression import (
    CommonSubexpression,
    CommonSubexpressionElimination,
)
from .dead_code import DeadCodeElimination
from .metrics import OptimizationMetrics, PassStats, compare_tac
from .optimizer import Optimizer
from .strength_reduction import StrengthReduction

__all__ = [
    "AlgebraicSimplification",
    "ConstantFolding",
    "ConstantFoldingError",
    "ConstantPropagation",
    "CopyPropagation",
    "CommonSubexpression",
    "CommonSubexpressionElimination",
    "DeadCodeElimination",
    "OptimizationMetrics",
    "Optimizer",
    "PassStats",
    "StrengthReduction",
    "compare_tac",
]
