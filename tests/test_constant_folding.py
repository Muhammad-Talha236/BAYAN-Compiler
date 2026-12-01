import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from BAYAN.optimization import ConstantFolding, Optimizer


class TestConstantFolding(unittest.TestCase):
    def setUp(self):
        self.cf = ConstantFolding()

    def test_boolean_operations(self):
        ir = [
            "t1 = TRUE AND FALSE",
            "t2 = TRUE OR FALSE",
            "t3 = NOT TRUE",
            "t4 = NOT FALSE",
            "t5 = TRUE == FALSE",
            "t6 = TRUE != FALSE",
        ]
        self.assertEqual(
            self.cf.optimize(ir),
            [
                "t1 = FALSE",
                "t2 = TRUE",
                "t3 = FALSE",
                "t4 = TRUE",
                "t5 = FALSE",
                "t6 = TRUE",
            ],
        )

    def test_relational_operations(self):
        ir = [
            "t1 = 10 > 5",
            "t2 = 10 < 5",
            "t3 = 10 >= 10",
            "t4 = 10 <= 9",
            "t5 = 5 == 5",
            "t6 = 5 != 6",
        ]
        self.assertEqual(
            self.cf.optimize(ir),
            [
                "t1 = TRUE",
                "t2 = FALSE",
                "t3 = TRUE",
                "t4 = FALSE",
                "t5 = TRUE",
                "t6 = TRUE",
            ],
        )

    def test_mixed_int_and_float_comparisons(self):
        ir = [
            "t1 = 5 == 5.0",
            "t2 = 3.5 > 3",
            "t3 = -2.5 < -2",
            "t4 = 10 / 2 == 5.0",
            "t5 = 2.5 + 2.5 != 5",
        ]
        self.assertEqual(
            self.cf.optimize(ir),
            [
                "t1 = TRUE",
                "t2 = TRUE",
                "t3 = TRUE",
                "t4 = TRUE",
                "t5 = FALSE",
            ],
        )

    def test_string_and_char_semantics(self):
        ir = [
            's = "hello"',
            "c = 'a'",
            't1 = "a" == "a"',
            "t2 = 'x' != 'y'",
            't3 = "a" == \'a\'',
        ]
        self.assertEqual(
            self.cf.optimize(ir),
            [
                's = "hello"',
                "c = 'a'",
                "t1 = TRUE",
                "t2 = TRUE",
                't3 = "a" == \'a\'',
            ],
        )

    def test_nested_expressions_and_precedence(self):
        ir = [
            "t1 = 10 > 5 AND 2 < 3",
            "t2 = NOT (10 < 5) OR FALSE",
            "t3 = 2 + 3 * 4 == 14",
            "t4 = TRUE OR FALSE AND FALSE",
            "t5 = NOT TRUE AND FALSE",
        ]
        self.assertEqual(
            self.cf.optimize(ir),
            [
                "t1 = TRUE",
                "t2 = TRUE",
                "t3 = TRUE",
                "t4 = TRUE",
                "t5 = FALSE",
            ],
        )

    def test_expressions_with_variables_unchanged(self):
        ir = [
            "t1 = a > 5",
            "t2 = a AND TRUE",
            "t3 = NOT flag",
            "t4 = 10 + x",
        ]
        self.assertEqual(self.cf.optimize(ir), ir)

    def test_division_by_zero_left_unchanged(self):
        ir = [
            "t1 = 10 / 0",
            "t2 = 10 % 0",
            "t3 = 10 / 0 == 1",
        ]
        self.assertEqual(self.cf.optimize(ir), ir)

    def test_optimizer_pipeline_folds_propagated_boolean_and_relational(self):
        ir = [
            "DECLARE INT a",
            "DECLARE INT b",
            "a = 10",
            "b = 5",
            "t1 = a > b",
            "t2 = t1 AND TRUE",
            "PRINT t2",
        ]
        self.assertEqual(
            Optimizer().optimize(ir),
            [
                "DECLARE INT a",
                "DECLARE INT b",
                "a = 10",
                "b = 5",
                "PRINT TRUE",
            ],
        )


if __name__ == "__main__":
    unittest.main()
