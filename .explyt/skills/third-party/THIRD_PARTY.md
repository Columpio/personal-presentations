# Third-party skills

Agent skills vendored from upstream repositories, pinned to exact commits, trimmed and minimally adapted
for this repository. They are reached through the repo's `presentations` meta-skill. Every SKILL.md
description ends with "Part of the presentations toolkit: reached through the `presentations` skill."
Local edits inside files are marked with `<!-- local: ... -->` (Markdown) or `# local:` (scripts).

Vendored on 2026-12-12. Each skill directory keeps its upstream licence file.

| Local path | Upstream repo | Path in repo | Commit | Licence | Local changes |
| --- | --- | --- | --- | --- | --- |
| `frontend-slides/` | `zarazhangrui/frontend-slides` | `/` (repo root) | `9906a34d640d2111f724544cbc50f7f130569ae1` | MIT | Kept SKILL.md, STYLE_PRESETS.md, html-template.md, animation-patterns.md, viewport-base.css, bold-template-pack/, scripts/extract-pptx.py, scripts/export-pdf.sh; dropped deploy.sh, plugin manifests, README, `.github`; description refocused on design direction; local notes: deck-build owns the engine and wins on conflicts, deck-brief replaces the four-question interview, output to `decks/<slug>/`, previews to the system temp dir, no Vercel step (deck-publish), no macOS `open`, inline editing off, opt-in consent for pip/Playwright downloads. |
| `html-ppt-patterns/` | `lewislulu/html-ppt-skill` | `/` (repo root) | `fd1629067909ff55b36b905476de4e5f26062a1f` | MIT | Renamed `html-ppt` → `html-ppt-patterns`; reference-pack note (adapt patterns, never scaffold, never link files at runtime); dropped `docs/` images and GIFs, `scripts/` (render.sh, new-deck.sh, verify-output PNGs), `examples/`, `assets/demo-images/`, README files at the root, `.clawscan-allow`, `.gitignore`; removed the Install section; annotated leftover references. |
| `deck-frontend-design/` | `anthropics/skills` | `skills/frontend-design` | `c82f95bc9d46711013adb11f692bcd915f559ce0` | Apache-2.0 (LICENSE.txt) | Renamed `frontend-design` → `deck-frontend-design` to avoid a clash with a global skill; description adapted to decks; body unchanged. |
| `better-colors/` | `jakubkrehel/skills` | `skills/better-colors` | `f8457b0f6c786ae1342d20ecd85ef8e332d652a2` | MIT (repo LICENSE copied) | Description suffix; note that other `better-*` siblings are not installed; dropped `agents/openai.yaml`. |
| `better-typography/` | `jakubkrehel/skills` | `skills/better-typography` | `f8457b0f6c786ae1342d20ecd85ef8e332d652a2` | MIT (repo LICENSE copied) | Same as better-colors. |
| `suggest-lucide-icons/` | `nweii/agent-stuff` (branch `master`) | `skills/suggest-lucide-icons` | `ad50d6ea6d04488883512470c2932a3da0619c14` | MIT (repo LICENSE copied) | Catalog URL pinned from `lucide-static@latest` to `@1.93.0` (version-specific cache file); explicit UTF-8 for cache read/write and stdout (Windows cp1252 consoles); description shortened; Windows/`python` note. |
| `create-svg-illustrations/` | `narumiruna/skills` | `visuals/skills/create-svg-illustrations` | `be5b22a3f617acd8bfdb756e18529f0292a448ab` | MIT (repo LICENSE copied) | Description suffix; note that Marp references do not apply (inline SVG or `decks/<slug>/assets/`). |
| `pyramid-principle-core/` | `tyroneross/pyramid-principle` | `skills/pyramid-principle-core` | `369e714f0282f49181f0fdb0c8dcf4af1b30e336` | Apache-2.0 (repo LICENSE copied) | Copied upstream `docs/source-anchors.md` into `references/`; `${CLAUDE_PLUGIN_ROOT}` paths made relative; note on non-vendored siblings (source-integrity, short-form, long-form); description shortened. |
| `pyramid-presentation/` | `tyroneross/pyramid-principle` | `skills/pyramid-presentation` | `369e714f0282f49181f0fdb0c8dcf4af1b30e336` | Apache-2.0 (repo LICENSE copied) | Removed the Visual Workspace section and `references/workspace.md` (`npm run workspace` does not exist here); sibling paths made relative; note on non-vendored siblings; description shortened. |
| `pyramid-audit/` | `tyroneross/pyramid-principle` | `skills/pyramid-audit` | `369e714f0282f49181f0fdb0c8dcf4af1b30e336` | Apache-2.0 (repo LICENSE copied) | Sibling paths made relative (SKILL.md and both references); note on non-vendored siblings; description shortened. |
| `dialectical-mapping-steelmanning/` | `lyndonkl/claude` | `skills/dialectical-mapping-steelmanning` | `c30b3319af8887ac09efb1aefed27bec41ab434e` | MIT (repo LICENSE copied) | Description shortened; body unchanged. |
| `meme-factory/` | `softaworks/agent-toolkit` | `skills/meme-factory` | `3027f20f3181758385a1bb8c022d4041dfb4de84` | MIT (repo LICENSE copied) | Local note: memes only in `chill` decks (sparingly in `talk`), download images into `decks/<slug>/assets/`, record each in `credits.json` with licence "none (third-party copyright; used as quotation/parody)", no confidential text in memegen URLs; dropped README.md; description shortened. |

## How to update

1. Clone the upstream repo shallowly at the new commit into the system temp dir
   (`git clone --depth 1 https://github.com/<owner>/<repo>.git`) and record `git rev-parse HEAD`.
2. Diff the upstream skill directory against the pinned commit (or against this copy, ignoring
   `local:` lines) to see what changed upstream.
3. Copy the new upstream files over the local directory, keeping only the files listed above
   (do not bring back removed scripts, images, manifests or demo assets).
4. Re-apply every `<!-- local: ... -->` / `# local:` edit (search the old copy for `local:`),
   including the frontmatter `name` and description suffix.
5. Re-run the safety pass (network calls, `subprocess`/`exec`, credentials, git, hooks, telemetry,
   `npx`/`npm install`/`pip install`, minified code) and the frontmatter check for unique, valid names
   and non-nested skill directories.
6. Update the commit SHA, date and change list in the table above.
