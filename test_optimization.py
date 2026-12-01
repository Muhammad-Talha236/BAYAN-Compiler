import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from BAYAN.optimization import (
    ConstantFolding,
    ConstantPropagation,
    CopyPropagation,
    CommonSubexpressionElimination,
    DeadCodeElimination,
    Optimizer,
)


def show(title, original, result):
    print(f"\n========== {title} ==========\n")
    for line in result:
        print(line)


def main():
    # 1. Constant Folding
    folding_input = [
        "DECLARE INT a",
        "a = 10",
        "t1 = 10 + 20",
        "t2 = 5 * 4",
        "t3 = t1 + 10",
        "t4 = 100 - 25",
        "PRINT t1",
    ]
    show("CONSTANT FOLDING", folding_input,
         ConstantFolding().optimize(folding_input))

    # 2. Constant Propagation
    propagation_input = [
        "DECLARE INT a",
        "a = 10",
        "t1 = a + 5",
        "PRINT t1",
    ]
    show("CONSTANT PROPAGATION", propagation_input,
         ConstantPropagation().optimize(propagation_input))

    # 3. Copy Propagation
    copy_input = [
        "DECLARE INT a",
        "DECLARE INT b",
        "a = b",
        "t1 = a + 5",
        "PRINT t1",
    ]
    show("COPY PROPAGATION", copy_input,
         CopyPropagation().optimize(copy_input))

    # 4. Common Subexpression Elimination
    cse_input = [
        "DECLARE INT a",
        "DECLARE INT b",
        "t1 = a + b",
        "t2 = a + b",
        "t3 = t1 * 2",
        "PRINT t2",
    ]
    show("COMMON SUBEXPRESSION ELIMINATION", cse_input,
         CommonSubexpressionElimination().optimize(cse_input))

    # 5. Dead Code Elimination
    dead_input = [
        "DECLARE INT a",
        "t1 = 10 + 20",
        "t2 = 5 * 4",
        "a = 7",
        "PRINT a",
    ]
    show("DEAD CODE ELIMINATION", dead_input,
         DeadCodeElimination().optimize(dead_input))

    # 6. Full pipeline
    pipeline_input = [
        "DECLARE INT a",
        "DECLARE INT b",
        "a = 10",
        "b = 20",
        "t1 = a + b",
        "t2 = a + b",
        "t3 = t2 * 2",
        "PRINT t3",
    ]
    show("ORIGINAL IR", pipeline_input, pipeline_input)
    show("FULL OPTIMIZATION PIPELINE", pipeline_input,
         Optimizer().optimize(pipeline_input))


if __name__ == "__main__":
    main()
