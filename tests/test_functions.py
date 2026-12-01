import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from BAYAN.codegen import BytecodeGenerator, CodeGenError, ZubaanRuntimeError, ZubaanVM
from BAYAN.intermediate.generator import IntermediateCodeGenerator
from BAYAN.lexer.lexer import Lexer
from BAYAN.optimization import Optimizer
from BAYAN.parser.parser import Parser, ParserError
from BAYAN.semantic.analyzer import SemanticAnalyzer, SemanticError


class TestFunctions(unittest.TestCase):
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

    def assert_func_equivalence(self, source, expected_output):
        unopt_tac, _, unopt_out = self.compile_and_run(source, optimize=False)
        _, _, opt_out = self.compile_and_run(source, optimize=True)
        self.assertEqual(unopt_out, expected_output)
        self.assertEqual(opt_out, unopt_out)
        return unopt_tac

    def test_basic_function_and_void_function(self):
        source = """
        KAAM INT add(INT a, INT b)
            WAPAS a + b;
        KHATAM

        KAAM VOID show_double(INT x)
            DIKHAO x * 2;
        KHATAM

        SHURU
            RAKHO INT res = add(3, 4);
            DIKHAO res;
            show_double(res);
        KHATAM
        """
        self.assert_func_equivalence(source, ["7", "14"])

    def test_nested_calls_and_local_frame_isolation(self):
        source = """
        KAAM INT square(INT x)
            RAKHO INT y = x * x;
            WAPAS y;
        KHATAM

        KAAM INT sum_squares(INT a, INT b)
            RAKHO INT y = square(a) + square(b);
            WAPAS y;
        KHATAM

        SHURU
            RAKHO INT y = 100;
            DIKHAO sum_squares(3, 4);
            DIKHAO y;
        KHATAM
        """
        self.assert_func_equivalence(source, ["25", "100"])

    def test_recursive_factorial_and_fibonacci(self):
        source = """
        KAAM INT fact(INT n)
            AGAR (n <= 1)
                WAPAS 1;
            WARNA
                WAPAS n * fact(n - 1);
            KHATAM
        KHATAM

        KAAM INT fib(INT n)
            AGAR (n <= 1)
                WAPAS n;
            WARNA
                WAPAS fib(n - 1) + fib(n - 2);
            KHATAM
        KHATAM

        SHURU
            DIKHAO fact(5);
            DIKHAO fib(6);
        KHATAM
        """
        self.assert_func_equivalence(source, ["120", "8"])

    def test_global_variable_access_and_mutation_in_function(self):
        source = """
        SHURU
            RAKHO INT counter = 0;

            KAAM VOID inc(INT step)
                counter += step;
            KHATAM

            inc(5);
            inc(3);
            DIKHAO counter;
        KHATAM
        """
        self.assert_func_equivalence(source, ["8"])

    def test_semantic_errors_for_functions(self):
        cases = [
            # Undefined function
            "SHURU DIKHAO foo(1); KHATAM",
            # Wrong argument count
            "KAAM INT f(INT a) WAPAS a; KHATAM SHURU DIKHAO f(1, 2); KHATAM",
            # Wrong argument type
            'KAAM INT f(INT a) WAPAS a; KHATAM SHURU DIKHAO f("hi"); KHATAM',
            # Duplicate function
            "KAAM INT f() WAPAS 1; KHATAM KAAM INT f() WAPAS 2; KHATAM SHURU KHATAM",
            # Duplicate parameter
            "KAAM INT f(INT a, INT a) WAPAS a; KHATAM SHURU KHATAM",
            # Return type mismatch
            'KAAM INT f() WAPAS "bad"; KHATAM SHURU KHATAM',
            # Missing return in non-VOID function
            "KAAM INT f(INT a) DIKHAO a; KHATAM SHURU KHATAM",
            # Value returned in VOID function
            "KAAM VOID f() WAPAS 1; KHATAM SHURU KHATAM",
            # WAPAS outside function
            "SHURU WAPAS 1; KHATAM",
            # VOID function used in expression
            "KAAM VOID f() DIKHAO 1; KHATAM SHURU RAKHO INT x = f(); KHATAM",
        ]
        for source in cases:
            ast = Parser(Lexer(source).tokenize()).parse_program()
            with self.assertRaises(SemanticError, msg=f"Expected SemanticError for: {source}"):
                SemanticAnalyzer().analyze(ast)

    def test_parser_errors_for_functions(self):
        bad_cases = [
            "KAAM INT f(INT a) WAPAS a; SHURU KHATAM",
            "KAAM BADTYPE f() WAPAS 1; KHATAM SHURU KHATAM",
            "KAAM INT f(VOID a) WAPAS 1; KHATAM SHURU KHATAM",
        ]
        for source in bad_cases:
            with self.assertRaises(ParserError, msg=f"Expected ParserError for: {source}"):
                Parser(Lexer(source).tokenize()).parse_program()

    def test_codegen_and_vm_function_errors_and_recursion_limit(self):
        with self.assertRaises(CodeGenError):
            BytecodeGenerator().generate(["CALL missing 0"])

        with self.assertRaises(CodeGenError):
            BytecodeGenerator().generate([
                "CALL f 1",
                "FUNC f",
                "RETURN",
                "END_FUNC f",
            ])

        infinite_rec = """
        KAAM VOID inf()
            inf();
        KHATAM
        SHURU
            inf();
        KHATAM
        """
        with self.assertRaises(ZubaanRuntimeError):
            self.compile_and_run(infinite_rec, optimize=True, max_steps=100)


if __name__ == "__main__":
    unittest.main()
