import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from BAYAN.optimization import (
    AlgebraicSimplification,
    ConstantPropagation,
    CopyPropagation,
    Optimizer,
)


class TestAlgebraicSimplification(unittest.TestCase):
    def setUp(self):
        self.pass_ = AlgebraicSimplification()

    def test_additive_identities(self):
        ir = [
            "DECLARE INT a",
            "t1 = a + 0",
            "t2 = 0 + a",
            "t3 = a - 0",
            "t4 = 0 - a",
            "t5 = a - a",
        ]
        expected = [
            "DECLARE INT a",
            "t1 = a",
            "t2 = a",
            "t3 = a",
            "t4 = - a",
            "t5 = 0",
        ]
        self.assertEqual(self.pass_.optimize(ir), expected)

    def test_multiplicative_and_division_identities(self):
        ir = [
            "DECLARE INT a",
            "t1 = a * 1",
            "t2 = 1 * a",
            "t3 = a * 0",
            "t4 = 0 * a",
            "t5 = a / 1",
            "t6 = a * 0.0",
        ]
        expected = [
            "DECLARE INT a",
            "t1 = a",
            "t2 = a",
            "t3 = 0",
            "t4 = 0",
            "t5 = a",
            "t6 = 0.0",
        ]
        self.assertEqual(self.pass_.optimize(ir), expected)

    def test_unsafe_division_not_simplified(self):
        ir = [
            "DECLARE INT a",
            "t1 = 0 / a",
            "t2 = a / a",
        ]
        self.assertEqual(self.pass_.optimize(ir), ir)

    def test_boolean_identities(self):
        ir = [
            "DECLARE BOOL flag",
            "t1 = flag AND TRUE",
            "t2 = TRUE AND flag",
            "t3 = flag AND FALSE",
            "t4 = FALSE AND flag",
            "t5 = flag OR FALSE",
            "t6 = FALSE OR flag",
            "t7 = flag OR TRUE",
            "t8 = TRUE OR flag",
            "t9 = NOT TRUE",
            "t10 = NOT FALSE",
            "t11 = NOT flag",
        ]
        expected = [
            "DECLARE BOOL flag",
            "t1 = flag",
            "t2 = flag",
            "t3 = FALSE",
            "t4 = FALSE",
            "t5 = flag",
            "t6 = flag",
            "t7 = TRUE",
            "t8 = TRUE",
            "t9 = FALSE",
            "t10 = TRUE",
            "t11 = NOT flag",
        ]
        self.assertEqual(self.pass_.optimize(ir), expected)

    def test_non_assignment_instructions_preserved(self):
        ir = [
            "DECLARE INT x",
            "PRINT x",
            "PRINT 0",
        ]
        self.assertEqual(self.pass_.optimize(ir), ir)

    def test_pipeline_synergy_with_other_passes(self):
        ir = [
            "DECLARE INT a",
            "DECLARE INT b",
            "DECLARE INT c",
            "a = 0",
            "t1 = b * a",
            "t2 = t1 + c",
            "PRINT t2",
        ]
        expected = [
            "DECLARE INT a",
            "DECLARE INT b",
            "DECLARE INT c",
            "a = 0",
            "PRINT c",
        ]
        self.assertEqual(Optimizer().optimize(ir), expected)

    def test_negative_literal_and_bool_copy_regression(self):
        const_prop_ir = [
            "DECLARE INT a",
            "a = -5",
            "t1 = a + 10",
            "PRINT t1",
        ]
        self.assertEqual(
            ConstantPropagation().optimize(const_prop_ir),
            [
                "DECLARE INT a",
                "a = -5",
                "t1 = -5 + 10",
                "PRINT t1",
            ],
        )

        copy_prop_ir = [
            "DECLARE BOOL f",
            "f = TRUE",
            "t1 = f",
            "PRINT t1",
        ]
        self.assertEqual(
            CopyPropagation().optimize(copy_prop_ir),
            [
                "DECLARE BOOL f",
                "f = TRUE",
                "t1 = f",
                "PRINT f",
            ],
        )


if __name__ == "__main__":
    unittest.main()
