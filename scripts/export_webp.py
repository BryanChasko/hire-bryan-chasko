#!/usr/bin/env python3
"""export one image to webp at a fixed quality with metadata stripped.

failure modes: missing input or a missing Pillow install exits nonzero;
empty input is an error, never a silent skip. output bytes repeat for the
same input bytes, quality, and size.
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

QUALITY = 82


def export_webp(source: Path, dest: Path) -> str:
    """convert source to webp at QUALITY; return the sha256 of dest bytes."""
    if not source.exists() or source.stat().st_size == 0:
        raise ValueError(f"input missing or empty: {source}")
    try:
        from PIL import Image
    except ImportError as exc:  # pragma: no cover - exercised by message only
        raise ValueError("Pillow is required: install the art extra") from exc
    dest.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(source) as image:
        image.convert("RGB").save(dest, format="WEBP", quality=QUALITY, method=6)
    return hashlib.sha256(dest.read_bytes()).hexdigest()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("dest", type=Path)
    args = parser.parse_args(argv)
    try:
        digest = export_webp(args.source, args.dest)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(f"{digest}  {args.dest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
