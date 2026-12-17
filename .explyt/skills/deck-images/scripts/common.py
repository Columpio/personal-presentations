"""Shared helpers for the deck-images scripts: UTF-8 console, HTTP, licences and credits.json."""

from __future__ import annotations

import html
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path
from typing import NoReturn

USER_AGENT = "personal-presentations/1.0 (https://github.com/Columpio/personal-presentations)"
REPO_ROOT = Path(__file__).resolve().parents[4]
CREDITS_SCHEMA = "deck-credits/1"

# Licences accepted without --allow-license, keyed by normalised code.
ALLOWED_LICENSES = {"cc0", "pdm", "by", "by-sa"}
LICENSE_NAMES = {"cc0": "CC0", "pdm": "Public Domain Mark", "by": "CC BY", "by-sa": "CC BY-SA",
                 "by-nc": "CC BY-NC", "by-nd": "CC BY-ND", "by-nc-sa": "CC BY-NC-SA", "by-nc-nd": "CC BY-NC-ND"}


def setup_console() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except AttributeError:
            pass


def fail(message: str, code: int = 1) -> NoReturn:
    print(f"error: {message}", file=sys.stderr)
    raise SystemExit(code)


def _origin(url: str) -> tuple[str, str, int | None]:
    parts = urllib.parse.urlsplit(url)
    return parts.scheme, (parts.hostname or "").lower(), parts.port or {"http": 80, "https": 443}.get(parts.scheme)


class _CredentialsStayOnOrigin(urllib.request.HTTPRedirectHandler):
    """urllib copies every header to the redirect target; keep Authorization on the host it was meant for."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is not None and new.has_header("Authorization") and _origin(newurl) != _origin(req.full_url):
            new.remove_header("Authorization")
            print(f"note: redirected to {_origin(newurl)[1]}; the Authorization header was not sent there",
                  file=sys.stderr)
        return new


_OPENER = urllib.request.build_opener(_CredentialsStayOnOrigin)


def http_get(url: str, headers: dict | None = None, timeout: float = 60) -> tuple[int, dict, bytes]:
    """GET returning (status, lower-cased headers, body) for both success and HTTP errors.

    Redirects are followed, but an Authorization header is sent only to the scheme, host and port of `url`.
    """
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, **(headers or {})})
    try:
        with _OPENER.open(req, timeout=timeout) as resp:
            return resp.status, {k.lower(): v for k, v in resp.headers.items()}, resp.read()
    except urllib.error.HTTPError as err:
        return err.code, {k.lower(): v for k, v in (err.headers or {}).items()}, err.read() or b""


def get_json(url: str, timeout: float = 60) -> dict | list:
    try:
        status, _, body = http_get(url, {"Accept": "application/json"}, timeout)
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        fail(f"network error for {url}: {exc}")
    if status != 200:
        fail(f"HTTP {status} from {url}: {body[:300].decode('utf-8', 'replace')}")
    return json.loads(body.decode("utf-8"))


def strip_html(value: str | None) -> str:
    if not value:
        return ""
    # Commons hides duplicate names in display:none spans.
    value = re.sub(r'<span[^>]*display:\s*none[^>]*>.*?</span>', "", value, flags=re.S | re.I)
    value = re.sub(r"<[^>]+>", "", value)
    return re.sub(r"\s+", " ", html.unescape(value)).strip()


def normalize_license(name: str | None) -> str:
    """Map an Openverse code or a Commons LicenseShortName to a short code (cc0, pdm, by, by-sa, ...)."""
    if not name:
        return "unknown"
    s = name.strip().lower()
    if s in LICENSE_NAMES:
        return s
    if s.startswith("cc0") or s.startswith("cc-zero"):
        return "cc0"
    if s.startswith("public domain") or s in ("pd", "pdm", "pdm-owner") or s.startswith("pd-") or s.startswith("pd "):
        return "pdm"
    m = re.match(r"^cc[- ]((?:by)(?:[- ](?:nc|nd|sa))*)\b", s)
    if m:
        return m.group(1).replace(" ", "-")
    return "other"


def license_label(code: str, version: str | None = None, raw: str | None = None) -> str:
    if raw and code not in ("cc0", "pdm", "by", "by-sa", "by-nc", "by-nd", "by-nc-sa", "by-nc-nd"):
        return raw
    if code == "pdm":
        return raw if raw and raw.lower().startswith("public domain") else "Public Domain Mark"
    label = LICENSE_NAMES.get(code, raw or code)
    if version and code != "pdm":
        label += f" {version}"
    return label


def license_allowed(code: str, raw: str | None, allow: list[str]) -> bool:
    if code in ALLOWED_LICENSES:
        return True
    wanted = {a.strip().lower() for a in allow}
    return code in wanted or (raw or "").strip().lower() in wanted


# ---------------------------------------------------------------- credits.json


def deck_paths(out: Path) -> tuple[Path, Path]:
    """Return (deck dir, credits.json) for an output path inside decks/<slug>/assets/."""
    resolved = out.resolve()
    for parent in resolved.parents:
        if parent.name == "assets":
            return parent.parent, parent / "credits.json"
    print(f"warning: {out} is not inside an assets/ folder; credits.json goes next to the image",
          file=sys.stderr)
    return resolved.parent, resolved.parent / "credits.json"


def relative_to_deck(path: Path, deck_dir: Path) -> str:
    try:
        return path.resolve().relative_to(deck_dir.resolve()).as_posix()
    except ValueError:
        return path.resolve().as_posix()


def append_credit(credits_path: Path, record: dict) -> None:
    if credits_path.exists():
        data = json.loads(credits_path.read_text(encoding="utf-8"))
    else:
        data = {"schema": CREDITS_SCHEMA, "images": []}
    images = [r for r in data.setdefault("images", []) if r.get("file") != record["file"]]
    if len(images) != len(data["images"]):
        print(f"note: replaced the existing credits record for {record['file']}", file=sys.stderr)
    images.append(record)
    data["images"] = images
    credits_path.parent.mkdir(parents=True, exist_ok=True)
    credits_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def today() -> str:
    return date.today().isoformat()


EXT_BY_TYPE = {"image/jpeg": "jpg", "image/jpg": "jpg", "image/png": "png", "image/webp": "webp",
               "image/gif": "gif", "image/svg+xml": "svg", "image/avif": "avif", "image/tiff": "tif"}


def ext_for(content_type: str | None) -> str | None:
    if not content_type:
        return None
    return EXT_BY_TYPE.get(content_type.split(";")[0].strip().lower())


def output_path(out: str, ext: str) -> Path:
    """Use the extension from the real content type; warn if --out named a different one."""
    p = Path(out)
    known = {"." + e for e in EXT_BY_TYPE.values()} | {".jpeg"}
    if p.suffix.lower() in known:
        if p.suffix.lower().lstrip(".") not in (ext, "jpeg" if ext == "jpg" else ext):
            print(f"note: the server sent .{ext}, so the file is saved as {p.with_suffix('.' + ext).name}",
                  file=sys.stderr)
        return p.with_suffix("." + ext)
    return p.with_name(p.name + "." + ext)
