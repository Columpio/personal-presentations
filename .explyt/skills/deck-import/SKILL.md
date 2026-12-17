---
name: deck-import
description: "Brings an existing presentation or document (ODP, PPTX, PDF, DOCX, ODT, Markdown, HTML) into a deck's private working area as structured JSON plus a complete Markdown inventory, losing nothing. Part of the presentations toolkit: reached through the `presentations` skill."
when_to_use: "Use when a deck starts from an existing file or an old deck: 'convert this ODP/PPTX', 'import my slides', 'make a web deck from this PDF/document'."
---
# Deck import

Goal: the source's whole content (every slide, point, quote, reference, speaker note, link and image) sits in `decks/<slug>/notes/import/` in a form the restructuring step can work from, with stable ids for each unit. Like `source/`, `notes/import/` is git-ignored: it is a full copy of the source and stays on the owner's machine.

Main rule: import is a faithful copy, not an edit. Do not drop, merge, reorder, shorten, translate or "fix" anything here. Restructuring belongs to `deck-structure`; defects you notice go on a list for the owner.

## Steps

1. **Identify the format and the deck.** Check the file extension and, if it is unclear, the file signature (ODP and PPTX are zip packages). Agree the deck slug with the owner if there is no deck folder yet (kebab-case, Latin letters, from the title).
   Real slide structure is read from ODP, FODP and PPTX. PDF, DOCX, ODT, HTML and Markdown are converted (markitdown or Pandoc) and split into pseudo-slides at pages or headings: the structure is approximate and you must say so to the owner. Old `.ppt` and Keynote files are not read: ask the owner to save them as PPTX, ODP or PDF.
   Done when you know the format, the slug and whether the structure will be exact.

2. **Put the original in `source/`.** Copy the file unchanged to `decks/<slug>/source/` (keep its file name). `source/` is private and never published; whether it is committed to git is a per-repository decision recorded in `AGENTS.md` (in this repository it is not committed). Done when the copy exists and its size matches the original.

3. **Run the extractor** from the repository root:

   ```bash
   python .explyt/skills/deck-import/scripts/extract.py "decks/<slug>/source/<file>" \
       --out decks/<slug>/notes/import/extract.json \
       --md decks/<slug>/notes/import/inventory.md \
       --assets decks/<slug>/notes/import/assets
   ```

   `--assets` writes every embedded picture once (`slide-NN-KK.ext`, in slide order); omit it when the source has no images. For converted documents, `--converter pandoc|markitdown` overrides the automatic choice (markitdown for PDF/DOCX/HTML, Pandoc for ODT).
   Done when the command prints a summary line (slides, text items, images, tables, notes, links) and both files exist. If it prints warnings (linked images, missing pictures, approximate structure), pass them on to the owner.

4. **Check the extraction against the source.** Compare the printed slide count with the source's own count (the title bar of the original, the owner's statement, or page count for PDF). Open `inventory.md` and spot-check: the first and last slide, one slide with nested bullets (both levels present), one long quote (quotation marks and the reference intact), every link, and any non-Latin script (Greek, Hebrew) for broken characters. Hidden slides are marked **HIDDEN**; ask the owner whether they stay. For approximate imports, check that the pseudo-slide split makes sense against the original pages or headings.
   Done when the count matches and the spot checks pass. If something is missing, fix the extractor or extract it by hand into `notes/import/manual.md`; never continue with silent gaps.

5. **Write the defect list** for the owner in `decks/<slug>/notes/import/found.md` and summarise it in the chat: typos, a verse or page reference that does not match the quoted text, unbalanced quotation marks, copy-paste leftovers (a name from another slide, a stray fragment), duplicated slides or points, empty placeholders, links that may be private, and slides without titles. Quote the inventory id and the exact text for each item and say what looks wrong; do not correct the source or the inventory. Check scripture or citation references against the quoted words before calling them wrong.
   Done when every item has an id, a quote and a one-line reason, or the file says that nothing was found.

6. **Hand off to `deck-structure`.** It reads `inventory.md` (ids `S12.3`, notes `S12.N1`, images `S12.I1`, tables `S12.T1`) and maps every unit to a planned slide, a merge or a reasoned drop. Tell the owner what was imported (slides, items, notes, images, links), what is approximate, and the defect list.
   Done when the owner has the summary and the next step is restructuring.

Read `references/extract-schema.md` when you need a JSON field the Markdown does not show, or when you write code that reads `extract.json`.

## Decisions for the owner

- The slug, and whether hidden slides stay in the source of truth.
- What to do with each defect on the list (fix in the new deck, keep as is, ask a co-author).
- For approximate imports: whether the pseudo-slide split is acceptable or the owner provides a better source (an ODP/PPTX export instead of a PDF).

## Output

```
decks/<slug>/source/<original file>          # private, unchanged
decks/<slug>/notes/import/extract.json       # full structure, schema deck-import/1
decks/<slug>/notes/import/inventory.md       # readable inventory with ids
decks/<slug>/notes/import/assets/            # embedded images (if any)
decks/<slug>/notes/import/found.md           # defects for the owner
```

Nothing under `notes/` or `source/` is published.

## Don'ts

- Do not rewrite, translate, summarise or "clean up" the content during import, even obvious typos.
- Do not copy imported images into `decks/<slug>/assets/` yet: whether an image is used, and with what credits, is decided later (`deck-visual-language`, `deck-images`).
- Do not convert ODP through tools that need LibreOffice; the extractor reads the ODF XML directly.
