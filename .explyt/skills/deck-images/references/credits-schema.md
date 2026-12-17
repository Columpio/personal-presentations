# `assets/credits.json` (`deck-credits/1`)

One file per deck: `decks/<slug>/assets/credits.json`. `generate.py` and `fetch.py` create it if missing and append one record per image; a second run for the same `file` replaces that record. Hand-made SVG and the owner's own photos need no record (add one with `kind: "own"` if the owner wants their own work credited). Read this when you build the credits slide or add a record by hand.

```json
{
  "schema": "deck-credits/1",
  "images": [
    {
      "file": "assets/sinaiticus.jpg",
      "kind": "licensed",
      "source": "Wikimedia Commons",
      "title": "Codex Sinaiticus.jpg",
      "author": "PotatoCow25",
      "license": "CC0",
      "license_url": "http://creativecommons.org/publicdomain/zero/1.0/deed.en",
      "landing_page": "https://commons.wikimedia.org/wiki/File:Codex_Sinaiticus.jpg",
      "image_url": "https://upload.wikimedia.org/...",
      "attribution": "“Codex Sinaiticus.jpg” by PotatoCow25, CC0 (...), via Wikimedia Commons: https://commons.wikimedia.org/wiki/File:Codex_Sinaiticus.jpg",
      "credit": "Own work",
      "date": "2026-12-12"
    },
    {
      "file": "assets/lighthouse.jpg",
      "kind": "generated",
      "provider": "Pollinations",
      "model": "tongyi-mai/z-image-turbo",
      "prompt": "A weathered stone lighthouse on a basalt cliff at dusk, ...",
      "seed": 7,
      "width": 1536,
      "height": 864,
      "date": "2026-12-12",
      "license": "AI-generated via Pollinations (Z-Image Turbo, Apache-2.0 weights); no third-party rights claimed"
    }
  ]
}
```

## Fields

Common to every record:

| Field | Required | Meaning |
|---|---|---|
| `file` | yes | Path relative to the deck folder (`assets/...`), exactly as the HTML references it. Unique key. |
| `kind` | yes | `licensed` (third-party image under a free licence), `generated` (AI image), `meme` (meme from memegen.link: also `source`, `template`, and `license` "none (third-party copyright; used as quotation/parody)"), `own` (the owner's work, optional). |
| `license` | yes | Licence name as shown to the audience (`CC BY 2.0`, `CC BY-SA 4.0`, `CC0`, `Public domain`, or the generation note). |
| `date` | yes | Date the image was added, `YYYY-MM-DD`. |

`licensed` records (written by `fetch.py`):

| Field | Meaning |
|---|---|
| `source` | `Wikimedia Commons` or `Openverse (<provider>)`, e.g. `Openverse (flickr)`. |
| `title` | Work title (Commons: the file name). |
| `author` | Creator, HTML stripped; `unknown` if the source has none. |
| `license_url` | Licence deed URL; may be `null` for public-domain items. |
| `landing_page` | Page that documents the licence (Commons file page, Flickr page...). Link to it in the credits. |
| `image_url` | The URL actually downloaded. |
| `attribution` | Ready attribution sentence (Openverse's own, or composed for Commons). Prefer it on the credits slide. |
| `credit` | Commons "Credit" field (source institution, "Own work"), when present. |

`generated` records (written by `generate.py`): `provider`, `model` (canonical name the service reported), `prompt`, `seed`, `width`, `height`. Prompt + seed + size + model reproduce the image (the service caches identical requests). The API key is never stored.

## Showing credits in the deck

Every deck with at least one `licensed`, `generated` or `meme` record shows credits built from this file — a final "Image credits" slide, or a credits panel reachable from the deck (for example an overlay opened from the last slide). For each record list: which slide or a thumbnail, the attribution (`attribution`, or title — author — licence with links to `landing_page` and `license_url`); group generated images in one line ("Illustrations on slides 3, 7: AI-generated via Pollinations, Z-Image Turbo"). CC BY and CC BY-SA require the author, the title or link, the licence with a link, and a note if you modified the image (cropped, recoloured: add "cropped" / "modified" to the line). Public-domain and CC0 items need no attribution legally, but list them anyway: it tells the audience where the evidence comes from.

Remove a record when its image leaves the deck; `deck-review` and `deck-publish` compare `credits.json` with the images the HTML actually uses.
