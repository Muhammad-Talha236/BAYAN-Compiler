import sys
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).parent / "src")
)

from BAYAN.optimization.constant_folding import (
    ConstantFolding
)


def main():

    optimizer = ConstantFolding()

    instructions = [
        "DECLARE INT a",
        "a = 10",
        "t1 = 10 + 20",
        "t2 = 5 * 4",
        "t3 = t1 + 10",
        "t4 = 100 - 25",
        "PRINT t1",
    ]

    optimized = optimizer.optimize(instructions)

    print("\n========== ORIGINAL IR ==========\n")

    for instruction in instructions:
        print(instruction)

    print("\n========== OPTIMIZED IR ==========\n")

    for instruction in optimized:
        print(instruction)


if __name__ == "__main__":
    main()
