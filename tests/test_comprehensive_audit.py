import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from BAYAN.codegen import BytecodeGenerator, ZubaanRuntimeError, ZubaanVM
from BAYAN.intermediate.generator import IntermediateCodeGenerator
from BAYAN.lexer.lexer import Lexer, LexicalError
from BAYAN.optimization import Optimizer
from BAYAN.parser.parser import Parser, ParserError
from BAYAN.semantic.analyzer import SemanticAnalyzer, SemanticError


class TestComprehensiveAudit(unittest.TestCase):
    def compile_and_run(self, source, optimize=True):
        tokens = Lexer(source).tokenize()
        ast = Parser(tokens).parse_program()
        SemanticAnalyzer().analyze(ast)
        tac = IntermediateCodeGenerator().generate(ast)
        metrics = None
        if optimize:
            tac, metrics = Optimizer().optimize_with_metrics(tac)
        bytecode = BytecodeGenerator().generate(tac)
        output = ZubaanVM().execute(bytecode)
        return tac, metrics, bytecode, output

    def test_empty_zubaan_program_end_to_end(self):
        source = "SHURU KHATAM"
        tac, metrics, _, output = self.compile_and_run(source, optimize=True)
        self.assertEqual(tac, [])
        self.assertEqual(metrics.original_count, 0)
        self.assertEqual(metrics.optimized_count, 0)
        self.assertEqual(output, [])

    def test_invalid_tokens_raise_lexical_error_with_location(self):
        bad_inputs = [
            "SHURU @ KHATAM",
            'SHURU RAKHO STRING s = "bad\\q"; KHATAM',
            'SHURU RAKHO STRING s = "unterminated\n"; KHATAM',
            "SHURU RAKHO CHAR c = ''; KHATAM",
            "SHURU RAKHO CHAR c = 'ab'; KHATAM",
        ]
        for src in bad_inputs:
            with self.assertRaises(LexicalError, msg=f"Expected LexicalError for: {src}") as ctx:
                Lexer(src).tokenize()
            self.assertIn("line", str(ctx.exception))

    def test_invalid_syntax_raises_parser_error_with_location(self):
        bad_inputs = [
            "SHURU RAKHO INT = 5; KHATAM",
            "SHURU RAKHO INT a = (1 + 2; KHATAM",
            "SHURU a = ; KHATAM",
            "SHURU DIKHAO 1 KHATAM",
        ]
        for src in bad_inputs:
            with self.assertRaises(ParserError, msg=f"Expected ParserError for: {src}") as ctx:
                Parser(Lexer(src).tokenize()).parse_program()
            self.assertIn("line", str(ctx.exception))

    def test_semantic_undeclared_duplicate_and_type_mismatch_errors(self):
        bad_inputs = [
            "SHURU x = 5; KHATAM",
            "SHURU RAKHO INT a = 1; RAKHO INT a = 2; KHATAM",
            'SHURU RAKHO INT a = "text"; KHATAM',
            "SHURU RAKHO INT a = TRUE + 1; KHATAM",
            "SHURU RAKHO FLOAT f = 5.5 % 2; KHATAM",
            'SHURU RAKHO BOOL b = "a" > "b"; KHATAM',
            "KAAM INT f(INT a) RAKHO INT a = 2; WAPAS a; KHATAM SHURU KHATAM",
        ]
        for src in bad_inputs:
            ast = Parser(Lexer(src).tokenize()).parse_program()
            with self.assertRaises(SemanticError, msg=f"Expected SemanticError for: {src}"):
                SemanticAnalyzer().analyze(ast)

    def test_large_nested_expression_equivalence(self):
        source = """
        SHURU
            RAKHO INT a = 4;
            RAKHO INT b = 6;
            RAKHO INT c = 2;
            RAKHO FLOAT res = ((a + b) * (c + 3) - (b * 2)) / 2 + (10 % 3);
            RAKHO BOOL ok = (res > 18.0 AND NOT (a == b)) OR FALSE;
            DIKHAO res;
            DIKHAO ok;
        KHATAM
        """
        # ((10) * (5) - 12) / 2 + 1 = 38 / 2 + 1 = 19.0 + 1 = 20.0
        _, _, _, unopt_out = self.compile_and_run(source, optimize=False)
        _, metrics, _, opt_out = self.compile_and_run(source, optimize=True)
        self.assertEqual(unopt_out, ["20.0", "TRUE"])
        self.assertEqual(opt_out, unopt_out)
        self.assertGreater(metrics.iterations, 1)
        self.assertGreater(metrics.instructions_eliminated, 0)

    def test_division_by_zero_at_runtime_from_source(self):
        source = """
        SHURU
            RAKHO INT a = 10;
            RAKHO INT b = 0;
            DIKHAO a / b;
        KHATAM
        """
        with self.assertRaises(ZubaanRuntimeError):
            self.compile_and_run(source, optimize=True)

        with self.assertRaises(ZubaanRuntimeError):
            self.compile_and_run(source, optimize=False)

    def test_all_five_demo_examples_match_expected_outputs(self):
        examples_dir = Path(__file__).resolve().parent.parent / "examples"
        expected = {
            "01_basic.zb": ["ZUBAAN Basic Demo", "22", "2.4", "TRUE", "A"],
            "02_control_flow.zb": ["10", "200", "30", "400"],
            "03_functions.zb": ["10", "120"],
            "04_integrated_grading.zb": ["1", "74", "B", "2", "87", "A", "3", "97", "A"],
            "05_optimization_demo.zb": ["10"],
        }
        for filename, expected_out in expected.items():
            src = (examples_dir / filename).read_text(encoding="utf-8")
            _, _, _, unopt = self.compile_and_run(src, optimize=False)
            _, _, _, opt = self.compile_and_run(src, optimize=True)
            self.assertEqual(unopt, expected_out, msg=f"Unoptimized mismatch in {filename}")
            self.assertEqual(opt, unopt, msg=f"Opt/Unopt mismatch in {filename}")


if __name__ == "__main__":
    unittest.main()
