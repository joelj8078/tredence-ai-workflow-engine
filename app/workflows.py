
"""
Sample workflow implementation.

We implement the "Code Review Mini-Agent" workflow described in the assignment:

1. Extract functions
2. Check complexity
3. Detect basic issues
4. Suggest improvements
5. Loop until "quality_score >= threshold"

All logic is simple and rule-based – no ML.
"""

from __future__ import annotations

import ast
from typing import Dict, Any, List

from .registry import tool_registry
from .engine import WorkflowEngine


# ---------------- Tools (nodes) ----------------

def extract_functions(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extract function names from Python source code.

    Input:
        state["code"]: str

    Output:
        {
            "functions": List[str],
            "num_functions": int
        }
    """
    code = state.get("code", "")
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return {
            "functions": [],
            "num_functions": 0,
        }

    functions: List[str] = [
        node.name for node in tree.body if isinstance(node, ast.FunctionDef)
    ]
    return {
        "functions": functions,
        "num_functions": len(functions),
    }


def check_complexity(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Very naive complexity heuristic:

    complexity_score = num_functions * average_lines_per_function
    """
    code = state.get("code", "")
    num_functions = state.get("num_functions", 0)

    lines = code.splitlines()
    total_lines = len(lines) or 1

    avg_lines_per_fn = total_lines / max(1, num_functions or 1)
    complexity_score = int(num_functions * avg_lines_per_fn)

    return {
        "total_lines": total_lines,
        "complexity_score": complexity_score,
    }


def detect_issues(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Simple "issue" detector based on complexity, but account for simulated fixes.
    """
    complexity_score = state.get("complexity_score", 0)
    raw_issues = max(0, complexity_score // 5)

    # subtract simulated fixes (persisted in state)
    fixed = int(state.get("fixed_issues", 0))
    issues = max(0, raw_issues - fixed)
    return {"issues": issues}


def suggest_improvements(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Generate simple human-readable suggestions based on the current state.
    """
    suggestions: List[str] = []

    num_functions = state.get("num_functions", 0)
    issues = state.get("issues", 0)
    complexity_score = state.get("complexity_score", 0)

    if num_functions == 0:
        suggestions.append("Consider splitting your code into smaller functions.")
    if complexity_score > 50:
        suggestions.append("Overall complexity is high. Try breaking large functions into smaller ones.")
    if issues > 0:
        suggestions.append("Address the reported issues to improve code quality.")
    if not suggestions:
        suggestions.append("Code looks simple and easy to understand.")

    return {"suggestions": suggestions}


def evaluate_quality(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Decide whether to stop or loop. If not good enough, simulate a fix by
    incrementing `fixed_issues` in the state (so detect_issues will see it).
    """
    issues = int(state.get("issues", 0))
    num_functions = int(state.get("num_functions", 0))
    threshold = float(state.get("threshold", 0.8))
    iteration = int(state.get("iteration", 0))

    denom = max(1, num_functions * 2)
    quality_score = max(0.0, 1.0 - (issues / denom if denom else 0.0))

    iteration += 1

    result: Dict[str, Any] = {
        "quality_score": quality_score,
        "iteration": iteration,
    }

    # If good enough or max iterations reached, stop
    if quality_score >= threshold or iteration >= 10:
        return result

    # Simulate a single fix across runs by incrementing fixed_issues
    fixed_before = int(state.get("fixed_issues", 0))
    result["fixed_issues"] = fixed_before + 1
    result["next_node"] = "detect_issues"
    return result


# ---------------- Registration helpers ----------------

def register_code_review_tools() -> None:
    """Register all tools for the code review workflow in the global registry."""
    tool_registry.register("extract_functions", extract_functions)
    tool_registry.register("check_complexity", check_complexity)
    tool_registry.register("detect_issues", detect_issues)
    tool_registry.register("suggest_improvements", suggest_improvements)
    tool_registry.register("evaluate_quality", evaluate_quality)


def register_code_review_graph(engine: WorkflowEngine) -> None:
    """
    Create a sample graph for the Code Review Mini-Agent.

    Nodes:
        extract_functions -> check_complexity -> detect_issues
        -> suggest_improvements -> evaluate_quality
        -> (optionally back to detect_issues via branching)
    """
    nodes = {
        "extract_functions": "extract_functions",
        "check_complexity": "check_complexity",
        "detect_issues": "detect_issues",
        "suggest_improvements": "suggest_improvements",
        "evaluate_quality": "evaluate_quality",
    }

    edges = {
        "extract_functions": "check_complexity",
        "check_complexity": "detect_issues",
        "detect_issues": "suggest_improvements",
        "suggest_improvements": "evaluate_quality",
        "evaluate_quality": None,  # end
    }

    engine.create_graph(
        graph_id="code_review",
        nodes=nodes,
        edges=edges,
        start_node="extract_functions",
    )
