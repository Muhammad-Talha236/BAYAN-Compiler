
from dataclasses import dataclass
from typing import Optional, Any


@dataclass
class Symbol:
    name: str
    var_type: str
    initialized: bool = False
    value: Optional[Any] = None


class SymbolTable:

    def __init__(self, parent=None):
        self.symbols = {}
        self.parent = parent

    def declare(self, name, var_type):

        if name in self.symbols:
            raise ValueError(
                f"Variable '{name}' is already declared."
            )

        symbol = Symbol(
            name=name,
            var_type=var_type
        )

        self.symbols[name] = symbol

        return symbol

    def lookup(self, name):

        if name in self.symbols:
            return self.symbols[name]

        if self.parent is not None:
            return self.parent.lookup(name)

        return None

    def update(self, name, initialized=True, value=None):

        symbol = self.lookup(name)

        if symbol is None:
            raise ValueError(
                f"Variable '{name}' is not declared."
            )

        symbol.initialized = initialized
        symbol.value = value

        return symbol

    def exists(self, name):

        return name in self.symbols

    def get_all_symbols(self):

        return self.symbols

    def __repr__(self):

        return repr(self.symbols)
