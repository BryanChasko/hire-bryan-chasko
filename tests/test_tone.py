"""tone scan tests: clean text passes, banned shapes fail with a line number."""

from __future__ import annotations

from hirefactory.tone import scan_text


def test_empty_text_is_an_error() -> None:
    assert scan_text("", "sample.md") == ["sample.md: empty text"]


def test_clean_text_passes() -> None:
    text = "# notes\n\nplain proof with a ledger row behind it.\n"
    assert scan_text(text, "sample.md") == []


def test_banned_word_is_reported() -> None:
    problems = scan_text("we actually shipped it\n", "sample.md")
    assert problems == ["sample.md:1: banned word actually"]


def test_numbered_list_is_reported() -> None:
    problems = scan_text("1. first step\n", "sample.md")
    assert problems == ["sample.md:1: numbered list line"]


def test_email_is_reported() -> None:
    problems = scan_text("write to someone@example.com today\n", "sample.md")
    assert problems == ["sample.md:1: email address"]


def test_phone_like_detail_is_reported() -> None:
    problems = scan_text("call 555-010-1234 soon\n", "sample.md")
    assert problems == ["sample.md:1: phone-like detail"]
