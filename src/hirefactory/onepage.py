"""one-page resume renderer: data in, exactly one pdf page out.

typography leads; no scenery rides a resume. line wrapping rebalances so a
paragraph does not end on a two-word widow line when a narrower measure fixes
it. negotiation-stage detail (travel, relocation, work terms) never prints:
an availability field in data is accepted for compatibility and ignored here.

failure modes: unknown role, empty fields, or content that would spill past
one page all raise ValueError before a file is written. the layout draws on a
single canvas page and checks the cursor after every block, so an overlong
spin fails loudly instead of silently becoming two pages.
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
    availability: str = ""
    art: str = ""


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
            availability=str(obj.get("availability", "")).strip(),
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


def wrap_balanced(text: str, font: str, size: float, width: float) -> list[str]:
    """wrap text, narrowing the measure until the last line carries weight.

    a last line with one or two words wastes the reader's eye return. try the
    full width first, then narrower measures that pull words down evenly.
    """
    from reportlab.pdfbase import pdfmetrics

    best: list[str] = []
    for scale in (1.0, 0.97, 0.94, 0.91, 0.88, 0.85):
        lines = _wrap(text, font, size, width * scale)
        best = lines
        if len(lines) <= 1:
            return lines
        last = lines[-1]
        last_w = pdfmetrics.stringWidth(last, font, size)
        if len(last.split()) >= 3 and last_w >= 0.28 * width:
            return lines
    return best


def has_widow(lines: list[str]) -> bool:
    """true when a wrapped block ends on one or two stray words."""
    return len(lines) > 1 and len(lines[-1].split()) <= 2


_FONT_FILES = {
    "serif-bold": "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
    "sans": "/usr/share/fonts/truetype/lato/Lato-Regular.ttf",
    "sans-bold": "/usr/share/fonts/truetype/lato/Lato-Bold.ttf",
    "sans-italic": "/usr/share/fonts/truetype/lato/Lato-Italic.ttf",
}
_fonts_ready = False


def fonts() -> dict[str, str]:
    """register lato and liberation serif when present; else helvetica names."""
    global _fonts_ready
    names = {
        "serif-bold": "Helvetica-Bold",
        "sans": "Helvetica",
        "sans-bold": "Helvetica-Bold",
        "sans-italic": "Helvetica-Oblique",
    }
    if _fonts_ready:
        return {
            "serif-bold": "HireSerif-Bold",
            "sans": "HireSans",
            "sans-bold": "HireSans-Bold",
            "sans-italic": "HireSans-Italic",
        }
    if not all(Path(path).exists() for path in _FONT_FILES.values()):
        return names
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    pdfmetrics.registerFont(TTFont("HireSerif-Bold", _FONT_FILES["serif-bold"]))
    pdfmetrics.registerFont(TTFont("HireSans", _FONT_FILES["sans"]))
    pdfmetrics.registerFont(TTFont("HireSans-Bold", _FONT_FILES["sans-bold"]))
    pdfmetrics.registerFont(TTFont("HireSans-Italic", _FONT_FILES["sans-italic"]))
    _fonts_ready = True
    return fonts()


def render_one_pager(
    page: OnePage, root: Path, out_path: Path, name: str, links: list[str]
) -> Path:
    """render one role to a single-page pdf; raise ValueError on overflow."""
    try:
        from reportlab.lib.colors import HexColor
        from reportlab.pdfgen import canvas
    except ImportError as exc:
        raise ValueError("reportlab is required: install the pdf extra") from exc

    face = fonts()
    ink = HexColor("#16202a")
    accent = HexColor("#0f5f6b")
    muted = HexColor("#5a6a72")
    line_color = HexColor("#c9d4d8")

    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=(PAGE_W, PAGE_H))
    pdf.setTitle(f"{name} - {page.headline}")
    y = PAGE_H - MARGIN

    pdf.setFillColor(accent)
    pdf.rect(MARGIN, y - 3, CONTENT_W, 3, stroke=0, fill=1)
    y -= 20

    def need(height: float) -> None:
        if y - height < MARGIN:
            raise ValueError(f"one-page content overflows for role {page.role!r}")

    def draw(text: str, font: str, size: float, leading: float, color, indent: float = 0.0) -> None:
        nonlocal y
        for wrapped in wrap_balanced(text, font, size, CONTENT_W - indent):
            need(leading)
            pdf.setFont(font, size)
            pdf.setFillColor(color)
            pdf.drawString(MARGIN + indent, y - size, wrapped)
            y -= leading

    def gap(points: float) -> None:
        nonlocal y
        y -= points

    def heading(text: str) -> None:
        gap(14)
        draw(text, face["sans-bold"], 10, 14, accent)
        gap(3)
        pdf.setStrokeColor(line_color)
        pdf.setLineWidth(0.6)
        pdf.line(MARGIN, y, MARGIN + CONTENT_W, y)
        gap(8)

    draw(name, face["serif-bold"], 27, 31, ink)
    draw(page.headline, face["sans-bold"], 12.5, 16, accent)
    gap(2)
    draw("  |  ".join(links), face["sans"], 8, 11, muted)
    heading("Summary")
    draw(page.summary, face["sans"], 10.5, 15.5, ink)
    heading("Selected proof")
    for item in page.proof:
        lines = wrap_balanced(item, face["sans"], 10.2, CONTENT_W - 12)
        for idx, wrapped in enumerate(lines):
            need(14.8)
            pdf.setFont(face["sans"], 10.2)
            pdf.setFillColor(ink)
            if idx == 0:
                pdf.drawString(MARGIN, y - 10.2, "-")
            pdf.drawString(MARGIN + 12, y - 10.2, wrapped)
            y -= 14.8
        gap(4)
    heading("Record")
    for entry in page.record:
        need(14.8)
        pdf.setFont(face["sans-bold"], 10.2)
        pdf.setFillColor(ink)
        pdf.drawString(MARGIN, y - 10.2, f"{entry['title']} - {entry['org']}")
        pdf.setFont(face["sans"], 8.6)
        pdf.setFillColor(muted)
        pdf.drawRightString(MARGIN + CONTENT_W, y - 10.2, entry["dates"])
        y -= 14.8
        draw(entry["detail"], face["sans"], 10.2, 14.8, ink, indent=12)
        gap(4)
    heading("Skills and programs")
    draw(page.skills, face["sans"], 10.2, 14.8, ink)
    gap(14)
    draw(page.recognition, face["sans-italic"], 8.6, 12, muted)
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
