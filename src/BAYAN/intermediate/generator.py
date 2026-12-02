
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


class IntermediateCodeError(Exception):
    """Raised when intermediate code generation fails."""
    pass


class IntermediateCodeGenerator:

    def __init__(self):

        self.instructions = []
        self.temp_counter = 0
        self.label_counter = 0
        self.loop_end_labels = []
        self.function_scopes = [{}]
        self.nested_function_counter = 0
        self.deferred_functions = []
        self.current_return_type = None

    # ==========================================
    # TEMPORARY VARIABLE & LABEL GENERATION
    # ==========================================

    def new_temp(self):

        self.temp_counter += 1

        return f"t{self.temp_counter}"

    def new_label(self):

        self.label_counter += 1

        return f"L{self.label_counter}"

    # ==========================================
    # GENERATE INTERMEDIATE CODE
    # ==========================================

    def generate(self, program):

        if not isinstance(program, ProgramNode):
            raise IntermediateCodeError(
                "Expected a ProgramNode."
            )

        # Reset generator for each program.
        self.instructions = []
        self.temp_counter = 0
        self.label_counter = 0
        self.loop_end_labels = []
        self.function_scopes = [{fn.name: fn.name for fn in program.functions}]
        self.nested_function_counter = 0
        self.deferred_functions = []
        self.current_return_type = None

        for statement in program.statements:
            self.generate_statement(statement)

        for fn in program.functions:
            self.generate_function(fn, tac_name=fn.name)

        while self.deferred_functions:
            fn, tac_name, scope_snapshot = self.deferred_functions.pop(0)
            prev_scopes = self.function_scopes
            self.function_scopes = scope_snapshot
            try:
                self.generate_function(fn, tac_name=tac_name)
            finally:
                self.function_scopes = prev_scopes

        return self.instructions

    # ==========================================
    # STATEMENT GENERATION
    # ==========================================

    def generate_statement(self, statement):

        if isinstance(statement, VariableDeclarationNode):
            self.generate_declaration(statement)

        elif isinstance(statement, AssignmentNode):
            self.generate_assignment(statement)

        elif isinstance(statement, PrintNode):
            self.generate_print(statement)

        elif isinstance(statement, IfNode):
            self.generate_if(statement)

        elif isinstance(statement, WhileNode):
            self.generate_while(statement)

        elif isinstance(statement, BreakNode):
            self.generate_break(statement)

        elif isinstance(statement, SwitchNode):
            self.generate_switch(statement)

        elif isinstance(statement, ReturnNode):
            self.generate_return(statement)

        elif isinstance(statement, FunctionNode):
            self.register_nested_function(statement)

        elif isinstance(statement, FunctionCallNode):
            self.generate_call_statement(statement)

        else:
            raise IntermediateCodeError(
                f"Unsupported AST statement: "
                f"{type(statement).__name__}"
            )

    # ==========================================
    # VARIABLE DECLARATION
    # ==========================================

    def generate_declaration(self, node):

        self.instructions.append(
            f"DECLARE {node.var_type} {node.name}"
        )

        if node.initializer is not None:

            value = self.generate_expression(
                node.initializer
            )

            self.instructions.append(
                f"{node.name} = {value}"
            )

    # ==========================================
    # ASSIGNMENT
    # ==========================================

    def generate_assignment(self, node):

        # Simple assignment
        if node.operator == "=":

            value = self.generate_expression(
                node.expression
            )

            self.instructions.append(
                f"{node.name} = {value}"
            )

            return

        # Compound assignment
        compound_operators = {
            "+=": "+",
            "-=": "-",
            "*=": "*",
            "/=": "/",
            "%=": "%",
        }

        if node.operator in compound_operators:

            right_value = self.generate_expression(
                node.expression
            )

            operator = compound_operators[
                node.operator
            ]

            temp = self.new_temp()

            self.instructions.append(
                f"{temp} = {node.name} "
                f"{operator} {right_value}"
            )

            self.instructions.append(
                f"{node.name} = {temp}"
            )

            return

        raise IntermediateCodeError(
            f"Unsupported assignment operator "
            f"'{node.operator}'."
        )

    # ==========================================
    # PRINT STATEMENT
    # ==========================================

    def generate_print(self, node):

        value = self.generate_expression(
            node.expression
        )

        self.instructions.append(
            f"PRINT {value}"
        )

    # ==========================================
    # CONDITIONAL STATEMENT (AGAR / WARNA)
    # ==========================================

    def generate_if(self, node):

        condition = self.generate_expression(
            node.condition
        )

        if node.else_branch is None:
            end_label = self.new_label()

            self.instructions.append(
                f"IF_FALSE {condition} GOTO {end_label}"
            )

            for statement in node.then_branch:
                self.generate_statement(statement)

            self.instructions.append(
                f"LABEL {end_label}"
            )
            return

        else_label = self.new_label()
        end_label = self.new_label()

        self.instructions.append(
            f"IF_FALSE {condition} GOTO {else_label}"
        )

        for statement in node.then_branch:
            self.generate_statement(statement)

        self.instructions.append(
            f"GOTO {end_label}"
        )
        self.instructions.append(
            f"LABEL {else_label}"
        )

        for statement in node.else_branch:
            self.generate_statement(statement)

        self.instructions.append(
            f"LABEL {end_label}"
        )

    # ==========================================
    # LOOP STATEMENT (JABTAK)
    # ==========================================

    def generate_while(self, node):

        start_label = self.new_label()
        end_label = self.new_label()

        self.instructions.append(
            f"LABEL {start_label}"
        )

        condition = self.generate_expression(
            node.condition
        )

        self.instructions.append(
            f"IF_FALSE {condition} GOTO {end_label}"
        )

        self.loop_end_labels.append(end_label)
        try:
            for statement in node.body:
                self.generate_statement(statement)
        finally:
            self.loop_end_labels.pop()

        self.instructions.append(
            f"GOTO {start_label}"
        )
        self.instructions.append(
            f"LABEL {end_label}"
        )

    def generate_break(self, node):

        if not self.loop_end_labels:
            raise IntermediateCodeError(
                "BREAK statement used outside of a loop."
            )

        self.instructions.append(
            f"GOTO {self.loop_end_labels[-1]}"
        )

    # ==========================================
    # SELECTION STATEMENT (CHUNO / HALAT / BAQI)
    # ==========================================

    def generate_switch(self, node):

        selector = self.generate_expression(node.expression)

        if not node.cases and node.default_body is None:
            return

        end_label = self.new_label()

        for case in node.cases:
            case_val = self.generate_expression(case.value)
            cmp_temp = self.new_temp()
            next_label = self.new_label()

            self.instructions.append(
                f"{cmp_temp} = {selector} == {case_val}"
            )
            self.instructions.append(
                f"IF_FALSE {cmp_temp} GOTO {next_label}"
            )

            for stmt in case.body:
                self.generate_statement(stmt)

            self.instructions.append(f"GOTO {end_label}")
            self.instructions.append(f"LABEL {next_label}")

        if node.default_body is not None:
            for stmt in node.default_body:
                self.generate_statement(stmt)

        self.instructions.append(f"LABEL {end_label}")

    # ==========================================
    # FUNCTIONS (KAAM / WAPAS)
    # ==========================================

    def resolve_function_name(self, name):

        for scope in reversed(self.function_scopes):
            if name in scope:
                return scope[name]
        return name

    def register_nested_function(self, fn):

        self.nested_function_counter += 1
        tac_name = f"__nested_{fn.name}_{self.nested_function_counter}"
        self.function_scopes[-1][fn.name] = tac_name
        scope_snapshot = [dict(scope) for scope in self.function_scopes]
        self.deferred_functions.append((fn, tac_name, scope_snapshot))

    def generate_function(self, fn, tac_name=None):

        fn_label = tac_name or fn.name
        params_str = " ".join(
            f"{param.name}:{param.var_type}"
            for param in fn.params
        )
        header = f"FUNC {fn_label} {params_str}".strip()
        self.instructions.append(header)

        prev_return_type = self.current_return_type
        self.current_return_type = fn.return_type
        self.function_scopes.append({})
        try:
            for statement in fn.body:
                self.generate_statement(statement)
        finally:
            self.function_scopes.pop()
            self.current_return_type = prev_return_type

        self.instructions.append(f"END_FUNC {fn_label}")

    def generate_return(self, node):

        if node.expression is None:
            self.instructions.append("RETURN")
            return

        value = self.generate_expression(node.expression)
        if self.current_return_type in ("INT", "FLOAT"):
            temp = self.new_temp()
            self.instructions.append(
                f"{temp} = {self.current_return_type}({value})"
            )
            value = temp
        self.instructions.append(f"RETURN {value}")

    def generate_call_statement(self, node):

        arg_values = [
            self.generate_expression(arg)
            for arg in node.arguments
        ]
        for val in arg_values:
            self.instructions.append(f"PARAM {val}")

        target_name = self.resolve_function_name(node.name)
        self.instructions.append(
            f"CALL {target_name} {len(arg_values)}"
        )

    # ==========================================
    # EXPRESSION GENERATION
    # ==========================================

    def generate_expression(self, expression):

        # Literal
        if isinstance(expression, LiteralNode):

            return self.format_literal(expression)

        # Identifier
        if isinstance(expression, IdentifierNode):

            return expression.name

        # Unary expression
        if isinstance(expression, UnaryExpressionNode):

            operand = self.generate_expression(
                expression.operand
            )

            temp = self.new_temp()

            operator = expression.operator

            self.instructions.append(
                f"{temp} = {operator} {operand}"
            )

            return temp

        # Binary expression
        if isinstance(expression, BinaryExpressionNode):

            left = self.generate_expression(
                expression.left
            )

            right = self.generate_expression(
                expression.right
            )

            temp = self.new_temp()

            self.instructions.append(
                f"{temp} = {left} "
                f"{expression.operator} {right}"
            )

            return temp

        # Explicit type cast
        if isinstance(expression, CastNode):

            value = self.generate_expression(expression.expression)
            temp = self.new_temp()
            self.instructions.append(
                f"{temp} = {expression.target_type}({value})"
            )
            return temp

        # Function call expression
        if isinstance(expression, FunctionCallNode):

            arg_values = [
                self.generate_expression(arg)
                for arg in expression.arguments
            ]
            for val in arg_values:
                self.instructions.append(f"PARAM {val}")

            temp = self.new_temp()
            target_name = self.resolve_function_name(expression.name)
            self.instructions.append(
                f"{temp} = CALL {target_name} {len(arg_values)}"
            )
            return temp

        raise IntermediateCodeError(
            f"Unsupported expression node: "
            f"{type(expression).__name__}"
        )

    # ==========================================
    # LITERAL FORMATTING
    # ==========================================

    def format_literal(self, node):

        value = node.value
        literal_type = node.literal_type

        if literal_type == "STRING":

            escaped = (
                str(value)
                .replace("\\", "\\\\")
                .replace('"', '\\"')
                .replace("\n", "\\n")
                .replace("\t", "\\t")
                .replace("\r", "\\r")
            )

            return f'"{escaped}"'

        if literal_type == "CHAR":

            escaped = (
                str(value)
                .replace("\\", "\\\\")
                .replace("'", "\\'")
                .replace("\n", "\\n")
                .replace("\t", "\\t")
                .replace("\r", "\\r")
            )

            return f"'{escaped}'"

        if literal_type == "BOOL":

            return "TRUE" if value else "FALSE"

        return str(value)
