"""CLI entry point for RepoLens."""

import sys

import click
from rich.console import Console

from repolens.analyzer import Analyzer
from repolens.report import Reporter

console = Console()


@click.command()
@click.argument("repo")
@click.option("--format", "output_format", type=click.Choice(["terminal", "json", "html"]), default="terminal", help="Output format.")
@click.option("--output", "-o", type=click.Path(), default=None, help="Output file path (for json/html).")
@click.option("--skip-security", is_flag=True, help="Skip security scanning.")
@click.option("--skip-complexity", is_flag=True, help="Skip complexity analysis.")
@click.option("--skip-duplication", is_flag=True, help="Skip duplication detection.")
@click.option("--skip-dependencies", is_flag=True, help="Skip dependency checking.")
@click.option("--skip-structure", is_flag=True, help="Skip structure analysis.")
@click.version_option(version="1.0.0", prog_name="repolens")
def main(repo: str, output_format: str, output: str | None, skip_security: bool, skip_complexity: bool, skip_duplication: bool, skip_dependencies: bool, skip_structure: bool) -> None:
    """Analyze a GitHub repository or local path for code quality metrics.

    REPO can be a GitHub URL (https://github.com/user/repo) or a local directory path.
    """
    try:
        analyzer = Analyzer(
            repo,
            skip_security=skip_security,
            skip_complexity=skip_complexity,
            skip_duplication=skip_duplication,
            skip_dependencies=skip_dependencies,
            skip_structure=skip_structure,
        )
        results = analyzer.run()
        reporter = Reporter(results)
        reporter.render(output_format=output_format, output_path=output)
    except FileNotFoundError as exc:
        console.print(f"[red]Error:[/red] {exc}")
        sys.exit(1)
    except Exception as exc:
        console.print(f"[red]Unexpected error:[/red] {exc}")
        sys.exit(1)


if __name__ == "__main__":
    main()
