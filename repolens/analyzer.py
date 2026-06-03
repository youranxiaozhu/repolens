"""Orchestrates all quality metric analyses."""

from __future__ import annotations

import os
import time
from dataclasses import dataclass, field

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from repolens.git_utils import clone_repo, get_file_list, is_url
from repolens.metrics.complexity import analyze_complexity
from repolens.metrics.dependencies import analyze_dependencies
from repolens.metrics.duplication import analyze_duplication
from repolens.metrics.security import analyze_security
from repolens.metrics.structure import analyze_structure

console = Console()


@dataclass
class AnalysisResults:
    """Container for all analysis results."""

    repo_path: str = ""
    repo_name: str = ""
    total_files: int = 0
    total_lines: int = 0
    languages: dict[str, int] = field(default_factory=dict)
    duration: float = 0.0
    complexity: dict = field(default_factory=dict)
    duplication: dict = field(default_factory=dict)
    security: dict = field(default_factory=dict)
    dependencies: dict = field(default_factory=dict)
    structure: dict = field(default_factory=dict)
    overall_score: int = 0


class Analyzer:
    """Orchestrates all metric analyses on a repository."""

    def __init__(
        self,
        repo: str,
        skip_security: bool = False,
        skip_complexity: bool = False,
        skip_duplication: bool = False,
        skip_dependencies: bool = False,
        skip_structure: bool = False,
    ) -> None:
        self.repo = repo
        self.skip_security = skip_security
        self.skip_complexity = skip_complexity
        self.skip_duplication = skip_duplication
        self.skip_dependencies = skip_dependencies
        self.skip_structure = skip_structure

    def run(self) -> AnalysisResults:
        """Run all enabled analyses and return aggregated results."""
        start = time.time()
        results = AnalysisResults()

        # Resolve repo path
        if is_url(self.repo):
            console.print(f"[cyan]Cloning {self.repo}...[/cyan]")
            results.repo_path = clone_repo(self.repo)
            results.repo_name = self.repo.rstrip("/").split("/")[-1].replace(".git", "")
        else:
            path = os.path.abspath(self.repo)
            if not os.path.isdir(path):
                raise FileNotFoundError(f"Directory not found: {path}")
            results.repo_path = path
            results.repo_name = os.path.basename(path)

        # Get file list
        files = get_file_list(results.repo_path)
        results.total_files = len(files)

        # Count total lines
        total = 0
        for f in files:
            try:
                with open(f, encoding="utf-8", errors="ignore") as fh:
                    total += sum(1 for _ in fh)
            except (OSError, UnicodeDecodeError):
                pass
        results.total_lines = total

        # Detect languages
        results.languages = self._detect_languages(files)

        # Run metrics with progress
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
            transient=True,
        ) as progress:
            if not self.skip_complexity:
                progress.add_task("Analyzing complexity...", total=None)
                results.complexity = analyze_complexity(files)

            if not self.skip_duplication:
                progress.add_task("Detecting duplication...", total=None)
                results.duplication = analyze_duplication(files)

            if not self.skip_security:
                progress.add_task("Scanning security...", total=None)
                results.security = analyze_security(files)

            if not self.skip_dependencies:
                progress.add_task("Checking dependencies...", total=None)
                results.dependencies = analyze_dependencies(results.repo_path)

            if not self.skip_structure:
                progress.add_task("Analyzing structure...", total=None)
                results.structure = analyze_structure(results.repo_path, files)

        # Compute overall score
        results.overall_score = self._compute_score(results)
        results.duration = time.time() - start

        return results

    @staticmethod
    def _detect_languages(files: list[str]) -> dict[str, int]:
        """Count files per language by extension."""
        ext_map = {
            ".py": "Python", ".js": "JavaScript", ".ts": "TypeScript",
            ".jsx": "React JSX", ".tsx": "React TSX", ".java": "Java",
            ".c": "C", ".cpp": "C++", ".h": "C/C++ Header",
            ".cs": "C#", ".go": "Go", ".rs": "Rust", ".rb": "Ruby",
            ".php": "PHP", ".swift": "Swift", ".kt": "Kotlin",
            ".sh": "Shell", ".bash": "Shell", ".zsh": "Shell",
            ".html": "HTML", ".css": "CSS", ".scss": "SCSS",
            ".json": "JSON", ".yaml": "YAML", ".yml": "YAML",
            ".toml": "TOML", ".xml": "XML", ".md": "Markdown",
            ".sql": "SQL", ".r": "R", ".lua": "Lua", ".dart": "Dart",
        }
        langs: dict[str, int] = {}
        for f in files:
            _, ext = os.path.splitext(f)
            lang = ext_map.get(ext.lower())
            if lang:
                langs[lang] = langs.get(lang, 0) + 1
        return dict(sorted(langs.items(), key=lambda x: -x[1]))

    @staticmethod
    def _compute_score(results: AnalysisResults) -> int:
        """Compute an overall quality score (0-100)."""
        scores = []
        weights = []

        # Complexity score
        if results.complexity:
            avg = results.complexity.get("average_complexity", 0)
            score = max(0, 100 - int(avg * 10))
            scores.append(score)
            weights.append(25)

        # Duplication score
        if results.duplication:
            dup_pct = results.duplication.get("duplication_percentage", 0)
            score = max(0, 100 - int(dup_pct * 2))
            scores.append(score)
            weights.append(20)

        # Security score
        if results.security:
            issues = results.security.get("total_issues", 0)
            score = max(0, 100 - issues * 10)
            scores.append(score)
            weights.append(30)

        # Dependencies score
        if results.dependencies:
            outdated = results.dependencies.get("outdated_count", 0)
            score = max(0, 100 - outdated * 5)
            scores.append(score)
            weights.append(15)

        # Structure score
        if results.structure:
            score = results.structure.get("score", 50)
            scores.append(score)
            weights.append(10)

        if not scores:
            return 0

        total_weight = sum(weights)
        weighted = sum(s * w for s, w in zip(scores, weights))
        return round(weighted / total_weight)
