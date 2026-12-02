
from BAYAN.ast.nodes import (
    ProgramNode,
    VariableDeclarationNode,
    AssignmentNode,
    PrintNode,
    LiteralNode,
    IdentifierNode,
    UnaryExpressionNode,
    BinaryExpressionNode,
    CastNode,
    IfNode,
    WhileNode,
    BreakNode,
    FunctionNode,
    ReturnNode,
    FunctionCallNode,
    SwitchNode,
)

from BAYAN.semantic.symbol_table import SymbolTable


class SemanticError(Exception):
    """Raised when BAYAN code violates semantic rules."""
    pass


class SemanticAnalyzer:

    NUMERIC_TYPES = {"INT", "FLOAT"}

    SUPPORTED_TYPES = {
        "INT",
        "FLOAT",
        "CHAR",
        "STRING",
        "BOOL",
    }

    # AST literal types mapped to BAYAN data types.
    LITERAL_TYPE_MAP = {
        "INTEGER": "INT",
        "INT": "INT",
        "FLOAT": "FLOAT",
        "CHAR": "CHAR",
        "STRING": "STRING",
        "BOOL": "BOOL",
    }

    COMPOUND_OPERATORS = {
        "+=": "+",
        "-=": "-",
        "*=": "*",
        "/=": "/",
        "%=": "%",
    }

    def __init__(self):
        self.symbol_table = SymbolTable()
        self.global_symbol_table = self.symbol_table
        self.functions = {}
        self.function_scopes = [self.functions]
        self.current_return_type = None
        self.loop_depth = 0

    # ==========================================
    # PROGRAM ANALYSIS
    # ==========================================

    def analyze(self, program):

        if not isinstance(program, ProgramNode):
            raise SemanticError(
                "Expected a ProgramNode."
            )

        self.global_symbol_table = self.symbol_table
        self.functions = {}
        self.function_scopes = [self.functions]
        self.current_return_type = None
        self.loop_depth = 0

        # Register all function signatures first (supports recursion & mutual calls).
        for fn in program.functions:
            self.register_function(fn)

        # Analyze main program statements in global scope.
        for statement in program.statements:
            self.analyze_statement(statement)

        # Analyze each function body in its own local scope.
        for fn in program.functions:
            self.analyze_function(fn)

        return self.symbol_table

    def register_function(self, fn):

        current_scope = self.function_scopes[-1]
        if fn.name in current_scope:
            raise SemanticError(
                f"Duplicate function declaration: '{fn.name}' is already declared."
            )

        if fn.return_type not in (self.SUPPORTED_TYPES | {"VOID"}):
            raise SemanticError(
                f"Unsupported return type '{fn.return_type}' in function '{fn.name}'."
            )

        seen_params = set()
        for param in fn.params:
            if param.var_type not in self.SUPPORTED_TYPES:
                raise SemanticError(
                    f"Unsupported parameter type '{param.var_type}' in function '{fn.name}'."
                )
            if param.name in seen_params:
                raise SemanticError(
                    f"Duplicate parameter '{param.name}' in function '{fn.name}'."
                )
            seen_params.add(param.name)

        current_scope[fn.name] = fn

    def lookup_function(self, name):

        for scope in reversed(self.function_scopes):
            if name in scope:
                return scope[name]
        return None

    def analyze_function(self, fn):

        prev_scope = self.symbol_table
        prev_return_type = self.current_return_type
        local_scope = SymbolTable(parent=self.global_symbol_table)
        prev_loop_depth = self.loop_depth
        self.symbol_table = local_scope
        self.current_return_type = fn.return_type
        self.loop_depth = 0
        self.function_scopes.append({})

        try:
            for param in fn.params:
                local_scope.declare(param.name, param.var_type)
                local_scope.update(param.name, initialized=True)

            for statement in fn.body:
                self.analyze_statement(statement)

            if fn.return_type != "VOID" and not self._has_guaranteed_return(fn.body):
                raise SemanticError(
                    f"Function '{fn.name}' with return type {fn.return_type} "
                    f"must return a value on all paths."
                )
        finally:
            self.function_scopes.pop()
            self.symbol_table = prev_scope
            self.current_return_type = prev_return_type
            self.loop_depth = prev_loop_depth

    def _has_guaranteed_return(self, statements):

        for stmt in statements:
            if isinstance(stmt, ReturnNode):
                return True
            if isinstance(stmt, IfNode) and stmt.else_branch is not None:
                if (
                    self._has_guaranteed_return(stmt.then_branch)
                    and self._has_guaranteed_return(stmt.else_branch)
                ):
                    return True
            if isinstance(stmt, SwitchNode) and stmt.default_body is not None:
                if (
                    all(self._has_guaranteed_return(c.body) for c in stmt.cases)
                    and self._has_guaranteed_return(stmt.default_body)
                ):
                    return True
        return False

    # ==========================================
    # STATEMENT DISPATCHER
    # ==========================================

    def analyze_statement(self, statement):

        if isinstance(statement, VariableDeclarationNode):
            self.analyze_declaration(statement)

        elif isinstance(statement, AssignmentNode):
            self.analyze_assignment(statement)

        elif isinstance(statement, PrintNode):
            self.infer_expression_type(
                statement.expression
            )

        elif isinstance(statement, IfNode):
            self.analyze_if(statement)

        elif isinstance(statement, WhileNode):
            self.analyze_while(statement)

        elif isinstance(statement, BreakNode):
            self.analyze_break(statement)

        elif isinstance(statement, SwitchNode):
            self.analyze_switch(statement)

        elif isinstance(statement, ReturnNode):
            self.analyze_return(statement)

        elif isinstance(statement, FunctionNode):
            self.register_function(statement)
            self.analyze_function(statement)

        elif isinstance(statement, FunctionCallNode):
            self.analyze_function_call(statement)

        else:
            raise SemanticError(
                f"Unsupported AST statement: "
                f"{type(statement).__name__}"
            )

    # ==========================================
    # VARIABLE DECLARATION
    # ==========================================

    def analyze_declaration(self, node):

        if node.var_type not in self.SUPPORTED_TYPES:
            raise SemanticError(
                f"Unsupported data type '{node.var_type}'."
            )

        if self.symbol_table.exists(node.name):
            raise SemanticError(
                f"Duplicate declaration: "
                f"Variable '{node.name}' is already declared."
            )

        self.symbol_table.declare(
            node.name,
            node.var_type
        )

        if node.initializer is not None:

            expression_type = self.infer_expression_type(
                node.initializer
            )

            self.check_assignment_compatibility(
                node.var_type,
                expression_type,
                node.name
            )

            self.symbol_table.update(
                node.name,
                initialized=True
            )

    # ==========================================
    # CONDITIONAL ANALYSIS (AGAR / WARNA)
    # ==========================================

    def analyze_if(self, node):

        condition_type = self.infer_expression_type(
            node.condition
        )

        if condition_type != "BOOL":
            raise SemanticError(
                f"Condition in AGAR must evaluate to BOOL, "
                f"but got {condition_type}."
            )

        pre_init = {
            name: sym.initialized
            for name, sym in self.symbol_table.get_all_symbols().items()
        }

        for statement in node.then_branch:
            self.analyze_statement(statement)

        then_init = {
            name: sym.initialized
            for name, sym in self.symbol_table.get_all_symbols().items()
        }

        if node.else_branch is not None:
            # Restore pre-IF initialization state before analyzing WARNA branch.
            for name, was_init in pre_init.items():
                self.symbol_table.lookup(name).initialized = was_init

            for statement in node.else_branch:
                self.analyze_statement(statement)

            else_init = {
                name: sym.initialized
                for name, sym in self.symbol_table.get_all_symbols().items()
            }

            # A pre-existing variable is definitely initialized after AGAR/WARNA
            # only if it was initialized before or in both branches.
            for name, was_init in pre_init.items():
                sym = self.symbol_table.lookup(name)
                sym.initialized = was_init or (
                    then_init.get(name, False) and else_init.get(name, False)
                )
        else:
            # Without WARNA, a branch may be skipped, so restore pre-IF state.
            for name, was_init in pre_init.items():
                self.symbol_table.lookup(name).initialized = was_init

    # ==========================================
    # LOOP ANALYSIS (JABTAK)
    # ==========================================

    def analyze_while(self, node):

        condition_type = self.infer_expression_type(
            node.condition
        )

        if condition_type != "BOOL":
            raise SemanticError(
                f"Condition in JABTAK must evaluate to BOOL, "
                f"but got {condition_type}."
            )

        pre_init = {
            name: sym.initialized
            for name, sym in self.symbol_table.get_all_symbols().items()
        }

        self.loop_depth += 1
        try:
            for statement in node.body:
                self.analyze_statement(statement)
        finally:
            self.loop_depth -= 1

        # A loop may execute 0 times; restore pre-loop initialization state.
        for name, was_init in pre_init.items():
            self.symbol_table.lookup(name).initialized = was_init

    def analyze_break(self, node):

        if self.loop_depth <= 0:
            raise SemanticError(
                "BREAK statement can only be used inside a loop."
            )

    # ==========================================
    # SELECTION ANALYSIS (CHUNO / HALAT / BAQI)
    # ==========================================

    def analyze_switch(self, node):

        expr_type = self.infer_expression_type(node.expression)

        pre_init = {
            name: sym.initialized
            for name, sym in self.symbol_table.get_all_symbols().items()
        }

        seen_cases = set()
        branch_inits = []

        for case in node.cases:
            case_type = self.infer_expression_type(case.value)

            compatible = (
                case_type == expr_type
                or (
                    case_type in self.NUMERIC_TYPES
                    and expr_type in self.NUMERIC_TYPES
                )
            )
            if not compatible:
                raise SemanticError(
                    f"HALAT case type {case_type} is incompatible with "
                    f"CHUNO expression type {expr_type}."
                )

            case_key = (
                ("NUMERIC", float(case.value.value))
                if case_type in self.NUMERIC_TYPES
                else (case_type, case.value.value)
            )
            if case_key in seen_cases:
                raise SemanticError(
                    f"Duplicate HALAT case value {case.value.value!r} in CHUNO."
                )
            seen_cases.add(case_key)

            for name, was_init in pre_init.items():
                self.symbol_table.lookup(name).initialized = was_init

            for stmt in case.body:
                self.analyze_statement(stmt)

            branch_inits.append({
                name: sym.initialized
                for name, sym in self.symbol_table.get_all_symbols().items()
            })

        if node.default_body is not None:
            for name, was_init in pre_init.items():
                self.symbol_table.lookup(name).initialized = was_init

            for stmt in node.default_body:
                self.analyze_statement(stmt)

            branch_inits.append({
                name: sym.initialized
                for name, sym in self.symbol_table.get_all_symbols().items()
            })

            for name, was_init in pre_init.items():
                self.symbol_table.lookup(name).initialized = was_init or all(
                    branch.get(name, False) for branch in branch_inits
                )
        else:
            for name, was_init in pre_init.items():
                self.symbol_table.lookup(name).initialized = was_init

    # ==========================================
    # RETURN & FUNCTION CALL ANALYSIS
    # ==========================================

    def analyze_return(self, node):

        if self.current_return_type is None:
            raise SemanticError(
                "WAPAS statement can only be used inside a KAAM function."
            )

        if self.current_return_type == "VOID":
            if node.expression is not None:
                raise SemanticError(
                    "VOID function cannot return a value."
                )
            return

        if node.expression is None:
            raise SemanticError(
                f"Function expecting {self.current_return_type} must return a value."
            )

        expr_type = self.infer_expression_type(node.expression)
        self.check_assignment_compatibility(
            self.current_return_type,
            expr_type,
            "return value",
        )

    def analyze_function_call(self, node):

        fn = self.lookup_function(node.name)
        if fn is None:
            raise SemanticError(
                f"Undefined function '{node.name}'."
            )

        if len(node.arguments) != len(fn.params):
            raise SemanticError(
                f"Function '{node.name}' expects {len(fn.params)} argument(s), "
                f"but got {len(node.arguments)}."
            )

        for param, arg in zip(fn.params, node.arguments):
            arg_type = self.infer_expression_type(arg)
            self.check_assignment_compatibility(
                param.var_type,
                arg_type,
                param.name,
            )

        return fn.return_type

    # ==========================================
    # ASSIGNMENT ANALYSIS
    # ==========================================

    def analyze_assignment(self, node):

        symbol = self.symbol_table.lookup(node.name)

        if symbol is None:
            raise SemanticError(
                f"Undeclared variable '{node.name}'."
            )

        # Simple assignment
        if node.operator == "=":

            expression_type = self.infer_expression_type(
                node.expression
            )

            self.check_assignment_compatibility(
                symbol.var_type,
                expression_type,
                node.name
            )

            self.symbol_table.update(
                node.name,
                initialized=True
            )

            return

        # Compound assignment
        if node.operator in self.COMPOUND_OPERATORS:

            if not symbol.initialized:
                raise SemanticError(
                    f"Variable '{node.name}' "
                    f"must be initialized before "
                    f"compound assignment."
                )

            right_type = self.infer_expression_type(
                node.expression
            )

            operator = self.COMPOUND_OPERATORS[
                node.operator
            ]

            result_type = self.check_binary_operation(
                symbol.var_type,
                operator,
                right_type
            )

            self.check_assignment_compatibility(
                symbol.var_type,
                result_type,
                node.name
            )

            return

        raise SemanticError(
            f"Unsupported assignment operator "
            f"'{node.operator}'."
        )

    # ==========================================
    # TYPE COMPATIBILITY
    # ==========================================

    def check_assignment_compatibility(
        self,
        target_type,
        source_type,
        variable_name
    ):

        # Numeric types convert implicitly: INT -> FLOAT (widening), FLOAT -> INT (truncation).
        if (
            target_type in self.NUMERIC_TYPES
            and source_type in self.NUMERIC_TYPES
        ):
            return

        if target_type != source_type:
            raise SemanticError(
                f"Type mismatch: Cannot assign "
                f"{source_type} to {target_type} "
                f"variable '{variable_name}'."
            )

    # ==========================================
    # EXPRESSION TYPE INFERENCE
    # ==========================================

    def infer_expression_type(self, expression):

        # Literal
        if isinstance(expression, LiteralNode):

            literal_type = expression.literal_type

            normalized_type = self.LITERAL_TYPE_MAP.get(
                literal_type
            )

            if normalized_type is None:
                raise SemanticError(
                    f"Unknown literal type '{literal_type}'."
                )

            return normalized_type

        # Identifier
        if isinstance(expression, IdentifierNode):

            symbol = self.symbol_table.lookup(
                expression.name
            )

            if symbol is None:
                raise SemanticError(
                    f"Undeclared variable "
                    f"'{expression.name}'."
                )

            if not symbol.initialized:
                raise SemanticError(
                    f"Variable '{expression.name}' "
                    f"may be used before initialization."
                )

            return symbol.var_type

        # Unary expression
        if isinstance(expression, UnaryExpressionNode):

            operand_type = self.infer_expression_type(
                expression.operand
            )

            if expression.operator == "-":

                if operand_type not in self.NUMERIC_TYPES:
                    raise SemanticError(
                        "Unary '-' requires a numeric operand."
                    )

                return operand_type

            if expression.operator == "NOT":

                if operand_type != "BOOL":
                    raise SemanticError(
                        "NOT operator requires a BOOL operand."
                    )

                return "BOOL"

            raise SemanticError(
                f"Unsupported unary operator "
                f"'{expression.operator}'."
            )

        # Binary expression
        if isinstance(expression, BinaryExpressionNode):

            left_type = self.infer_expression_type(
                expression.left
            )

            right_type = self.infer_expression_type(
                expression.right
            )

            return self.check_binary_operation(
                left_type,
                expression.operator,
                right_type
            )

        # Explicit type cast
        if isinstance(expression, CastNode):

            source_type = self.infer_expression_type(
                expression.expression
            )

            if expression.target_type not in self.NUMERIC_TYPES:
                raise SemanticError(
                    f"Unsupported cast target type '{expression.target_type}'. "
                    f"Only INT and FLOAT casts are supported."
                )

            if source_type not in self.NUMERIC_TYPES:
                raise SemanticError(
                    f"Cannot cast {source_type} to {expression.target_type}."
                )

            return expression.target_type

        # Function call expression
        if isinstance(expression, FunctionCallNode):

            return_type = self.analyze_function_call(expression)
            if return_type == "VOID":
                raise SemanticError(
                    f"VOID function '{expression.name}' cannot be used in an expression."
                )
            return return_type

        raise SemanticError(
            f"Unsupported expression node: "
            f"{type(expression).__name__}"
        )

    # ==========================================
    # BINARY OPERATION TYPE CHECKING
    # ==========================================

    def check_binary_operation(
        self,
        left_type,
        operator,
        right_type
    ):

        # Arithmetic operators
        if operator in {"+", "-", "*", "/", "%"}:

            if (
                left_type not in self.NUMERIC_TYPES
                or right_type not in self.NUMERIC_TYPES
            ):
                raise SemanticError(
                    f"Operator '{operator}' requires "
                    f"numeric operands, but received "
                    f"{left_type} and {right_type}."
                )

            if operator == "%":

                if left_type != "INT" or right_type != "INT":
                    raise SemanticError(
                        "Modulo operator '%' requires "
                        "INT operands."
                    )

                return "INT"

            if operator == "/":
                return "FLOAT"

            if (
                left_type == "FLOAT"
                or right_type == "FLOAT"
            ):
                return "FLOAT"

            return "INT"

        # Logical operators
        if operator in {"AND", "OR"}:

            if left_type != "BOOL" or right_type != "BOOL":
                raise SemanticError(
                    f"Logical operator '{operator}' "
                    f"requires BOOL operands."
                )

            return "BOOL"

        # Equality operators
        if operator in {"==", "!="}:

            compatible = (
                left_type == right_type
                or (
                    left_type in self.NUMERIC_TYPES
                    and right_type in self.NUMERIC_TYPES
                )
            )

            if not compatible:
                raise SemanticError(
                    f"Cannot compare {left_type} "
                    f"with {right_type} using '{operator}'."
                )

            return "BOOL"

        # Relational operators
        if operator in {">", "<", ">=", "<="}:

            if (
                left_type not in self.NUMERIC_TYPES
                or right_type not in self.NUMERIC_TYPES
            ):
                raise SemanticError(
                    f"Relational operator '{operator}' "
                    f"requires numeric operands."
                )

            return "BOOL"

        raise SemanticError(
            f"Unsupported binary operator '{operator}'."
        )
