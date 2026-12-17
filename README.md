# Presentations

HTML presentations by Yurii Kostyukov, published at **https://columpio.github.io/personal-presentations/** with a searchable, filterable gallery.

Each deck is a single self-contained `index.html` in `decks/<slug>/` — no build step, works offline once loaded, keyboard-driven (arrows, `O` overview, `F` fullscreen, `?` help), printable to PDF one slide per page. Decks may be in any language; everything else here is English.

## Working with the repository

The decks are made and maintained with an AI coding agent using the skills in [`.explyt/skills/`](.explyt/skills/): the `presentations` meta-skill routes each request to the specialised `deck-*` skills (brief, import, structure, visual language, build, images, review, publish) and to vendored third-party skills listed in [`THIRD_PARTY.md`](.explyt/skills/third-party/THIRD_PARTY.md). Conventions and commands are in [`AGENTS.md`](AGENTS.md).

Local preview:

```bash
python tools/build_catalog.py
python -m http.server 8000   # then open http://localhost:8000/
```

Pushing to `main` checks the catalog and deploys the site with GitHub Actions.

## Licence

Code (gallery, tools, slide engine) is MIT unless a file says otherwise. Vendored skills keep their own licences. Deck content is © Yurii Kostyukov; images carry the credits recorded in each deck's `assets/credits.json`.
