# ZUBAAN Compiler

**ZUBAAN** is a custom, statically typed programming language compiler and stack-based Virtual Machine written in Python (standard library only) for a BS Computer Science Compiler Construction project.

## Features

- **Data Types:** `INT`, `FLOAT`, `BOOL`, `STRING`, `CHAR`, and `VOID` (functions)
- **Expressions:** Arithmetic (`+`, `-`, `*`, `/`, `%`, unary `-`), relational (`>`, `<`, `>=`, `<=`), equality (`==`, `!=`), and logical (`AND`, `OR`, `NOT`)
- **Control Flow:** `AGAR` / `WARNA` conditionals, `JABTAK` loops, and `CHUNO` / `HALAT` / `BAQI` switch-case statements
- **Functions:** `KAAM` / `WAPAS` declarations, parameters, `VOID` procedures, recursion, and isolated call frames
- **7-Pass TAC Optimizer:** Constant Propagation, Constant Folding, Algebraic Simplification, Strength Reduction, Copy Propagation, Common Subexpression Elimination, and Dead Code Elimination with static metrics
- **Stack-Based Bytecode & VM:** Two-pass `BytecodeGenerator` and `ZubaanVM` with runtime type checks and infinite-loop protection (`max_steps`)

## Architecture & Documentation

- [Architecture & Pipeline](docs/ARCHITECTURE.md)
- [Language Reference](docs/LANGUAGE_REFERENCE.md)
- [Formal EBNF Grammar](docs/GRAMMAR.md)
- [Optimization Engine](docs/OPTIMIZATION.md)
- [Testing Guide](docs/TESTING.md)
- [Viva Preparation (40+ Q&A)](VIVA_PREPARATION.md)

## Project Structure

```text
ZUBAAN-Compiler/
├── main.py                      # 7-phase compiler driver (accepts optional .zb path)
├── examples/                    # Sample ZUBAAN (.zb) programs
├── docs/                        # Architecture, language, grammar, optimization, testing docs
├── src/BAYAN/
│   ├── lexer/                   # Token & Lexer
│   ├── ast/                     # AST dataclass nodes
│   ├── parser/                  # Recursive-descent & precedence-climbing Parser
│   ├── semantic/                # Scoped SymbolTable & SemanticAnalyzer
│   ├── intermediate/            # Three-Address Code (TAC) generator
│   ├── optimization/            # 7 optimization passes, ir_utils, metrics, Optimizer
│   └── codegen/                 # BytecodeGenerator & ZubaanVM
├── tests/                       # 92 automated unittest cases
├── test_optimization.py         # Standalone optimization demo script
├── test_constant_folding.py     # Standalone constant folding demo script
└── VIVA_PREPARATION.md          # Viva Q&A guide
```

## Setup & Execution

Requires **Python 3.10+** (no third-party dependencies).

```bash
# Optional virtual environment setup (Windows PowerShell)
python -m venv venv
.\venv\Scripts\Activate.ps1

# Run default example (examples/hello.zb)
python main.py

# Run any ZUBAAN program
python main.py examples/01_basic.zb
python main.py examples/02_control_flow.zb
python main.py examples/03_functions.zb
python main.py examples/04_integrated_grading.zb
python main.py examples/05_optimization_demo.zb
```

## Example Programs & Expected VM Outputs

| File | Description | Expected Output |
|---|---|---|
| `examples/hello.zb` | Arithmetic & `DIKHAO` | `150` |
| `examples/01_basic.zb` | All data types, arithmetic & comparisons | `ZUBAAN Basic Demo`, `22`, `2.4`, `TRUE`, `A` |
| `examples/02_control_flow.zb` | `JABTAK`, nested `AGAR`/`WARNA`, `CHUNO`/`HALAT`/`BAQI` | `10`, `200`, `30`, `400` |
| `examples/03_functions.zb` | Multiple `KAAM` functions & recursive `factorial(5)` | `10`, `120` |
| `examples/04_integrated_grading.zb` | Grading calculator combining functions, loops, conditionals & `CHUNO` | `1`, `74`, `B`, `2`, `87`, `A`, `3`, `97`, `A` |
| `examples/05_optimization_demo.zb` | Optimization showcase (23 -> 17 TAC, 26.09% static reduction) | `10` |

## Running Tests

```bash
python -m unittest discover -s tests -v
python test_optimization.py
```

## Known Limitations

- Reserved keywords `ROKO`, `JARI`, `HAR`, `DO`, `PARHO`, and `++`/`--` are tokenized by the lexer but not implemented in the parser/VM.
- `AGAR`, `JABTAK`, and `CHUNO` blocks share their enclosing function/global `SymbolTable` (only `KAAM` functions create separate local scopes).
- Optimization passes are basic-block-local (resetting at `LABEL`/`GOTO`/`IF_FALSE`/`CALL`) and `DeadCodeElimination` conservatively retains user-variable assignments.
