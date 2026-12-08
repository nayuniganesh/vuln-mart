"""DS-018: Isolated Code Injection demonstration fixture (Dynamic Calculation Module)."""

import ast
import operator

# Hard safety guard: prevents arbitrary Python code execution via eval/exec at runtime.
_SIMULATE_ONLY = True

_ALLOWED_BINOPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}

_ALLOWED_UNARYOPS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def _safe_ast_math(node: ast.AST) -> float:
    """Evaluate strictly numeric arithmetic AST nodes without calling eval()."""
    if isinstance(node, ast.Expression):
        return _safe_ast_math(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return float(node.value)
    if isinstance(node, ast.BinOp) and type(node.op) in _ALLOWED_BINOPS:
        left = _safe_ast_math(node.left)
        right = _safe_ast_math(node.right)
        return float(_ALLOWED_BINOPS[type(node.op)](left, right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _ALLOWED_UNARYOPS:
        return float(_ALLOWED_UNARYOPS[type(node.op)](_safe_ast_math(node.operand)))
    raise ValueError("Only numeric arithmetic expressions (+, -, *, /) are permitted in simulation.")


def unsafe_discount_calculator(expression: str) -> dict:
    """
    DS-018: Intentional educational Code Injection fixture (Dynamic Calculation Module).
    Includes an identifiable `eval()` sink for SAST tools while executing only a safe,
    non-code AST arithmetic evaluator at runtime.
    """
    # DS-018: Dynamic expression string built from user-supplied input
    dynamic_code = f"({expression})"

    if not _SIMULATE_ONLY:
        # Unreachable SAST-identifiable dynamic evaluation sink; never executed at runtime
        value = eval(dynamic_code)  # noqa: S307
        return {"ds_id": "DS-018", "executed_eval": True, "result": value}

    try:
        parsed = ast.parse(expression, mode="eval")
        value = round(_safe_ast_math(parsed), 2)
        return {
            "ds_id": "DS-018",
            "executed_eval": False,
            "simulated": True,
            "expression": expression,
            "result": value,
            "blocked_code_injection": False,
            "error": None,
        }
    except (SyntaxError, ValueError, ZeroDivisionError) as exc:
        return {
            "ds_id": "DS-018",
            "executed_eval": False,
            "simulated": True,
            "expression": expression,
            "result": None,
            "blocked_code_injection": True,
            "error": f"Simulated safety guard rejected expression: {exc}",
        }
