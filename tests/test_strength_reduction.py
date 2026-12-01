import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from BAYAN.optimization import Optimizer, StrengthReduction


class TestStrengthReduction(unittest.TestCase):
    def setUp(self):
        self.sr = StrengthReduction()

    def test_multiply_by_two_reduction(self):
        ir = [
            "DECLARE INT a",
            "t1 = a * 2",
            "t2 = 2 * a",
            "PRINT t1",
            "PRINT t2",
        ]
        self.assertEqual(
            self.sr.optimize(ir),
            [
                "DECLARE INT a",
                "t1 = a + a",
                "t2 = a + a",
                "PRINT t1",
                "PRINT t2",
            ],
        )

    def test_exact_power_of_two_division_reduction(self):
        ir = [
            "DECLARE INT a",
            "t1 = a / 2",
            "t2 = a / 4",
            "t3 = a / 8",
            "t4 = a / 2.0",
        ]
        self.assertEqual(
            self.sr.optimize(ir),
            [
                "DECLARE INT a",
                "t1 = a * 0.5",
                "t2 = a * 0.25",
                "t3 = a * 0.125",
                "t4 = a * 0.5",
            ],
        )

    def test_unsafe_or_non_beneficial_cases_unchanged(self):
        ir = [
            "DECLARE INT a",
            "t1 = a * 2.0",   # preserves INT->FLOAT promotion
            "t2 = a * 4",     # avoids expanding single TAC instruction
            "t3 = a / 3",     # 1/3 is not exact in binary floating-point
            "t4 = a / 0",     # division by zero left untouched
            "t5 = 2 / a",     # variable in divisor not reduced
            "t6 = TRUE * 2",  # boolean literal not treated as variable
        ]
        self.assertEqual(self.sr.optimize(ir), ir)

    def test_pipeline_integration_with_cse_and_dce(self):
        ir = [
            "DECLARE INT a",
            "t1 = a + a",
            "t2 = a * 2",
            "PRINT t1",
            "PRINT t2",
        ]
        self.assertEqual(
            Optimizer().optimize(ir),
            [
                "DECLARE INT a",
                "t1 = a + a",
                "PRINT t1",
                "PRINT t1",
            ],
        )

    def test_pipeline_integration_with_constants(self):
        ir = [
            "DECLARE INT a",
            "a = 6",
            "t1 = a * 2",
            "t2 = t1 / 4",
            "PRINT t2",
        ]
        self.assertEqual(
            Optimizer().optimize(ir),
            [
                "DECLARE INT a",
                "a = 6",
                "PRINT 3.0",
            ],
        )


if __name__ == "__main__":
    unittest.main()
