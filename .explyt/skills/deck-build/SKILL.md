---
name: deck-build
description: "Builds or edits a deck as one self-contained HTML file on the repository's slide engine: creates it from the template, writes slides from the plan, adds speaker notes, passes the automated check. Part of the presentations toolkit: reached through the `presentations` skill."
when_to_use: "A brief and a slide plan exist and the slides must be written, or specific slides of an existing deck in decks/<slug>/ must be changed. Not for deciding what the deck says (deck-brief, deck-structure) or for judging the result (deck-review)."
---

# deck-build

**Goal:** turn an approved slide plan into `decks/<slug>/index.html`, a single HTML file that runs on the engine in `templates/deck.html` and passes `scripts/check_deck.py` with zero errors.

**Main rule:** every content slide makes one point: a headline that states the takeaway as a sentence, one focal visual that proves or shows it, and no bullet without its own icon. If the content does not fit the 1920x1080 stage, cut or split the slide. Never shrink text to make it fit.

Run all commands from the repository root. Read `references/engine.md` before you write or edit any slide: it lists the layouts, classes, tokens, keyboard map and what the checker enforces.

## Inputs that must exist

- `decks/<slug>/brief.md`: audience, mode (`discussion`, `talk` or `chill`), language, duration, goals. Produced by `deck-brief`.
- The slide plan from `deck-structure`: one entry per slide with its point and intended visual.

If either is missing, stop. Do not write them yourself; go back through the `presentations` skill.

## Steps

1. **Create or open the deck.** For a new deck:

   ```
   python .explyt/skills/deck-build/scripts/new_deck.py <slug> --title "..." --lang ru --mode discussion \
     --description "..." --date YYYY-MM-DD [--audience "..."] [--duration 30] [--tags a,b] [--blank]
   ```

   Take every value from the brief. Without `--blank` the file keeps the demo slides, one per layout: use them as the markup reference and replace them as you go. The folder may already hold `brief.md`, `notes/` and `source/`: the script keeps them and refuses only when `index.html` or `deck.json` exists; for an existing deck, open its `index.html` and follow "Editing an existing deck" below.
   *Done when* `decks/<slug>/` has `index.html`, `deck.json`, `assets/` and `notes/`, and `<html lang>` matches the brief.

2. **Set the design direction.** The template's default theme is a starting point, not the answer. Use `frontend-slides` for style discovery (it shows three real previews, has presets and anti-slop rules), `deck-visual-language` for per-slide visual patterns and icon rules, and `better-colors` / `better-typography` to choose values. Apply the result by editing the `DESIGN TOKENS` block at the top of `index.html`, not by overriding styles slide by slide.
   *Done when* the user has picked a direction, the tokens carry it, and the title slide plus one content slide look right in a screenshot.

3. **Write the slides one by one, in plan order.** For each slide: pick the layout that matches the shape of the content (comparison, sequence, timeline, claim and objection, parts of a whole), write the assertion headline, build the one focal visual, then add only the text the visual needs. Give the `<section>` a stable id (`s-<topic>`). Bullets go in `<ul class="icon-list">`, each `<li>` starting with its own inline SVG icon that depicts that bullet; no icon is repeated in the deck. Find real icon names with `suggest-lucide-icons` and inline their SVG, or draw one with `create-svg-illustrations`. Images come from `deck-images` and need `alt`.
   The mode changes what you build:
   - `discussion`: dense slides for experts. Show contradictions with the `versus` layout, arguments with the `lanes` layout, and put hard questions on their own `l-question` slides. No decorative pictures.
   - `talk`: one idea per slide, larger visuals, less text.
   - `chill`: relaxed pace, humour and memes (`meme-factory`) are welcome.

   *Done when* every slide in the plan exists, no `data-demo` slide is left, and each content slide has a sentence headline and a visual.

4. **Write speaker notes** when the brief asks for them: an `<aside class="notes">` in every content slide with what to say, not a copy of the slide. Notes are written in the deck's language.
   *Done when* the checker prints no "slides without speaker notes" warning, or the brief says notes are not needed.

5. **Check and fix until it passes.**

   ```
   python .explyt/skills/deck-build/scripts/check_deck.py <slug> --screens <temp-dir>
   ```

   Fix every error. Read each warning and either fix it or be able to say why it does not apply. Then look at the screenshots: the checker cannot see ugly spacing, a weak focal point or colours that clash. Use a folder in the system temp directory for `--screens`.
   *Done when* the script exits 0 and you have looked at every slide's screenshot.

6. **Regenerate the preview and the catalog.**

   ```
   python tools/build_catalog.py --thumbs <slug>
   python tools/build_catalog.py
   python tools/build_catalog.py --check
   ```

   *Done when* `decks/<slug>/preview.png` shows slide 1 cleanly and `--check` prints OK.

7. **Hand over to `deck-review`.** Report the deck path, the slide count, the checker result and any warnings you left in place with the reason.

## Editing an existing deck

- Make targeted edits to the specific slides. Never regenerate or rewrite the whole file: other slides carry approved wording and hand-tuned visuals.
- Keep slide ids stable. Deep links (`#/s-intro`), notes and review comments refer to them. A new slide gets a new id; a rewritten slide keeps its id.
- Leave the `ENGINE` CSS and the script block alone unless the task is an engine fix. An engine fix belongs in `templates/deck.html` first, then in the decks that need it.
- After any edit run steps 5 and 6 again.

## Leave to the user

- The choice of design direction and any change to an approved one.
- Facts, numbers, quotes and sources. Never invent data to fill a chart; mark the gap and ask.
- Cutting content when a slide does not fit: propose the cut or the split, do not drop points silently.
- Setting `status` to `published` (`deck-publish` then commits and pushes as `AGENTS.md` says).

## Don'ts that matter

- Do not make text smaller than the tokens allow (running text 28px, labels 24px on the stage) to fit a slide. Split it.
- Do not use plain bullet lists, a shared bullet glyph or the same icon twice.
- Do not add a build step, a framework or a script from a CDN. The file must work on its own; webfonts are the only network resource and have system fallbacks.
- Do not use `display: none` to switch slides or change how the stage scales: the gallery thumbnail, the presenter previews and the checker rely on it.
- Do not put private material in `assets/`; everything there is published. Private files go in `source/`, `notes/` or `*.md`.
