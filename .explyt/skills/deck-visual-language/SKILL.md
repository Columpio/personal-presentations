---
name: deck-visual-language
description: "Chooses how each slide shows its content: a visual information pattern instead of bullets (comparison, timeline, causal chain, claim–objection–rebuttal...), unique SVG icons per bullet, and the image policy per deck mode. Part of the presentations toolkit: reached through the `presentations` skill."
when_to_use: Use when planning or building slides, when a slide is a wall of text or a plain bullet list, or when choosing icons, diagrams or pictures.
---
# Deck visual language

Goal: every slide shows its idea the way recent AI assistants answer with visual blocks (cards, side-by-side comparisons, timelines, diagrams, highlighted key facts) instead of Markdown-style bullets and headings. A slide's visual must carry information: if removing it loses nothing, it is decoration and does not count.

Main rules:

1. **Assertion + evidence.** The headline is a full-sentence claim; the body is the visual evidence for it (Alley's assertion–evidence structure). Topic-plus-bullets slides are the last resort.
2. **One focal point per slide**, signalled (highlight the node, bar, word or arrow that matters). Labels sit next to what they label.
3. **An informative visual on every slide.** Choose a pattern from `references/patterns.md` by the shape of the content.
4. **Every bullet has its own icon.** When a list is unavoidable, use the engine's `icon-list`: each item starts with its own inline SVG icon whose meaning matches the item. No shared bullet glyph and no icon repeated anywhere in the deck (`check_deck.py` fails a repeat within a slide and warns about a repeat across slides; treat the warning as a defect). Find real icon names with the vendored `suggest-lucide-icons` skill and inline the SVG (stroke `currentColor`, `aria-hidden="true"`), or draw one with `create-svg-illustrations`. One visual family per deck (same stroke width, corner style, size).
5. **Colour has meaning.** One accent for "the point", a consistent colour per position or actor across the whole deck (for example, the author's position vs the opposing position), never colour as the only cue — add a label, shape or icon. Palettes and contrast: vendored `better-colors`; type scale: `better-typography`; anti-template direction: `deck-frontend-design` and `frontend-slides`.
6. **Text budget.** Body text at least 28px on the 1920×1080 stage; a long quote gets a quote layout, with the decisive words highlighted and the reference visible; no paragraph longer than about 40 words on a slide.

## Image policy by mode (from `brief.md`)

| Mode | Allowed | Not allowed |
|---|---|---|
| `discussion` | Design, diagrams and SVG illustrations of ideas; an image only when it is the evidence itself (a manuscript, a source chart) | Photos or generated pictures that take slide space for mood |
| `talk` | Meaningful photos and illustrations, diagrams, a few memes | Stock pictures "for the topic" |
| `chill` | Illustrations, photos, memes (vendored `meme-factory`) | Memes that mock the audience or a person |

Image sourcing, generation and credits: `deck-images`.

## Procedure per slide

1. Read the slide's planned headline and content (`notes/plan.md` from `deck-structure`).
2. Name the content's shape (comparison, sequence, cause–effect, tension, quote + commentary, open question, ...) and pick the pattern in `references/patterns.md`; vary patterns so no three consecutive slides share a layout.
3. Decide the focal point and how it is signalled.
4. Decide icons for any list items, and check for repeats on the slide and the deck.
5. Record the choice in the plan's "visual" column, then build it with `deck-build`'s layouts.

Done when every slide in the plan has a pattern, a focal point, and icons for its list items.

## Interactivity

Use it only when it carries meaning in a live deck: a reveal of the answer after the question (`data-step` fragments), a toggle between two readings of a text, a hover note with the full quote. Never hide the disagreement or the key evidence behind a click, and keep the printed/PDF version complete.
