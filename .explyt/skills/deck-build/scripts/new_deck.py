#!/usr/bin/env python3
"""Create decks/<slug>/ from the deck-build engine template.

Usage:
  python .explyt/skills/deck-build/scripts/new_deck.py <slug> --title "..." --lang ru --mode discussion
         [--description "..."] [--date YYYY-MM-DD] [--audience "..."] [--duration 30]
         [--tags a,b] [--blank]

Writes decks/<slug>/index.html (the template with title, language and meta filled
in; demo slides kept, or a single title slide with --blank), deck.json (status
"draft") and the assets/ and notes/ folders. The folder may already exist with
private files (brief.md, notes/, source/) as long as it has no index.html and no
deck.json: existing files are never overwritten. Standard library only.
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import re
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
TEMPLATE = SKILL_DIR / "templates" / "deck.html"

# Same rules as tools/build_catalog.py, so a new deck always passes the catalog check.
SLUG_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
LANG_RE = re.compile(r"^[A-Za-z]{2,3}(-[A-Za-z0-9]{2,8})*$")
MODES = ("discussion", "talk", "chill")

BLANK_SLIDES = """<!-- SLIDES:BEGIN -->

<section class="slide l-title" id="s-title">
  <p class="eyebrow">TODO: event or context</p>
  <h1 data-fill="title">Deck title</h1>
  <p class="lead" data-fill="description">Description</p>
  <p class="meta"><span>TODO: speaker</span><time data-fill="date" datetime="2025-01-01">2025-01-01</time></p>
  <aside class="notes"><p>TODO: opening line.</p></aside>
</section>

<!-- SLIDES:END -->"""


def configure_console() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            if os.environ.get("PYTHONIOENCODING"):
                stream.reconfigure(errors="backslashreplace")
            else:
                stream.reconfigure(encoding="utf-8", errors="backslashreplace")


def find_repo_root() -> Path:
    for start in (Path.cwd(), SKILL_DIR):
        for candidate in (start, *start.parents):
            if (candidate / "tools" / "build_catalog.py").is_file() and (candidate / "decks").is_dir():
                return candidate
    raise SystemExit("error: cannot find the presentations repository (a folder with tools/build_catalog.py and decks/)")


def fill_template(source: str, *, title: str, description: str, lang: str, date: str, blank: bool) -> str:
    attr = lambda s: html.escape(s, quote=True)  # noqa: E731
    text = lambda s: html.escape(s, quote=False)  # noqa: E731

    if blank:
        source, n = re.subn(r"<!-- SLIDES:BEGIN -->.*?<!-- SLIDES:END -->", lambda _: BLANK_SLIDES, source, flags=re.S)
        if n != 1:
            raise SystemExit("error: the template has no SLIDES:BEGIN / SLIDES:END markers")

    # Each pattern has the value to replace as group 2, between groups 1 and 3.
    replacements = [
        (r'(<html lang=")([^"]*)(">)', attr(lang)),
        (r"(<title>)(.*?)(</title>)", text(title)),
        (r'(<meta name="description" content=")([^"]*)(">)', attr(description)),
        (r'(<meta property="og:title" content=")([^"]*)(">)', attr(title)),
        (r'(<meta property="og:description" content=")([^"]*)(">)', attr(description)),
        (r'(<h1 data-fill="title">)(.*?)(</h1>)', text(title)),
        (r'(<p class="lead" data-fill="description">)(.*?)(</p>)', text(description)),
        (r'(<time data-fill="date" datetime=")([^<]*)(</time>)', f'{date}">{date}'),
    ]
    for pattern, value in replacements:
        source, n = re.subn(pattern, lambda m, v=value: m.group(1) + v + m.group(3), source, count=1, flags=re.S)
        if n != 1:
            raise SystemExit(f"error: template placeholder not found: {pattern}")
    return source


def parse_date(value: str) -> str:
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            return dt.date.fromisoformat(value).isoformat()
    except ValueError:
        pass
    raise argparse.ArgumentTypeError(f"must be a real date in YYYY-MM-DD format, got {value!r}")


def main(argv: list[str] | None = None) -> int:
    configure_console()
    parser = argparse.ArgumentParser(
        prog="new_deck.py",
        description="Create decks/<slug>/ from the deck engine template.",
        epilog='example: python .explyt/skills/deck-build/scripts/new_deck.py ai-review --title "Code review with AI" --lang en --mode discussion',
    )
    parser.add_argument("slug", help="folder name: lowercase letters and digits separated by single hyphens")
    parser.add_argument("--title", required=True, help="deck title (any language)")
    parser.add_argument("--lang", required=True, help="BCP-47 language code of the slides, e.g. ru or en")
    parser.add_argument("--mode", required=True, choices=MODES, help="deck mode from the brief")
    parser.add_argument("--description", help="one-sentence description for the gallery card and meta tags (defaults to the title)")
    parser.add_argument("--date", type=parse_date, default=dt.date.today().isoformat(), help="talk date, YYYY-MM-DD (default: today)")
    parser.add_argument("--audience", help="who the deck is for")
    parser.add_argument("--duration", type=int, metavar="MIN", help="talk length in minutes")
    parser.add_argument("--tags", help="comma-separated lowercase tags")
    parser.add_argument("--blank", action="store_true", help="start with a single title slide instead of the demo slides")
    args = parser.parse_args(argv)

    if not SLUG_RE.match(args.slug):
        parser.error(f"slug {args.slug!r} is invalid: use lowercase letters and digits separated by single hyphens")
    if not LANG_RE.match(args.lang):
        parser.error(f"--lang must be a BCP-47 code such as 'ru' or 'en', got {args.lang!r}")
    title = args.title.strip()
    if not title:
        parser.error("--title must not be empty")
    if args.duration is not None and args.duration <= 0:
        parser.error("--duration must be a positive number of minutes")
    tags: list[str] = []
    if args.tags:
        tags = list(dict.fromkeys(t.strip().lower() for t in args.tags.split(",") if t.strip()))

    description = (args.description or "").strip()
    if not description:
        description = title
        print("note: no --description given; using the title. Replace it in deck.json and the <meta> tags.")

    repo = find_repo_root()
    deck_dir = repo / "decks" / args.slug
    rel = deck_dir.relative_to(repo).as_posix()
    if deck_dir.exists() and not deck_dir.is_dir():
        print(f"error: {rel} exists and is not a folder", file=sys.stderr)
        return 1
    # brief.md, notes/ and source/ are written before the deck, so only the deck's own files block creation.
    existing = [name for name in ("index.html", "deck.json") if (deck_dir / name).exists()]
    if existing:
        print(f"error: {rel}/ already has {' and '.join(existing)}; refusing to overwrite it", file=sys.stderr)
        return 1

    page = fill_template(
        TEMPLATE.read_text(encoding="utf-8"),
        title=title, description=description, lang=args.lang, date=args.date, blank=args.blank,
    )
    meta: dict[str, object] = {
        "title": title,
        "description": description,
        "lang": args.lang,
        "date": args.date,
        "mode": args.mode,
        "status": "draft",
    }
    if tags:
        meta["tags"] = tags
    if args.audience and args.audience.strip():
        meta["audience"] = args.audience.strip()
    if args.duration:
        meta["duration_min"] = args.duration

    deck_dir.mkdir(parents=True, exist_ok=True)
    # Mode "x" fails instead of overwriting if a file appeared after the check above.
    with open(deck_dir / "index.html", "x", encoding="utf-8", newline="\n") as f:
        f.write(page)
    with open(deck_dir / "deck.json", "x", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(meta, ensure_ascii=False, indent=2) + "\n")
    for sub in ("assets", "notes"):
        (deck_dir / sub).mkdir(exist_ok=True)
        if not any((deck_dir / sub).iterdir()):
            (deck_dir / sub / ".gitkeep").write_bytes(b"")

    print(f"Created {rel}/ ({'one title slide' if args.blank else 'demo slides kept: replace every data-demo slide'})")
    print(f"  {rel}/index.html\n  {rel}/deck.json (status: draft)\n  {rel}/assets/\n  {rel}/notes/")
    print(f"Next: write the slides, then run python .explyt/skills/deck-build/scripts/check_deck.py {args.slug}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
