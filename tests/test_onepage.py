"""one-page renderer tests: validation first, then a real one-page render."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from hirefactory.onepage import (
    CONTENT_W,
    DATA_REL,
    fonts,
    get_one_pager,
    has_widow,
    load_one_pagers,
    render_role,
    wrap_balanced,
)

pytest.importorskip("reportlab")
pypdf = pytest.importorskip("pypdf")

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / DATA_REL
EXPECTED = {
    "channel-partnerships",
    "technical-sales",
    "sales-engineering",
    "partner-programs",
    "community-leadership",
}


def test_empty_data_file_is_an_error(tmp_path: Path) -> None:
    path = tmp_path / "one-page.json"
    path.write_text('{"roles": {}}', encoding="utf-8")
    with pytest.raises(ValueError, match="no roles"):
        load_one_pagers(path)


def test_seeded_roles_cover_every_family() -> None:
    assert EXPECTED.issubset(set(load_one_pagers(DATA)))


def test_unknown_role_is_an_error() -> None:
    with pytest.raises(ValueError, match="unknown one-page role"):
        get_one_pager(DATA, "chief-everything-officer")


def test_missing_headline_is_an_error(tmp_path: Path) -> None:
    raw = json.loads(DATA.read_text(encoding="utf-8"))
    raw["roles"]["technical-sales"]["headline"] = ""
    path = tmp_path / "one-page.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(ValueError, match="missing headline"):
        load_one_pagers(path)


def test_seeded_copy_has_no_widow_lines() -> None:
    face = fonts()
    for page in load_one_pagers(DATA).values():
        blocks = [page.summary, page.skills, *page.proof]
        blocks += [entry["detail"] for entry in page.record]
        for block in blocks:
            indent = 12 if block in page.proof else 0
            assert not has_widow(wrap_balanced(block, face["sans"], 10.2, CONTENT_W - indent))


def test_render_is_exactly_one_page_with_headline(tmp_path: Path) -> None:
    out = render_role(ROOT, "partner-programs", tmp_path / "one.pdf")
    reader = pypdf.PdfReader(str(out))
    assert len(reader.pages) == 1
    text = reader.pages[0].extract_text()
    assert "bryan chasko" in text
    assert "Partner programs" in text
    assert "Community Hero" in text
    hero_at = text.index("Community Hero")
    assert text.lower().index("dealer") < hero_at
    for term in ("travel", "relocation", "hybrid", "Remote or"):
        assert term not in text
