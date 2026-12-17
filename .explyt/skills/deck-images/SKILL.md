---
name: deck-images
description: "Images for slides under the deck's mode policy: AI generation via Pollinations (Z-Image Turbo), freely licensed images from Openverse and Wikimedia Commons, and credits in assets/credits.json. Part of the presentations toolkit: reached through the `presentations` skill."
when_to_use: "Use when a slide needs a photo, illustration, generated picture or meme, when the user asks to add or replace pictures, or when credits for images must be checked or shown."
---
# Deck images

Goal: every image in a deck carries information, has a known source and licence, is reasonably sized, and is credited in the deck.

Main rule: an image earns its slide space only if removing it would remove information. "A picture pasted for the sake of it" is not allowed in any mode. If no image passes that test, the slide's visual is design or a diagram (`deck-visual-language`), not a picture.

## Visual policy by deck mode

Read the mode from `decks/<slug>/brief.md`.

| Mode | Use | Do not use |
|---|---|---|
| `discussion` (expert audience, debate) | Visuals are design and diagrams that illustrate ideas: hand-made SVG. A photo or scan only when it **is** the evidence: a manuscript page, a chart or table from a source, a historical document under discussion. | Photos, stock pictures or generated pictures that occupy slide space for mood or "topic". |
| `talk` | Meaningful illustrations and photos (real people, places, artefacts the talk is about; a generated scene for a metaphor), diagrams, a few memes where they make a point. | Generic stock "about the topic", more than a few memes. |
| `chill` | Illustrations and memes welcome; memes through the vendored `meme-factory` skill. | Memes that mock the audience or a real person. |

Choosing the kind of visual:

- **Concepts, relations, arguments, processes** → hand-made SVG (vendored `create-svg-illustrations`, icons via `suggest-lucide-icons`). This is the default.
- **Real people, places, artefacts, documents** → a freely licensed photo or scan (search below).
- **Metaphors and scenes that do not exist** → generation (Pollinations).
- **Jokes** → `meme-factory`, only in `talk` (sparingly) and `chill`.

## Steps

1. **Decide whether the slide needs an image.** Name the information the image adds (one sentence). Check it against the mode table. Done when you have that sentence, or you decided the slide uses SVG or design instead.

2. **Licensed image (real things).** Search, then pick with the owner when the choice matters:

   ```bash
   python .explyt/skills/deck-images/scripts/search.py "Codex Sinaiticus" --source both --limit 8
   python .explyt/skills/deck-images/scripts/fetch.py "<landing page, direct URL, Commons file page or Openverse id>" \
       --out decks/<slug>/assets/<name>
   ```

   Search in English (more results). The search shows only CC0, public domain, CC BY and CC BY-SA; `fetch.py` re-checks the licence and refuses anything else unless the owner explicitly approves it (`--allow-license by-nc`). Pass a landing page or direct URL from the latest search (it is resolved through the last results), a Commons file page, or an Openverse id. Open the landing page and look at the image before using it. Done when the file is in `assets/`, the command printed its licence, and `credits.json` has the record.

3. **Generated image (metaphors, scenes).** Read `references/sources-and-api.md` (prompting and API facts) first in a session. Check the model is up, preview the request, then generate:

   ```bash
   python .explyt/skills/deck-images/scripts/generate.py --list-models | grep -i z-image
   python .explyt/skills/deck-images/scripts/generate.py "<long concrete English prompt>" \
       --out decks/<slug>/assets/<name> --width 1536 --height 864 --seed 1 --dry-run
   python .explyt/skills/deck-images/scripts/generate.py "<same prompt>" \
       --out decks/<slug>/assets/<name> --width 1536 --height 864 --seed 1
   ```

   The key is read from `POLLINATIONS_API_KEY` or the repo-root `.env`; if the script says there is no key or it is invalid (401) or out of balance (402), tell the owner what to do and stop — never look for a key elsewhere. Never ask the model to draw text in Cyrillic or any language other than short English words; slide text is HTML. Use the deck's palette and style words in every prompt; for alternatives change `--seed`. Done when the image is saved (extension from the response type) and `credits.json` has the record with prompt and seed.

4. **Size and format.** Keep images no wider than about 2048 px and light enough for the web: photos as JPEG or WebP (quality ~85), PNG only for flat graphics or transparency. `fetch.py` already downscales wide images and recompresses heavy JPEGs and large opaque PNGs (`--original` keeps the download untouched). For other files use Pillow, for example:

   ```bash
   python -c "from PIL import Image; im=Image.open('in.png').convert('RGB'); im.thumbnail((2048,2048)); im.save('out.jpg', quality=85, optimize=True, progressive=True)"
   ```

   Done when no image in `assets/` is wider than ~2048 px or heavier than ~1 MB without a reason.

5. **Place the image** with meaningful `alt` text (what the image shows and why it is there, in the deck language), cropping via CSS `object-fit`/`object-position` rather than editing the file where possible. If you crop or alter a CC BY / BY-SA image, mark it as modified in the credits.

6. **Credits in the deck.** Every deck with third-party or generated images shows credits built from `assets/credits.json`: a final credits slide or a credits panel in the deck. Read `references/credits-schema.md` for the record fields and what each credit line must contain. Remove the record when an image leaves the deck. Done when every image in the HTML has a record and every record appears in the deck's credits.

## Decisions for the owner

- Which candidate to use when several fit, and any licence outside CC0 / public domain / CC BY / CC BY-SA.
- Spending on generation beyond a few images (each costs money from the owner's key), and providing or topping up the key.
- Whether a borderline image (a meme in `talk`, a photo in `discussion`) passes the "removing it removes information" test.

## Output

- Image files in `decks/<slug>/assets/` (subfolders allowed), kebab-case English names.
- `decks/<slug>/assets/credits.json` updated by the scripts (schema `deck-credits/1`).
- A short report to the owner: per image the slide, what it shows, source and licence (or "generated, prompt …, seed …").

## Don'ts

- Do not scrape Google Images or take images from sites without a stated free licence.
- Do not print, log, commit or put the Pollinations key in a URL, a file or a credits record.
- Do not fill a `discussion` deck with mood pictures; do not decorate any slide with an image that adds nothing.
- Do not render text, especially non-English text, inside generated images.
