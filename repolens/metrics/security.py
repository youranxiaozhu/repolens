"""Security scanning for hardcoded secrets and vulnerable patterns."""

from __future__ import annotations

import os
import re


# Patterns that indicate potential security issues
SECRET_PATTERNS: list[tuple[str, str, str]] = [
    (r"(?i)(api[_-]?key|apikey)\s*[:=]\s*['\"]([A-Za-z0-9+/=_\-]{16,})['\"]", "API Key", "high"),
    (r"(?i)(secret|password|passwd|pwd)\s*[:=]\s*['\"]([^'\"]{8,})['\"]", "Hardcoded Password", "critical"),
    (r"(?i)(token)\s*[:=]\s*['\"]([A-Za-z0-9+/=_\-]{16,})['\"]", "Hardcoded Token", "high"),
    (r"(?i)(aws[_-]?access[_-]?key[_-]?id)\s*[:=]\s*['\"]?(AKIA[A-Z0-9]{16})['\"]?", "AWS Access Key", "critical"),
    (r"(?i)(aws[_-]?secret[_-]?access[_-]?key)\s*[:=]\s*['\"]([A-Za-z0-9+/]{40})['\"]", "AWS Secret Key", "critical"),
    (r"-----BEGIN\s+(RSA\s+)?PRIVATE\s+KEY-----", "Private Key", "critical"),
    (r"(?i)(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36}", "GitHub Token", "critical"),
    (r"(?i)sk-[A-Za-z0-9]{48}", "OpenAI API Key", "critical"),
    (r"(?i)xox[bpors]-[A-Za-z0-9\-]{10,}", "Slack Token", "high"),
    (r"(?i)mongodb(\+srv)?://[^\s]+", "MongoDB Connection String", "high"),
    (r"(?i)postgres(ql)?://[^\s]+", "PostgreSQL Connection String", "high"),
    (r"(?i)mysql://[^\s]+", "MySQL Connection String", "high"),
]

# Vulnerable code patterns
VULNERABLE_PATTERNS: list[tuple[str, str, str]] = [
    (r"eval\s*\(", "Use of eval()", "high"),
    (r"exec\s*\(", "Use of exec()", "high"),
    (r"subprocess\.call\s*\(\s*['\"]", "Shell injection risk", "high"),
    (r"os\.system\s*\(", "Shell injection risk", "high"),
    (r"pickle\.loads?\s*\(", "Insecure deserialization", "medium"),
    (r"yaml\.load\s*\((?!.*Loader)", "Unsafe YAML loading", "medium"),
    (r"tempfile\.mktemp\s*\(", "Insecure temp file", "medium"),
    (r"verify\s*=\s*False", "SSL verification disabled", "high"),
    (r"DEBUG\s*=\s*True", "Debug mode enabled", "low"),
    (r"(?i)SELECT\s+.*\s+FROM\s+.*\s+%s", "Potential SQL injection", "high"),
]

# File patterns to skip
SKIP_PATTERNS = {
    ".min.js", ".min.css", ".lock", ".map", ".svg",
    ".png", ".jpg", ".jpeg", ".gif", ".ico", ".woff", ".woff2",
    ".ttf", ".eot", ".mp3", ".mp4", ".zip", ".tar", ".gz",
}


def analyze_security(files: list[str]) -> dict:
    """Scan files for security issues.

    Returns counts by severity and detailed findings.
    """
    findings: list[dict] = []
    severity_counts = {"critical": 0, "high": 0, "medium": 0, "low": 0}

    for filepath in files:
        # Skip binary and non-text files
        _, ext = os.path.splitext(filepath)
        if ext.lower() in SKIP_PATTERNS:
            continue

        try:
            with open(filepath, encoding="utf-8", errors="ignore") as f:
                content = f.read()
        except (OSError, UnicodeDecodeError):
            continue

        basename = os.path.basename(filepath)

        # Check secret patterns
        for pattern, label, severity in SECRET_PATTERNS:
            for match in re.finditer(pattern, content):
                line_num = content[:match.start()].count("\n") + 1
                matched_text = match.group(0)
                # Mask sensitive values
                masked = _mask_secret(matched_text)
                findings.append({
                    "file": basename,
                    "line": line_num,
                    "type": label,
                    "severity": severity,
                    "snippet": masked,
                })
                severity_counts[severity] += 1

        # Check vulnerable patterns
        for pattern, label, severity in VULNERABLE_PATTERNS:
            for match in re.finditer(pattern, content):
                line_num = content[:match.start()].count("\n") + 1
                findings.append({
                    "file": basename,
                    "line": line_num,
                    "type": label,
                    "severity": severity,
                    "snippet": match.group(0).strip()[:80],
                })
                severity_counts[severity] += 1

    # Sort by severity
    severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    findings.sort(key=lambda x: (severity_order.get(x["severity"], 99), x["file"]))

    return {
        "total_issues": len(findings),
        "severity_counts": severity_counts,
        "findings": findings,
    }


def _mask_secret(text: str) -> str:
    """Mask the secret value portion of a matched string."""
    if "=" in text or ":" in text:
        for sep in ("=", ":"):
            if sep in text:
                parts = text.split(sep, 1)
                if len(parts) == 2:
                    key = parts[0].strip()
                    val = parts[1].strip().strip("'\"")
                    if len(val) > 8:
                        masked = val[:4] + "*" * (len(val) - 8) + val[-4:]
                    else:
                        masked = "****"
                    return f"{key}{sep} '{masked}'"
    if len(text) > 16:
        return text[:8] + "*" * (len(text) - 12) + text[-4:]
    return "****"
