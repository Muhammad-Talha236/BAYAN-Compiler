import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from BAYAN.codegen import (
    BytecodeGenerator,
    CodeGenError,
    Instruction,
    ZubaanRuntimeError,
    ZubaanVM,
)
from BAYAN.intermediate.generator import IntermediateCodeGenerator
from BAYAN.lexer.lexer import Lexer
from BAYAN.optimization import Optimizer
from BAYAN.parser.parser import Parser, ParserError
from BAYAN.semantic.analyzer import SemanticAnalyzer, SemanticError


class TestConditionalControlFlow(unittest.TestCase):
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

    def assert_unopt_opt_equivalent(self, source, expected_output):
        unopt_tac, _, unopt_out = self.compile_and_run(source, optimize=False)
        opt_tac, _, opt_out = self.compile_and_run(source, optimize=True)
        self.assertEqual(unopt_out, expected_output)
        self.assertEqual(opt_out, unopt_out)
        return unopt_tac, opt_tac

    def test_agar_true_without_warna(self):
        source = """
        SHURU
            RAKHO INT a = 10;
            AGAR (a > 5)
                DIKHAO a;
            KHATAM
            DIKHAO 99;
        KHATAM
        """
        unopt_tac, _ = self.assert_unopt_opt_equivalent(source, ["10", "99"])
        self.assertIn("IF_FALSE t1 GOTO L1", unopt_tac)
        self.assertIn("LABEL L1", unopt_tac)

    def test_agar_false_without_warna(self):
        source = """
        SHURU
            RAKHO INT a = 2;
            AGAR (a > 5)
                DIKHAO a;
            KHATAM
            DIKHAO 99;
        KHATAM
        """
        self.assert_unopt_opt_equivalent(source, ["99"])

    def test_agar_warna_true_and_false_branches(self):
        true_src = """
        SHURU
            RAKHO INT a = 10;
            AGAR (a > 5)
                DIKHAO a;
            WARNA
                DIKHAO 0;
            KHATAM
        KHATAM
        """
        unopt_tac, _ = self.assert_unopt_opt_equivalent(true_src, ["10"])
        self.assertIn("GOTO L2", unopt_tac)
        self.assertIn("LABEL L1", unopt_tac)
        self.assertIn("LABEL L2", unopt_tac)

        false_src = """
        SHURU
            RAKHO INT a = 3;
            AGAR (a > 5)
                DIKHAO a;
            WARNA
                DIKHAO 0;
            KHATAM
        KHATAM
        """
        self.assert_unopt_opt_equivalent(false_src, ["0"])

    def test_nested_agar_and_nested_agar_warna(self):
        nested_agar = """
        SHURU
            RAKHO INT a = 10;
            RAKHO INT b = 20;
            AGAR (a > 5)
                AGAR (b > 15)
                    DIKHAO 1;
                KHATAM
                DIKHAO 2;
            KHATAM
        KHATAM
        """
        self.assert_unopt_opt_equivalent(nested_agar, ["1", "2"])

        nested_agar_warna = """
        SHURU
            RAKHO INT x = 7;
            AGAR (x > 5)
                AGAR (x > 10)
                    DIKHAO 100;
                WARNA
                    DIKHAO 50;
                KHATAM
            WARNA
                DIKHAO 0;
            KHATAM
        KHATAM
        """
        self.assert_unopt_opt_equivalent(nested_agar_warna, ["50"])

    def test_multiple_statements_and_reassignment_across_branches(self):
        source = """
        SHURU
            RAKHO INT a = 10;
            RAKHO INT b = 1;
            AGAR (a == 10)
                b = 20;
                DIKHAO b;
                b += 5;
            WARNA
                b = 99;
                DIKHAO b;
            KHATAM
            DIKHAO b;
        KHATAM
        """
        self.assert_unopt_opt_equivalent(source, ["20", "25"])

    def test_relational_equality_and_boolean_conditions(self):
        source = """
        SHURU
            RAKHO INT a = 5;
            RAKHO BOOL flag = TRUE;
            AGAR (a >= 5 AND a <= 10)
                DIKHAO 1;
            KHATAM
            AGAR (a != 5 OR NOT flag)
                DIKHAO 2;
            WARNA
                DIKHAO 3;
            KHATAM
            AGAR (flag)
                DIKHAO 4;
            KHATAM
        KHATAM
        """
        self.assert_unopt_opt_equivalent(source, ["1", "3", "4"])

    def test_invalid_condition_types_raise_semantic_error(self):
        for expr in ("10", '"hello"', "5 + 3"):
            source = f"""
            SHURU
                AGAR ({expr})
                    DIKHAO 1;
                KHATAM
            KHATAM
            """
            tokens = Lexer(source).tokenize()
            ast = Parser(tokens).parse_program()
            with self.assertRaises(SemanticError):
                SemanticAnalyzer().analyze(ast)

    def test_missing_khatam_and_malformed_conditional_syntax(self):
        missing_khatam = """
        SHURU
            AGAR (TRUE)
                DIKHAO 1;
        KHATAM
        """
        with self.assertRaises(ParserError):
            Parser(Lexer(missing_khatam).tokenize()).parse_program()

        missing_parens = """
        SHURU
            AGAR TRUE
                DIKHAO 1;
            KHATAM
        KHATAM
        """
        with self.assertRaises(ParserError):
            Parser(Lexer(missing_parens).tokenize()).parse_program()

        empty_cond = """
        SHURU
            AGAR ()
                DIKHAO 1;
            KHATAM
        KHATAM
        """
        with self.assertRaises(ParserError):
            Parser(Lexer(empty_cond).tokenize()).parse_program()

    def test_invalid_jump_targets_raise_errors(self):
        with self.assertRaises(CodeGenError):
            BytecodeGenerator().generate(["GOTO L_MISSING"])

        with self.assertRaises(CodeGenError):
            BytecodeGenerator().generate(["IF_FALSE TRUE GOTO L_MISSING"])

        with self.assertRaises(CodeGenError):
            BytecodeGenerator().generate(["LABEL L1", "LABEL L1"])

        vm = ZubaanVM()
        with self.assertRaises(ZubaanRuntimeError):
            vm.execute([Instruction("JUMP", 99), Instruction("HALT")])

        with self.assertRaises(ZubaanRuntimeError):
            vm.execute([
                Instruction("PUSH_CONST", False),
                Instruction("JUMP_IF_FALSE", -1),
                Instruction("HALT"),
            ])


if __name__ == "__main__":
    unittest.main()
