"""ledger tests: empty input first, then the seeded rows and tamper cases."""

from __future__ import annotations

from pathlib import Path

import pytest

from hirefactory.ledger import load_ledger, verify_repo, verify_rows

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "source-ledger" / "ledger.csv"


def test_empty_ledger_file_is_an_error(tmp_path: Path) -> None:
    path = tmp_path / "ledger.csv"
    path.write_text("id,title,origin,date,hash,status,claim\n", encoding="utf-8")
    with pytest.raises(ValueError, match="no rows"):
        load_ledger(path)


def test_missing_ledger_is_an_error(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="not found"):
        load_ledger(tmp_path / "ledger.csv")


def test_bad_header_is_an_error(tmp_path: Path) -> None:
    path = tmp_path / "ledger.csv"
    path.write_text("id,title\nx,y\n", encoding="utf-8")
    with pytest.raises(ValueError, match="header"):
        load_ledger(path)


def test_seeded_ledger_hashes_verify() -> None:
    rows = load_ledger(LEDGER)
    assert len(rows) >= 10
    assert verify_rows(rows) == []


def test_seeded_repo_verifies() -> None:
    assert verify_repo(ROOT) == []


def test_tampered_claim_fails_hash_check() -> None:
    rows = load_ledger(LEDGER)
    first = rows[0]
    tampered = first.__class__(
        id=first.id,
        title=first.title,
        origin=first.origin,
        date=first.date,
        hash=first.hash,
        status=first.status,
        claim="a claim the source never made",
    )
    problems = verify_rows([tampered])
    assert problems == [f"hash mismatch for {first.id}"]


def test_duplicate_id_is_reported() -> None:
    rows = load_ledger(LEDGER)
    problems = verify_rows([rows[0], rows[0]])
    assert any("duplicate" in problem for problem in problems)
