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
from BAYAN.parser.parser import Parser
from BAYAN.semantic.analyzer import SemanticAnalyzer


class TestCodegenAndVM(unittest.TestCase):
    def setUp(self):
        self.codegen = BytecodeGenerator()
        self.vm = ZubaanVM()

    def run_tac(self, tac):
        bytecode = self.codegen.generate(tac)
        return self.vm.execute(bytecode)

    # ==========================================
    # 1. TEMPORARY VS SOURCE VARIABLE HANDLING
    # ==========================================

    def test_temporaries_work_without_declare_while_undeclared_vars_fail(self):
        self.assertEqual(self.run_tac(["t1 = 5 + 3", "PRINT t1"]), ["8"])

        with self.assertRaises(ZubaanRuntimeError):
            self.run_tac(["x = 10"])

    def test_uninitialized_declared_variable_raises_runtime_error(self):
        with self.assertRaises(ZubaanRuntimeError):
            self.run_tac(["DECLARE INT x", "PRINT x"])

    def test_variable_reassignment_and_temporaries(self):
        tac = [
            "DECLARE INT x",
            "x = 3",
            "t1 = x + 4",
            "PRINT t1",
            "x = 10",
            "t2 = x * 2",
            "PRINT t2",
        ]
        self.assertEqual(self.run_tac(tac), ["7", "20"])
        self.assertEqual(self.vm.memory["x"], 10)

    # ==========================================
    # 2. RUNTIME TYPE SAFETY
    # ==========================================

    def test_int_and_float_arithmetic_and_promotion(self):
        tac = [
            "DECLARE INT a",
            "DECLARE FLOAT b",
            "a = 10",
            "b = a",
            "t1 = a + 2.5",
            "t2 = a / 4",
            "t3 = a % 3",
            "t4 = - a",
            "PRINT b",
            "PRINT t1",
            "PRINT t2",
            "PRINT t3",
            "PRINT t4",
        ]
        self.assertEqual(self.run_tac(tac), ["10.0", "12.5", "2.5", "1", "-10"])

    def test_bool_relational_and_equality_operators(self):
        tac = [
            "DECLARE BOOL flag",
            "flag = TRUE",
            "t1 = NOT flag",
            "t2 = flag AND FALSE",
            "t3 = t1 OR TRUE",
            "t4 = 10 > 5",
            "t5 = 10 < 5",
            "t6 = 10 >= 10",
            "t7 = 10 <= 9",
            "t8 = 5 == 5.0",
            "t9 = 5 != 6",
            "PRINT t1",
            "PRINT t2",
            "PRINT t3",
            "PRINT t4",
            "PRINT t5",
            "PRINT t6",
            "PRINT t7",
            "PRINT t8",
            "PRINT t9",
        ]
        self.assertEqual(
            self.run_tac(tac),
            ["FALSE", "FALSE", "TRUE", "TRUE", "FALSE", "TRUE", "FALSE", "TRUE", "TRUE"],
        )

    def test_string_and_char_values_with_escapes(self):
        tac = [
            "DECLARE STRING s",
            "DECLARE CHAR c",
            's = "hello \\"zubaan\\" world"',
            "c = 'Z'",
            't1 = s == "hello \\"zubaan\\" world"',
            "t2 = c != 'A'",
            "PRINT s",
            "PRINT c",
            "PRINT t1",
            "PRINT t2",
        ]
        self.assertEqual(
            self.run_tac(tac),
            ['hello "zubaan" world', "Z", "TRUE", "TRUE"],
        )

    def test_runtime_type_mismatches_raise_errors(self):
        with self.assertRaises(ZubaanRuntimeError):
            self.run_tac(["DECLARE INT a", 'a = "bad"'])

        with self.assertRaises(ZubaanRuntimeError):
            self.run_tac(["DECLARE INT a", "a = TRUE"])

        with self.assertRaises(ZubaanRuntimeError):
            self.run_tac(["DECLARE BOOL b", "b = 1"])

        with self.assertRaises(ZubaanRuntimeError):
            self.run_tac(["DECLARE CHAR c", 'c = "AB"'])

        with self.assertRaises(ZubaanRuntimeError):
            self.run_tac(["t1 = TRUE + 1"])

        with self.assertRaises(ZubaanRuntimeError):
            self.run_tac(['t1 = "a" + 1'])

        with self.assertRaises(ZubaanRuntimeError):
            self.run_tac(["t1 = 5.5 % 2"])

        with self.assertRaises(ZubaanRuntimeError):
            self.run_tac(["t1 = NOT 1"])

        with self.assertRaises(ZubaanRuntimeError):
            self.run_tac(["t1 = 1 AND TRUE"])

    # ==========================================
    # 3. BYTECODE GENERATOR ORDERING & ERRORS
    # ==========================================

    def test_bytecode_stack_ordering_precedence_and_nesting(self):
        tac = [
            "DECLARE INT a",
            "a = -5",
            "t1 = (2 + 3) * -a",
            "t2 = NOT (t1 > 20)",
            "PRINT t2",
        ]
        bytecode = self.codegen.generate(tac)
        self.assertEqual(
            bytecode,
            [
                Instruction("DECLARE", ("a", "INT")),
                Instruction("PUSH_CONST", 5),
                Instruction("NEG"),
                Instruction("STORE", "a"),
                Instruction("PUSH_CONST", 2),
                Instruction("PUSH_CONST", 3),
                Instruction("ADD"),
                Instruction("LOAD", "a"),
                Instruction("NEG"),
                Instruction("MUL"),
                Instruction("STORE", "t1"),
                Instruction("LOAD", "t1"),
                Instruction("PUSH_CONST", 20),
                Instruction("GT"),
                Instruction("NOT"),
                Instruction("STORE", "t2"),
                Instruction("LOAD", "t2"),
                Instruction("PRINT"),
                Instruction("HALT"),
            ],
        )
        self.assertEqual(self.vm.execute(bytecode), ["FALSE"])

    def test_malformed_or_unsupported_tac_raises_codegen_error(self):
        for bad_tac in (
            ["UNKNOWN OP"],
            ["PRINT "],
            ["a = "],
            ["t1 = 1 + * 2"],
            ["t1 = (1 + 2"],
        ):
            with self.assertRaises(CodeGenError):
                self.codegen.generate(bad_tac)

    # ==========================================
    # 4. VIRTUAL MACHINE ROBUSTNESS
    # ==========================================

    def test_empty_program(self):
        bytecode = self.codegen.generate([])
        self.assertEqual(bytecode, [Instruction("HALT")])
        self.assertEqual(self.vm.execute(bytecode), [])

    def test_division_and_modulo_by_zero_raise_runtime_error(self):
        with self.assertRaises(ZubaanRuntimeError):
            self.run_tac(["t1 = 10 / 0"])

        with self.assertRaises(ZubaanRuntimeError):
            self.run_tac(["t1 = 10 % 0"])

    def test_vm_error_conditions_and_state_isolation(self):
        with self.assertRaises(ZubaanRuntimeError):
            self.vm.execute([])

        with self.assertRaises(ZubaanRuntimeError):
            self.vm.execute(["not-an-instruction"])

        with self.assertRaises(ZubaanRuntimeError):
            self.vm.execute([Instruction("DECLARE", ("x", "BADTYPE")), Instruction("HALT")])

        with self.assertRaises(ZubaanRuntimeError):
            self.vm.execute([Instruction("PUSH_CONST", None), Instruction("HALT")])

        with self.assertRaises(ZubaanRuntimeError):
            self.vm.execute([Instruction("PRINT"), Instruction("HALT")])

        with self.assertRaises(ZubaanRuntimeError):
            self.vm.execute([Instruction("LOAD", "missing"), Instruction("HALT")])

        with self.assertRaises(ZubaanRuntimeError):
            self.vm.execute([Instruction("BAD_OPCODE"), Instruction("HALT")])

        with self.assertRaises(ZubaanRuntimeError):
            self.vm.execute([Instruction("PUSH_CONST", 1)])  # missing HALT

        # Repeated execute() calls must not leak state from previous run
        self.assertEqual(self.run_tac(["DECLARE INT first", "first = 42", "PRINT first"]), ["42"])
        with self.assertRaises(ZubaanRuntimeError):
            self.run_tac(["PRINT first"])
        self.assertEqual(self.vm.output, [])
        self.assertNotIn("first", self.vm.memory)

    # ==========================================
    # 5. OPTIMIZATION EQUIVALENCE
    # ==========================================

    def _assert_opt_equivalence(self, tac, expected_output, expected_vars=None):
        optimized = Optimizer().optimize(tac)

        vm_unopt = ZubaanVM()
        out_unopt = vm_unopt.execute(self.codegen.generate(tac))

        vm_opt = ZubaanVM()
        out_opt = vm_opt.execute(self.codegen.generate(optimized))

        self.assertEqual(out_unopt, expected_output)
        self.assertEqual(out_opt, out_unopt)
        if expected_vars:
            for var_name, expected_val in expected_vars.items():
                self.assertEqual(vm_unopt.memory[var_name], expected_val)
                self.assertEqual(vm_opt.memory[var_name], expected_val)

    def test_equivalence_constant_folding_and_propagation(self):
        self._assert_opt_equivalence(
            [
                "DECLARE INT a",
                "DECLARE INT b",
                "a = 10",
                "b = a + 20",
                "t1 = b * 2",
                "PRINT t1",
            ],
            expected_output=["60"],
            expected_vars={"a": 10, "b": 30},
        )

    def test_equivalence_copy_propagation_and_cse(self):
        self._assert_opt_equivalence(
            [
                "DECLARE INT x",
                "DECLARE INT y",
                "DECLARE INT z",
                "x = 7",
                "y = x",
                "t1 = x + 3",
                "t2 = y + 3",
                "z = t1 + t2",
                "PRINT z",
            ],
            expected_output=["20"],
            expected_vars={"x": 7, "y": 7, "z": 20},
        )

    def test_equivalence_algebraic_strength_reduction_and_dce(self):
        self._assert_opt_equivalence(
            [
                "DECLARE INT a",
                "DECLARE FLOAT b",
                "a = 6",
                "t1 = a * 1",
                "t2 = t1 + 0",
                "t3 = t2 * 2",
                "b = t3 / 4",
                "t4 = 99 + 1",  # dead temporary
                "PRINT b",
            ],
            expected_output=["3.0"],
            expected_vars={"a": 6, "b": 3.0},
        )

    def test_equivalence_boolean_expressions(self):
        self._assert_opt_equivalence(
            [
                "DECLARE INT a",
                "DECLARE BOOL ok",
                "a = 10",
                "t1 = a > 5",
                "t2 = NOT FALSE",
                "ok = t1 AND t2",
                "PRINT ok",
            ],
            expected_output=["TRUE"],
            expected_vars={"a": 10, "ok": True},
        )

    def test_full_compiler_pipeline_unoptimized_vs_optimized_equivalence(self):
        source = """
        SHURU
            RAKHO INT a = 10;
            RAKHO INT b = 20;
            RAKHO INT c = 5;
            RAKHO FLOAT d = (a + b) / 4;
            RAKHO BOOL ok = d > 5 AND NOT FALSE;
            DIKHAO (a + b) * c;
            DIKHAO d;
            DIKHAO ok;
        KHATAM
        """
        tokens = Lexer(source).tokenize()
        ast = Parser(tokens).parse_program()
        SemanticAnalyzer().analyze(ast)
        unoptimized_tac = IntermediateCodeGenerator().generate(ast)
        self._assert_opt_equivalence(
            unoptimized_tac,
            expected_output=["150", "7.5", "TRUE"],
            expected_vars={"a": 10, "b": 20, "c": 5, "d": 7.5, "ok": True},
        )


if __name__ == "__main__":
    unittest.main()
