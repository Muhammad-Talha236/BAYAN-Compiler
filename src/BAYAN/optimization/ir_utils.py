"""Shared helpers for BAYAN's current three-address-code format."""

import ast
import re

_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_DECLARATION = re.compile(r"^DECLARE\s+([A-Za-z_][A-Za-z0-9_]*)\s+([A-Za-z_][A-Za-z0-9_]*)$")
_LABEL = re.compile(r"^LABEL\s+([A-Za-z_][A-Za-z0-9_]*)$")
_GOTO = re.compile(r"^GOTO\s+([A-Za-z_][A-Za-z0-9_]*)$")
_IF_FALSE_GOTO = re.compile(r"^IF_FALSE\s+(.+?)\s+GOTO\s+([A-Za-z_][A-Za-z0-9_]*)$")
_FUNC = re.compile(r"^FUNC\s+([A-Za-z_][A-Za-z0-9_]*)(?:\s+(.*))?$")
_END_FUNC = re.compile(r"^END_FUNC\s+([A-Za-z_][A-Za-z0-9_]*)$")
_PARAM = re.compile(r"^PARAM\s+(.+)$")
_CALL = re.compile(r"^(?:([A-Za-z_][A-Za-z0-9_]*)\s*=\s*)?CALL\s+([A-Za-z_][A-Za-z0-9_]*)\s+([0-9]+)$")
_RETURN = re.compile(r"^RETURN(?:\s+(.+))?$")
_TOKEN = re.compile(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|[A-Za-z_][A-Za-z0-9_]*')


def parse_declaration(instruction):
    match = _DECLARATION.match(instruction.strip())
    return (match.group(1), match.group(2)) if match else None


def parse_label(instruction):
    match = _LABEL.match(instruction.strip())
    return match.group(1) if match else None


def parse_goto(instruction):
    match = _GOTO.match(instruction.strip())
    return match.group(1) if match else None


def parse_if_false_goto(instruction):
    match = _IF_FALSE_GOTO.match(instruction.strip())
    return (match.group(1).strip(), match.group(2)) if match else None


def is_control_flow(instruction):
    return (
        parse_label(instruction) is not None
        or parse_goto(instruction) is not None
        or parse_if_false_goto(instruction) is not None
        or parse_func(instruction) is not None
        or parse_end_func(instruction) is not None
        or parse_return(instruction) is not None
        or parse_call(instruction) is not None
    )


def parse_func(instruction):
    match = _FUNC.match(instruction.strip())
    if not match:
        return None
    name = match.group(1)
    raw_params = (match.group(2) or "").strip()
    params = []
    if raw_params:
        for item in raw_params.split():
            if ":" not in item:
                return None
            p_name, p_type = item.split(":", 1)
            params.append((p_name, p_type))
    return name, params


def parse_end_func(instruction):
    match = _END_FUNC.match(instruction.strip())
    return match.group(1) if match else None


def parse_param(instruction):
    match = _PARAM.match(instruction.strip())
    return match.group(1).strip() if match else None


def parse_call(instruction):
    match = _CALL.match(instruction.strip())
    if not match:
        return None
    return match.group(1), match.group(2), int(match.group(3))


def parse_return(instruction):
    text = instruction.strip()
    if text == "RETURN":
        return (True, None)
    match = _RETURN.match(text)
    if match and match.group(1) is not None:
        return (True, match.group(1).strip())
    return None


def parse_print(instruction):
    text = instruction.strip()
    if text.startswith("PRINT "):
        return text[6:].strip()
    return None


def parse_assignment(instruction):
    text = instruction.strip()
    if (
        text.startswith("DECLARE ")
        or text.startswith("PRINT ")
        or text.startswith("PARAM ")
        or is_control_flow(text)
        or "=" not in text
    ):
        return None
    left, right = text.split("=", 1)
    target = left.strip()
    if not _IDENTIFIER.match(target):
        return None
    return target, right.strip()


def is_identifier(value):
    value = value.strip()
    if value in ("TRUE", "FALSE"):
        return False
    return bool(_IDENTIFIER.match(value))


def is_literal(value):
    value = value.strip()
    if value in ("TRUE", "FALSE"):
        return True
    try:
        node = ast.parse(value, mode="eval").body
    except SyntaxError:
        return False
    if isinstance(node, ast.Constant):
        return type(node.value) in (int, float, str, bool)
    if isinstance(node, ast.UnaryOp):
        if isinstance(node.op, (ast.UAdd, ast.USub)):
            return (
                isinstance(node.operand, ast.Constant)
                and type(node.operand.value) in (int, float)
            )
    return False


def expression_names(expression):
    """Return variable names used in an expression, excluding boolean literals."""
    try:
        root = ast.parse(expression, mode="eval").body
    except SyntaxError:
        names = set()
        for token in _TOKEN.findall(expression):
            if token.startswith('"') or token.startswith("'"):
                continue
            if token not in ("TRUE", "FALSE", "AND", "OR", "NOT", "INT", "FLOAT"):
                names.add(token)
        return names
    names = set()
    for node in ast.walk(root):
        if isinstance(node, ast.Name) and node.id not in ("TRUE", "FALSE", "INT", "FLOAT"):
            names.add(node.id)
    return names


def substitute_names(expression, replacements):
    """Replace bare identifiers while leaving quoted string/char contents untouched."""
    def replace(match):
        token = match.group(0)
        if token.startswith('"') or token.startswith("'"):
            return token
        if token in ("TRUE", "FALSE"):
            return token
        return replacements.get(token, token)
    return _TOKEN.sub(replace, expression)


def is_temporary(name):
    return bool(re.fullmatch(r"t[0-9]+", name))


def expression_key(expression):
    """Build a structural key for unary/binary expressions used by CSE."""
    try:
        node = ast.parse(expression, mode="eval").body
    except SyntaxError:
        return None

    def key(n):
        if isinstance(n, ast.Name):
            return ("name", n.id)
        if isinstance(n, ast.Constant):
            return ("constant", type(n.value).__name__, repr(n.value))
        if isinstance(n, ast.UnaryOp):
            return ("unary", type(n.op).__name__, key(n.operand))
        if isinstance(n, ast.BinOp):
            left, right = key(n.left), key(n.right)
            op_name = type(n.op).__name__
            if isinstance(n.op, (ast.Add, ast.Mult)) and repr(left) > repr(right):
                left, right = right, left
            return ("binary", op_name, left, right)
        return None

    if not isinstance(node, (ast.UnaryOp, ast.BinOp)):
        return None
    return key(node)
