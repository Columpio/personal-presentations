---
name: presentations
description: "Entry point for ALL presentation work in this repo: create, import/convert, restructure, design, build, edit, add images, review, publish or export HTML slide decks. Routes to the deck-* and vendored skills."
when_to_use: "Use for any request about presentations, decks, slides, talks or the site gallery: 'make a deck about…', 'convert this ODP/PPTX', 'restructure', 'make it prettier', 'add pictures/memes', 'review', 'publish', 'export PDF', or edits to anything under decks/."
---
# Presentations (meta-skill)

You are the orchestrator for every presentation task in this repository. Decide which phase the request is in, load the specialised skills for that phase with the skill tool, and run them in order. Do not build slides from memory of how decks "usually" look: the specialised skills hold the conventions.

Repository conventions (from `AGENTS.md`): each deck lives in `decks/<slug>/` with `index.html`, `deck.json`, `preview.png`, `assets/`; private working files `brief.md`, `notes/`, `source/` are never published, and `source/` is not committed. Everything in the repository is English except the content of the decks themselves, which is in the language the brief names.

## The owner's standing requirements (apply to every deck)

- Beautiful, colourful, well-designed slides; nothing that reads as a template or "AI slop".
- An informative visual on every slide — information shown the way modern AI assistants answer with visual blocks, not Markdown bullets and headings. Decoration does not count.
- Every bullet has its own meaningful SVG icon.
- Images follow the deck mode: `discussion` (ideas visualised by design and diagrams, no space-wasting pictures), `talk` (meaningful pictures, a few memes, a few hard questions), `chill` (memes and illustrations welcome).
- Independent reviews by fresh subagents before publishing (visual beauty, audience comprehension, factual accuracy, technical quality).
- Use subagents for independent parallel work (several slides or sections, several reviewers), never for understanding the task.

## Routing

| Phase | Skill(s) | When |
|---|---|---|
| Brief | `deck-brief` | New deck, or a deck without `brief.md`, or the audience/mode changed. Ask with a structured question tool: mode, language, audience, length/delivery — never skip this for a new deck. |
| Import | `deck-import` | The source is a file (ODP, PPTX, PDF, DOCX, Markdown, a web page) or an old deck. |
| Structure | `deck-structure` (+ vendored `pyramid-principle-core`, `pyramid-presentation`, `dialectical-mapping-steelmanning`) | Planning a new deck, restructuring an imported one, merging, shortening, reordering. |
| Visual language | `deck-visual-language` (+ vendored `suggest-lucide-icons`, `create-svg-illustrations`, `better-colors`, `better-typography`) | Choosing how each slide shows its content, icons, diagrams, colour. |
| Design direction | vendored `frontend-slides` (style discovery with real previews, presets, bold template pack), `deck-frontend-design`, `html-ppt-patterns` (reference only) | A new deck's look, or "make it more beautiful". |
| Build / edit | `deck-build` (engine template, `new_deck.py`, `check_deck.py`) | Writing or changing slides. Edits are targeted: never regenerate a whole existing deck. |
| Images | `deck-images` (Pollinations Z-Image generation, Openverse/Wikimedia search, credits), vendored `meme-factory` | Pictures, generated illustrations, memes, credits. |
| Review | `deck-review` (fresh parallel reviewers; the technical role runs through the built-in `code-review-orchestrated`), vendored `pyramid-audit` | Before publishing a new deck, after big edits, or on request. |
| Publish / export | `deck-publish` (`export_pdf.py`) | Putting a deck on the site, updating it, PDF export. |

## Pipelines

**New deck:** `deck-brief` → `deck-structure` (owner approves the plan) → design direction (`frontend-slides` previews, owner picks) → `deck-visual-language` → `deck-build` (+ `deck-images`) → `deck-review` → fixes → `deck-publish`.

**Convert an existing presentation:** `deck-import` → `deck-brief` (ask only what the source does not answer) → `deck-structure` (restructure explicitly, report what moved and what was dropped) → the rest of the new-deck pipeline.

**Edit a deck:** read `brief.md` and `notes/plan.md` → targeted edits with `deck-build` (and `deck-visual-language` / `deck-images` as needed) → `check_deck.py` → a reduced `deck-review` for the changed slides if the change is substantial → `deck-publish`.

**Review only:** `deck-review`; fix only after the owner sees the list, unless he asked to fix everything.

**Make it prettier:** screenshots via `check_deck.py --screens` → `deck-review` visual role → `frontend-slides` / `deck-frontend-design` / `deck-visual-language` → targeted edits → screenshots again.

## Asking the owner

Ask with a structured question tool when you have one (options, recommended first), grouping all open questions in one call. For a new deck always confirm: mode (`discussion` / `talk` / `chill`), language, audience (who, what they know, what they will object to), length or "handbook", delivery and speaker notes. Strategic choices one at a time; do not interrogate about things already answered in `brief.md` or the conversation.

## Finishing

Commit and push follow `AGENTS.md`. Report to the owner: the live URL, what changed, review findings that were fixed and those left open, and anything you could not verify.
