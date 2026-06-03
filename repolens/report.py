"""Terminal and file reporting with Rich and JSON/HTML export."""

from __future__ import annotations

import json
import os
from datetime import datetime

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

console = Console()


class Reporter:
    """Renders analysis results in various formats."""

    def __init__(self, results) -> None:
        self.results = results

    def render(self, output_format: str = "terminal", output_path: str | None = None) -> None:
        """Render results in the specified format."""
        if output_format == "terminal":
            self._render_terminal()
        elif output_format == "json":
            path = output_path or "repolens-report.json"
            self._render_json(path)
        elif output_format == "html":
            path = output_path or "repolens-report.html"
            self._render_html(path)

    def _render_terminal(self) -> None:
        """Render a rich terminal report."""
        r = self.results

        # Header
        score_color = "green" if r.overall_score >= 70 else "yellow" if r.overall_score >= 40 else "red"
        header = Text()
        header.append(f"  RepoLens Analysis: ", style="bold")
        header.append(f"{r.repo_name}", style="bold cyan")
        console.print()
        console.print(Panel(header, border_style="blue"))
        console.print()

        # Summary
        summary = Table(show_header=False, box=None, padding=(0, 2))
        summary.add_column("Key", style="bold")
        summary.add_column("Value")
        summary.add_row("Overall Score", f"[{score_color}]{r.overall_score}/100[/{score_color}]")
        summary.add_row("Total Files", str(r.total_files))
        summary.add_row("Total Lines", f"{r.total_lines:,}")
        summary.add_row("Languages", ", ".join(f"{k} ({v})" for k, v in list(r.languages.items())[:5]))
        summary.add_row("Analysis Time", f"{r.duration:.2f}s")
        console.print(Panel(summary, title="[bold]Summary[/bold]", border_style="cyan"))
        console.print()

        # Complexity
        if r.complexity:
            self._render_complexity_table(r.complexity)

        # Duplication
        if r.duplication:
            self._render_duplication_panel(r.duplication)

        # Security
        if r.security:
            self._render_security_table(r.security)

        # Dependencies
        if r.dependencies:
            self._render_dependencies_panel(r.dependencies)

        # Structure
        if r.structure:
            self._render_structure_panel(r.structure)

    def _render_complexity_table(self, data: dict) -> None:
        """Render complexity analysis table."""
        table = Table(title="Cyclomatic Complexity", border_style="yellow")
        table.add_column("File", style="cyan")
        table.add_column("Complexity", justify="right")
        table.add_column("Rating", justify="center")

        for fname, c in list(data.get("file_complexities", {}).items())[:10]:
            if c <= 5:
                rating = "[green]Good[/green]"
            elif c <= 10:
                rating = "[yellow]Fair[/yellow]"
            else:
                rating = "[red]High[/red]"
            table.add_row(fname, str(c), rating)

        console.print(table)
        console.print(f"  Average: {data.get('average_complexity', 0)} | Max: {data.get('max_complexity', 0)}")
        if data.get("high_complexity_files"):
            console.print(f"  [red]High complexity files:[/red] {', '.join(data['high_complexity_files'][:5])}")
        console.print()

    def _render_duplication_panel(self, data: dict) -> None:
        """Render duplication analysis panel."""
        pct = data.get("duplication_percentage", 0)
        color = "green" if pct < 5 else "yellow" if pct < 15 else "red"

        text = Text()
        text.append(f"  Duplication: ", style="bold")
        text.append(f"{pct}%", style=f"bold {color}")
        text.append(f"  ({data.get('duplicate_lines', 0)} lines in {data.get('duplicate_blocks', 0)} blocks)")
        text.append(f"\n  Files scanned: {data.get('files_scanned', 0)} | Source lines: {data.get('total_source_lines', 0):,}")
        console.print(Panel(text, title="[bold]Code Duplication[/bold]", border_style="yellow"))
        console.print()

    def _render_security_table(self, data: dict) -> None:
        """Render security findings table."""
        total = data.get("total_issues", 0)
        counts = data.get("severity_counts", {})

        if total == 0:
            console.print(Panel("[green]No security issues found![/green]", title="Security Scan", border_style="green"))
            console.print()
            return

        header = f"Found {total} issue(s): "
        header += f"[red]{counts.get('critical', 0)} critical[/red] "
        header += f"[yellow]{counts.get('high', 0)} high[/yellow] "
        header += f"[cyan]{counts.get('medium', 0)} medium[/cyan] "
        header += f"[dim]{counts.get('low', 0)} low[/dim]"
        console.print(header)

        table = Table(title="Security Findings", border_style="red")
        table.add_column("Severity", width=10)
        table.add_column("File", style="cyan")
        table.add_column("Line", justify="right")
        table.add_column("Type")
        table.add_column("Snippet")

        for finding in data.get("findings", [])[:15]:
            sev = finding["severity"]
            color = {"critical": "red", "high": "yellow", "medium": "cyan", "low": "dim"}.get(sev, "white")
            table.add_row(
                f"[{color}]{sev.upper()}[/{color}]",
                finding["file"],
                str(finding["line"]),
                finding["type"],
                finding.get("snippet", "")[:50],
            )

        console.print(table)
        console.print()

    def _render_dependencies_panel(self, data: dict) -> None:
        """Render dependency analysis panel."""
        managers = ", ".join(data.get("package_managers", [])) or "None detected"
        text = Text()
        text.append(f"  Package managers: ", style="bold")
        text.append(f"{managers}\n")
        text.append(f"  Total dependencies: ", style="bold")
        text.append(f"{data.get('total_dependencies', 0)}\n")
        text.append(f"  Lockfile: ", style="bold")
        lockfile = "Present" if data.get("has_lockfile") else "[red]Missing[/red]"
        text.append(f"{lockfile}\n")
        text.append(f"  Pinned versions: ", style="bold")
        pinned = "Yes" if data.get("has_pinned_versions") else "[yellow]Some unpinned[/yellow]"
        text.append(f"{pinned}")

        console.print(Panel(text, title="[bold]Dependencies[/bold]", border_style="magenta"))
        console.print()

    def _render_structure_panel(self, data: dict) -> None:
        """Render project structure analysis panel."""
        score = data.get("score", 0)
        color = "green" if score >= 70 else "yellow" if score >= 40 else "red"

        text = Text()
        text.append(f"  Structure score: ", style="bold")
        text.append(f"{score}/100\n", style=f"bold {color}")
        text.append(f"  Max depth: {data.get('max_directory_depth', 0)} | ")
        text.append(f"Directories: {data.get('total_directories', 0)}\n")

        missing = data.get("missing_items", [])
        if missing:
            text.append(f"  Missing: ", style="bold yellow")
            text.append(f"{', '.join(missing)}\n")

        present = [k for k, v in data.get("present_items", {}).items() if v]
        if present:
            text.append(f"  Present: ", style="bold green")
            text.append(f"{', '.join(present)}")

        console.print(Panel(text, title="[bold]Project Structure[/bold]", border_style="blue"))
        console.print()

    def _render_json(self, path: str) -> None:
        """Export results as JSON."""
        r = self.results
        data = {
            "repo": r.repo_name,
            "overall_score": r.overall_score,
            "total_files": r.total_files,
            "total_lines": r.total_lines,
            "languages": r.languages,
            "duration_seconds": round(r.duration, 2),
            "complexity": r.complexity,
            "duplication": r.duplication,
            "security": r.security,
            "dependencies": r.dependencies,
            "structure": r.structure,
            "generated_at": datetime.now().isoformat(),
        }
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        console.print(f"[green]JSON report saved to {path}[/green]")

    def _render_html(self, path: str) -> None:
        """Export results as HTML."""
        r = self.results
        score_color = "#22c55e" if r.overall_score >= 70 else "#eab308" if r.overall_score >= 40 else "#ef4444"

        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>RepoLens Report - {r.repo_name}</title>
<style>
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: #0f172a; color: #e2e8f0; padding: 2rem; }}
.container {{ max-width: 900px; margin: 0 auto; }}
h1 {{ color: #38bdf8; margin-bottom: 0.5rem; }}
.score {{ font-size: 3rem; font-weight: bold; color: {score_color}; }}
.card {{ background: #1e293b; border-radius: 12px; padding: 1.5rem; margin: 1rem 0; border: 1px solid #334155; }}
.card h2 {{ color: #94a3b8; font-size: 1rem; text-transform: uppercase; margin-bottom: 1rem; }}
table {{ width: 100%; border-collapse: collapse; }}
th, td {{ padding: 0.5rem 1rem; text-align: left; border-bottom: 1px solid #334155; }}
th {{ color: #94a3b8; font-weight: 600; }}
.badge {{ display: inline-block; padding: 0.2rem 0.6rem; border-radius: 4px; font-size: 0.8rem; }}
.badge-green {{ background: #166534; color: #bbf7d0; }}
.badge-yellow {{ background: #854d0e; color: #fef08a; }}
.badge-red {{ background: #991b1b; color: #fecaca; }}
.stat {{ display: inline-block; margin-right: 2rem; margin-bottom: 0.5rem; }}
.stat-label {{ color: #64748b; font-size: 0.85rem; }}
.stat-value {{ font-size: 1.5rem; font-weight: bold; }}
</style>
</head>
<body>
<div class="container">
<h1>RepoLens Report</h1>
<p style="color:#94a3b8;margin-bottom:1rem;">{r.repo_name}</p>
<div class="card">
<div class="score">{r.overall_score}/100</div>
<div style="margin-top:1rem;">
<div class="stat"><div class="stat-label">Files</div><div class="stat-value">{r.total_files}</div></div>
<div class="stat"><div class="stat-label">Lines</div><div class="stat-value">{r.total_lines:,}</div></div>
<div class="stat"><div class="stat-label">Time</div><div class="stat-value">{r.duration:.1f}s</div></div>
</div>
</div>
"""
        # Complexity section
        if r.complexity:
            html += '<div class="card"><h2>Cyclomatic Complexity</h2><table><tr><th>File</th><th>Complexity</th><th>Rating</th></tr>'
            for fname, c in list(r.complexity.get("file_complexities", {}).items())[:10]:
                rating_class = "badge-green" if c <= 5 else "badge-yellow" if c <= 10 else "badge-red"
                rating_text = "Good" if c <= 5 else "Fair" if c <= 10 else "High"
                html += f'<tr><td>{fname}</td><td>{c}</td><td><span class="badge {rating_class}">{rating_text}</span></td></tr>'
            html += '</table></div>'

        # Security section
        if r.security and r.security.get("total_issues", 0) > 0:
            html += f'<div class="card"><h2>Security Issues ({r.security["total_issues"]})</h2><table><tr><th>Severity</th><th>File</th><th>Type</th></tr>'
            for f in r.security.get("findings", [])[:15]:
                sev = f["severity"]
                cls = {"critical": "badge-red", "high": "badge-yellow"}.get(sev, "badge-green")
                html += f'<tr><td><span class="badge {cls}">{sev.upper()}</span></td><td>{f["file"]}</td><td>{f["type"]}</td></tr>'
            html += '</table></div>'

        # Structure section
        if r.structure:
            html += f'<div class="card"><h2>Project Structure</h2><p>Score: <strong>{r.structure.get("score", 0)}/100</strong></p>'
            missing = r.structure.get("missing_items", [])
            if missing:
                html += f'<p style="margin-top:0.5rem;">Missing: {", ".join(missing)}</p>'
            html += '</div>'

        html += f'\n<p style="margin-top:2rem;color:#475569;font-size:0.85rem;">Generated by RepoLens on {datetime.now().strftime("%Y-%m-%d %H:%M")}</p>'
        html += '</div></body></html>'

        with open(path, "w", encoding="utf-8") as f:
            f.write(html)
        console.print(f"[green]HTML report saved to {path}[/green]")
