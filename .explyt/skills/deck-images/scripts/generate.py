#!/usr/bin/env python3
"""Generate a slide image with Pollinations (Z-Image Turbo by default) and record it in credits.json.

The API key is read from the POLLINATIONS_API_KEY environment variable or from .env at the
repository root. It is sent only in the Authorization header: never in the URL, logs or files.

Example (from the repository root):
  python .explyt/skills/deck-images/scripts/generate.py \\
      "A lighthouse on a basalt cliff at dusk, wide shot, ..." \\
      --out decks/my-deck/assets/lighthouse --width 1536 --height 864 --seed 7
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (REPO_ROOT, append_credit, deck_paths, ext_for, fail, get_json, http_get,  # noqa: E402
                    output_path, relative_to_deck, setup_console, today)

BASE = "https://gen.pollinations.ai"
MODELS_URL = f"{BASE}/image/models"
MAX_PIXELS = 2_359_296
MIN_SIDE = 256
TIMEOUT = 180
LICENCE_NOTE = ("AI-generated via Pollinations (Z-Image Turbo, Apache-2.0 weights); "
                "no third-party rights claimed")


def read_key() -> str | None:
    key = os.environ.get("POLLINATIONS_API_KEY", "").strip()
    if key:
        return key
    env_file = REPO_ROOT / ".env"
    if not env_file.is_file():
        return None
    for line in env_file.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        if name.strip().removeprefix("export ").strip() == "POLLINATIONS_API_KEY":
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
                value = value[1:-1]
            return value.strip() or None
    return None


def find_model(wanted: str) -> dict:
    models = get_json(MODELS_URL, timeout=30)
    for m in models:
        if wanted == m.get("name") or wanted in (m.get("aliases") or []):
            return m
    image_models = sorted(m["name"] for m in models if m.get("category") == "image")
    fail(f"model {wanted!r} is not listed at {MODELS_URL}. Image models now: {', '.join(image_models[:20])} ...")


def check_size(width: int, height: int) -> None:
    if width < MIN_SIDE or height < MIN_SIDE:
        fail(f"width and height must be at least {MIN_SIDE} px (got {width}x{height})")
    if width * height > MAX_PIXELS:
        fail(f"{width}x{height} = {width * height} px exceeds the {MAX_PIXELS} px limit; "
             "for 16:9 use at most 2048x1152 (1280x720 or 1536x864 are usual)")


def error_message(status: int, headers: dict, body: bytes) -> str:
    code, text = "", body[:500].decode("utf-8", "replace")
    try:
        err = json.loads(body).get("error") or {}
        code, text = err.get("code", ""), err.get("message", text)
    except (ValueError, AttributeError):
        pass
    advice = {
        400: "a request parameter is invalid; check width/height (>= 256, <= 2,359,296 px total), seed and model.",
        401: "the API key is missing or invalid. Create a secret key (sk_...) at https://enter.pollinations.ai/keys "
             "and put it in .env as POLLINATIONS_API_KEY=sk_... (never in the URL or a committed file).",
        402: "the key has no balance left (INSUFFICIENT_BALANCE or KEY_BUDGET_EXHAUSTED). Top up or raise the "
             "key budget at https://enter.pollinations.ai, then rerun the same command.",
        403: "this key is not allowed to use the model; allow it in the key settings at "
             "https://enter.pollinations.ai/keys or choose another model.",
        422: "the prompt was rejected by the content policy; rephrase it.",
        429: "rate limited; wait and retry.",
    }.get(status, "the service failed; retry later." if status >= 500 else "unexpected response.")
    return f"HTTP {status}{f' {code}' if code else ''}: {text}\n  -> {advice}"


def generate(url: str, key: str, retries: int = 3) -> tuple[dict, bytes]:
    headers = {"Authorization": f"Bearer {key}", "Accept": "image/*"}
    for attempt in range(1, retries + 2):
        try:
            status, resp_headers, body = http_get(url, headers, timeout=TIMEOUT)
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            # The identical URL joins the running job server-side, so a retry is not billed twice.
            if attempt > retries:
                fail(f"network error or timeout after {attempt} attempts: {exc}")
            print(f"note: {exc}; retrying the identical request ({attempt}/{retries})", file=sys.stderr)
            time.sleep(5 * attempt)
            continue
        if status == 200:
            return resp_headers, body
        if (status == 429 or status >= 500) and attempt <= retries:
            wait = 5 * attempt
            if status == 429:
                try:
                    wait = max(1, int(float(resp_headers.get("retry-after", wait))))
                except ValueError:
                    pass
            print(f"note: HTTP {status}; retrying in {wait} s ({attempt}/{retries})", file=sys.stderr)
            time.sleep(wait)
            continue
        fail(error_message(status, resp_headers, body))
    fail("unreachable")


def main() -> int:
    setup_console()
    parser = argparse.ArgumentParser(
        description="Generate an image via Pollinations (default model Z-Image Turbo) into a deck's assets "
                    "folder and append a record to that deck's assets/credits.json.",
        epilog="Key: env POLLINATIONS_API_KEY or POLLINATIONS_API_KEY=... in the repo-root .env. "
               "Same prompt + same seed returns the cached image; change --seed for a new one.")
    parser.add_argument("prompt", nargs="?", help="long, concrete, positive description (English); no text to render "
                                       "except short English words")
    parser.add_argument("--out",
                        help="decks/<slug>/assets/<name>; the extension is taken from the response Content-Type")
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument("--seed", type=int, default=0, help="default 0; vary it to get a different image")
    parser.add_argument("--model", default="zimage", help="model name or alias (default: zimage)")
    parser.add_argument("--safe", action="store_true", help="ask the service for its safe-content filter")
    parser.add_argument("--dry-run", action="store_true",
                        help="print the request URL (without the key) and the planned credits record; no request")
    parser.add_argument("--list-models", action="store_true",
                        help="list the image models (name, aliases, price, health) and exit; needs no key")
    args = parser.parse_args()

    if args.list_models:
        for m in get_json(MODELS_URL, timeout=30):
            if m.get("category") != "image":
                continue
            price = (m.get("pricing") or {}).get("completionImageTokens", "?")
            health = (m.get("health") or {}).get("status", "unknown")
            flags = " paid-only" if m.get("paid_only") else ""
            print(f"{m['name']}  aliases={','.join(m.get('aliases') or []) or '-'}  price={price}  "
                  f"health={health}{flags}")
        return 0
    if not args.prompt or not args.out:
        parser.error("a prompt and --out are required (or use --list-models)")
    prompt = " ".join(args.prompt.split())
    if not prompt:
        fail("the prompt is empty")
    check_size(args.width, args.height)

    model = find_model(args.model)
    health = (model.get("health") or {}).get("status", "unknown")
    if health not in ("healthy", "unknown"):
        print(f"warning: model {model['name']} health is {health!r}; the request may fail", file=sys.stderr)
    if model.get("paid_only"):
        print(f"note: {model['name']} is paid-only", file=sys.stderr)
    price = (model.get("pricing") or {}).get("completionImageTokens")

    params = {"model": model["name"], "width": args.width, "height": args.height, "seed": args.seed}
    if args.safe:
        params["safe"] = "true"
    url = f"{BASE}/image/{urllib.parse.quote(prompt, safe='')}?{urllib.parse.urlencode(params)}"

    deck_dir, credits_path = deck_paths(Path(args.out))
    record = {
        "file": None,
        "kind": "generated",
        "provider": "Pollinations",
        "model": model["name"],
        "prompt": prompt,
        "seed": args.seed,
        "width": args.width,
        "height": args.height,
        "date": today(),
        "license": LICENCE_NOTE if model["name"] == "tongyi-mai/z-image-turbo" else
                   f"AI-generated via Pollinations ({model.get('title') or model['name']}); "
                   "check the model's licence before publishing",
    }

    if args.dry_run:
        record["file"] = relative_to_deck(output_path(args.out, "jpg"), deck_dir) + "  (extension from Content-Type)"
        print(f"model: {model['name']} (health: {health}; price per image: {price} pollen)")
        print(f"request: GET {url}")
        print("header: Authorization: Bearer <POLLINATIONS_API_KEY>")
        print(f"key available: {'yes' if read_key() else 'no'}")
        print(f"credits file: {credits_path}")
        print("planned record:")
        print(json.dumps(record, ensure_ascii=False, indent=2))
        return 0

    key = read_key()
    if not key:
        fail("no API key. Create a secret key (sk_...) at https://enter.pollinations.ai/keys and add the line "
             "POLLINATIONS_API_KEY=sk_... to .env at the repository root (git-ignored), or export it in the "
             "environment.", code=2)

    headers, body = generate(url, key)
    ext = ext_for(headers.get("content-type"))
    if not ext:
        fail(f"the response is not an image (Content-Type: {headers.get('content-type')!r})")
    out = output_path(args.out, ext)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(body)
    used = headers.get("x-model-used")
    if used and used != model["name"]:
        print(f"warning: the service used {used} instead of {model['name']}", file=sys.stderr)
        record["model"] = used
    record["file"] = relative_to_deck(out, deck_dir)
    append_credit(credits_path, record)
    print(f"saved {out.as_posix()} ({len(body)} bytes, {headers.get('content-type')})")
    print(f"credits: {credits_path.as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
