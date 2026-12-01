import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from BAYAN.optimization import (
    CommonSubexpressionElimination,
    ConstantFolding,
    ConstantPropagation,
    CopyPropagation,
    DeadCodeElimination,
    Optimizer,
)
from BAYAN.optimization.ir_utils import expression_names


class TestOptimizationArchitecture(unittest.TestCase):
    def test_constant_folding_division_and_div_by_zero_safety(self):
        ir = [
            "t1 = 10 / 2",
            "t2 = 10 / 0",
            "t3 = 10 % 0",
            'PRINT "a = b"',
        ]
        self.assertEqual(
            ConstantFolding().optimize(ir),
            [
                "t1 = 5.0",
                "t2 = 10 / 0",
                "t3 = 10 % 0",
                'PRINT "a = b"',
            ],
        )

    def test_dce_preserves_live_temporaries_in_boolean_expressions(self):
        self.assertEqual(expression_names("t1 AND b"), {"t1", "b"})
        self.assertEqual(expression_names("NOT t1"), {"t1"})

        ir = [
            "DECLARE BOOL a",
            "DECLARE BOOL b",
            "t1 = a AND b",
            "t2 = t1 OR b",
            "PRINT t2",
        ]
        self.assertEqual(DeadCodeElimination().optimize(ir), ir)

    def test_cse_distinguishes_int_and_float_constants(self):
        ir = [
            "DECLARE INT a",
            "t1 = a + 2",
            "t2 = a + 2.0",
            "PRINT t1",
            "PRINT t2",
        ]
        self.assertEqual(CommonSubexpressionElimination().optimize(ir), ir)

    def test_reassignment_invalidation_across_passes(self):
        const_ir = [
            "DECLARE INT a",
            "a = 5",
            "t1 = a + 1",
            "a = 10",
            "t2 = a + 1",
            "PRINT t1",
            "PRINT t2",
        ]
        self.assertEqual(
            ConstantPropagation().optimize(const_ir),
            [
                "DECLARE INT a",
                "a = 5",
                "t1 = 5 + 1",
                "a = 10",
                "t2 = 10 + 1",
                "PRINT t1",
                "PRINT t2",
            ],
        )

        copy_ir = [
            "DECLARE INT a",
            "DECLARE INT b",
            "a = b",
            "b = 99",
            "PRINT a",
        ]
        self.assertEqual(CopyPropagation().optimize(copy_ir), copy_ir)

        cse_ir = [
            "DECLARE INT a",
            "DECLARE INT b",
            "t1 = a + b",
            "a = 5",
            "t2 = a + b",
            "PRINT t1",
            "PRINT t2",
        ]
        self.assertEqual(CommonSubexpressionElimination().optimize(cse_ir), cse_ir)

    def test_optimizer_convergence_on_chained_passes(self):
        ir = [
            "DECLARE INT a",
            "DECLARE INT b",
            "a = 10",
            "b = a",
            "t1 = b * 1",
            "t2 = t1 + 0",
            "t3 = t2 / 2",
            "PRINT t3",
        ]
        self.assertEqual(
            Optimizer().optimize(ir),
            [
                "DECLARE INT a",
                "DECLARE INT b",
                "a = 10",
                "b = 10",
                "PRINT 5.0",
            ],
        )


if __name__ == "__main__":
    unittest.main()
