# BAYAN Compiler

**BAYAN Compiler** is a custom, statically typed programming language compiler and stack-based Virtual Machine implemented in Python (standard library only, Python 3.10+). It implements a complete 7-phase compilation and execution pipeline from lexical analysis to stack-based bytecode execution.

## Language Features

- **Data Types:** `INT`, `FLOAT`, `BOOL`, `STRING`, `CHAR`, and `VOID` (function return type).
- **Type Conversion & Casting:**
  - **Implicit Conversion:** `INT → FLOAT` (widening) and `FLOAT → INT` (truncation toward zero) in declarations, assignments, compound `/=`, function arguments, and `WAPAS` returns.
  - **Explicit Casting:** `INT(expr)` and `FLOAT(expr)` for numeric expressions (including nested casts).
- **Expressions & Operators:**
  - Arithmetic: `+`, `-`, `*`, `/`, `%`, unary `-` (`INT / INT` yields `FLOAT`; any arithmetic with `FLOAT` yields `FLOAT`; `%` requires `INT`).
  - Assignment: `=`, `+=`, `-=`, `*=`, `/=`, `%=`.
  - Relational & Equality: `>`, `<`, `>=`, `<=`, `==`, `!=`.
  - Logical: `AND`, `OR`, `NOT` (eagerly evaluated `BOOL` operations).
- **Control Flow:**
  - Conditionals: `AGAR (<cond>) { ... }` with optional `WARNA { ... }`.
  - Loops: `JABTAK (<cond>) { ... }` with `BREAK;` (terminates the innermost enclosing loop).
  - Selection: `CHUNO (<expr>) { HALAT <literal>: ... BAQI: ... }` (non-fallthrough cases).
- **Functions:**
  - `KAAM <TYPE|VOID> <name>(<params>) { ... }` with `WAPAS [<expr>];`.
  - Supports top-level functions, mutual calls, recursion, and **nested `KAAM` declarations** (lexically scoped to their enclosing function, with access to their own parameters/locals and `SHURU` globals).

## Syntax Example

Main programs are enclosed in `SHURU ... KHATAM`, while nested constructs use `{ ... }`:

```text
KAAM INT sum_of_squares(INT a, INT b) {
    KAAM INT square(INT n) {
        WAPAS n * n;
    }
    WAPAS square(a) + square(b);
}

SHURU
    RAKHO FLOAT price = 10.75;
    RAKHO INT truncated = price;          // Implicit FLOAT -> INT (10)
    RAKHO FLOAT widened = FLOAT(5 + 2);   // Explicit INT -> FLOAT (7.0)

    DIKHAO sum_of_squares(3, 4);          // 25
    DIKHAO truncated;                     // 10
    DIKHAO widened;                       // 7.0

    RAKHO INT i = 1;
    JABTAK (i <= 5) {
        AGAR (i == 3) {
            BREAK;
        }
        DIKHAO i;
        i += 1;
    }
KHATAM
```

## Compiler Architecture & Execution Pipeline

1. **Lexical Analysis (`src/BAYAN/lexer/`):** `Lexer` scans source code into `Token` objects with line/column numbers and raises `LexicalError` on invalid characters, invalid escapes, or unterminated literals/comments.
2. **Syntax Analysis & AST (`src/BAYAN/parser/`, `src/BAYAN/ast/`):** Recursive-descent and precedence-climbing `Parser` builds `@dataclass` AST nodes (`ProgramNode`, `FunctionNode`, `IfNode`, `WhileNode`, `BreakNode`, `SwitchNode`, `CastNode`, etc.) and raises `ParserError` on syntax errors.
3. **Semantic Analysis (`src/BAYAN/semantic/`):** `SemanticAnalyzer` performs scoped function registration (top-level and nested), scoped `SymbolTable` checks, type inference/conversion validation, initialization tracking, `BREAK` loop-depth checking, `CHUNO` case validation, and guaranteed-return checking (`SemanticError`).
4. **Intermediate Code Generation (`src/BAYAN/intermediate/`):** `IntermediateCodeGenerator` lowers the AST into Three-Address Code (TAC) using `DECLARE`, temporaries (`t1`, `t2`, ...), `LABEL`, `GOTO`, `IF_FALSE ... GOTO`, `INT(...)`/`FLOAT(...)`, `FUNC`/`END_FUNC`, `PARAM`, `CALL`, `RETURN`, and `PRINT`. Nested functions are lowered to unique mangled top-level `FUNC` blocks.
5. **Code Optimization (`src/BAYAN/optimization/`):** `Optimizer` runs 7 passes iteratively to a fixed point (`max_iterations=5`) and reports `OptimizationMetrics`:
   - **Constant Propagation:** Replaces variables with known constant values (preserving `INT`/`FLOAT` coercion).
   - **Constant Folding:** Evaluates constant arithmetic, boolean, relational, and `INT(...)`/`FLOAT(...)` cast expressions at compile time.
   - **Algebraic Simplification:** Simplifies type-preserving identities (`x + 0`, `x * 1`, `x - x`, boolean identities, and `FLOAT` `/ 1`).
   - **Strength Reduction:** Replaces `x * 2` with `x + x` and exact binary divisions (`/ 2`, `/ 4`, `/ 8`) with `* 0.5`, `* 0.25`, `* 0.125`.
   - **Copy Propagation:** Replaces aliased variables with their source variable within matching types.
   - **Common Subexpression Elimination (CSE):** Reuses previously computed unary/binary expressions within a basic block.
   - **Dead Code Elimination (DCE):** Removes unused temporary (`tN`) assignments while conservatively preserving user variables.
6. **Target Code Generation (`src/BAYAN/codegen/generator.py`):** Two-pass `BytecodeGenerator` lowers TAC into stack-based `Instruction` objects (`DECLARE`, `PUSH_CONST`, `LOAD`, `STORE`, `ADD`–`MOD`, `NEG`, `NOT`, `CAST_INT`, `CAST_FLOAT`, `EQ`–`LE`, `JUMP`, `JUMP_IF_FALSE`, `ENTER_FRAME`, `CALL`, `RETURN`, `RETURN_VOID`, `POP`, `PRINT`, `HALT`) and resolves jump/call addresses.
7. **Virtual Machine (`src/BAYAN/codegen/vm.py`):** `ZubaanVM` executes bytecode with an operand stack, isolated call frames, global variable fallback, runtime type coercion, division/modulo-by-zero checks, and `max_steps=100_000` infinite-loop protection (`ZubaanRuntimeError`).

## Project Structure

```text
BAYAN-Compiler/
├── main.py                      # 7-phase compiler driver (accepts optional source path)
├── examples/                    # Sample BAYAN (.by) programs
├── src/BAYAN/
│   ├── lexer/                   # Token & Lexer
│   ├── ast/                     # AST dataclass nodes
│   ├── parser/                  # Recursive-descent & precedence-climbing Parser
│   ├── semantic/                # Scoped SymbolTable & SemanticAnalyzer
│   ├── intermediate/            # Three-Address Code (TAC) generator
│   ├── optimization/            # 7 optimization passes, ir_utils, metrics, Optimizer
│   └── codegen/                 # BytecodeGenerator & ZubaanVM
├── tests/                       # 114 automated unittest cases + comprehensive_test.by
│   └── negative/                # 18 invalid .by programs (Lexical/Parser/Semantic errors)
├── test_optimization.py         # Standalone optimization demo script
└── test_constant_folding.py     # Standalone constant folding demo script
```

## Setup & Execution

Requires **Python 3.10+** (no third-party dependencies).

```bash
# Run default stress-test example (examples/hello.by)
python main.py

# Run any BAYAN program
python main.py examples/01_basic.by
python main.py examples/02_control_flow.by
python main.py examples/03_functions.by
python main.py examples/04_integrated_grading.by
python main.py examples/05_optimization_demo.by
python main.py tests/comprehensive_test.by
```

## Running Tests

```bash
python -m unittest discover -s tests -v
python test_optimization.py
python test_constant_folding.py
```

## Known Limitations

- Reserved keywords `ROKO`, `JARI`, `HAR`, `DO`, `PARHO`, and `++`/`--` are tokenized by the lexer but not implemented in the parser/VM.
- `AGAR`, `JABTAK`, and `CHUNO` blocks share their enclosing function/global `SymbolTable` (only `KAAM` functions create separate local variable scopes).
- Nested `KAAM` functions can access their own parameters/locals and `SHURU` globals, but cannot capture local variables from enclosing functions (no closures).
- `AND` and `OR` evaluate both operands eagerly rather than short-circuiting.
- Optimization passes are basic-block-local (resetting at `LABEL`/`GOTO`/`IF_FALSE`/`CALL`) and `DeadCodeElimination` conservatively retains user-variable assignments.
