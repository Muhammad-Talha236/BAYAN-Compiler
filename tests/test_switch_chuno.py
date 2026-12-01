import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from BAYAN.codegen import BytecodeGenerator, ZubaanVM
from BAYAN.intermediate.generator import IntermediateCodeGenerator
from BAYAN.lexer.lexer import Lexer
from BAYAN.optimization import Optimizer
from BAYAN.parser.parser import Parser, ParserError
from BAYAN.semantic.analyzer import SemanticAnalyzer, SemanticError


class TestSwitchChuno(unittest.TestCase):
    def compile_and_run(self, source, optimize=True):
        tokens = Lexer(source).tokenize()
        ast = Parser(tokens).parse_program()
        SemanticAnalyzer().analyze(ast)
        tac = IntermediateCodeGenerator().generate(ast)
        if optimize:
            tac = Optimizer().optimize(tac)
        bytecode = BytecodeGenerator().generate(tac)
        output = ZubaanVM().execute(bytecode)
        return tac, bytecode, output

    def assert_switch_equivalence(self, source, expected_output):
        unopt_tac, _, unopt_out = self.compile_and_run(source, optimize=False)
        _, _, opt_out = self.compile_and_run(source, optimize=True)
        self.assertEqual(unopt_out, expected_output)
        self.assertEqual(opt_out, unopt_out)
        return unopt_tac

    def test_first_middle_last_and_default_cases(self):
        def program_for(val):
            return f"""
            SHURU
                RAKHO INT x = {val};
                CHUNO (x)
                    HALAT 1:
                        DIKHAO 100;
                    HALAT 2:
                        DIKHAO 200;
                    HALAT 3:
                        DIKHAO 300;
                    BAQI:
                        DIKHAO 999;
                KHATAM
            KHATAM
            """

        self.assert_switch_equivalence(program_for(1), ["100"])
        self.assert_switch_equivalence(program_for(2), ["200"])
        self.assert_switch_equivalence(program_for(3), ["300"])
        self.assert_switch_equivalence(program_for(7), ["999"])

    def test_no_match_and_no_baqi(self):
        source = """
        SHURU
            RAKHO INT x = 10;
            CHUNO (x)
                HALAT 1:
                    DIKHAO 100;
                HALAT 2:
                    DIKHAO 200;
            KHATAM
            DIKHAO 55;
        KHATAM
        """
        self.assert_switch_equivalence(source, ["55"])

    def test_multiple_statements_per_case(self):
        source = """
        SHURU
            RAKHO INT x = 2;
            RAKHO INT total = 0;
            CHUNO (x)
                HALAT 1:
                    total = 10;
                    DIKHAO total;
                HALAT 2:
                    total = 20;
                    total += 5;
                    DIKHAO total;
                BAQI:
                    DIKHAO 0;
            KHATAM
            DIKHAO total;
        KHATAM
        """
        self.assert_switch_equivalence(source, ["25", "25"])

    def test_nested_chuno_statements(self):
        source = """
        SHURU
            RAKHO INT a = 1;
            RAKHO INT b = 2;
            CHUNO (a)
                HALAT 1:
                    CHUNO (b)
                        HALAT 1:
                            DIKHAO 11;
                        HALAT 2:
                            DIKHAO 12;
                        BAQI:
                            DIKHAO 19;
                    KHATAM
                HALAT 2:
                    DIKHAO 20;
                BAQI:
                    DIKHAO 99;
            KHATAM
        KHATAM
        """
        self.assert_switch_equivalence(source, ["12"])

    def test_chuno_inside_agar_and_jabtak(self):
        source = """
        SHURU
            RAKHO INT i = 1;
            JABTAK (i <= 3)
                AGAR (i > 0)
                    CHUNO (i)
                        HALAT 1:
                            DIKHAO 10;
                        HALAT 2:
                            DIKHAO 20;
                        BAQI:
                            DIKHAO 30;
                    KHATAM
                KHATAM
                i += 1;
            KHATAM
        KHATAM
        """
        self.assert_switch_equivalence(source, ["10", "20", "30"])

    def test_chuno_inside_function_with_return(self):
        source = """
        KAAM INT classify(INT n)
            CHUNO (n)
                HALAT -1:
                    WAPAS 0;
                HALAT 1:
                    WAPAS 10;
                BAQI:
                    WAPAS 99;
            KHATAM
        KHATAM

        SHURU
            DIKHAO classify(-1);
            DIKHAO classify(1);
            DIKHAO classify(5);
        KHATAM
        """
        self.assert_switch_equivalence(source, ["0", "10", "99"])

    def test_semantic_errors_duplicate_and_invalid_case_types(self):
        dup_case = """
        SHURU
            RAKHO INT x = 1;
            CHUNO (x)
                HALAT 1:
                    DIKHAO 10;
                HALAT 1:
                    DIKHAO 20;
            KHATAM
        KHATAM
        """
        ast = Parser(Lexer(dup_case).tokenize()).parse_program()
        with self.assertRaises(SemanticError):
            SemanticAnalyzer().analyze(ast)

        invalid_case_type = """
        SHURU
            RAKHO INT x = 1;
            CHUNO (x)
                HALAT "hello":
                    DIKHAO 10;
            KHATAM
        KHATAM
        """
        ast2 = Parser(Lexer(invalid_case_type).tokenize()).parse_program()
        with self.assertRaises(SemanticError):
            SemanticAnalyzer().analyze(ast2)

    def test_parser_errors_duplicate_baqi_missing_khatam_and_malformed_syntax(self):
        bad_cases = [
            # Duplicate BAQI
            "SHURU RAKHO INT x = 1; CHUNO (x) HALAT 1: DIKHAO 1; BAQI: DIKHAO 2; BAQI: DIKHAO 3; KHATAM KHATAM",
            # HALAT after BAQI
            "SHURU RAKHO INT x = 1; CHUNO (x) BAQI: DIKHAO 2; HALAT 1: DIKHAO 1; KHATAM KHATAM",
            # Missing KHATAM
            "SHURU RAKHO INT x = 1; CHUNO (x) HALAT 1: DIKHAO 1; KHATAM",
            # Missing parens around selector
            "SHURU RAKHO INT x = 1; CHUNO x HALAT 1: DIKHAO 1; KHATAM KHATAM",
            # Missing colon after HALAT literal
            "SHURU RAKHO INT x = 1; CHUNO (x) HALAT 1 DIKHAO 1; KHATAM KHATAM",
            # Non-literal in HALAT
            "SHURU RAKHO INT x = 1; CHUNO (x) HALAT x: DIKHAO 1; KHATAM KHATAM",
        ]
        for source in bad_cases:
            with self.assertRaises(ParserError, msg=f"Expected ParserError for: {source}"):
                Parser(Lexer(source).tokenize()).parse_program()


if __name__ == "__main__":
    unittest.main()
