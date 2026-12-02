
from dataclasses import dataclass, field
from typing import Any, List, Optional


@dataclass
class ProgramNode:
    statements: List[Any] = field(default_factory=list)
    functions: List[Any] = field(default_factory=list)


@dataclass
class VariableDeclarationNode:
    var_type: str
    name: str
    initializer: Any = None


@dataclass
class AssignmentNode:
    name: str
    operator: str
    expression: Any


@dataclass
class PrintNode:
    expression: Any


@dataclass
class LiteralNode:
    value: Any
    literal_type: str


@dataclass
class IdentifierNode:
    name: str


@dataclass
class UnaryExpressionNode:
    operator: str
    operand: Any


@dataclass
class BinaryExpressionNode:
    left: Any
    operator: str
    right: Any


@dataclass
class CastNode:
    target_type: str
    expression: Any


@dataclass
class IfNode:
    condition: Any
    then_branch: List[Any] = field(default_factory=list)
    else_branch: Optional[List[Any]] = None


@dataclass
class WhileNode:
    condition: Any
    body: List[Any] = field(default_factory=list)


@dataclass
class BreakNode:
    pass


@dataclass
class ParameterNode:
    var_type: str
    name: str


@dataclass
class FunctionNode:
    return_type: str
    name: str
    params: List[ParameterNode] = field(default_factory=list)
    body: List[Any] = field(default_factory=list)


@dataclass
class ReturnNode:
    expression: Any = None


@dataclass
class FunctionCallNode:
    name: str
    arguments: List[Any] = field(default_factory=list)


@dataclass
class CaseNode:
    value: Any
    body: List[Any] = field(default_factory=list)


@dataclass
class SwitchNode:
    expression: Any
    cases: List[CaseNode] = field(default_factory=list)
    default_body: Optional[List[Any]] = None
