#!/usr/bin/env python3
"""Export a deck to a 16:9 PDF, one slide per page.

Serves the repository root on a temporary local HTTP server, opens
decks/<slug>/index.html in headless Chromium and prints it with print media
at 1920x1080 px per page. The deck's own `@media print` rules decide the page
breaks (the deck-build engine puts one slide on each page).

Usage:
  python .explyt/skills/deck-publish/scripts/export_pdf.py <slug> [--out FILE.pdf]
  python .explyt/skills/deck-publish/scripts/export_pdf.py --file PATH/TO/deck.html [--out FILE.pdf]

The default output is <system temp dir>/<slug>.pdf: PDFs are not committed.
Needs the `playwright` Python package and a Chromium-based browser (bundled
Chromium, then Google Chrome, then Microsoft Edge). The page count is compared
with the number of slides (read with `pypdf` if installed, otherwise counted
from the page objects in the file).
"""

from __future__ import annotations

import argparse
import functools
import http.server
import os
import re
import sys
import tempfile
import threading
from pathlib import Path
from typing import Any
from urllib.parse import quote

REPO_ROOT = Path(__file__).resolve().parents[4]
DECKS_DIR = REPO_ROOT / "decks"
SLUG_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
SLIDE_RE = re.compile(r"<section\b[^>]*\bclass\s*=\s*[\"'][^\"']*\bslide\b", re.IGNORECASE)
PAGE = {"width": 1920, "height": 1080}


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002 - signature from base class
        pass


def start_server(root: Path) -> http.server.ThreadingHTTPServer:
    handler = functools.partial(QuietHandler, directory=str(root))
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
        "error: no Chromium-based browser could be started.\n"
        + "\n".join(failures)
        + "\nInstall one with: python -m playwright install chromium"
    )


def count_pdf_pages(pdf: Path) -> int:
    try:
        from pypdf import PdfReader
    except ImportError:
        # Chromium writes page objects uncompressed, so they can be counted in the raw bytes.
        return len(re.findall(rb"/Type\s*/Page(?![a-zA-Z])", pdf.read_bytes()))
    return len(PdfReader(str(pdf)).pages)


def resolve_input(args: argparse.Namespace) -> tuple[Path, Path, str]:
    """Return (server root, html file, default PDF name)."""
    if args.file:
        html = Path(args.file).resolve()
        if not html.is_file():
            raise SystemExit(f"error: file not found: {html}")
        return html.parent, html, html.stem
    if not SLUG_RE.match(args.slug):
        raise SystemExit(f"error: invalid slug: {args.slug!r}")
    html = DECKS_DIR / args.slug / "index.html"
    if not html.is_file():
        raise SystemExit(f"error: deck not found: {html.relative_to(REPO_ROOT).as_posix()}")
    return REPO_ROOT, html, args.slug


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure") and not os.environ.get("PYTHONIOENCODING"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")

    parser = argparse.ArgumentParser(description="Export a deck to a 16:9 PDF, one slide per page.")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("slug", nargs="?", help="deck folder name under decks/")
    source.add_argument("--file", help="export an arbitrary HTML file instead of a deck (its folder is served)")
    parser.add_argument("--out", help="output PDF path (default: <system temp dir>/<slug>.pdf)")
    args = parser.parse_args(argv)

    root, html, name = resolve_input(args)
    out = Path(args.out).resolve() if args.out else Path(tempfile.gettempdir()) / f"{name}.pdf"
    out.parent.mkdir(parents=True, exist_ok=True)
    expected_slides = len(SLIDE_RE.findall(html.read_text(encoding="utf-8", errors="replace")))

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print(
            "error: needs the Playwright package. Install it with:\n"
            "  python -m pip install playwright && python -m playwright install chromium",
            file=sys.stderr,
        )
        return 1

    server = start_server(root)
    url = f"http://127.0.0.1:{server.server_address[1]}/{quote(html.relative_to(root).as_posix())}"
    try:
        with sync_playwright() as p:
            browser = launch_browser(p)
            try:
                context = browser.new_context(viewport=PAGE, device_scale_factor=1, reduced_motion="reduce")
                page = context.new_page()
                page.emulate_media(media="print")
                page.goto(url, wait_until="networkidle", timeout=60_000)
                page.evaluate("document.fonts.ready.then(() => true)")
                page.wait_for_load_state("networkidle")
                page.pdf(
                    path=str(out),
                    width=f"{PAGE['width']}px",
                    height=f"{PAGE['height']}px",
                    print_background=True,
                    margin={"top": "0", "right": "0", "bottom": "0", "left": "0"},
                )
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()

    pages = count_pdf_pages(out)
    print(f"Wrote {out} ({pages} page(s))")
    if expected_slides and pages != expected_slides:
        print(
            f"warning: {expected_slides} slide(s) in the HTML but {pages} PDF page(s); "
            "check the deck's @media print rules (one slide per page, no overflow).",
            file=sys.stderr,
        )
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
