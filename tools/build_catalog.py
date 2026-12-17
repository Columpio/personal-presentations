#!/usr/bin/env python3
"""Build, check and illustrate the deck catalog.

Scans decks/<slug>/deck.json, validates every deck and writes decks/catalog.json,
the manifest the gallery page reads (GitHub Pages cannot list directories).

Usage:
  python tools/build_catalog.py                 write decks/catalog.json
  python tools/build_catalog.py --check         fail if the catalog is stale or a deck is invalid
  python tools/build_catalog.py --thumbs [SLUG ...]
                                                render decks/<slug>/preview.png (all decks by default)

The catalog part uses only the standard library; --thumbs needs the `playwright`
Python package and a Chromium-based browser.
"""

from __future__ import annotations

import argparse
import datetime as dt
import functools
import http.server
import json
import os
import re
import sys
import threading
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
DECKS_DIR = REPO_ROOT / "decks"
CATALOG_PATH = DECKS_DIR / "catalog.json"
CATALOG_VERSION = 1

SLUG_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
LANG_RE = re.compile(r"^[A-Za-z]{2,3}(-[A-Za-z0-9]{2,8})*$")
MODES = ("discussion", "talk", "chill")
STATUSES = ("draft", "published")
REQUIRED_FIELDS = ("title", "description", "lang", "date", "mode")
OPTIONAL_FIELDS = ("tags", "audience", "duration_min", "status")
KNOWN_FIELDS = REQUIRED_FIELDS + OPTIONAL_FIELDS

VIEWPORT = {"width": 1280, "height": 720}


def configure_console() -> None:
    """Never crash when printing non-ASCII titles (e.g. Git Bash pipes default to a legacy code page)."""
    for stream in (sys.stdout, sys.stderr):
        if not hasattr(stream, "reconfigure"):
            continue
        if os.environ.get("PYTHONIOENCODING"):
            stream.reconfigure(errors="backslashreplace")
        else:
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")


def rel(path: Path) -> str:
    try:
        return path.relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return str(path)


# --------------------------------------------------------------------------- catalog


class SlideCounter(HTMLParser):
    """Counts <section> elements whose class list contains `slide`."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.count = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag != "section":
            return
        classes = next((value or "" for name, value in attrs if name == "class"), "")
        if "slide" in classes.split():
            self.count += 1


def count_slides(index_html: Path) -> int:
    parser = SlideCounter()
    parser.feed(index_html.read_text(encoding="utf-8", errors="replace"))
    parser.close()
    return parser.count


@dataclass
class ScanResult:
    entries: list[dict[str, Any]] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


def validate_metadata(where: str, meta: Any) -> list[str]:
    """Return one message per problem, each naming the deck file and the field."""
    if not isinstance(meta, dict):
        return [f"{where}: top level must be a JSON object"]

    errors: list[str] = []

    def err(name: str, message: str) -> None:
        errors.append(f"{where}: field '{name}' {message}")

    for name in REQUIRED_FIELDS:
        if name not in meta:
            err(name, "is required")
    for name in sorted(set(meta) - set(KNOWN_FIELDS)):
        err(name, f"is not a known field (allowed: {', '.join(KNOWN_FIELDS)})")

    for name in ("title", "description"):
        if name in meta and not (isinstance(meta[name], str) and meta[name].strip()):
            err(name, "must be a non-empty string")

    if "lang" in meta:
        lang = meta["lang"]
        if not (isinstance(lang, str) and LANG_RE.match(lang)):
            err("lang", f"must be a BCP-47 language code such as 'ru' or 'en', got {lang!r}")

    if "date" in meta:
        value = meta["date"]
        valid = False
        if isinstance(value, str) and DATE_RE.match(value):
            try:
                dt.date.fromisoformat(value)
                valid = True
            except ValueError:
                pass
        if not valid:
            err("date", f"must be a real date in YYYY-MM-DD format, got {value!r}")

    if "mode" in meta and meta["mode"] not in MODES:
        err("mode", f"must be one of {', '.join(MODES)}, got {meta['mode']!r}")

    if "status" in meta and meta["status"] not in STATUSES:
        err("status", f"must be one of {', '.join(STATUSES)}, got {meta['status']!r}")

    if "tags" in meta:
        tags = meta["tags"]
        if not isinstance(tags, list):
            err("tags", "must be an array of strings")
        else:
            for i, tag in enumerate(tags):
                if not (isinstance(tag, str) and tag.strip()):
                    err("tags", f"item {i} must be a non-empty string, got {tag!r}")
                elif tag != tag.lower() or tag != tag.strip():
                    err("tags", f"item {i} must be lowercase without surrounding spaces, got {tag!r}")
            strings = [t for t in tags if isinstance(t, str)]
            if len(set(strings)) != len(strings):
                err("tags", "must not contain duplicates")

    if "audience" in meta and not (isinstance(meta["audience"], str) and meta["audience"].strip()):
        err("audience", "must be a non-empty string")

    if "duration_min" in meta:
        value = meta["duration_min"]
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            err("duration_min", f"must be a positive integer, got {value!r}")

    return errors


def scan_decks() -> ScanResult:
    result = ScanResult()
    if not DECKS_DIR.is_dir():
        return result

    for deck_dir in sorted(p for p in DECKS_DIR.iterdir() if p.is_dir() and not p.name.startswith(".")):
        slug = deck_dir.name
        meta_path = deck_dir / "deck.json"
        where = rel(meta_path)

        if not meta_path.is_file():
            result.errors.append(f"{rel(deck_dir)}/: missing deck.json (every folder in decks/ is a deck)")
            continue
        if not SLUG_RE.match(slug):
            result.errors.append(
                f"{rel(deck_dir)}/: folder name '{slug}' is not a valid slug "
                "(lowercase letters and digits separated by single hyphens)"
            )
            continue

        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except UnicodeDecodeError as exc:
            result.errors.append(f"{where}: file is not valid UTF-8 ({exc})")
            continue
        except json.JSONDecodeError as exc:
            result.errors.append(f"{where}: invalid JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}")
            continue

        deck_errors = validate_metadata(where, meta)

        index_html = deck_dir / "index.html"
        slides = 0
        if not index_html.is_file():
            deck_errors.append(f"{rel(index_html)}: file is missing")
        else:
            slides = count_slides(index_html)
            if slides == 0:
                deck_errors.append(f'{rel(index_html)}: no <section class="slide"> elements found')

        if deck_errors:
            result.errors.extend(deck_errors)
            continue

        preview = deck_dir / "preview.png"
        result.entries.append(
            {
                "slug": slug,
                "title": meta["title"].strip(),
                "description": meta["description"].strip(),
                "lang": meta["lang"],
                "date": meta["date"],
                "mode": meta["mode"],
                "status": meta.get("status", "published"),
                "tags": list(meta.get("tags", [])),
                "audience": meta.get("audience"),
                "duration_min": meta.get("duration_min"),
                "slides": slides,
                "url": f"decks/{slug}/",
                "preview": f"decks/{slug}/preview.png" if preview.is_file() else None,
            }
        )

    # Newest first; slug breaks ties so the order is stable.
    result.entries.sort(key=lambda e: e["slug"])
    result.entries.sort(key=lambda e: e["date"], reverse=True)
    return result


def render_catalog(entries: list[dict[str, Any]]) -> str:
    catalog = {"version": CATALOG_VERSION, "decks": entries}
    return json.dumps(catalog, ensure_ascii=False, indent=2) + "\n"


def report_errors(errors: list[str]) -> None:
    print(f"error: {len(errors)} problem(s) found in decks/:", file=sys.stderr)
    for message in errors:
        print(f"  - {message}", file=sys.stderr)


def cmd_build() -> int:
    scan = scan_decks()
    if scan.errors:
        report_errors(scan.errors)
        print(f"{rel(CATALOG_PATH)} was not written; fix the problems above and rerun.", file=sys.stderr)
        return 1
    text = render_catalog(scan.entries)
    old = CATALOG_PATH.read_bytes() if CATALOG_PATH.is_file() else None
    new = text.encode("utf-8")
    if old == new:
        print(f"{rel(CATALOG_PATH)} is up to date ({len(scan.entries)} deck(s)).")
    else:
        CATALOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        CATALOG_PATH.write_bytes(new)
        print(f"Wrote {rel(CATALOG_PATH)} ({len(scan.entries)} deck(s)).")
    for entry in scan.entries:
        flags = [] if entry["preview"] else ["no preview"]
        if entry["status"] == "draft":
            flags.append("draft")
        suffix = f" [{', '.join(flags)}]" if flags else ""
        print(f"  {entry['date']}  {entry['slug']}  ({entry['slides']} slides)  {entry['title']}{suffix}")
    return 0


def cmd_check() -> int:
    scan = scan_decks()
    if scan.errors:
        report_errors(scan.errors)
        return 1
    expected = render_catalog(scan.entries).encode("utf-8")
    actual = CATALOG_PATH.read_bytes() if CATALOG_PATH.is_file() else None
    if actual is None:
        print(f"error: {rel(CATALOG_PATH)} is missing. Run: python tools/build_catalog.py", file=sys.stderr)
        return 1
    if actual != expected:
        print(
            f"error: {rel(CATALOG_PATH)} is out of date with decks/*/deck.json. "
            "Run: python tools/build_catalog.py and commit the result.",
            file=sys.stderr,
        )
        return 1
    print(f"OK: {rel(CATALOG_PATH)} is up to date ({len(scan.entries)} deck(s), all valid).")
    return 0


# --------------------------------------------------------------------------- thumbnails


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002 - signature from base class
        pass


def start_server() -> http.server.ThreadingHTTPServer:
    handler = functools.partial(QuietHandler, directory=str(REPO_ROOT))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def launch_browser(playwright: Any) -> Any:
    attempts = [("bundled Chromium", {}), ("Google Chrome", {"channel": "chrome"}), ("Microsoft Edge", {"channel": "msedge"})]
    failures = []
    for label, options in attempts:
        try:
            browser = playwright.chromium.launch(headless=True, **options)
            print(f"Using {label} {browser.version}")
            return browser
        except Exception as exc:  # noqa: BLE001 - try the next browser, report all failures at the end
            first_line = str(exc).strip().splitlines()[0] if str(exc).strip() else type(exc).__name__
            failures.append(f"  - {label}: {first_line}")
    raise SystemExit(
        "error: no Chromium-based browser could be started for --thumbs.\n"
        + "\n".join(failures)
        + "\nInstall one with: python -m playwright install chromium"
    )


def cmd_thumbs(slugs: list[str]) -> int:
    scan = scan_decks()
    known = {entry["slug"] for entry in scan.entries}
    if slugs:
        unknown = [s for s in slugs if s not in known]
        if unknown:
            if scan.errors:
                report_errors(scan.errors)
            print(f"error: unknown or invalid deck(s): {', '.join(unknown)}", file=sys.stderr)
            return 1
        targets = slugs
    else:
        if scan.errors:
            report_errors(scan.errors)
            print("Invalid decks are skipped.", file=sys.stderr)
        targets = sorted(known)
    if not targets:
        print("No decks to render.")
        return 1 if scan.errors else 0

    try:
        from playwright.sync_api import Error as PlaywrightError
        from playwright.sync_api import sync_playwright
    except ImportError:
        print(
            "error: --thumbs needs the Playwright package. Install it with:\n"
            "  python -m pip install playwright && python -m playwright install chromium",
            file=sys.stderr,
        )
        return 1

    server = start_server()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    failed = 0
    try:
        with sync_playwright() as p:
            browser = launch_browser(p)
            try:
                for slug in targets:
                    out = DECKS_DIR / slug / "preview.png"
                    context = browser.new_context(viewport=VIEWPORT, device_scale_factor=1, reduced_motion="reduce")
                    page = context.new_page()
                    try:
                        page.goto(f"{base}/decks/{slug}/index.html", wait_until="networkidle", timeout=60_000)
                        page.evaluate("document.fonts.ready.then(() => true)")
                        page.wait_for_load_state("networkidle")
                        first = page.locator("section.slide").first
                        if first.count():
                            first.evaluate("el => el.scrollIntoView({block: 'start', behavior: 'instant'})")
                        page.wait_for_timeout(300)  # let entrance transitions settle
                        page.screenshot(path=str(out), animations="disabled", full_page=False)
                        print(f"  wrote {rel(out)}")
                    except PlaywrightError as exc:
                        failed += 1
                        print(f"error: {slug}: {str(exc).splitlines()[0]}", file=sys.stderr)
                    finally:
                        context.close()
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()

    if failed:
        print(f"error: {failed} preview(s) failed.", file=sys.stderr)
        return 1
    print("Done. Rebuild the catalog so it records the new previews: python tools/build_catalog.py")
    return 0


# --------------------------------------------------------------------------- CLI


def main(argv: list[str] | None = None) -> int:
    configure_console()
    parser = argparse.ArgumentParser(
        prog="build_catalog.py",
        description="Build decks/catalog.json from decks/<slug>/deck.json, check it, or render deck previews.",
        epilog=(
            "examples:\n"
            "  python tools/build_catalog.py                  rebuild decks/catalog.json\n"
            "  python tools/build_catalog.py --check          verify catalog and decks (CI)\n"
            "  python tools/build_catalog.py --thumbs         render previews for all decks\n"
            "  python tools/build_catalog.py --thumbs my-deck render one preview"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--check",
        action="store_true",
        help="do not write; exit 1 if any deck is invalid or decks/catalog.json is out of date",
    )
    mode.add_argument(
        "--thumbs",
        nargs="*",
        metavar="SLUG",
        help="render decks/<slug>/preview.png (1280x720, first slide) for the given decks, or all decks",
    )
    args = parser.parse_args(argv)

    if args.check:
        return cmd_check()
    if args.thumbs is not None:
        return cmd_thumbs(args.thumbs)
    return cmd_build()


if __name__ == "__main__":
    sys.exit(main())
