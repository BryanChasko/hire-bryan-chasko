"""one-page resume renderer: data in, exactly one pdf page out.

failure modes: unknown role, empty fields, missing art, or content that would
spill past one page all raise ValueError before a file is written. the layout
draws on a single canvas page and checks the cursor after every block, so an
overlong spin fails loudly instead of silently becoming two pages.
"""

from __future__ import annotations

import io
import json
from dataclasses import dataclass
from pathlib import Path

PAGE_W, PAGE_H = 612.0, 792.0
MARGIN = 40.0
CONTENT_W = PAGE_W - 2 * MARGIN
DATA_REL = Path("resume-spins") / "one-page.json"


@dataclass(frozen=True)
class OnePage:
    role: str
    headline: str
    summary: str
    proof: tuple[str, ...]
    record: tuple[dict[str, str], ...]
    skills: str
    recognition: str
    availability: str
    art: str


def _require_text(obj: dict, field: str, role: str) -> str:
    value = str(obj.get(field, "")).strip()
    if not value:
        raise ValueError(f"one-page role {role!r} missing {field}")
    return value


def load_one_pagers(data_path: Path) -> dict[str, OnePage]:
    """load and validate one-page data; raise ValueError on empty input."""
    if not data_path.exists():
        raise ValueError(f"one-page data not found: {data_path}")
    raw = json.loads(data_path.read_text(encoding="utf-8"))
    roles = raw.get("roles") if isinstance(raw, dict) else None
    if not roles:
        raise ValueError("one-page data has no roles")
    parsed: dict[str, OnePage] = {}
    for role, obj in roles.items():
        proof = tuple(str(item).strip() for item in obj.get("proof", []) if str(item).strip())
        if not proof:
            raise ValueError(f"one-page role {role!r} has no proof bullets")
        record = []
        for entry in obj.get("record", []):
            record.append(
                {
                    "title": _require_text(entry, "title", role),
                    "org": _require_text(entry, "org", role),
                    "dates": _require_text(entry, "dates", role),
                    "detail": _require_text(entry, "detail", role),
                }
            )
        if not record:
            raise ValueError(f"one-page role {role!r} has no record entries")
        art = str(obj.get("art", "")).strip() or f"art/sections/resume-spins-{role}-resume.webp"
        parsed[role] = OnePage(
            role=role,
            headline=_require_text(obj, "headline", role),
            summary=_require_text(obj, "summary", role),
            proof=proof,
            record=tuple(record),
            skills=_require_text(obj, "skills", role),
            recognition=_require_text(obj, "recognition", role),
            availability=_require_text(obj, "availability", role),
            art=art,
        )
    return parsed


def get_one_pager(data_path: Path, role: str) -> OnePage:
    """return one role entry; raise ValueError for an unknown role."""
    pagers = load_one_pagers(data_path)
    if role not in pagers:
        raise ValueError(f"unknown one-page role {role!r}; known: {', '.join(sorted(pagers))}")
    return pagers[role]


def _wrap(text: str, font: str, size: float, width: float) -> list[str]:
    from reportlab.pdfbase import pdfmetrics

    words = text.split()
    if not words:
        return []
    lines: list[str] = []
    current = words[0]
    for word in words[1:]:
        trial = current + " " + word
        if pdfmetrics.stringWidth(trial, font, size) <= width:
            current = trial
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def _header_image_bytes(art_path: Path) -> io.BytesIO:
    from PIL import Image

    if not art_path.exists() or art_path.stat().st_size == 0:
        raise ValueError(f"one-page art missing or empty: {art_path}")
    image = Image.open(art_path).convert("RGB")
    target_ratio = CONTENT_W / 72.0
    width, height = image.size
    crop_h = int(width / target_ratio)
    top = max(0, (height - crop_h) // 2)
    image = image.crop((0, top, width, top + crop_h))
    image = image.resize((1200, max(1, int(1200 / target_ratio))))
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=80)
    buffer.seek(0)
    return buffer


def render_one_pager(
    page: OnePage, root: Path, out_path: Path, name: str, links: list[str]
) -> Path:
    """render one role to a single-page pdf; raise ValueError on overflow."""
    try:
        from reportlab.lib.colors import HexColor
        from reportlab.lib.utils import ImageReader
        from reportlab.pdfgen import canvas
    except ImportError as exc:
        raise ValueError("reportlab is required: install the pdf extra") from exc

    ink = HexColor("#16202a")
    accent = HexColor("#0f5f6b")
    muted = HexColor("#5a6a72")
    line_color = HexColor("#c9d4d8")

    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=(PAGE_W, PAGE_H))
    pdf.setTitle(f"{name} - {page.headline}")
    y = PAGE_H - MARGIN

    art_path = root / page.art
    image_data = _header_image_bytes(art_path)
    pdf.drawImage(
        ImageReader(image_data),
        MARGIN,
        y - 72,
        width=CONTENT_W,
        height=72,
        preserveAspectRatio=False,
        mask=None,
    )
    y -= 72 + 16

    def need(height: float) -> None:
        if y - height < MARGIN:
            raise ValueError(f"one-page content overflows for role {page.role!r}")

    def draw(text: str, font: str, size: float, leading: float, color, indent: float = 0.0) -> None:
        nonlocal y
        for wrapped in _wrap(text, font, size, CONTENT_W - indent):
            need(leading)
            pdf.setFont(font, size)
            pdf.setFillColor(color)
            pdf.drawString(MARGIN + indent, y - size, wrapped)
            y -= leading

    def gap(points: float) -> None:
        nonlocal y
        y -= points

    def heading(text: str) -> None:
        gap(12)
        draw(text, "Helvetica-Bold", 10, 14, accent)
        gap(3)
        pdf.setStrokeColor(line_color)
        pdf.setLineWidth(0.6)
        pdf.line(MARGIN, y, MARGIN + CONTENT_W, y)
        gap(8)

    draw(name, "Helvetica-Bold", 26, 30, ink)
    draw(page.headline, "Helvetica-Bold", 13, 17, accent)
    draw("  |  ".join(links), "Helvetica", 8, 11, muted)
    heading("Summary")
    draw(page.summary, "Helvetica", 10.5, 15.5, ink)
    heading("Selected proof")
    for item in page.proof:
        lines = _wrap(item, "Helvetica", 10.2, CONTENT_W - 12)
        for idx, wrapped in enumerate(lines):
            need(14.8)
            pdf.setFont("Helvetica", 10.2)
            pdf.setFillColor(ink)
            if idx == 0:
                pdf.drawString(MARGIN, y - 10.2, "-")
            pdf.drawString(MARGIN + 12, y - 10.2, wrapped)
            y -= 14.8
        gap(3)
    heading("Record")
    for entry in page.record:
        draw(
            f"{entry['title']} - {entry['org']}  ({entry['dates']})",
            "Helvetica-Bold",
            10.2,
            14.8,
            ink,
        )
        draw(entry["detail"], "Helvetica", 10.2, 14.8, ink, indent=12)
        gap(3)
    heading("Skills and programs")
    draw(page.skills, "Helvetica", 10.2, 14.8, ink)
    gap(12)
    draw(page.recognition, "Helvetica-Oblique", 8.6, 12, muted)
    draw(page.availability, "Helvetica", 8.6, 12, muted)
    pdf.showPage()
    pdf.save()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(buffer.getvalue())
    return out_path


def render_role(root: Path, role: str, out_path: Path, data_path: Path | None = None) -> Path:
    """load data and render one role; the public entry point for the cli."""
    path = data_path or (root / DATA_REL)
    raw = json.loads(path.read_text(encoding="utf-8"))
    name = str(raw.get("name", "")).strip() or "bryan chasko"
    links = [str(item) for item in raw.get("links", [])]
    return render_one_pager(get_one_pager(path, role), root, out_path, name, links)
