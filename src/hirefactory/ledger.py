"""source ledger loading and hash checks.

failure modes: an empty or missing ledger is fatal; a hash mismatch is
reported per row and the caller exits nonzero.
"""

from __future__ import annotations

import csv
import hashlib
from dataclasses import dataclass
from pathlib import Path

LEDGER_REL = Path("source-ledger") / "ledger.csv"
FIELDS = ("id", "title", "origin", "date", "hash", "status", "claim")


@dataclass(frozen=True)
class Row:
    id: str
    title: str
    origin: str
    date: str
    hash: str
    status: str
    claim: str

    def payload(self) -> str:
        return "|".join([self.id, self.title, self.origin, self.date, self.status, self.claim])

    def digest(self) -> str:
        return hashlib.sha256(self.payload().encode("utf-8")).hexdigest()


def load_ledger(path: Path) -> list[Row]:
    """load ledger rows; raise ValueError on empty input or a bad header."""
    if not path.exists():
        raise ValueError(f"ledger not found: {path}")
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None or tuple(reader.fieldnames) != FIELDS:
            raise ValueError("ledger header must be: " + ",".join(FIELDS))
        rows = [Row(**{field: (raw[field] or "") for field in FIELDS}) for raw in reader]
    if not rows:
        raise ValueError("ledger has no rows")
    for row in rows:
        if not row.id or not row.origin:
            raise ValueError(f"ledger row missing id or origin: {row!r}")
    return rows


def verify_rows(rows: list[Row]) -> list[str]:
    """return one problem string per hash mismatch; empty list means clean."""
    problems: list[str] = []
    seen: set[str] = set()
    for row in rows:
        if row.id in seen:
            problems.append(f"duplicate ledger id: {row.id}")
        seen.add(row.id)
        if row.digest() != row.hash:
            problems.append(f"hash mismatch for {row.id}")
    return problems


def verify_repo(root: Path) -> list[str]:
    """verify the seeded ledger under a repo root."""
    return verify_rows(load_ledger(root / LEDGER_REL))
