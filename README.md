# RepoLens

[![PyPI version](https://img.shields.io/pypi/v/repolens.svg)](https://pypi.org/project/repolens/)
[![Python](https://img.shields.io/pypi/pyversions/repolens.svg)](https://pypi.org/project/repolens/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Downloads](https://img.shields.io/pypi/dm/repolens.svg)](https://pypi.org/project/repolens/)

One-command GitHub repository quality analyzer. Get instant insights into code complexity, duplication, security vulnerabilities, dependencies, and project structure.

## Features

- **Cyclomatic Complexity** — Per-file complexity analysis for Python with AST-based detection
- **Code Duplication** — Sliding-window duplicate block detection across source files
- **Security Scanning** — Detects hardcoded secrets (API keys, passwords, tokens) and vulnerable code patterns
- **Dependency Analysis** — Checks for outdated/unpinned dependencies in pip and npm projects
- **Structure Analysis** — Evaluates project organization against best practices
- **Multiple Output Formats** — Rich terminal report, JSON export, or beautiful HTML report
- **Git Integration** — Works with GitHub URLs or local directories

## Installation

```bash
pip install repolens
```

Or install from source:

```bash
git clone https://github.com/zhuchaojie/repolens.git
cd repolens
pip install -e .
```

## Quick Start

Analyze a GitHub repository:

```bash
repolens https://github.com/user/repo
```

Analyze a local directory:

```bash
repolens /path/to/project
```

Export as JSON:

```bash
repolens https://github.com/user/repo --format json -o report.json
```

Export as HTML:

```bash
repolens https://github.com/user/repo --format html -o report.html
```

Skip specific analyses:

```bash
repolens . --skip-security --skip-duplication
```

## Sample Output

```
╭─────────────────────────────────────────╮
│  RepoLens Analysis: my-awesome-project │
╰─────────────────────────────────────────╯

╭──── Summary ────╮
  Overall Score    78/100
  Total Files      142
  Total Lines      12,450
  Languages        Python (89), JavaScript (23), TypeScript (15)
  Analysis Time    1.23s
╰─────────────────╯

┌─── Cyclomatic Complexity ───────────────────────┐
│ File              Complexity  Rating            │
├─────────────────────────────────────────────────┤
│ core.py                   18  High              │
│ parser.py                 12  Fair              │
│ utils.py                   8  Fair              │
│ config.py                  3  Good              │
└─────────────────────────────────────────────────┘

╭─── Code Duplication ───╮
  Duplication: 6.2%  (234 lines in 12 blocks)
  Files scanned: 89 | Source lines: 3,774
╰────────────────────────╯

Found 3 issue(s): 1 critical 1 high 0 medium 1 low
┌─── Security Findings ─────────────────────────────────────────────┐
│ Severity   File              Line  Type              Snippet     │
├───────────────────────────────────────────────────────────────────┤
│ CRITICAL   config.py           42  Hardcoded Password password=  │
│ HIGH       api_client.py       15  API Key           api_key=... │
│ LOW        settings.py          8  Debug Mode        DEBUG=True  │
└───────────────────────────────────────────────────────────────────┘
```

## CLI Reference

```
Usage: repolens [OPTIONS] REPO

  Analyze a GitHub repository or local path for code quality metrics.

Options:
  --format [terminal|json|html]  Output format.
  -o, --output PATH              Output file path (for json/html).
  --skip-security                Skip security scanning.
  --skip-complexity              Skip complexity analysis.
  --skip-duplication             Skip duplication detection.
  --skip-dependencies            Skip dependency checking.
  --skip-structure               Skip structure analysis.
  --version                      Show the version and exit.
  --help                         Show this message and exit.
```

## License

MIT License. See [LICENSE](LICENSE) for details.
