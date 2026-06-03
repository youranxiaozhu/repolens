"""Project structure analysis."""

from __future__ import annotations

import os
from pathlib import Path


# Expected files/directories for well-structured projects
EXPECTED_ITEMS = {
    "readme": {"README.md", "README.rst", "README.txt", "README"},
    "license": {"LICENSE", "LICENSE.md", "LICENSE.txt", "LICENCE", "COPYING"},
    "gitignore": {".gitignore"},
    "tests": {"tests", "test", "spec", "__tests__"},
    "ci": {".github", ".gitlab-ci.yml", ".circleci", "Jenkinsfile", ".travis.yml"},
    "docs": {"docs", "doc", "documentation"},
    "config": {
        "pyproject.toml", "setup.py", "setup.cfg", "Makefile",
        "package.json", "Cargo.toml", "go.mod", "CMakeLists.txt",
        "pom.xml", "build.gradle",
    },
    "env": {".env.example", ".env.sample", ".env.template"},
    "docker": {"Dockerfile", "docker-compose.yml", "docker-compose.yaml"},
}

# Directories to ignore
IGNORE_DIRS = {
    ".git", "__pycache__", "node_modules", ".venv", "venv",
    "env", ".tox", ".mypy_cache", ".pytest_cache", "dist",
    "build", ".eggs", "*.egg-info",
}


def analyze_structure(repo_path: str, files: list[str]) -> dict:
    """Analyze the project structure for best practices.

    Checks for presence of key files and directory organization.
    """
    present_items: dict[str, bool] = {}
    missing_items: list[str] = []

    for category, candidates in EXPECTED_ITEMS.items():
        found = False
        for candidate in candidates:
            path = os.path.join(repo_path, candidate)
            if os.path.exists(path):
                found = True
                break
        present_items[category] = found
        if not found:
            missing_items.append(category)

    # Check directory depth
    max_depth = 0
    for filepath in files:
        rel = os.path.relpath(filepath, repo_path)
        depth = rel.count(os.sep)
        max_depth = max(max_depth, depth)

    # Check for large directories
    dir_counts: dict[str, int] = {}
    for filepath in files:
        rel = os.path.relpath(filepath, repo_path)
        parts = Path(rel).parts
        if parts:
            top_dir = parts[0]
            dir_counts[top_dir] = dir_counts.get(top_dir, 0) + 1

    large_dirs = {d: c for d, c in dir_counts.items() if c > 100}

    # Compute structure score
    score = 100
    for category, present in present_items.items():
        if not present:
            weight = {"readme": 15, "license": 10, "gitignore": 10, "tests": 15, "ci": 10, "docs": 5, "config": 15, "env": 5, "docker": 5}
            score -= weight.get(category, 5)

    # Penalize very deep structures
    if max_depth > 8:
        score -= 10
    elif max_depth > 6:
        score -= 5

    score = max(0, min(100, score))

    return {
        "present_items": present_items,
        "missing_items": missing_items,
        "max_directory_depth": max_depth,
        "large_directories": large_dirs,
        "total_directories": len(dir_counts),
        "score": score,
    }
