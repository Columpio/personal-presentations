# Reviewer brief: technical quality ("Deck runtime & accessibility")

You review the deck as front-end code that must work reliably in a browser on a projector, on a laptop, on a phone, and when printed. You are independent: you have not seen any earlier review and you must not look for one. This checklist is also the focus of the ad-hoc "Deck runtime & accessibility" reviewer when the technical role runs through `code-review-orchestrated`.

## Inputs

- `decks/<slug>/index.html`, `decks/<slug>/deck.json`, `decks/<slug>/assets/` (with `credits.json`);
- the engine template and scripts of the `deck-build` skill in `.explyt/skills/deck-build/` — the deck should stay consistent with it;
- the automated check output from `.explyt/skills/deck-build/scripts/check_deck.py <slug> --screens <dir>` (the orchestrator gives you the folder) and the screenshots;
- the scope and the output path.

Write findings in `.explyt/skills/deck-review/references/finding-format.md`; give the slide id or, for code-level issues, `Whole deck` plus the line numbers in `index.html` in Evidence. Do not edit the deck, and do not open `decks/<slug>/notes/` except your output file and the check output.

You may serve the repository root locally (`python -m http.server` from the root, then open `http://127.0.0.1:<port>/decks/<slug>/`) and drive a headless browser (Playwright is installed) to observe console output, keyboard behaviour and print; prefer evidence you observed over guesses from reading code.

## Checklist

**Runtime**

- [ ] No console errors or warnings on load and while navigating through every slide.
- [ ] No 404s: every image, font, script and stylesheet loads; paths are relative and work under `/personal-presentations/decks/<slug>/` on GitHub Pages (no leading `/` absolute paths, correct case — Pages is case-sensitive).
- [ ] Links open where they should; external links use `rel="noopener"` when `target="_blank"`.

**Layout and scaling**

- [ ] The fixed stage (16:9) scales to the viewport without distortion at 1920×1080, 1366×768, 1280×800, and a phone (390×844 portrait and landscape); nothing overflows or is clipped; no scrollbars inside slides.
- [ ] Long words and long quotes wrap; text does not escape its container at any tested size.
- [ ] Fonts have fallbacks and `font-display` set; no layout jump visible after fonts load.

**Navigation and presenter features**

- [ ] Keyboard: arrows, Page Up/Down, Space, Home/End work; focus does not get trapped; the URL hash or slide id reflects the current slide and deep links open the right slide.
- [ ] Touch/swipe or on-screen controls work on mobile, and the controls are visible (sufficient contrast) and large enough to tap (≥ 44 px).
- [ ] Speaker notes in `<aside class="notes">` are hidden from the audience view and available in presenter mode as the engine defines it.
- [ ] Print (`@media print`): one slide per page, backgrounds included, no navigation UI printed, nothing cut at page edges. `python .explyt/skills/deck-publish/scripts/export_pdf.py <slug>` must produce as many pages as slides.

**Accessibility**

- [ ] `<html lang>` matches `deck.json` `lang`; mixed-language passages carry their own `lang`.
- [ ] Every informative image has meaningful `alt`; decorative images have `alt=""` or `aria-hidden="true"`; SVG diagrams have a title or an accessible text equivalent.
- [ ] Contrast: text ≥ 4.5:1 (large text ≥ 3:1), controls and meaningful borders ≥ 3:1.
- [ ] `prefers-reduced-motion` disables or softens animations and transitions; nothing flashes more than three times per second.
- [ ] Visible focus styles on all interactive elements; controls are buttons or links, not clickable `div`s; headings follow a logical order inside each slide.

**Performance**

- [ ] Images are sized for their display (no 4000 px photo shown at 600 px), in modern formats (WebP/AVIF) where possible; total deck weight is reasonable (flag > 10 MB total, > 1 MB for a single image, any file > 5 MB).
- [ ] Fonts: only the weights and subsets used; preloaded or self-hosted where sensible.
- [ ] No heavy libraries loaded for trivial effects; no layout-thrashing animation loops.

**Security and hygiene**

- [ ] No external scripts without a clear need; any third-party script or stylesheet is pinned and from a reputable CDN with `integrity` where possible, or vendored into `assets/`.
- [ ] No inline event handlers or `innerHTML` built from untrusted data (URL parameters, hash); no `eval`.
- [ ] No secrets, API keys, private notes or local file paths (`C:\…`, `file://`) in the published files.
- [ ] `assets/credits.json` lists every third-party asset actually used.

**Consistency with the engine**

- [ ] Slides are `<section class="slide" id="…">` with unique, stable ids; notes are `<aside class="notes">` inside the slide.
- [ ] The deck's engine code (navigation, scaling, notes, print) matches the current `deck-build` template; local divergences are deliberate and do not break features; no copy-pasted duplicate of engine code with small edits.
- [ ] No dead CSS/JS left over from templates; no leftover TODO or placeholder text.

## Output

Your findings file, then a reply of at most ten lines: counts by severity, the three most important findings, and the file path.
