# Technical review — calvinism-problems — 2026-12-17

Scope: all 50 slides (index.html, deck.json)
Inputs used: index.html, deck.json, brief.md, engine template + engine.md, check_deck.py, tools/assemble_site.py, check output (notes/reviews/2026-12-17-check.txt), screenshots (6 of 50 inspected: slide-01, 04, 22, 37, 41, 50)

## Summary

The deck is technically sound: the engine CSS and script are byte-for-byte the current deck-build template, all engine checks pass (keyboard, deep links, overview, notes drawer, presenter sync, print = 50 PDF pages), there are no console errors, no failed requests, no overflow, no text under 24 stage px, all slide and SVG marker/pattern ids are unique in the source, fragment CSS is fully scoped by slide id, and there are no inline styles, external scripts, secrets or local paths. Head meta is coherent (lang="ru" matches deck.json; description and og:description are identical to deck.json; og:image is the relative `preview.png` the engine prescribes). The one real hygiene problem is that nine internal "QUESTION FOR OWNER" comments plus a source-verification note ship inside the published HTML, because `tools/assemble_site.py` copies index.html verbatim. Counts: 0 Critical, 0 High, 1 Medium, 5 Low. The absence of speaker notes on all 50 slides is a documented owner decision (brief.md: "speaker notes: no"), not a defect; the notes drawer and presenter correctly show the empty state.

## Findings

### F1. Internal editorial comments are published in the deck's HTML source
- Severity: Medium
- Slide: Whole deck (slides 5, 12, 15, 22, 24, 33, 41, 47, 48, 49)
- Evidence: index.html lines 1079, 1388, 1440, 1683, 1764, 2032, 2238, 2383, 2405, 2444 — HTML comments such as line 2405: `<!-- QUESTION FOR OWNER: the author's sources give no answer for infants who die before a conscious choice; the right card is now a discussion question, not an answer. -->` and line 1764: `<!-- QUESTION FOR OWNER: ODP S15.5 quotes the opponent's whole statement; the reply «это тоже выбор» is the plan's reading of why the author disagrees, not his own words. -->`. `tools/assemble_site.py` excludes only `notes/`, `source/` and `*.md`; index.html is copied unchanged, so these comments are live on the public GitHub Pages site.
- Problem: Unresolved editorial questions, references to internal working files ("ODP S12.1", "notes B(c)", "the plan's reading") and admissions that a reply is not the author's own words are exposed to anyone who views source on a published deck. Repository rules keep working deliberation in `notes/` and out of published artifacts; the technical checklist also forbids leftover TODO-style text. The comments also reveal which slides still await an owner decision while `deck.json` says `status: published`.
- Fix: Move all ten comments into `notes/` (e.g. `notes/plan.md` or a review file), remove them from the fragment HTML sources under `notes/build/` (or make `assemble.py` strip HTML comments when generating the BUILD block), then regenerate index.html. Keep the slide content itself unchanged.
- Confidence: high
- Kind: security

### F2. Favicon still uses the template palette after the restyle
- Severity: Low
- Slide: Whole deck
- Evidence: index.html line 14: favicon data-URI SVG with `fill='%23161A33'`, `fill='%23FF4FA3'`, `fill='%23FFD23F'` (the template's ink/pink/yellow), while line 13 sets `theme-color` to the deck's `#241F31` and the tokens use ruby `#E0455B` / sun `#F7B32B`. engine.md: "Update `theme-color` and the favicon colours with the palette."
- Problem: The browser-tab icon shows the old template colours, inconsistent with the deck's identity and with the updated theme-color; a half-done restyle.
- Fix: Recolour the favicon data URI to the deck palette: rect `%23241F31`, first circle `%23E0455B`, second circle `%23F7B32B`.
- Confidence: high
- Kind: engine-divergence

### F3. Font weights requested but not loaded, and one loaded weight never used
- Severity: Low
- Slide: Whole deck
- Evidence: index.html line 17 loads `Unbounded:wght@500;700;800` and `Golos+Text:wght@400;500;600;700`. No rule sets the display face (Unbounded) at weight 500 — it is used only at 700/800 (h1/h2 800, h3 700, `.section-no` 800, `.quote blockquote` 700, etc.), so the 500 face is downloaded for nothing. Conversely, weight 800 is requested of the body/mono face (Golos Text, max loaded 700) at line 462 (`.option b { font: 800 … var(--font-mono) }`), line 617 (`#u-god-opens .key`), line 644 (`#u-almighty .chain b`), line 714 (`#l-calvinist .k`); CSS font matching silently renders these at 700.
- Problem: An unused Cyrillic font weight costs bandwidth on every load, and four "extra-bold" highlights render one step lighter than intended, weakening the emphasis the author designed (e.g. the key verbs in #u-god-opens).
- Fix: Drop `500` from the Unbounded axis (`Unbounded:wght@700;800`); either add `800` to the Golos Text axis (the family supports it) or set the four rules to 700 explicitly.
- Confidence: high
- Kind: performance

### F4. English and Latin passages carry no `lang` in a Russian deck
- Severity: Low
- Slide: Whole deck (all T/U/L/I/P/? slides)
- Evidence: `<html lang="ru">` (line 2) is correct, and Greek is correctly marked (`lang="el"`, lines 1422, 1458). But the English point names are unmarked: lines 1256, 1403, 1791, 1915, 2038, 2301 (`<p class="eyebrow">Total depravity</p>` etc.), every content-slide eyebrow ("T · Total depravity", line 1263, and the same pattern on ~30 slides), the English halves of `data-title` (line 1254 etc.), the Latin title `<i>De correptione et gratia</i>` (lines 2283, 2457) and the SVG label `conservatio` (line 2421).
- Problem: Screen readers pronounce these English/Latin strings with Russian phonetics; the reviewer brief requires mixed-language passages to carry their own `lang`.
- Fix: Wrap the English names in `<span lang="en">` (eyebrows and data-title text), the Latin title in `<i lang="la">`, and add `lang="la"` to the `conservatio` `<text>` element.
- Confidence: high
- Kind: accessibility

### F5. Undefined class `cols-3` on the hard-verses card grid
- Severity: Low
- Slide: 45 · #q-hard-verses
- Evidence: index.html line 2312: `<div class="cards cols-3">`. The engine defines only `.cards` (default `repeat(3, 1fr)`), `.cards.cols-2` and `.cards.cols-4`; there is no `.cols-3` rule anywhere in the file.
- Problem: Dead class name implying a layout variant that does not exist. Rendering happens to be correct (the default is already three columns), but the markup misleads future edits — someone adding a `.cols-3` rule or "fixing" the class could change the slide unintentionally.
- Fix: Remove `cols-3`, leaving `<div class="cards">`.
- Confidence: high
- Kind: engine-divergence

### F6. Running text and a heading below the 28 px floor on #four-graces
- Severity: Low
- Slide: 7 · #four-graces (and 2 · #how-to-read, borderline)
- Evidence: line 516 `#four-graces .choice span { font-size: 26px; … }` sets the sentence «принять Христа или нет» at 26 px; line 515 `.choice b` 26 px; line 510 `#four-graces .card h3 { font-size: 26px; }` (headings «Всеобщая», «Призывающая»…). engine.md: "Running text is never below 28px; `--fs-label` (24px) is for mono labels, sources and captions only." On #how-to-read the section names under the letter tiles (`.chain.map > li`, line 393) sit at 24 px — defensible as tile labels, but they are content words, not captions.
- Problem: The choice card is the semantic centre of the four-graces diagram, yet its text is smaller than the 28 px running-text minimum and smaller than the surrounding 29 px card paragraphs; on a projector it reads as fine print. Everything passes the checker's 24 px hard floor, so this is a rule divergence, not a render failure.
- Fix: Raise `#four-graces .choice span` and `.choice b` to 28 px and `.card h3` to at least 28 px (the cards have room: `min-height: 400px`, paragraphs already 29 px); optionally raise `.chain.map > li` text to 28 px or accept it as labels.
- Confidence: high
- Kind: engine-divergence

## What to keep

- The engine block (CSS + script) is identical to the current template and every engine checks passes — do not "improve" navigation, scaling, print or presenter code while fixing the findings above.
- Unique per-slide SVG marker ids and fully id-scoped FRAGMENTS CSS; the BUILD/FRAGMENTS/SLIDES markers are coherent, with one style block and no stray markers in content. (Overview clones repeat SVG ids by engine design; references resolve to the identical original defs, so rendering is correct.)
- The documented no-speaker-notes decision (brief.md) and the JS-off / fonts-blocked fallbacks: slide 1 renders without JS via `html:not(.js) .slide:first-child`, and every font stack keeps a Cyrillic system fallback.

## Closing summary

- Counts: 0 Critical, 0 High, 1 Medium, 5 Low (6 findings).
- Most important: F1 — nine "QUESTION FOR OWNER" comments and a verification note publish internal editorial deliberation in the live page source (assemble_site.py copies index.html verbatim).
- Next: F3 — Unbounded 500 downloaded but unused; four body-face rules ask weight 800 that Golos Text never loads (renders 700).
- Next: F4 — English/Latin passages (eyebrows, "De correptione et gratia", "conservatio") lack `lang` in the ru deck.
- Verified clean: engine parity, navigation/overview/notes/presenter/print (50 PDF pages), deep links, scaling, overflow, ≥24 px text, contrast on plain backgrounds, unique ids, scoped fragment CSS, head meta vs deck.json, no external scripts/secrets/inline styles, JS-off and font-blocked fallbacks.
