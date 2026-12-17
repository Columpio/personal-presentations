# Image sources: API facts and prompting

Read this before the first generation in a session, when a script reports an error you need to interpret, or when you write a prompt.

## Pollinations (generation)

- Request: `GET https://gen.pollinations.ai/image/{url-encoded prompt}?model=...&width=...&height=...&seed=...[&safe=true]`. The response body is the image (usually JPEG; the extension follows `Content-Type`). `generate.py` does this.
- Auth: header `Authorization: Bearer sk_...` with a secret key from https://enter.pollinations.ai/keys. The key comes from the environment variable `POLLINATIONS_API_KEY` or the git-ignored `.env` at the repository root. Never put it in a URL, a log, a commit, a credits record or the chat. Do not try to obtain or guess a key: ask the owner.
- Models: `GET https://gen.pollinations.ai/image/models` (no key) lists `name`, `aliases`, `paid_only`, `pricing`, `health`; `generate.py --list-models` prints it. Default model: `tongyi-mai/z-image-turbo` (aliases `zimage`, `z-image`, `z-image-turbo`), about $0.004 per image (prices are listed in pollen, 1 pollen ≈ $1); a new key comes with roughly $0.25 of credit, i.e. about 60 images.
- Size: each side ≥ 256 px, total ≤ 2,359,296 px. 16:9 maximum 2048×1152. Usual: 1280×720 (default), 1536×864 (full-bleed 16:9), 1024×1024, 1152×864 (4:3), 1248×832 (3:2), 720×1280 (portrait).
- `seed`: default 0. Identical requests return the cached image, so change the seed to get a new variant; keep the seed in credits to reproduce one.
- No negative prompt and no image input for Z-Image; `nologo`/`enhance` are not part of the current API.
- Errors (JSON `{"status", "success": false, "error": {"code", "message"}}`), as `generate.py` explains them:
  - 400 bad parameter (size, seed, model); 401 missing or invalid key; 402 no balance (`INSUFFICIENT_BALANCE`, `KEY_BUDGET_EXHAUSTED`) — the owner tops up; 403 the key may not use this model; 422 content policy — rephrase; 429 rate limit — the script honours `Retry-After`; 5xx and timeouts — the script retries the identical URL, which joins the running job and is not billed twice.
- Latency: about 3 s typical; the script allows 180 s.

## Prompting Z-Image Turbo

- Write long, concrete, positive descriptions in English, in this order: subject; composition and framing (wide shot, centred, rule of thirds, empty space on the left for the slide text); style (flat vector illustration, watercolour, engraving, photographic, isometric); palette (name the deck's colours, e.g. "deep indigo, warm ochre, off-white"); lighting; background.
- There is no negative prompt: describe what you want, not what to avoid ("plain off-white background" instead of "no clutter").
- Text rendering works only for short English or Chinese words. Never ask it to write Cyrillic or any other text; put all words in HTML over or beside the image.
- Match the deck: same style words and palette for every image in one deck, and leave calm space where the slide text goes.
- For a series, keep the prompt skeleton and vary only the subject; vary the seed for alternatives and show the owner two or three before committing to one.

Example:

> Flat vector illustration of two diverging mountain paths seen from above, one path climbing into warm morning light, the other descending into cool blue shadow, a small traveller standing at the fork, generous empty off-white space on the left third, palette of deep indigo, warm ochre and soft cream, gentle grain texture, calm and thoughtful mood

## Openverse (free-licence search)

- `GET https://api.openverse.org/v1/images/?q=...&license=cc0,pdm,by,by-sa&page_size=20` — no key; limits about 100 requests per minute and 1000 per day.
- Result fields: `id`, `title`, `creator`, `creator_url`, `license` (code), `license_version`, `license_url`, `url` (direct file), `foreign_landing_url`, `provider`, `width`, `height`, `attribution` (ready sentence), `mature`.
- One image: `GET https://api.openverse.org/v1/images/{id}/`. `fetch.py` re-reads the record by id before downloading, so the licence comes from Openverse, not from a guess.

## Wikimedia Commons

- Search: `https://commons.wikimedia.org/w/api.php?action=query&format=json&formatversion=2&generator=search&gsrsearch=filetype:bitmap <q>&gsrnamespace=6&gsrlimit=10&prop=imageinfo&iiprop=url|size|mime|extmetadata&iiurlwidth=1600`.
- One file: same `prop`/`iiprop`, with `titles=File:<name>` or `pageids=<id>`.
- Licence fields in `imageinfo[0].extmetadata.*.value`: `LicenseShortName` ("CC BY-SA 4.0", "Public domain", "CC0"), `LicenseUrl`, `Artist` and `Credit` (HTML: strip tags), `AttributionRequired`, `ImageDescription`.
- A descriptive User-Agent with contact is mandatory, also for downloads from `upload.wikimedia.org`; the scripts send `personal-presentations/1.0 (https://github.com/Columpio/personal-presentations)`. Send requests one at a time.
- `thumburl` (1600 px wide) is preferred over huge originals.

## Never

- Scrape Google Images or copy images from arbitrary sites: no licence information, and it breaks their terms.
- Use NC (non-commercial) or ND (no-derivatives) material without the owner's explicit decision; `fetch.py` refuses it unless `--allow-license` names it.
