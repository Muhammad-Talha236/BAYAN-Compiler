
from .tokens import Token


# BAYAN reserved keywords
KEYWORDS = {
    "SHURU",
    "KHATAM",
    "RAKHO",
    "AGAR",
    "WARNA",
    "CHUNO",
    "HALAT",
    "BAQI",
    "JABTAK",
    "HAR",
    "DO",
    "KAAM",
    "WAPAS",
    "PARHO",
    "DIKHAO",
    "ROKO",
    "BREAK",
    "JARI",

    # Data types
    "INT",
    "FLOAT",
    "CHAR",
    "STRING",
    "BOOL",
    "VOID",

    # Boolean values and logical operators
    "TRUE",
    "FALSE",
    "AND",
    "OR",
    "NOT",
}


# Longest operators must be checked first.
OPERATORS = [
    "+=", "-=", "*=", "/=", "%=",
    "==", "!=", ">=", "<=",
    "++", "--",
    "+", "-", "*", "/", "%",
    "=", ">", "<",
]


DELIMITERS = {
    ";", "{", "}", "(", ")",
    "[", "]", ",", ":"
}


class LexicalError(Exception):
    pass


class Lexer:

    def __init__(self, source_code):
        self.source = source_code

        self.position = 0
        self.line = 1
        self.column = 1

        self.tokens = []

    def current_char(self):
        if self.position >= len(self.source):
            return None

        return self.source[self.position]

    def peek(self, offset=1):
        index = self.position + offset

        if index >= len(self.source):
            return None

        return self.source[index]

    def advance(self):
        char = self.current_char()

        if char is None:
            return None

        self.position += 1

        if char == "\n":
            self.line += 1
            self.column = 1
        else:
            self.column += 1

        return char

    def add_token(self, token_type, value, line, column):
        self.tokens.append(
            Token(token_type, value, line, column)
        )

    def skip_whitespace(self):
        while (
            self.current_char() is not None
            and self.current_char().isspace()
        ):
            self.advance()

    def skip_line_comment(self):
        while (
            self.current_char() is not None
            and self.current_char() != "\n"
        ):
            self.advance()

    def skip_block_comment(self):
        start_line = self.line
        start_column = self.column

        self.advance()  # /
        self.advance()  # *

        while self.current_char() is not None:

            if (
                self.current_char() == "*"
                and self.peek() == "/"
            ):
                self.advance()
                self.advance()
                return

            self.advance()

        raise LexicalError(
            f"Unterminated block comment at "
            f"line {start_line}, column {start_column}"
        )

    def read_identifier(self):
        start = self.position
        line = self.line
        column = self.column

        while (
            self.current_char() is not None
            and (
                self.current_char().isalnum()
                or self.current_char() == "_"
            )
        ):
            self.advance()

        value = self.source[start:self.position]

        if value in KEYWORDS:
            token_type = "KEYWORD"
        else:
            token_type = "IDENTIFIER"

        self.add_token(token_type, value, line, column)

    def read_number(self):
        start = self.position
        line = self.line
        column = self.column

        while (
            self.current_char() is not None
            and self.current_char().isdigit()
        ):
            self.advance()

        token_type = "INTEGER_LITERAL"

        if (
            self.current_char() == "."
            and self.peek() is not None
            and self.peek().isdigit()
        ):
            token_type = "FLOAT_LITERAL"

            self.advance()

            while (
                self.current_char() is not None
                and self.current_char().isdigit()
            ):
                self.advance()

        value = self.source[start:self.position]

        self.add_token(token_type, value, line, column)

    def read_string(self, quote):
        start_line = self.line
        start_column = self.column

        self.advance()  # Opening quote

        value = []

        while self.current_char() is not None:

            char = self.current_char()

            if char == quote:
                self.advance()

                token_type = (
                    "STRING_LITERAL"
                    if quote == '"'
                    else "CHAR_LITERAL"
                )

                if quote == "'" and len(value) != 1:
                    raise LexicalError(
                        f"Character literal must contain "
                        f"exactly one character at "
                        f"line {start_line}, "
                        f"column {start_column}"
                    )

                self.add_token(
                    token_type,
                    "".join(value),
                    start_line,
                    start_column
                )
                return

            if char == "\n":
                raise LexicalError(
                    f"Unterminated string at "
                    f"line {start_line}, column {start_column}"
                )

            if char == "\\":
                self.advance()

                escaped = self.current_char()

                if escaped is None:
                    break

                escape_map = {
                    "n": "\n",
                    "t": "\t",
                    "r": "\r",
                    "\\": "\\",
                    '"': '"',
                    "'": "'",
                }

                if escaped not in escape_map:
                    raise LexicalError(
                        f"Invalid escape sequence "
                        f"at line {self.line}, "
                        f"column {self.column}"
                    )

                value.append(escape_map[escaped])
                self.advance()

            else:
                value.append(char)
                self.advance()

        raise LexicalError(
            f"Unterminated literal at "
            f"line {start_line}, column {start_column}"
        )

    def read_operator(self):
        line = self.line
        column = self.column

        for operator in OPERATORS:

            if self.source.startswith(
                operator, self.position
            ):
                for _ in operator:
                    self.advance()

                self.add_token(
                    "OPERATOR",
                    operator,
                    line,
                    column
                )
                return True

        return False

    def tokenize(self):

        while self.current_char() is not None:

            char = self.current_char()

            if char.isspace():
                self.skip_whitespace()
                continue

            # Single-line comments
            if char == "/" and self.peek() == "/":
                self.skip_line_comment()
                continue

            # Multi-line comments
            if char == "/" and self.peek() == "*":
                self.skip_block_comment()
                continue

            if char.isalpha() or char == "_":
                self.read_identifier()
                continue

            if char.isdigit():
                self.read_number()
                continue

            if char in ('"', "'"):
                self.read_string(char)
                continue

            if char in DELIMITERS:
                line = self.line
                column = self.column

                self.advance()

                self.add_token(
                    "DELIMITER",
                    char,
                    line,
                    column
                )
                continue

            if self.read_operator():
                continue

            raise LexicalError(
                f"Unexpected character {char!r} "
                f"at line {self.line}, "
                f"column {self.column}"
            )

        self.add_token(
            "EOF",
            "$",
            self.line,
            self.column
        )

        return self.tokens
