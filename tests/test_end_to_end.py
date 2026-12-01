import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from BAYAN.codegen import BytecodeGenerator, ZubaanVM
from BAYAN.intermediate.generator import IntermediateCodeGenerator
from BAYAN.lexer.lexer import Lexer, LexicalError
from BAYAN.optimization import Optimizer
from BAYAN.parser.parser import Parser, ParserError
from BAYAN.semantic.analyzer import SemanticAnalyzer, SemanticError


class TestEndToEndIntegration(unittest.TestCase):
    def run_pipeline(self, source, optimize=True):
        tokens = Lexer(source).tokenize()
        ast = Parser(tokens).parse_program()
        SemanticAnalyzer().analyze(ast)
        tac = IntermediateCodeGenerator().generate(ast)
        if optimize:
            tac, _ = Optimizer().optimize_with_metrics(tac)
        bytecode = BytecodeGenerator().generate(tac)
        return ZubaanVM().execute(bytecode)

    def assert_e2e_equivalent(self, source, expected_output):
        unopt = self.run_pipeline(source, optimize=False)
        opt = self.run_pipeline(source, optimize=True)
        self.assertEqual(unopt, expected_output)
        self.assertEqual(opt, unopt)

    def test_multiple_functions_calling_each_other_with_loops_and_conditionals(self):
        source = """
        KAAM BOOL is_even(INT n)
            AGAR (n % 2 == 0)
                WAPAS TRUE;
            WARNA
                WAPAS FALSE;
            KHATAM
        KHATAM

        KAAM INT sum_even_up_to(INT limit)
            RAKHO INT i = 1;
            RAKHO INT total = 0;
            JABTAK (i <= limit)
                AGAR (is_even(i))
                    total += i;
                KHATAM
                i += 1;
            KHATAM
            WAPAS total;
        KHATAM

        SHURU
            DIKHAO sum_even_up_to(6);
            DIKHAO sum_even_up_to(1);
        KHATAM
        """
        self.assert_e2e_equivalent(source, ["12", "0"])

    def test_nested_chuno_and_agar_inside_function_and_loop(self):
        source = """
        KAAM INT score(INT code, INT bonus)
            CHUNO (code)
                HALAT 1:
                    AGAR (bonus > 5)
                        WAPAS 10 + bonus;
                    WARNA
                        WAPAS 10;
                    KHATAM
                HALAT 2:
                    CHUNO (bonus)
                        HALAT 0:
                            WAPAS 20;
                        BAQI:
                            WAPAS 25;
                    KHATAM
                BAQI:
                    WAPAS 0;
            KHATAM
        KHATAM

        SHURU
            RAKHO INT i = 1;
            JABTAK (i <= 3)
                DIKHAO score(i, 6);
                i += 1;
            KHATAM
            DIKHAO score(2, 0);
        KHATAM
        """
        self.assert_e2e_equivalent(source, ["16", "25", "0", "20"])

    def test_recursive_gcd_with_conditional_returns(self):
        source = """
        KAAM INT gcd(INT a, INT b)
            AGAR (b == 0)
                WAPAS a;
            WARNA
                WAPAS gcd(b, a % b);
            KHATAM
        KHATAM

        SHURU
            DIKHAO gcd(48, 18);
            DIKHAO gcd(17, 5);
        KHATAM
        """
        self.assert_e2e_equivalent(source, ["6", "1"])

    def test_invalid_programs_across_phases(self):
        # Lexical error: unterminated block comment
        with self.assertRaises(LexicalError):
            self.run_pipeline("SHURU /* unterminated KHATAM")

        # Parser error: missing KHATAM
        with self.assertRaises(ParserError):
            self.run_pipeline("SHURU RAKHO INT a = 1;")

        # Semantic error: non-BOOL condition in JABTAK
        with self.assertRaises(SemanticError):
            self.run_pipeline("SHURU JABTAK (10) DIKHAO 1; KHATAM KHATAM")


if __name__ == "__main__":
    unittest.main()
