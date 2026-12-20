"""spin tests: every seeded role family loads, unknown roles fail plainly."""

from __future__ import annotations

from pathlib import Path

import pytest

from hirefactory.spins import list_roles, load_spin

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {
    "channel-partnerships",
    "technical-sales",
    "sales-engineering",
    "partner-programs",
    "community-leadership",
}


def test_seeded_roles_are_listed() -> None:
    assert EXPECTED.issubset(set(list_roles(ROOT)))


def test_each_seeded_spin_loads_with_proof_links() -> None:
    for role in EXPECTED:
        text = load_spin(ROOT, role)
        assert "bryan chasko" in text
        assert "https://builder.aws.com/community/@bryanchasko" in text


def test_unknown_role_is_an_error() -> None:
    with pytest.raises(ValueError, match="unknown spin role"):
        load_spin(ROOT, "chief-everything-officer")


def test_empty_spin_file_is_an_error(tmp_path: Path) -> None:
    folder = tmp_path / "resume-spins" / "blank-role"
    folder.mkdir(parents=True)
    (folder / "resume.md").write_text("", encoding="utf-8")
    with pytest.raises(ValueError, match="empty"):
        load_spin(tmp_path, "blank-role")
