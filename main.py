
import sys
from pathlib import Path
from pprint import pprint

sys.path.insert(
    0,
    str(Path(__file__).parent / "src")
)

from BAYAN.lexer.lexer import Lexer, LexicalError
from BAYAN.parser.parser import Parser, ParserError

from BAYAN.semantic.analyzer import (
    SemanticAnalyzer,
    SemanticError,
)

from BAYAN.intermediate.generator import (
    IntermediateCodeGenerator,
    IntermediateCodeError,
)

from BAYAN.optimization.optimizer import Optimizer

from BAYAN.codegen import (
    BytecodeGenerator,
    CodeGenError,
    ZubaanRuntimeError,
    ZubaanVM,
)


def main():

    if len(sys.argv) > 1:
        source_path = Path(sys.argv[1])
    else:
        source_path = (
            Path(__file__).parent
            / "examples"
            / "hello.zb"
        )

    if not source_path.is_file():
        print(f"\nFILE ERROR:\nSource file not found: {source_path}")
        return

    source_code = source_path.read_text(
        encoding="utf-8"
    )

    # ==========================================
    # PHASE 1: LEXICAL ANALYSIS
    # ==========================================

    try:

        lexer = Lexer(source_code)
        tokens = lexer.tokenize()

        print("\n========== BAYAN LEXER ==========\n")

        for token in tokens:
            print(token)

        print("\n========== LEXING COMPLETE ==========")

    except LexicalError as error:

        print("\nLEXICAL ERROR:")
        print(error)
        return

    # ==========================================
    # PHASE 2: SYNTAX ANALYSIS
    # ==========================================

    try:

        parser = Parser(tokens)

        print("\n========== BAYAN PARSER ==========\n")

        ast = parser.parse_program()

        print("\n========== ABSTRACT SYNTAX TREE ==========\n")

        pprint(ast, sort_dicts=False)

        print("\n========== PARSING COMPLETE ==========")

    except ParserError as error:

        print("\nPARSER ERROR:")
        print(error)
        return

    # ==========================================
    # PHASE 3: SEMANTIC ANALYSIS
    # ==========================================

    try:

        analyzer = SemanticAnalyzer()

        print("\n========== BAYAN SEMANTIC ANALYSIS ==========\n")

        symbol_table = analyzer.analyze(ast)

        print("Semantic analysis successful!")

        print("\n========== SYMBOL TABLE ==========\n")

        for name, symbol in symbol_table.get_all_symbols().items():

            print(
                f"Name: {symbol.name:<12} "
                f"Type: {symbol.var_type:<8} "
                f"Initialized: {symbol.initialized}"
            )

        print("\n========== SEMANTIC ANALYSIS COMPLETE ==========")

    except SemanticError as error:

        print("\nSEMANTIC ERROR:")
        print(error)
        return

    # ==========================================
    # PHASE 4: INTERMEDIATE CODE GENERATION
    # ==========================================

    try:

        generator = IntermediateCodeGenerator()

        print("\n========== BAYAN INTERMEDIATE CODE ==========\n")

        intermediate_code = generator.generate(ast)

        for index, instruction in enumerate(
            intermediate_code,
            start=1
        ):

            print(
                f"{index:03d}: {instruction}"
            )

        print("\n========== INTERMEDIATE CODE GENERATION COMPLETE ==========")

    except IntermediateCodeError as error:

        print("\nINTERMEDIATE CODE ERROR:")
        print(error)
        return

    # ==========================================
    # PHASE 5: INTERMEDIATE CODE OPTIMIZATION
    # ==========================================

    try:

        optimizer = Optimizer()

        print("\n========== BAYAN CODE OPTIMIZATION ==========\n")

        # Preserve original intermediate code.
        original_code = list(intermediate_code)

        # Generate optimized intermediate code with static metrics.
        optimized_code, optimization_metrics = optimizer.optimize_with_metrics(
            original_code
        )

        print("========== ORIGINAL INTERMEDIATE CODE ==========\n")

        for index, instruction in enumerate(
            original_code,
            start=1
        ):

            print(
                f"{index:03d}: {instruction}"
            )

        print("\n========== OPTIMIZED INTERMEDIATE CODE ==========\n")

        for index, instruction in enumerate(
            optimized_code,
            start=1
        ):

            print(
                f"{index:03d}: {instruction}"
            )

        print("\n========== OPTIMIZATION METRICS ==========\n")
        print(optimization_metrics.format_report())

        print("\n========== CODE OPTIMIZATION COMPLETE ==========")

    except Exception as error:

        print("\nOPTIMIZATION ERROR:")
        print(error)
        return

    # ==========================================
    # PHASE 6: TARGET CODE GENERATION
    # ==========================================

    try:

        codegen = BytecodeGenerator()

        print("\n========== BAYAN TARGET BYTECODE ==========\n")

        bytecode = codegen.generate(optimized_code)

        for index, instr in enumerate(bytecode):
            print(f"{index:03d}: {instr.format()}")

        print("\n========== TARGET CODE GENERATION COMPLETE ==========")

    except CodeGenError as error:

        print("\nCODE GENERATION ERROR:")
        print(error)
        return

    # ==========================================
    # PHASE 7: VIRTUAL MACHINE EXECUTION
    # ==========================================

    try:

        vm = ZubaanVM()

        print("\n========== BAYAN VM EXECUTION ==========\n")

        vm_output = vm.execute(bytecode)

        for line in vm_output:
            print(line)

        print("\n========== VM EXECUTION COMPLETE ==========")

    except ZubaanRuntimeError as error:

        print("\nRUNTIME ERROR:")
        print(error)
        return


if __name__ == "__main__":
    main()
