#!/usr/bin/env python3
"""Download one freely licensed image chosen with search.py and record its credits.

Accepts a Wikimedia Commons file page or upload.wikimedia.org URL, an Openverse image id or API
URL, or the landing page / direct URL of an Openverse result (looked up again through Openverse
to recover its licence). Licences other than CC0, Public Domain, CC BY and CC BY-SA are refused
unless --allow-license names them.

Example (from the repository root):
  python .explyt/skills/deck-images/scripts/fetch.py \\
      "https://commons.wikimedia.org/wiki/File:Codex_Sinaiticus_Matthew_6,4-32.JPG" \\
      --out decks/my-deck/assets/sinaiticus
"""

from __future__ import annotations

import argparse
import io
import json
import re
import sys
import urllib.error
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (append_credit, deck_paths, ext_for, fail, get_json, http_get, license_allowed,  # noqa: E402
                    output_path, relative_to_deck, setup_console, today)
from search import LAST_RESULTS, OPENVERSE_API, commons_query, openverse_candidate  # noqa: E402

MAX_WIDTH = 2048
UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", re.I)


def commons_lookup(ref: str) -> dict | None:
    """Commons query parameters for a Commons file reference, or None if it is not one."""
    parsed = urllib.parse.urlparse(ref)
    host = parsed.netloc.lower()
    query = urllib.parse.parse_qs(parsed.query)
    if host == "commons.wikimedia.org" and query.get("curid"):
        return {"pageids": query["curid"][0]}
    title = commons_file_title(ref)
    return {"titles": title} if title else None


def commons_file_title(ref: str) -> str | None:
    parsed = urllib.parse.urlparse(ref)
    host = parsed.netloc.lower()
    path = urllib.parse.unquote(parsed.path)
    if host.endswith("wikimedia.org") or host.endswith("wikipedia.org"):
        if "/wiki/" in path:
            name = path.split("/wiki/", 1)[1]
            if re.match(r"^(File|Image|Файл):", name, re.I):
                return "File:" + name.split(":", 1)[1].replace("_", " ")
        if host == "upload.wikimedia.org":
            parts = [p for p in path.split("/") if p]
            if "thumb" in parts:  # .../thumb/a/ab/Name.jpg/1600px-Name.jpg
                name = parts[parts.index("thumb") + 3]
            else:
                name = parts[-1]
            return "File:" + name.replace("_", " ")
        query = urllib.parse.parse_qs(parsed.query)
        if "title" in query and query["title"][0].lower().startswith("file:"):
            return query["title"][0].replace("_", " ")
    if ref.lower().startswith("file:"):
        return ref.replace("_", " ")
    return None


def resolve_commons(params: dict) -> dict:
    found = commons_query(params)
    if not found:
        fail(f"Wikimedia Commons has no file for {params}")
    return found[0]


def openverse_by_id(image_id: str) -> dict:
    return openverse_candidate(get_json(f"{OPENVERSE_API}{image_id}/", timeout=60))


def resolve_openverse(ref: str) -> dict:
    if UUID.fullmatch(ref.strip()):
        return openverse_by_id(ref.strip())
    m = UUID.search(ref)
    if m and "openverse" in ref:
        return openverse_by_id(m.group(0))
    if not urllib.parse.urlparse(ref).netloc:
        fail(f"cannot interpret {ref!r}: pass a landing page or image URL from search.py, "
             "a Commons file page, or an Openverse image id")
    # A landing page or direct URL: find it in the last search, then reload the record by id.
    if LAST_RESULTS.is_file():
        for c in json.loads(LAST_RESULTS.read_text(encoding="utf-8")):
            if c.get("source") == "openverse" and ref in (c.get("landing"), c.get("url")):
                return openverse_by_id(c["id"])
    fail(f"{ref} is not in the last search results. Run search.py again and pass the result's landing page "
         "or Openverse id, or check the licence on the landing page by hand.")


def shrink(data: bytes, ext: str) -> tuple[bytes, str]:
    """Downscale very wide raster images to MAX_WIDTH; recompress heavy JPEGs and large opaque PNG photos."""
    try:
        from PIL import Image
    except ImportError:
        return data, ext
    if ext not in ("jpg", "png", "webp"):
        return data, ext
    img = Image.open(io.BytesIO(data))
    changed = False
    if img.width > MAX_WIDTH:
        img = img.resize((MAX_WIDTH, round(img.height * MAX_WIDTH / img.width)), Image.LANCZOS)
        changed = True
    if ext == "jpg" and len(data) > 1_500_000:
        changed = True
    if ext == "png" and len(data) > 1_000_000 and img.mode in ("RGB", "L", "P") and "transparency" not in img.info:
        img, ext, changed = img.convert("RGB"), "jpg", True
    if not changed:
        return data, ext
    buf = io.BytesIO()
    if ext == "jpg":
        img.convert("RGB").save(buf, "JPEG", quality=85, optimize=True, progressive=True)
    elif ext == "webp":
        img.save(buf, "WEBP", quality=85)
    else:
        img.save(buf, "PNG", optimize=True)
    return buf.getvalue(), ext


def main() -> int:
    setup_console()
    parser = argparse.ArgumentParser(
        description="Download one freely licensed image (Openverse or Wikimedia Commons) into a deck's assets "
                    "folder and append its credits to assets/credits.json.",
        epilog="Allowed without a flag: CC0, Public Domain (Mark), CC BY, CC BY-SA.")
    parser.add_argument("ref", help="landing page or direct URL from search.py, a Commons file page, "
                                    "or an Openverse image id")
    parser.add_argument("--out", required=True, help="decks/<slug>/assets/<name>; extension follows the file type")
    parser.add_argument("--allow-license", action="append", default=[], metavar="NAME",
                        help="also accept this licence (code like by-nc or the exact name); repeatable")
    parser.add_argument("--original", action="store_true",
                        help=f"keep the file as downloaded (default: downscale to {MAX_WIDTH} px wide, "
                             "large PNG photos to JPEG)")
    args = parser.parse_args()

    commons = commons_lookup(args.ref)
    cand = resolve_commons(commons) if commons else resolve_openverse(args.ref)
    if not license_allowed(cand["license_code"], cand["license"], args.allow_license):
        fail(f"licence {cand['license']!r} of {cand['title']!r} is not CC0, Public Domain, CC BY or CC BY-SA. "
             f"Choose another image or, if the use is really permitted, rerun with --allow-license "
             f"{cand['license_code'] if cand['license_code'] not in ('other', 'unknown') else repr(cand['license'])}.",
             code=3)

    # Commons: prefer the 1600 px rendering over a huge original.
    url = cand.get("thumb_url") if cand["source"] == "commons" and (cand.get("width") or 0) > 1600 else cand["url"]
    try:
        status, headers, body = http_get(url, {"Accept": "image/*"}, timeout=120)
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        fail(f"download failed: {exc}")
    if status != 200:
        fail(f"download failed: HTTP {status} for {url}")
    ext = ext_for(headers.get("content-type")) or ext_for(cand.get("mime"))
    if not ext:
        fail(f"{url} did not return an image (Content-Type: {headers.get('content-type')!r})")
    if not args.original:
        try:
            body, ext = shrink(body, ext)
        except Exception as exc:  # noqa: BLE001 - Pillow raises format-specific errors on unusual or damaged files
            print(f"warning: could not downscale the image ({type(exc).__name__}: {exc}); "
                  "saving it as downloaded", file=sys.stderr)

    out = output_path(args.out, ext)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(body)
    deck_dir, credits_path = deck_paths(out)
    source = "Wikimedia Commons" if cand["source"] == "commons" else (
        f"Openverse ({cand.get('provider')})" if cand.get("provider") else "Openverse")
    record = {
        "file": relative_to_deck(out, deck_dir),
        "kind": "licensed",
        "source": source,
        "title": cand["title"],
        "author": cand["author"],
        "license": cand["license"],
        "license_url": cand.get("license_url"),
        "landing_page": cand.get("landing"),
        "image_url": url,
        "attribution": cand.get("attribution"),
        "date": today(),
    }
    if cand.get("credit"):
        record["credit"] = cand["credit"]
    append_credit(credits_path, record)
    print(f"saved {out.as_posix()} ({len(body)} bytes)")
    print(f"licence: {cand['license']} — {cand['title']} by {cand['author']}")
    print(f"credits: {credits_path.as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
