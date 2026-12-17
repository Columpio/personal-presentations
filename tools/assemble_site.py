#!/usr/bin/env python3
"""Copy the publishable part of the repository into a static site folder.

The result contains only index.html, 404.html, site/, decks/ (without private
working files) and an empty .nojekyll. CI publishes it to GitHub Pages; run it
locally to inspect exactly what will be deployed:

  python tools/assemble_site.py            # writes _site/
  python tools/assemble_site.py --out DIR
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
TOP_LEVEL_FILES = ("index.html", "404.html")
TOP_LEVEL_DIRS = ("site", "decks")
# Private working files inside decks/<slug>/ that must never be published.
PRIVATE_DIRS = {"source", "notes"}
PRIVATE_SUFFIXES = {".md"}


def is_private(path: Path) -> bool:
    """True for decks/<slug>/source/, decks/<slug>/notes/ and any *.md inside a deck folder."""
    parts = path.relative_to(REPO_ROOT / "decks").parts
    if len(parts) < 2:
        return False  # decks/catalog.json, decks/.gitkeep
    if parts[1] in PRIVATE_DIRS:
        return True
    return path.is_file() and path.suffix.lower() in PRIVATE_SUFFIXES


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Assemble the GitHub Pages site into a folder.")
    parser.add_argument("--out", default="_site", help="output folder relative to the repository root (default: _site)")
    args = parser.parse_args(argv)

    out = (REPO_ROOT / args.out).resolve()
    if out == REPO_ROOT or REPO_ROOT not in out.parents:
        print(f"error: --out must be a subfolder of the repository, got {out}", file=sys.stderr)
        return 1
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)

    for name in TOP_LEVEL_FILES:
        shutil.copy2(REPO_ROOT / name, out / name)
    shutil.copytree(REPO_ROOT / "site", out / "site")

    skipped = []

    def ignore(directory: str, names: list[str]) -> list[str]:
        hidden = []
        for name in names:
            path = Path(directory) / name
            if is_private(path):
                hidden.append(name)
                skipped.append(path.relative_to(REPO_ROOT).as_posix())
        return hidden

    shutil.copytree(REPO_ROOT / "decks", out / "decks", ignore=ignore)
    (out / ".nojekyll").write_bytes(b"")

    files = sum(1 for p in out.rglob("*") if p.is_file())
    print(f"Assembled {files} file(s) into {out.relative_to(REPO_ROOT).as_posix()}/")
    for path in skipped:
        print(f"  excluded private: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
