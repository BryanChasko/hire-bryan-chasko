"""tone and privacy scans for public markdown.

failure modes: a hit is reported with file and line; the scan never edits files.
"""

from __future__ import annotations

import re
from pathlib import Path

BANNED_WORDS = ("master", "real", "actual", "actually", "spearheaded", "honest")
_BANNED_RE = re.compile(r"\b(" + "|".join(BANNED_WORDS) + r")\b", re.IGNORECASE)
_NUMBERED_RE = re.compile(r"^\s*\d+[.)]\s+\S")
_PHONE_RE = re.compile(r"\b\d{3}[-.]\d{3}[-.]\d{4}\b")
_EMAIL_RE = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b")

SCAN_DIRS = ("skills-evidence", "resume-spins", "source-ledger", "playbooks", "agents", "outcomes")


def scan_text(text: str, label: str) -> list[str]:
    """return problems found in one text; empty input yields one problem."""
    if not text.strip():
        return [f"{label}: empty text"]
    problems: list[str] = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        banned = _BANNED_RE.search(line)
        if banned:
            problems.append(f"{label}:{lineno}: banned word {banned.group(1).lower()}")
        if _NUMBERED_RE.match(line):
            problems.append(f"{label}:{lineno}: numbered list line")
        if _PHONE_RE.search(line):
            problems.append(f"{label}:{lineno}: phone-like detail")
        if _EMAIL_RE.search(line):
            problems.append(f"{label}:{lineno}: email address")
    return problems


def scan_repo(root: Path) -> list[str]:
    """scan the front page and every public content folder under root."""
    targets = [root / "README.md"]
    for name in SCAN_DIRS:
        folder = root / name
        if folder.exists():
            targets.extend(sorted(folder.rglob("*.md")))
    problems: list[str] = []
    for path in targets:
        problems.extend(scan_text(path.read_text(encoding="utf-8"), str(path.relative_to(root))))
    return problems
