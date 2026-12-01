import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from BAYAN.codegen import BytecodeGenerator, ZubaanRuntimeError, ZubaanVM
from BAYAN.intermediate.generator import IntermediateCodeGenerator
from BAYAN.lexer.lexer import Lexer
from BAYAN.optimization import Optimizer
from BAYAN.parser.parser import Parser, ParserError
from BAYAN.semantic.analyzer import SemanticAnalyzer, SemanticError


class TestWhileLoops(unittest.TestCase):
    def compile_and_run(self, source, optimize=True, max_steps=100_000):
        tokens = Lexer(source).tokenize()
        ast = Parser(tokens).parse_program()
        SemanticAnalyzer().analyze(ast)
        tac = IntermediateCodeGenerator().generate(ast)
        if optimize:
            tac = Optimizer().optimize(tac)
        bytecode = BytecodeGenerator().generate(tac)
        output = ZubaanVM(max_steps=max_steps).execute(bytecode)
        return tac, bytecode, output

    def assert_loop_equivalence(self, source, expected_output):
        unopt_tac, _, unopt_out = self.compile_and_run(source, optimize=False)
        _, _, opt_out = self.compile_and_run(source, optimize=True)
        self.assertEqual(unopt_out, expected_output)
        self.assertEqual(opt_out, unopt_out)
        return unopt_tac

    def test_loop_condition_initially_false(self):
        source = """
        SHURU
            RAKHO INT i = 5;
            JABTAK (i < 5)
                DIKHAO i;
                i += 1;
            KHATAM
            DIKHAO 99;
        KHATAM
        """
        unopt_tac = self.assert_loop_equivalence(source, ["99"])
        self.assertIn("LABEL L1", unopt_tac)
        self.assertIn("IF_FALSE t1 GOTO L2", unopt_tac)
        self.assertIn("GOTO L1", unopt_tac)
        self.assertIn("LABEL L2", unopt_tac)

    def test_loop_executes_once(self):
        source = """
        SHURU
            RAKHO INT i = 0;
            JABTAK (i < 1)
                DIKHAO i;
                i += 1;
            KHATAM
        KHATAM
        """
        self.assert_loop_equivalence(source, ["0"])

    def test_loop_executes_multiple_times_and_reassigns(self):
        source = """
        SHURU
            RAKHO INT i = 1;
            RAKHO INT total = 0;
            JABTAK (i <= 4)
                total += i;
                i += 1;
            KHATAM
            DIKHAO total;
            DIKHAO i;
        KHATAM
        """
        self.assert_loop_equivalence(source, ["10", "5"])

    def test_nested_loops(self):
        source = """
        SHURU
            RAKHO INT i = 1;
            RAKHO INT j = 0;
            JABTAK (i <= 2)
                j = 1;
                JABTAK (j <= 2)
                    DIKHAO i * 10 + j;
                    j += 1;
                KHATAM
                i += 1;
            KHATAM
        KHATAM
        """
        self.assert_loop_equivalence(source, ["11", "12", "21", "22"])

    def test_loop_with_conditional_statements(self):
        source = """
        SHURU
            RAKHO INT i = 1;
            JABTAK (i <= 5)
                AGAR (i % 2 == 0)
                    DIKHAO i;
                WARNA
                    DIKHAO 0;
                KHATAM
                i += 1;
            KHATAM
        KHATAM
        """
        self.assert_loop_equivalence(source, ["0", "2", "0", "4", "0"])

    def test_semantic_initialization_soundness_for_loop_and_if(self):
        # Variable initialized only inside JABTAK is NOT guaranteed initialized after loop
        loop_uninit = """
        SHURU
            RAKHO INT x;
            RAKHO INT i = 0;
            JABTAK (i < 1)
                x = 10;
                i += 1;
            KHATAM
            DIKHAO x;
        KHATAM
        """
        ast = Parser(Lexer(loop_uninit).tokenize()).parse_program()
        with self.assertRaises(SemanticError):
            SemanticAnalyzer().analyze(ast)

        # Variable initialized only in AGAR (no WARNA) is NOT guaranteed initialized after AGAR
        if_uninit = """
        SHURU
            RAKHO INT x;
            AGAR (TRUE)
                x = 10;
            KHATAM
            DIKHAO x;
        KHATAM
        """
        ast2 = Parser(Lexer(if_uninit).tokenize()).parse_program()
        with self.assertRaises(SemanticError):
            SemanticAnalyzer().analyze(ast2)

        # Variable initialized in BOTH AGAR and WARNA IS initialized after AGAR/WARNA
        both_init = """
        SHURU
            RAKHO INT x;
            AGAR (TRUE)
                x = 10;
            WARNA
                x = 20;
            KHATAM
            DIKHAO x;
        KHATAM
        """
        self.assert_loop_equivalence(both_init, ["10"])

    def test_invalid_loop_condition_types_raise_semantic_error(self):
        for cond in ("5", '"loop"', "1 + 2"):
            source = f"""
            SHURU
                JABTAK ({cond})
                    DIKHAO 1;
                KHATAM
            KHATAM
            """
            ast = Parser(Lexer(source).tokenize()).parse_program()
            with self.assertRaises(SemanticError):
                SemanticAnalyzer().analyze(ast)

    def test_missing_khatam_and_malformed_loop_syntax(self):
        missing_khatam = """
        SHURU
            JABTAK (TRUE)
                DIKHAO 1;
        KHATAM
        """
        with self.assertRaises(ParserError):
            Parser(Lexer(missing_khatam).tokenize()).parse_program()

        missing_parens = """
        SHURU
            JABTAK TRUE
                DIKHAO 1;
            KHATAM
        KHATAM
        """
        with self.assertRaises(ParserError):
            Parser(Lexer(missing_parens).tokenize()).parse_program()

        empty_cond = """
        SHURU
            JABTAK ()
                DIKHAO 1;
            KHATAM
        KHATAM
        """
        with self.assertRaises(ParserError):
            Parser(Lexer(empty_cond).tokenize()).parse_program()

    def test_infinite_loop_step_limit_protection(self):
        source = """
        SHURU
            JABTAK (TRUE)
                DIKHAO 1;
            KHATAM
        KHATAM
        """
        with self.assertRaises(ZubaanRuntimeError):
            self.compile_and_run(source, optimize=True, max_steps=100)


if __name__ == "__main__":
    unittest.main()
