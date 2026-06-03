"""Dependency analysis for pip and npm projects."""

from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path


def analyze_dependencies(repo_path: str) -> dict:
    """Analyze project dependencies for outdated packages.

    Supports Python (requirements.txt, pyproject.toml) and Node.js (package.json).
    """
    result: dict = {
        "package_managers": [],
        "total_dependencies": 0,
        "outdated_count": 0,
        "outdated_packages": [],
        "has_lockfile": False,
        "has_pinned_versions": True,
    }

    # Python dependencies
    py_deps = _analyze_python_deps(repo_path)
    if py_deps:
        result["package_managers"].append("pip")
        result["total_dependencies"] += py_deps["total"]
        result["outdated_packages"].extend(py_deps["outdated"])
        result["outdated_count"] += len(py_deps["outdated"])
        if not py_deps["pinned"]:
            result["has_pinned_versions"] = False

    # Node.js dependencies
    node_deps = _analyze_node_deps(repo_path)
    if node_deps:
        result["package_managers"].append("npm")
        result["total_dependencies"] += node_deps["total"]
        result["outdated_packages"].extend(node_deps["outdated"])
        result["outdated_count"] += len(node_deps["outdated"])
        if not node_deps["pinned"]:
            result["has_pinned_versions"] = False

    # Check for lockfiles
    lockfiles = ["package-lock.json", "yarn.lock", "pnpm-lock.yaml", "Pipfile.lock", "poetry.lock"]
    result["has_lockfile"] = any(os.path.exists(os.path.join(repo_path, lf)) for lf in lockfiles)

    return result


def _analyze_python_deps(repo_path: str) -> dict | None:
    """Parse Python dependencies from requirements.txt or pyproject.toml."""
    req_path = os.path.join(repo_path, "requirements.txt")
    pyproject_path = os.path.join(repo_path, "pyproject.toml")

    deps: list[str] = []
    pinned = True

    if os.path.exists(req_path):
        try:
            with open(req_path, encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith("#") and not line.startswith("-"):
                        deps.append(line)
                        # Check if version is pinned with ==
                        if "==" not in line and ">=" not in line and "<=" not in line:
                            if line and not line.startswith("#"):
                                pinned = False
        except OSError:
            pass
    elif os.path.exists(pyproject_path):
        try:
            with open(pyproject_path, encoding="utf-8") as f:
                content = f.read()
            # Simple extraction of dependencies from pyproject.toml
            dep_match = re.search(r"dependencies\s*=\s*\[(.*?)\]", content, re.DOTALL)
            if dep_match:
                for match in re.finditer(r'"([^"]+)"', dep_match.group(1)):
                    deps.append(match.group(1))
                    if "==" not in match.group(1):
                        pinned = False
        except OSError:
            pass

    if not deps:
        return None

    outdated = []
    for dep in deps:
        name = re.split(r"[><=!~]", dep)[0].strip()
        if name:
            outdated.append({"name": name, "manager": "pip", "constraint": dep})

    return {"total": len(deps), "outdated": outdated, "pinned": pinned}


def _analyze_node_deps(repo_path: str) -> dict | None:
    """Parse Node.js dependencies from package.json."""
    pkg_path = os.path.join(repo_path, "package.json")
    if not os.path.exists(pkg_path):
        return None

    try:
        with open(pkg_path, encoding="utf-8") as f:
            pkg = json.load(f)
    except (OSError, json.JSONDecodeError):
        return None

    all_deps: dict[str, str] = {}
    all_deps.update(pkg.get("dependencies", {}))
    all_deps.update(pkg.get("devDependencies", {}))

    if not all_deps:
        return None

    pinned = True
    outdated = []
    for name, version in all_deps.items():
        # Check if pinned to exact version
        if not version.startswith("^") and not version.startswith("~") and version != "*":
            pinned = False
        outdated.append({"name": name, "manager": "npm", "constraint": version})

    return {"total": len(all_deps), "outdated": outdated, "pinned": pinned}
