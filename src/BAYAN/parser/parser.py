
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
    ParameterNode,
    FunctionNode,
    ReturnNode,
    FunctionCallNode,
    CaseNode,
    SwitchNode,
)


class ParserError(Exception):
    """Raised when the token sequence violates BAYAN grammar."""
    pass


class Parser:

    # Supported variable types
    DATA_TYPES = {
        "INT",
        "FLOAT",
        "CHAR",
        "STRING",
        "BOOL",
    }

    RETURN_TYPES = DATA_TYPES | {"VOID"}

    # Assignment operators
    ASSIGNMENT_OPERATORS = {
        "=", "+=", "-=", "*=", "/=", "%="
    }

    # Operator precedence
    PRECEDENCE = {
        "OR": 1,
        "AND": 2,

        "==": 3,
        "!=": 3,

        ">": 4,
        "<": 4,
        ">=": 4,
        "<=": 4,

        "+": 5,
        "-": 5,

        "*": 6,
        "/": 6,
        "%": 6,
    }

    def __init__(self, tokens):
        self.tokens = tokens
        self.position = 0

    @property
    def current_token(self):
        return self.tokens[self.position]

    # ==========================================
    # TOKEN MANAGEMENT
    # ==========================================

    def advance(self):

        token = self.current_token

        if token.type != "EOF":
            self.position += 1

        return token

    def consume(self, expected_type, expected_value=None):

        token = self.current_token

        if token.type != expected_type:
            raise ParserError(
                f"Expected {expected_type}, "
                f"but got {token.type} "
                f"at line {token.line}, column {token.column}"
            )

        if (
            expected_value is not None
            and token.value != expected_value
        ):
            raise ParserError(
                f"Expected '{expected_value}', "
                f"but got '{token.value}' "
                f"at line {token.line}, column {token.column}"
            )

        self.advance()

        return token

    def match(self, token_type, value=None):

        token = self.current_token

        if token.type != token_type:
            return False

        if value is not None and token.value != value:
            return False

        return True

    # ==========================================
    # PROGRAM
    # ==========================================

    def parse_program(self):

        print("Parsing started...")

        functions = []

        while self.match("KEYWORD", "KAAM"):
            functions.append(self.parse_function_declaration())

        self.consume("KEYWORD", "SHURU")

        statements = []

        while not self.match("KEYWORD", "KHATAM"):

            if self.match("EOF"):
                token = self.current_token

                raise ParserError(
                    f"Unexpected end of file. "
                    f"Expected KHATAM at "
                    f"line {token.line}, column {token.column}"
                )

            if self.match("KEYWORD", "KAAM"):
                functions.append(self.parse_function_declaration())
                continue

            statements.append(
                self.parse_statement()
            )

        self.consume("KEYWORD", "KHATAM")
        self.consume("EOF")

        print("Parsing successful!")

        return ProgramNode(statements=statements, functions=functions)

    # ==========================================
    # STATEMENT DISPATCHER
    # ==========================================

    def parse_statement(self):

        if self.match("KEYWORD", "DIKHAO"):
            return self.parse_print_statement()

        if self.match("KEYWORD", "RAKHO"):
            return self.parse_variable_declaration()

        if self.match("KEYWORD", "AGAR"):
            return self.parse_if_statement()

        if self.match("KEYWORD", "JABTAK"):
            return self.parse_while_statement()

        if self.match("KEYWORD", "BREAK"):
            return self.parse_break_statement()

        if self.match("KEYWORD", "CHUNO"):
            return self.parse_switch_statement()

        if self.match("KEYWORD", "KAAM"):
            return self.parse_function_declaration()

        if self.match("KEYWORD", "WAPAS"):
            return self.parse_return_statement()

        if self.match("IDENTIFIER"):
            if (
                self.position + 1 < len(self.tokens)
                and self.tokens[self.position + 1].type == "DELIMITER"
                and self.tokens[self.position + 1].value == "("
            ):
                call = self.parse_function_call()
                self.consume("DELIMITER", ";")
                return call
            return self.parse_assignment()

        token = self.current_token

        raise ParserError(
            f"Unexpected token '{token.value}' "
            f"at line {token.line}, column {token.column}. "
            f"Expected a valid statement."
        )

    # ==========================================
    # VARIABLE DECLARATION
    # ==========================================

    def parse_variable_declaration(self):

        self.consume("KEYWORD", "RAKHO")

        type_token = self.consume("KEYWORD")

        if type_token.value not in self.DATA_TYPES:
            raise ParserError(
                f"Invalid variable type '{type_token.value}' "
                f"at line {type_token.line}, "
                f"column {type_token.column}"
            )

        identifier = self.consume("IDENTIFIER")

        initializer = None

        # Optional initialization
        if self.match("OPERATOR", "="):

            self.consume("OPERATOR", "=")

            initializer = self.parse_expression()

        self.consume("DELIMITER", ";")

        return VariableDeclarationNode(
            var_type=type_token.value,
            name=identifier.value,
            initializer=initializer
        )

    # ==========================================
    # VARIABLE ASSIGNMENT
    # ==========================================

    def parse_assignment(self):

        identifier = self.consume("IDENTIFIER")

        operator_token = self.consume("OPERATOR")

        if operator_token.value not in self.ASSIGNMENT_OPERATORS:
            raise ParserError(
                f"Invalid assignment operator "
                f"'{operator_token.value}' "
                f"at line {operator_token.line}, "
                f"column {operator_token.column}"
            )

        expression = self.parse_expression()

        self.consume("DELIMITER", ";")

        return AssignmentNode(
            name=identifier.value,
            operator=operator_token.value,
            expression=expression
        )

    # ==========================================
    # PRINT STATEMENT
    # ==========================================

    def parse_print_statement(self):

        self.consume("KEYWORD", "DIKHAO")

        expression = self.parse_expression()

        self.consume("DELIMITER", ";")

        return PrintNode(expression)

    # ==========================================
    # BLOCK HELPER ({ ... })
    # ==========================================

    def _parse_block(self, context="block"):

        self.consume("DELIMITER", "{")

        statements = []

        while not self.match("DELIMITER", "}"):
            if self.match("EOF"):
                token = self.current_token
                raise ParserError(
                    f"Unexpected end of file inside {context}. "
                    f"Expected '}}' at line {token.line}, column {token.column}"
                )

            statements.append(self.parse_statement())

        self.consume("DELIMITER", "}")

        return statements

    # ==========================================
    # CONDITIONAL (AGAR / WARNA)
    # ==========================================

    def parse_if_statement(self):

        self.consume("KEYWORD", "AGAR")
        self.consume("DELIMITER", "(")

        condition = self.parse_expression()

        self.consume("DELIMITER", ")")

        then_branch = self._parse_block("AGAR block")

        else_branch = None

        if self.match("KEYWORD", "WARNA"):
            self.consume("KEYWORD", "WARNA")
            else_branch = self._parse_block("WARNA block")

        return IfNode(
            condition=condition,
            then_branch=then_branch,
            else_branch=else_branch,
        )

    # ==========================================
    # LOOP (JABTAK)
    # ==========================================

    def parse_while_statement(self):

        self.consume("KEYWORD", "JABTAK")
        self.consume("DELIMITER", "(")

        condition = self.parse_expression()

        self.consume("DELIMITER", ")")

        body = self._parse_block("JABTAK block")

        return WhileNode(
            condition=condition,
            body=body,
        )

    def parse_break_statement(self):

        self.consume("KEYWORD", "BREAK")
        self.consume("DELIMITER", ";")
        return BreakNode()

    # ==========================================
    # SELECTION (CHUNO / HALAT / BAQI)
    # ==========================================

    def parse_switch_statement(self):

        self.consume("KEYWORD", "CHUNO")
        self.consume("DELIMITER", "(")

        expression = self.parse_expression()

        self.consume("DELIMITER", ")")
        self.consume("DELIMITER", "{")

        cases = []
        default_body = None

        while not self.match("DELIMITER", "}"):
            if self.match("EOF"):
                token = self.current_token
                raise ParserError(
                    f"Unexpected end of file inside CHUNO block. "
                    f"Expected '}}' at line {token.line}, column {token.column}"
                )

            if self.match("KEYWORD", "HALAT"):
                if default_body is not None:
                    token = self.current_token
                    raise ParserError(
                        f"HALAT cannot appear after BAQI at "
                        f"line {token.line}, column {token.column}"
                    )

                self.consume("KEYWORD", "HALAT")
                case_value = self.parse_case_literal()
                self.consume("DELIMITER", ":")

                case_body = self._parse_case_body()
                cases.append(CaseNode(value=case_value, body=case_body))

            elif self.match("KEYWORD", "BAQI"):
                if default_body is not None:
                    token = self.current_token
                    raise ParserError(
                        f"Duplicate BAQI clause at "
                        f"line {token.line}, column {token.column}"
                    )

                self.consume("KEYWORD", "BAQI")
                self.consume("DELIMITER", ":")

                default_body = self._parse_case_body()

            else:
                token = self.current_token
                raise ParserError(
                    f"Expected HALAT, BAQI, or '}}' inside CHUNO block, "
                    f"but got '{token.value}' at line {token.line}, column {token.column}"
                )

        self.consume("DELIMITER", "}")

        return SwitchNode(
            expression=expression,
            cases=cases,
            default_body=default_body,
        )

    def _parse_case_body(self):
        body = []
        while (
            not self.match("KEYWORD", "HALAT")
            and not self.match("KEYWORD", "BAQI")
            and not self.match("DELIMITER", "}")
        ):
            if self.match("EOF"):
                token = self.current_token
                raise ParserError(
                    f"Unexpected end of file inside CHUNO case. "
                    f"Expected '}}' at line {token.line}, column {token.column}"
                )
            body.append(self.parse_statement())
        return body

    def parse_case_literal(self):
        token = self.current_token

        if token.type == "OPERATOR" and token.value == "-":
            self.advance()
            num_token = self.current_token
            if num_token.type == "INTEGER_LITERAL":
                self.advance()
                return LiteralNode(value=-int(num_token.value), literal_type="INTEGER")
            if num_token.type == "FLOAT_LITERAL":
                self.advance()
                return LiteralNode(value=-float(num_token.value), literal_type="FLOAT")
            raise ParserError(
                f"Expected numeric literal after '-' in HALAT at "
                f"line {num_token.line}, column {num_token.column}"
            )

        if token.type == "INTEGER_LITERAL":
            self.advance()
            return LiteralNode(value=int(token.value), literal_type="INTEGER")

        if token.type == "FLOAT_LITERAL":
            self.advance()
            return LiteralNode(value=float(token.value), literal_type="FLOAT")

        if token.type == "STRING_LITERAL":
            self.advance()
            return LiteralNode(value=token.value, literal_type="STRING")

        if token.type == "CHAR_LITERAL":
            self.advance()
            return LiteralNode(value=token.value, literal_type="CHAR")

        if token.type == "KEYWORD" and token.value in ("TRUE", "FALSE"):
            self.advance()
            return LiteralNode(value=(token.value == "TRUE"), literal_type="BOOL")

        raise ParserError(
            f"Expected literal value in HALAT, but got '{token.value}' "
            f"at line {token.line}, column {token.column}"
        )

    # ==========================================
    # FUNCTIONS (KAAM / WAPAS)
    # ==========================================

    def parse_function_declaration(self):

        self.consume("KEYWORD", "KAAM")

        return_type_token = self.consume("KEYWORD")

        if return_type_token.value not in self.RETURN_TYPES:
            raise ParserError(
                f"Invalid function return type '{return_type_token.value}' "
                f"at line {return_type_token.line}, "
                f"column {return_type_token.column}"
            )

        name_token = self.consume("IDENTIFIER")

        self.consume("DELIMITER", "(")

        params = []
        if not self.match("DELIMITER", ")"):
            while True:
                param_type_token = self.consume("KEYWORD")
                if param_type_token.value not in self.DATA_TYPES:
                    raise ParserError(
                        f"Invalid parameter type '{param_type_token.value}' "
                        f"at line {param_type_token.line}, "
                        f"column {param_type_token.column}"
                    )

                param_name_token = self.consume("IDENTIFIER")
                params.append(
                    ParameterNode(
                        var_type=param_type_token.value,
                        name=param_name_token.value,
                    )
                )

                if self.match("DELIMITER", ","):
                    self.consume("DELIMITER", ",")
                    continue
                break

        self.consume("DELIMITER", ")")

        body = self._parse_block(f"KAAM '{name_token.value}'")

        return FunctionNode(
            return_type=return_type_token.value,
            name=name_token.value,
            params=params,
            body=body,
        )

    def parse_return_statement(self):

        self.consume("KEYWORD", "WAPAS")

        if self.match("DELIMITER", ";"):
            self.consume("DELIMITER", ";")
            return ReturnNode(expression=None)

        expression = self.parse_expression()
        self.consume("DELIMITER", ";")
        return ReturnNode(expression=expression)

    def parse_function_call(self):

        name_token = self.consume("IDENTIFIER")
        self.consume("DELIMITER", "(")

        arguments = []
        if not self.match("DELIMITER", ")"):
            while True:
                arguments.append(self.parse_expression())
                if self.match("DELIMITER", ","):
                    self.consume("DELIMITER", ",")
                    continue
                break

        self.consume("DELIMITER", ")")

        return FunctionCallNode(
            name=name_token.value,
            arguments=arguments,
        )

    # ==========================================
    # EXPRESSION PARSER
    # ==========================================

    def get_operator(self):

        token = self.current_token

        if token.type in ("OPERATOR", "KEYWORD"):

            if token.value in self.PRECEDENCE:
                return token.value

        return None

    def parse_expression(self, min_precedence=1):

        left = self.parse_unary_expression()

        while True:

            operator = self.get_operator()

            if operator is None:
                break

            precedence = self.PRECEDENCE[operator]

            if precedence < min_precedence:
                break

            self.advance()

            right = self.parse_expression(
                precedence + 1
            )

            left = BinaryExpressionNode(
                left=left,
                operator=operator,
                right=right
            )

        return left

    # ==========================================
    # UNARY EXPRESSIONS
    # ==========================================

    def parse_unary_expression(self):

        token = self.current_token

        if (
            token.type == "OPERATOR"
            and token.value == "-"
        ) or (
            token.type == "KEYWORD"
            and token.value == "NOT"
        ):

            operator = token.value

            self.advance()

            operand = self.parse_unary_expression()

            return UnaryExpressionNode(
                operator=operator,
                operand=operand
            )

        return self.parse_primary_expression()

    # ==========================================
    # PRIMARY EXPRESSIONS
    # ==========================================

    def parse_primary_expression(self):

        token = self.current_token

        # Integer
        if token.type == "INTEGER_LITERAL":

            self.advance()

            return LiteralNode(
                value=int(token.value),
                literal_type="INTEGER"
            )

        # Float
        if token.type == "FLOAT_LITERAL":

            self.advance()

            return LiteralNode(
                value=float(token.value),
                literal_type="FLOAT"
            )

        # String
        if token.type == "STRING_LITERAL":

            self.advance()

            return LiteralNode(
                value=token.value,
                literal_type="STRING"
            )

        # Character
        if token.type == "CHAR_LITERAL":

            self.advance()

            return LiteralNode(
                value=token.value,
                literal_type="CHAR"
            )

        # Boolean
        if (
            token.type == "KEYWORD"
            and token.value in ("TRUE", "FALSE")
        ):

            self.advance()

            return LiteralNode(
                value=(token.value == "TRUE"),
                literal_type="BOOL"
            )

        # Explicit type cast: INT(expr), FLOAT(expr), etc.
        if (
            token.type == "KEYWORD"
            and token.value in self.DATA_TYPES
            and self.position + 1 < len(self.tokens)
            and self.tokens[self.position + 1].type == "DELIMITER"
            and self.tokens[self.position + 1].value == "("
        ):
            target_type = token.value
            self.advance()
            self.consume("DELIMITER", "(")
            expression = self.parse_expression()
            self.consume("DELIMITER", ")")
            return CastNode(
                target_type=target_type,
                expression=expression,
            )

        # Variable reference or function call
        if token.type == "IDENTIFIER":

            if (
                self.position + 1 < len(self.tokens)
                and self.tokens[self.position + 1].type == "DELIMITER"
                and self.tokens[self.position + 1].value == "("
            ):
                return self.parse_function_call()

            self.advance()

            return IdentifierNode(
                name=token.value
            )

        # Parenthesized expression
        if self.match("DELIMITER", "("):

            self.consume("DELIMITER", "(")

            expression = self.parse_expression()

            self.consume("DELIMITER", ")")

            return expression

        raise ParserError(
            f"Expected an expression, "
            f"but got '{token.value}' "
            f"at line {token.line}, column {token.column}"
        )
