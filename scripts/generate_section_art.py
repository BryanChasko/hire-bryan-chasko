#!/usr/bin/env python3
"""generate one header image per markdown section page through the muse image api.

dry-run by default: it prints the section count and writes the prompt plan only.
a live run needs --live. the api key comes from amazon web services systems
manager at run time and stays in memory only; it is never printed or logged.
outputs are never overwritten unless --force is given, so a stopped run resumes
by skipping finished sections. images are written as files only; stdout carries
counts and failures, never image bytes.

failure modes: 429, 408, and 409 retry with backoff up to 5 tries; other 4xx
responses fail that section fast and land in the failure count.
"""

from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import json
import os
import random
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

API_URL = "https://api.meta.ai/v1/images/generations"
MODEL = "muse-image-2.0"
SIZE = "1536x640"
DATE = "2026-12-20"
WORKERS = 3
EXCLUDE = {"STATUS.md"}
STYLE = (
    "clean flat vector spot illustration for a github section header, wide banner "
    "composition with calm negative space, warm southern new mexico light, "
    "chihuahuan desert plants such as yucca and ocotillo, distant jagged organ "
    "mountains near las cruces when a landscape fits. subject drawn from the "
    "section topic below, shown as pure scenery and simple physical objects "
    "only. no paper, no notebooks, no books, no screens, no signs, no "
    "documents, no charts, no writing of any kind, no vehicles, no campers, "
    "no trailers, no recreational vehicles. no saguaro cactus, no tall "
    "columnar cactus, nothing from arizona, no text, no letters, no numbers, "
    "no logos, no medals, no trophies, no statues, no people, no faces, no "
    "watermark."
)

_key = ""


def api_key() -> str:
    global _key
    if _key:
        return _key
    env = os.environ.get("MODEL_API_KEY", "").strip()
    if env:
        _key = env
        return _key
    _key = subprocess.run(
        [
            "aws",
            "ssm",
            "get-parameter",
            "--profile",
            "aerospaceug-admin",
            "--region",
            "us-east-1",
            "--name",
            "/heraldstack/shared/meta-model-api-key",
            "--with-decryption",
            "--query",
            "Parameter.Value",
            "--output",
            "text",
        ],
        capture_output=True,
        text=True,
        check=True,
        timeout=60,
    ).stdout.strip()
    return _key


def slug_for(rel: Path) -> str:
    raw = str(rel.with_suffix(""))
    return re.sub(r"[^a-z0-9]+", "-", raw.lower()).strip("-")


def first_paragraph(lines: list[str]) -> str:
    for line in lines:
        text = line.strip()
        if not text or text.startswith(("#", "-", "!", "|", "`")):
            continue
        text = re.sub(r"\[src-[a-z-]+\]", "", text)
        text = re.sub(r"https?://\S+", "", text)
        return re.sub(r"\s+", " ", text)[:220]
    return ""


def previous_prompts(root: Path) -> dict[str, dict]:
    plan = root / "art" / "section-prompts.json"
    if not plan.exists():
        return {}
    try:
        return {row["page"]: row for row in json.loads(plan.read_text(encoding="utf-8"))}
    except (json.JSONDecodeError, KeyError, TypeError):
        return {}


def collect(root: Path, preserve_pages: set[str] | None = None) -> list[dict]:
    previous = previous_prompts(root) if preserve_pages else {}
    rows: list[dict] = []
    for path in sorted(root.rglob("*.md")):
        rel = path.relative_to(root)
        if any(part.startswith(".") for part in rel.parts) or str(rel) in EXCLUDE:
            continue
        lines = path.read_text(encoding="utf-8").splitlines()
        title = next((ln[2:].strip() for ln in lines if ln.startswith("# ")), "")
        if not title:
            continue
        slug = slug_for(rel)
        topic = first_paragraph(lines[1:])
        prompt = f"section topic: {title}. context: {topic} style: {STYLE}"
        output = f"art/sections/{slug}.webp"
        kept = previous.get(str(rel))
        if preserve_pages and str(rel) in preserve_pages and kept and (root / output).exists():
            prompt = kept["prompt"]
        rows.append(
            {
                "page": str(rel),
                "title": title,
                "slug": slug,
                "output": output,
                "prompt": prompt,
                "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
                "model": MODEL,
                "size": SIZE,
                "date": DATE,
            }
        )
    return rows


def call_api(prompt: str) -> bytes:
    body = json.dumps({"model": MODEL, "prompt": prompt, "size": SIZE}).encode("utf-8")
    delay = 5.0
    for attempt in range(5):
        req = urllib.request.Request(
            API_URL,
            data=body,
            headers={
                "Authorization": "Bearer " + api_key(),
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=240) as resp:
                data = json.load(resp)
            return base64.b64decode(data["data"][0]["b64_json"])
        except urllib.error.HTTPError as exc:
            if exc.code not in (408, 409, 429) or attempt == 4:
                raise
            retry_after = exc.headers.get("Retry-After") if exc.headers else None
            wait = float(retry_after) if retry_after else delay + random.uniform(0, 2)
            time.sleep(wait)
            delay = min(delay * 2, 60)
    raise RuntimeError("unreachable")


def insert_image(root: Path, row: dict) -> None:
    page = root / row["page"]
    out_rel = Path(os.path.relpath(root / row["output"], start=page.parent))
    marker = f"]({out_rel})"
    lines = page.read_text(encoding="utf-8").splitlines()
    if any(marker in line for line in lines):
        return
    image_line = f"![{row['title']} header illustration]({out_rel})"
    for idx, line in enumerate(lines):
        if line.startswith("# "):
            lines[idx + 1 : idx + 1] = ["", image_line]
            break
    page.write_text("\n".join(lines) + "\n", encoding="utf-8")


def process(root: Path, row: dict, force: bool) -> tuple[str, str]:
    dest = root / row["output"]
    if dest.exists() and dest.stat().st_size > 0 and not force:
        insert_image(root, row)
        return row["slug"], "skipped"
    payload = call_api(row["prompt"])
    if not payload.startswith(b"RIFF"):
        raise ValueError("response is not webp bytes")
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".webp.tmp")
    tmp.write_bytes(payload)
    tmp.replace(dest)
    insert_image(root, row)
    return row["slug"], "written"


def write_logs(root: Path, rows: list[dict]) -> int:
    plan = root / "art" / "section-prompts.json"
    plan.parent.mkdir(parents=True, exist_ok=True)
    plan.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
    log = root / "art" / "section-log.csv"
    done = 0
    with log.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["page", "title", "prompt_sha256", "output", "sha256", "model", "date"])
        for row in rows:
            dest = root / row["output"]
            if dest.exists() and dest.stat().st_size > 0:
                done += 1
                digest = hashlib.sha256(dest.read_bytes()).hexdigest()
                writer.writerow(
                    [
                        row["page"],
                        row["title"],
                        row["prompt_sha256"],
                        row["output"],
                        digest,
                        MODEL,
                        DATE,
                    ]
                )
    return done


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--live", action="store_true", help="spend api calls; default is dry-run")
    parser.add_argument("--force", action="store_true", help="regenerate existing outputs")
    parser.add_argument("--only", default="", help="comma-separated page paths to limit the run")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    base_rows = collect(root)
    wanted: set[str] = set()
    if args.only:
        wanted = {item.strip() for item in args.only.split(",") if item.strip()}
    if args.live:
        targets = {
            row["page"]
            for row in base_rows
            if (not wanted or row["page"] in wanted)
            and (args.force or not (root / row["output"]).exists())
        }
    else:
        targets = set()
    preserve = {row["page"] for row in base_rows} - targets
    all_rows = collect(root, preserve_pages=preserve)
    rows = [row for row in all_rows if not wanted or row["page"] in wanted]
    if not rows:
        print("error: no section pages matched", file=sys.stderr)
        return 2
    done_before = write_logs(root, all_rows)
    if not args.live:
        print(f"dry-run sections={len(rows)} existing={done_before} plan=art/section-prompts.json")
        return 0
    written = skipped = failed = 0
    failures: list[str] = []
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        futures = {pool.submit(process, root, row, args.force): row for row in rows}
        for future in as_completed(futures):
            row = futures[future]
            try:
                _, status = future.result()
                if status == "written":
                    written += 1
                else:
                    skipped += 1
            except Exception as exc:  # per-section failure must not sink the run
                failed += 1
                failures.append(f"{row['slug']}:{type(exc).__name__}")
    done = write_logs(root, collect(root, preserve_pages=preserve))
    print(
        f"live sections={len(rows)} written={written} skipped={skipped} failed={failed} logged={done}"
    )
    for failure in failures[:10]:
        print(f"FAIL {failure}", file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
