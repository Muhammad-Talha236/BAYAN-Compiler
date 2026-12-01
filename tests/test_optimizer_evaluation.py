import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from BAYAN.optimization import Optimizer


class TestOptimizerEvaluation(unittest.TestCase):
    def setUp(self):
        self.optimizer = Optimizer()

    def test_empty_and_minimal_tac(self):
        empty_out, empty_metrics = self.optimizer.optimize_with_metrics([])
        self.assertEqual(empty_out, [])
        self.assertEqual(empty_metrics.original_count, 0)
        self.assertEqual(empty_metrics.optimized_count, 0)
        self.assertEqual(empty_metrics.instructions_eliminated, 0)
        self.assertEqual(empty_metrics.reduction_percentage, 0.0)
        self.assertEqual(empty_metrics.iterations, 1)

        minimal_ir = ["PRINT 1"]
        min_out, min_metrics = self.optimizer.optimize_with_metrics(minimal_ir)
        self.assertEqual(min_out, minimal_ir)
        self.assertEqual(min_metrics.original_count, 1)
        self.assertEqual(min_metrics.optimized_count, 1)
        self.assertEqual(min_metrics.instructions_eliminated, 0)
        self.assertEqual(min_metrics.reduction_percentage, 0.0)
        self.assertEqual(min_metrics.iterations, 1)

    def test_no_optimization_opportunities(self):
        ir = [
            "DECLARE INT x",
            "DECLARE INT y",
            "t1 = x + y",
            "PRINT t1",
        ]
        out, metrics = self.optimizer.optimize_with_metrics(ir)
        self.assertEqual(out, ir)
        self.assertEqual(metrics.original_count, 4)
        self.assertEqual(metrics.optimized_count, 4)
        self.assertEqual(metrics.instructions_eliminated, 0)
        self.assertEqual(metrics.reduction_percentage, 0.0)
        self.assertEqual(metrics.iterations, 1)
        self.assertTrue(
            all(s.instructions_changed == 0 for s in metrics.pass_stats.values())
        )

    def test_multiple_optimization_opportunities_and_metrics(self):
        ir = [
            "DECLARE INT a",
            "DECLARE INT b",
            "DECLARE INT c",
            "a = 10",
            "b = 20",
            "c = 5",
            "t1 = a + b",
            "t2 = t1 * c",
            "PRINT t2",
        ]
        out, metrics = self.optimizer.optimize_with_metrics(ir)
        self.assertEqual(
            out,
            [
                "DECLARE INT a",
                "DECLARE INT b",
                "DECLARE INT c",
                "a = 10",
                "b = 20",
                "c = 5",
                "PRINT 150",
            ],
        )
        self.assertEqual(metrics.original_count, 9)
        self.assertEqual(metrics.optimized_count, 7)
        self.assertEqual(metrics.instructions_eliminated, 2)
        self.assertEqual(metrics.reduction_percentage, 22.22)
        self.assertGreaterEqual(metrics.iterations, 2)
        self.assertGreater(metrics.pass_stats["DeadCodeElimination"].instructions_eliminated, 0)
        self.assertIn("Static instruction reduction: 22.22%", metrics.format_report())

    def test_cascading_optimizations_enable_each_other(self):
        # ConstantPropagation -> AlgebraicSimplification -> CopyPropagation -> DCE
        ir = [
            "DECLARE INT x",
            "DECLARE INT y",
            "x = 0",
            "t1 = y + x",
            "t2 = t1 * 1",
            "PRINT t2",
        ]
        out, metrics = self.optimizer.optimize_with_metrics(ir)
        self.assertEqual(
            out,
            [
                "DECLARE INT x",
                "DECLARE INT y",
                "x = 0",
                "PRINT y",
            ],
        )
        self.assertEqual(metrics.instructions_eliminated, 2)
        self.assertGreater(metrics.pass_stats["ConstantPropagation"].instructions_changed, 0)
        self.assertGreater(metrics.pass_stats["AlgebraicSimplification"].instructions_changed, 0)
        self.assertGreater(metrics.pass_stats["DeadCodeElimination"].instructions_eliminated, 0)

    def test_boolean_and_numeric_mixed_program(self):
        ir = [
            "DECLARE INT a",
            "DECLARE BOOL ok",
            "a = 10",
            "t1 = a / 2",
            "t2 = t1 == 5.0",
            "ok = t2 AND TRUE",
            "PRINT ok",
        ]
        out, metrics = self.optimizer.optimize_with_metrics(ir)
        self.assertEqual(
            out,
            [
                "DECLARE INT a",
                "DECLARE BOOL ok",
                "a = 10",
                "ok = TRUE",
                "PRINT TRUE",
            ],
        )
        self.assertEqual(metrics.instructions_eliminated, 2)

    def test_variable_reassignment_preserves_semantics(self):
        ir = [
            "DECLARE INT a",
            "a = 4",
            "t1 = a * 2",
            "PRINT t1",
            "a = 7",
            "t2 = a * 2",
            "PRINT t2",
        ]
        out, metrics = self.optimizer.optimize_with_metrics(ir)
        self.assertEqual(
            out,
            [
                "DECLARE INT a",
                "a = 4",
                "PRINT 8",
                "a = 7",
                "PRINT 14",
            ],
        )
        self.assertEqual(metrics.instructions_eliminated, 2)


if __name__ == "__main__":
    unittest.main()
