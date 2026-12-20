"""resume spin loading.

failure modes: an unknown role or an empty resume file is fatal; the caller
prints the error and exits nonzero.
"""

from __future__ import annotations

from pathlib import Path

SPINS_REL = Path("resume-spins")


def list_roles(root: Path) -> list[str]:
    """return role family folder names that hold a resume source."""
    folder = root / SPINS_REL
    if not folder.exists():
        return []
    return sorted(
        child.name
        for child in folder.iterdir()
        if child.is_dir() and (child / "resume.md").exists()
    )


def load_spin(root: Path, role: str) -> str:
    """load one spin resume; raise ValueError when missing or empty."""
    path = root / SPINS_REL / role / "resume.md"
    if not path.exists():
        known = ", ".join(list_roles(root)) or "none"
        raise ValueError(f"unknown spin role {role!r}; known roles: {known}")
    text = path.read_text(encoding="utf-8")
    if not text.strip():
        raise ValueError(f"spin resume is empty: {path}")
    return text
