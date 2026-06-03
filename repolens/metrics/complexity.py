"""Cyclomatic complexity analysis per file."""

from __future__ import annotations

import ast
import os
from collections import defaultdict


def analyze_complexity(files: list[str]) -> dict:
    """Analyze cyclomatic complexity for Python files.

    Returns a dict with per-file complexity and aggregate stats.
    """
    results: dict[str, int] = {}
    all_complexities: list[int] = []

    for filepath in files:
        if not filepath.endswith(".py"):
            continue
        try:
            with open(filepath, encoding="utf-8", errors="ignore") as f:
                source = f.read()
            tree = ast.parse(source, filename=filepath)
            complexity = _compute_complexity(tree)
            if complexity > 1:
                basename = os.path.basename(filepath)
                results[basename] = complexity
                all_complexities.append(complexity)
        except (SyntaxError, OSError):
            continue

    avg = round(sum(all_complexities) / len(all_complexities), 2) if all_complexities else 0
    max_c = max(all_complexities) if all_complexities else 0

    # Sort by complexity descending
    sorted_files = dict(sorted(results.items(), key=lambda x: -x[1]))

    return {
        "file_complexities": sorted_files,
        "average_complexity": avg,
        "max_complexity": max_c,
        "files_analyzed": len(all_complexities),
        "high_complexity_files": [f for f, c in sorted_files.items() if c > 10],
    }


def _compute_complexity(tree: ast.AST) -> int:
    """Compute cyclomatic complexity of an AST.

    Each decision point adds 1 to the base complexity of 1.
    """
    complexity = 1
    for node in ast.walk(tree):
        if isinstance(node, (ast.If, ast.IfExp)):
            complexity += 1
        elif isinstance(node, ast.For):
            complexity += 1
        elif isinstance(node, ast.While):
            complexity += 1
        elif isinstance(node, ast.ExceptHandler):
            complexity += 1
        elif isinstance(node, (ast.And, ast.Or)):
            complexity += 1
        elif isinstance(node, ast.Assert):
            complexity += 1
        elif isinstance(node, ast.comprehension):
            complexity += 1
    return complexity
