---
name: deck-publish
description: 'Publishes a deck to the GitHub Pages gallery — validates metadata, preview and catalog, checks that no private files or secrets ship, commits, pushes and confirms the live URL. Also exports a deck to PDF. Part of the presentations toolkit: reached through the `presentations` skill.'
when_to_use: 'Use when the user asks to publish, release, deploy or update a deck on the site, make a draft public, check the live page, enable GitHub Pages, or export a deck to PDF.'
---
# Publish a deck

> **Language.** Talk to the user in the user's language. Commit messages, file names and commands stay in English.

**Goal:** the deck is live at `https://columpio.github.io/personal-presentations/decks/<slug>/` with a current preview and catalog entry, and nothing private went with it.

**Main rule:** every check below runs before the commit, and a failed check stops the publication until it is fixed. Pushing follows `AGENTS.md`: in this repository it is automatic once every check passes. Pushing to `main` deploys to the public site, so the checks are the gate.

All commands run from the repository root. `<slug>` is the deck folder name under `decks/`.

## Steps

### 1. Confirm what to publish

Resolve the slug and whether the deck should be **public** or stay a **draft**. If the user did not say, ask one structured question (public / keep as draft / only export a PDF). If the user asked only for a PDF, skip to "Export to PDF".

*Done when:* the slug exists as `decks/<slug>/index.html` and the target status is known.

### 2. Set the status in `deck.json`

- Public: `"status": "published"` (a missing `status` also counts as published).
- Draft: `"status": "draft"`. A draft is still deployed and reachable by its URL, but the gallery hides it unless the page is opened with `?drafts=1`. Tell the user this: a draft is unlisted, not private.

Check the rest of `deck.json` while you are there: `title`, `description`, `lang`, `date` (`YYYY-MM-DD`), `mode` (`discussion` | `talk` | `chill`) are required; `tags`, `audience`, `duration_min` are optional. `description` is what the gallery card shows — make sure it says what the deck is about, in the deck's language.

*Done when:* `deck.json` has the intended status and the required fields.

### 3. Regenerate the preview and the catalog, then validate

```bash
python tools/build_catalog.py --thumbs <slug>   # renders decks/<slug>/preview.png
python tools/build_catalog.py                   # rewrites decks/catalog.json
python tools/build_catalog.py --check           # the same check CI runs
python .explyt/skills/deck-build/scripts/check_deck.py <slug>
```

Open `decks/<slug>/preview.png` and look at it: it must show the title slide fully rendered (fonts loaded, no half-finished animation, nothing cut off). If it does not, fix the deck with the `deck-build` skill and render again.

*Done when:* `--check` prints `OK`, `check_deck.py` reports no errors, and the preview looks right. Warnings from `check_deck.py` go to the user; errors block publication.

### 4. Check what would be published

```bash
python tools/assemble_site.py --out _site
```

`--out` must be a folder inside the repository; `_site/` is git-ignored. Inspect the output:

- the list of `excluded private:` lines covers `decks/<slug>/brief.md`, `source/`, `notes/` and any other `*.md` in the deck;
- `find _site/decks/<slug> -type f` contains only `index.html`, `deck.json`, `preview.png` and `assets/…` (with `assets/credits.json` if the deck uses third-party images);
- nothing under `_site/` contains secrets: `grep -rIl -E "sk_[A-Za-z0-9]{16,}|POLLINATIONS_API_KEY|api[_-]?key|BEGIN [A-Z ]*PRIVATE KEY" _site` should print nothing that is a real value.

Delete `_site/` afterwards (`rm -rf _site`).

- every image file under `_site/decks/<slug>/assets/` has a record in `credits.json` unless it is the author's own work (`kind: own`), and every record points at a file that exists.

*Done when:* the assembled deck folder holds only publishable files, no secrets, and credits match the images.

### 5. Check the working tree before committing

```bash
git status --short
git diff --stat
```

- **Secrets:** no `.env` (only `.env.example` with empty values), no `*.pem`, `*.key`, `id_*`, tokens or credentials files are staged or untracked-and-about-to-be-added. If one shows up, stop and tell the user; do not add it.
- **Size:** list files over 5 MB that would be committed and warn the user (GitHub Pages and git history both suffer; suggest compressing images to WebP/AVIF or resizing):
  ```bash
  git ls-files -mo --exclude-standard -z | xargs -0 -r du -k 2>/dev/null | awk '$1 > 5120 {print $1 " KB\t" $2}'
  ```
- **Scope:** only the deck's files, `decks/catalog.json` and changes the user asked for. Unrelated edits are left out of the commit and mentioned to the user.

*Done when:* the files to commit are known, none is a secret, large files are reported.

### 6. Commit

Stage the deck's files explicitly (`git add decks/<slug> decks/catalog.json`), not `git add -A`. Write a clear English message, for example `Publish deck: <slug>` or `Update deck <slug>: fix scripture references on slides 7-9`. `brief.md` and `notes/` are committed but never deployed to the site; `source/` is git-ignored and never committed.

*Done when:* `git log -1 --stat` shows the intended files.

### 7. Push

Push when `AGENTS.md` says pushing is automatic (it does here) or the user asked to; otherwise report that the commit is ready and ask.

Before the first push, check `git remote -v`. If there is no `origin`, stop and ask the user: creating or connecting the GitHub repository is the user's decision.

```bash
git push origin main
```

*Done when:* the push succeeded, or the user has been told the commit waits for permission.

### 8. Watch the deployment and verify the live URL

```bash
gh run list --workflow pages.yml --limit 3
gh run watch <run-id> --exit-status
```

If the run fails, read the log (`gh run view <run-id> --log-failed`), fix the cause, and repeat from step 3. A failing `Check catalog and deck metadata` step means the committed catalog is stale or a `deck.json` is invalid.

After a successful run, verify the page (the CDN may need up to a minute):

```bash
curl -s -o /dev/null -w "%{http_code}\n" https://columpio.github.io/personal-presentations/decks/<slug>/
curl -s -o /dev/null -w "%{http_code}\n" https://columpio.github.io/personal-presentations/decks/<slug>/preview.png
```

Both must return `200`. For a public deck, also open the gallery `https://columpio.github.io/personal-presentations/` and confirm the card is there.

*Done when:* the deck URL returns 200.

## Enable GitHub Pages once

The workflow `.github/workflows/pages.yml` deploys with `actions/deploy-pages`, so Pages must use the **GitHub Actions** source. Check the current setting:

```bash
gh api repos/Columpio/personal-presentations/pages
```

- `404 Not Found` — Pages is off. Enable it:
  ```bash
  gh api -X POST repos/Columpio/personal-presentations/pages -f build_type=workflow
  ```
- It exists but `"build_type": "legacy"` — switch it:
  ```bash
  gh api -X PUT repos/Columpio/personal-presentations/pages -f build_type=workflow
  ```

The response's `html_url` should be `https://columpio.github.io/personal-presentations/`. Enabling Pages changes repository settings: do it only when the user asked to publish or to set up the site, and say that you did it. On a private repository Pages needs a paid plan; if the API refuses, tell the user rather than changing the repository's visibility.

## Export to PDF

```bash
python .explyt/skills/deck-publish/scripts/export_pdf.py <slug> [--out FILE.pdf]
```

The script serves the repository root on a temporary local server, opens the deck in headless Chromium (bundled, then Chrome, then Edge) with print media and writes a 16:9 PDF, 1920×1080 px per page, with backgrounds. The deck's `@media print` rules decide page breaks; the `deck-build` engine prints one slide per page. The default output is `<system temp dir>/<slug>.pdf`. Give the user the path. PDFs are not committed unless the user asks.

The script compares the PDF page count with the number of `<section class="slide">` elements and exits with code 2 if they differ — that means the print stylesheet splits or merges slides; fix the deck's print rules rather than ignoring the warning. `--file PATH.html` exports an arbitrary HTML file instead of a deck.

## Leave to the user

- Whether a deck becomes public (`status`).
- Creating, renaming or changing the visibility of the GitHub repository.
- Anything found in the secrets check: what to do with a leaked key (rotate it) is the user's call.
- Committing PDFs or files over 5 MB.

## Output

A short report in the user's language:

- the live URL (or "commit ready, not pushed" with the commit hash);
- status: public or draft (with the `?drafts=1` note for drafts);
- check results: catalog, `check_deck.py` (warnings listed), private files excluded, secrets and size;
- the deployment run and the HTTP status of the deck URL;
- the PDF path, if one was exported.

## Don't

- Don't force-push or rewrite history on `main` without an explicit request.
- Don't use `git add -A` or `git add .` — it can pick up `.env`, scratch files and unrelated work.
- Don't skip `--check` or ship a stale `decks/catalog.json`: CI fails on it and the gallery shows stale cards.
- Don't treat a draft as private: its URL is public.
