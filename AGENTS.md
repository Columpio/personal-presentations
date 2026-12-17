# AGENTS.md

A personal collection of HTML presentations by Yurii Kostyukov, published as a GitHub Pages site with a searchable gallery: https://columpio.github.io/personal-presentations/

## Language

Everything in the repository is in English: code, comments, skills, this file, commit messages, the README, GitHub metadata, the gallery UI. The only exception is the content of a deck (slides, `deck.json` title and description), which is in the language its brief names. Talk to the owner in the language he writes in.

## Start here for any presentation task

Load the `presentations` skill (`.explyt/skills/presentations/`). It routes every request — create, import, restructure, design, build, edit, images, review, publish, export — to the specialised `deck-*` skills and the vendored ones in `.explyt/skills/third-party/` (provenance and update procedure in `THIRD_PARTY.md` there). Do not hand-roll a deck without it.

## Layout

```text
index.html, site/            Gallery home page (reads decks/catalog.json; no build step)
404.html
decks/catalog.json           Generated manifest of all decks — never edit by hand
decks/<slug>/                One deck; slug matches ^[a-z0-9]+(-[a-z0-9]+)*$
  index.html                 The deck: one self-contained file, each slide <section class="slide" id="...">
  deck.json                  Metadata: title, description, lang, date, mode, tags, audience, duration_min, status
  preview.png                Screenshot of slide 1 (1280x720) shown in the gallery
  assets/                    Images and SVG used by the deck; credits.json records every image's source/licence
  brief.md                   Working file, not deployed: audience, mode, language, length, goals (deck-brief)
  notes/                     Working files, not deployed: plan.md, style.md, reviews/; notes/import/ (extraction of the source) is git-ignored
  source/                    NOT COMMITTED (git-ignored): original ODP/PPTX/recordings
tools/build_catalog.py       Catalog build / --check / --thumbs (preview screenshots)
tools/assemble_site.py       Copies the publishable files into _site/ (used by CI)
.github/workflows/pages.yml  Checks the catalog, assembles and deploys to Pages on push to main
.explyt/skills/              Agent skills (presentations, deck-*, third-party/)
```

Working files (`brief.md`, any `*.md` in a deck folder, `notes/`, `source/`) are excluded from the deployed site by `tools/assemble_site.py`. `brief.md` and `notes/` are committed, and the repository is public, so they are readable on GitHub: keep anything confidential in `source/`, which is never committed.

## Deck metadata (`deck.json`)

`title`, `description`, `lang` (BCP-47), `date` (`YYYY-MM-DD`), `mode` (`discussion` | `talk` | `chill`) are required; `tags` (lowercase, unique), `audience`, `duration_min` (> 0), `status` (`draft` | `published`, default `published`) are optional. Unknown keys are errors. Drafts are hidden in the gallery unless the URL has `?drafts=1` — they are unlisted, not private.

Modes: `discussion` — a dense deck for a thoughtful audience, contradictions highlighted, hard questions on the slides, ideas visualised by design and diagrams rather than pictures; `talk` — an ordinary talk with meaningful pictures, a few memes and a few hard questions; `chill` — relaxed, memes welcome.

## Commands

Run from the repository root in Git Bash; Python 3.11+ (3.13 here) with `playwright` for screenshots and PDF.

```bash
python tools/build_catalog.py                 # rebuild decks/catalog.json (refuses to write if any deck is invalid)
python tools/build_catalog.py --check         # what CI runs: catalog up to date and every deck valid
python tools/build_catalog.py --thumbs <slug> # render decks/<slug>/preview.png (run the plain rebuild afterwards)
python -m http.server 8000                    # local preview at http://localhost:8000/ (file:// does not work)
python tools/assemble_site.py --out _site     # inspect exactly what will be published

python .explyt/skills/deck-build/scripts/new_deck.py <slug> --title "..." --lang ru --mode discussion
python .explyt/skills/deck-build/scripts/check_deck.py <slug> --screens <dir>   # overflow, icons, contrast, console errors, screenshots
python .explyt/skills/deck-import/scripts/extract.py <file.odp|pptx|pdf> --out <json> --md <md>
python .explyt/skills/deck-images/scripts/generate.py "<prompt>" --out decks/<slug>/assets/<name>
python .explyt/skills/deck-publish/scripts/export_pdf.py <slug>
```

A deck is done when `check_deck.py` passes, `build_catalog.py --check` passes after `--thumbs` and a rebuild, and the `deck-review` findings the owner wanted fixed are fixed.

## Rules

- **Edits to an existing deck are targeted.** Never regenerate or rewrite a whole deck file; change the slides concerned and keep slide `id`s stable (deep links use them).
- **Every slide carries an informative visual and every bullet its own SVG icon** (see `deck-visual-language`). A picture that could be removed without losing information is decoration.
- **Content belongs to the author.** Restructuring changes order, grouping, headlines and visual form, not the author's position. Wrong references, misquotes and typos are fixed and listed for the owner; contested arguments are raised as questions, never rewritten.
- **Images are credited.** Every downloaded or generated image gets a record in `decks/<slug>/assets/credits.json`, and decks with such images show credits. Never scrape Google Images.
- **Secrets:** the Pollinations key lives only in the environment variable `POLLINATIONS_API_KEY` or the git-ignored `.env` (template: `.env.example`). Never print it, put it in a URL, a file under version control, or a credits record.
- **Third-party skills** in `.explyt/skills/third-party/` are vendored copies; local changes are marked `<!-- local: ... -->`. Do not give a repository skill the name of a skill installed globally (for example `frontend-design`, `visual-explainer`): two skills with one name disable each other.
- **Commit and push without asking.** After finishing a change, commit with a clear English message and push to `main`; then watch the Pages run (`gh run watch`) and check the live URL. Known problem: pushes to `main` have not started the Pages workflow so far (cause not found; only `workflow_dispatch` runs exist) — if `gh run list --workflow pages.yml` shows no run for the new commit within half a minute, start it with `gh workflow run pages.yml --ref main`. Stage files explicitly; never commit `.env`, `source/` or files over 5 MB without a reason.
