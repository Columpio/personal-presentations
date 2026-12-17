#!/usr/bin/env python3
"""Search freely licensed images on Openverse and Wikimedia Commons.

Only CC0, Public Domain, CC BY and CC BY-SA results are shown. Pass the "landing" or "url" of a
candidate to fetch.py to download it and record its credits.

Example (from the repository root):
  python .explyt/skills/deck-images/scripts/search.py "Codex Sinaiticus" --source both --limit 5
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
import time
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (ALLOWED_LICENSES, get_json, license_label, normalize_license, setup_console,  # noqa: E402
                    strip_html)

OPENVERSE_API = "https://api.openverse.org/v1/images/"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
# The last results, so fetch.py can resolve a landing page or direct URL back to its licence record.
LAST_RESULTS = Path(tempfile.gettempdir()) / "deck-images-last-search.json"


def openverse_candidate(r: dict) -> dict:
    code = normalize_license(r.get("license"))
    return {
        "source": "openverse",
        "id": r.get("id"),
        "title": r.get("title") or "(untitled)",
        "author": r.get("creator") or "unknown",
        "author_url": r.get("creator_url"),
        "license_code": code,
        "license": license_label(code, r.get("license_version")),
        "license_url": r.get("license_url"),
        "width": r.get("width"),
        "height": r.get("height"),
        "landing": r.get("foreign_landing_url"),
        "url": r.get("url"),
        "api_url": r.get("detail_url"),
        "provider": r.get("provider"),
        "attribution": r.get("attribution"),
        "mature": r.get("mature", False),
    }


def search_openverse(query: str, limit: int) -> list[dict]:
    params = {"q": query, "license": "cc0,pdm,by,by-sa", "page_size": min(max(limit, 1), 20)}
    data = get_json(f"{OPENVERSE_API}?{urllib.parse.urlencode(params)}", timeout=60)
    return [openverse_candidate(r) for r in data.get("results", []) if not r.get("mature")][:limit]


def commons_candidate(page: dict) -> dict | None:
    info = (page.get("imageinfo") or [None])[0]
    if not info:
        return None
    meta = {k: (v or {}).get("value") for k, v in (info.get("extmetadata") or {}).items()}
    raw_license = strip_html(meta.get("LicenseShortName")) or None
    code = normalize_license(raw_license)
    title = page.get("title", "").removeprefix("File:")
    author = strip_html(meta.get("Artist")) or "unknown"
    attribution_required = str(meta.get("AttributionRequired", "true")).lower() != "false"
    label = raw_license or license_label(code)  # Commons names carry the version, e.g. "CC BY-SA 4.0"
    return {
        "source": "commons",
        "id": page.get("pageid"),
        "title": title,
        "author": author,
        "credit": strip_html(meta.get("Credit")) or None,
        "license_code": code,
        "license": label,
        "license_url": meta.get("LicenseUrl") or None,
        "attribution_required": attribution_required,
        "width": info.get("width"),
        "height": info.get("height"),
        "mime": info.get("mime"),
        "landing": info.get("descriptionurl"),
        "url": info.get("url"),
        "thumb_url": info.get("thumburl"),
        "description": strip_html(meta.get("ImageDescription"))[:300] or None,
        "attribution": commons_attribution(title, author, label, meta.get("LicenseUrl"), info.get("descriptionurl")),
    }


def commons_attribution(title: str, author: str, label: str, license_url: str | None, landing: str | None) -> str:
    text = f"\u201c{title}\u201d"
    if author and author != "unknown":
        text += f" by {author}"
    text += f", {label}" + (f" ({license_url})" if license_url else "")
    return text + ", via Wikimedia Commons" + (f": {landing}" if landing else "")


def commons_query(extra: dict) -> list[dict]:
    params = {"action": "query", "format": "json", "formatversion": "2", "prop": "imageinfo",
              "iiprop": "url|size|mime|extmetadata", "iiurlwidth": "1600", **extra}
    data = get_json(f"{COMMONS_API}?{urllib.parse.urlencode(params)}", timeout=60)
    pages = sorted((data.get("query") or {}).get("pages", []), key=lambda p: p.get("index", 0))
    return [c for c in (commons_candidate(p) for p in pages if not p.get("missing")) if c]


def search_commons(query: str, limit: int) -> list[dict]:
    found = commons_query({"generator": "search", "gsrsearch": f"filetype:bitmap {query}", "gsrnamespace": "6",
                           "gsrlimit": str(min(max(limit * 2, 1), 50))})
    return [c for c in found if c["license_code"] in ALLOWED_LICENSES][:limit]


def size(c: dict) -> str:
    return f"{c['width']}x{c['height']}" if c.get("width") and c.get("height") else "size ?"


def main() -> int:
    setup_console()
    parser = argparse.ArgumentParser(
        description="Search CC0 / public-domain / CC BY / CC BY-SA images on Openverse and Wikimedia Commons.",
        epilog="Then download one with fetch.py <landing-or-url> --out decks/<slug>/assets/<name>.")
    parser.add_argument("query", help="search words (English usually finds more)")
    parser.add_argument("--source", choices=["openverse", "commons", "both"], default="both")
    parser.add_argument("--limit", type=int, default=10, help="results per source (default 10)")
    parser.add_argument("--json", action="store_true", help="print candidates as JSON")
    args = parser.parse_args()

    results: list[dict] = []
    if args.source in ("openverse", "both"):
        results += search_openverse(args.query, args.limit)
    if args.source in ("commons", "both"):
        if args.source == "both":
            time.sleep(0.5)
        results += search_commons(args.query, args.limit)

    if results:
        LAST_RESULTS.write_text(json.dumps(results, ensure_ascii=False), encoding="utf-8")
    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
        return 0
    if not results:
        print("no freely licensed results; try other (English) words or the other source")
        return 0
    for n, c in enumerate(results, start=1):
        print(f"[{n}] {c['title']}  ({c['source']})")
        print(f"    author:  {c['author']}")
        print(f"    licence: {c['license']}" + (f"  {c['license_url']}" if c.get("license_url") else ""))
        print(f"    size:    {size(c)}")
        print(f"    landing: {c['landing']}")
        print(f"    url:     {c['url']}")
        if c["source"] == "openverse":
            print(f"    id:      {c['id']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
