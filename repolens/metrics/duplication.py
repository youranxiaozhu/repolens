"""Code duplication detection using normalized line comparison."""

from __future__ import annotations

import hashlib
import os
from collections import defaultdict


def analyze_duplication(files: list[str]) -> dict:
    """Detect code duplication across source files.

    Uses a sliding window of consecutive normalized lines to find duplicates.
    Returns duplication percentage and duplicate block details.
    """
    source_extensions = {
        ".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".c", ".cpp",
        ".h", ".cs", ".go", ".rs", ".rb", ".php", ".swift", ".kt",
    }

    # Collect normalized lines per file
    file_lines: dict[str, list[str]] = {}
    for filepath in files:
        _, ext = os.path.splitext(filepath)
        if ext.lower() not in source_extensions:
            continue
        try:
            with open(filepath, encoding="utf-8", errors="ignore") as f:
                lines = f.readlines()
            normalized = [_normalize_line(l) for l in lines]
            # Filter out empty/comment-only lines
            meaningful = [l for l in normalized if l and not l.startswith("#") and not l.startswith("//")]
            if len(meaningful) >= 5:
                file_lines[filepath] = meaningful
        except (OSError, UnicodeDecodeError):
            continue

    # Find duplicates using 5-line windows
    window_size = 5
    seen_hashes: dict[str, list[str]] = defaultdict(list)
    duplicate_blocks: list[dict] = []
    duplicate_lines = 0

    for filepath, lines in file_lines.items():
        seen_in_file: set[str] = set()
        for i in range(len(lines) - window_size + 1):
            block = "\n".join(lines[i : i + window_size])
            block_hash = hashlib.md5(block.encode()).hexdigest()
            if block_hash in seen_in_file:
                continue
            seen_in_file.add(block_hash)
            seen_hashes[block_hash].append(filepath)

    # Collect blocks that appear in multiple locations
    for block_hash, locations in seen_hashes.items():
        if len(locations) > 1:
            unique_files = list(set(locations))
            duplicate_blocks.append({
                "files": unique_files[:5],
                "occurrences": len(locations),
            })
            duplicate_lines += window_size * (len(locations) - 1)

    # Calculate total source lines
    total_lines = sum(len(lines) for lines in file_lines.values())
    dup_pct = round((duplicate_lines / total_lines * 100), 2) if total_lines > 0 else 0

    return {
        "duplication_percentage": dup_pct,
        "duplicate_blocks": len(duplicate_blocks),
        "duplicate_lines": duplicate_lines,
        "total_source_lines": total_lines,
        "files_scanned": len(file_lines),
        "top_duplicates": sorted(duplicate_blocks, key=lambda x: -x["occurrences"])[:10],
    }


def _normalize_line(line: str) -> str:
    """Normalize a line of code for comparison."""
    stripped = line.strip()
    # Remove inline comments
    for comment_start in ("#", "//"):
        idx = stripped.find(comment_start)
        if idx > 0:
            stripped = stripped[:idx].strip()
    return stripped
