"""Git utilities for cloning repos and listing files."""

from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path

try:
    import git

    HAS_GITPYTHON = True
except ImportError:
    HAS_GITPYTHON = False


# Directories and patterns to always skip
SKIP_DIRS = {
    ".git", "__pycache__", "node_modules", ".venv", "venv", "env",
    ".tox", ".mypy_cache", ".pytest_cache", "dist", "build", ".eggs",
    ".svn", ".hg",
}

SKIP_PATTERNS = {".pyc", ".pyo", ".so", ".o", ".a", ".dll", ".dylib"}


def is_url(repo: str) -> bool:
    """Check if the input is a Git URL."""
    return repo.startswith(("https://", "http://", "git@", "ssh://"))


def clone_repo(url: str) -> str:
    """Clone a Git repository to a temporary directory.

    Returns the path to the cloned repository.
    """
    if HAS_GITPYTHON:
        tmpdir = tempfile.mkdtemp(prefix="repolens_")
        try:
            git.Repo.clone_from(url, tmpdir, depth=1)
            return tmpdir
        except Exception:
            shutil.rmtree(tmpdir, ignore_errors=True)
            raise

    # Fallback to git command
    tmpdir = tempfile.mkdtemp(prefix="repolens_")
    ret = os.system(f'git clone --depth 1 "{url}" "{tmpdir}" 2>/dev/null')
    if ret != 0:
        shutil.rmtree(tmpdir, ignore_errors=True)
        raise RuntimeError(f"Failed to clone {url}. Is git installed?")
    return tmpdir


def get_file_list(repo_path: str) -> list[str]:
    """Get a list of all files in the repository, excluding ignored directories.

    Returns absolute paths to all files.
    """
    files: list[str] = []
    repo = Path(repo_path)

    for root, dirs, filenames in os.walk(repo_path):
        # Filter out skip directories in-place
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]

        for filename in filenames:
            _, ext = os.path.splitext(filename)
            if ext.lower() in SKIP_PATTERNS:
                continue
            filepath = os.path.join(root, filename)
            # Skip symlinks
            if os.path.islink(filepath):
                continue
            files.append(filepath)

    return sorted(files)
