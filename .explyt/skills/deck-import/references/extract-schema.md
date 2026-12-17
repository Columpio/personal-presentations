# Extraction JSON (`deck-import/1`)

Written by `scripts/extract.py --out <file.json>`. Read this when you need a field the Markdown inventory does not show, or when you write code that consumes the JSON.

## Top level

| Field | Type | Meaning |
|---|---|---|
| `schema` | string | Always `"deck-import/1"`. |
| `source` | object | `path`, `file_name`, `format` (`odp`, `fodp`, `pptx`, `pdf`, `docx`, `odt`, `html`, `md`, ...), `bytes`, `sha256` of the original file. |
| `extracted_at` | string | UTC timestamp, ISO 8601. |
| `extractor` | string | `odf-xml` (ODP/FODP), `python-pptx` (PPTX), `markitdown`, `pandoc` or `markdown` (read as is). |
| `approximate` | bool | `false` when slides were read from real slide structure (ODP, FODP, PPTX); `true` when a document was split into pseudo-slides. |
| `warnings` | string[] | Linked (not embedded) images, missing pictures, the "approximate structure" notice. Show them to the user. |
| `metadata` | object | Document metadata when present: `title`, `subject`, `description`, `creator`, `initial_creator`, `created`, `modified`, `generator`, `language`, `keywords` (list), `statistics`, `user_defined`; PPTX adds `last_modified_by`, `slide_width_cm`, `slide_height_cm`. Missing keys are omitted. |
| `slide_count` | int | Number of slides (= `len(slides)`), hidden slides included. |
| `slides` | object[] | In presentation order; see below. |
| `assets` | object[] | Images written by `--assets`: `file` (path), `source` (path inside the package or `inline:<sha1>`), `bytes`. Each unique picture is written once. |
| `raw_markdown` | string | Only for converted documents: the full converter output, so nothing is lost if the slide split is wrong. |

## Slide

| Field | Type | Meaning |
|---|---|---|
| `index` | int | 1-based position. Inventory ids use it. |
| `name` | string \| null | ODP `draw:name` (LibreOffice often copies the title here; `page<N>` when unnamed) or PPTX slide name. |
| `hidden` | bool | Hidden in the slide show (ODP `presentation:visibility="hidden"`, PPTX `show="0"`). |
| `layout` | string \| null | Master page or layout name (`TITLE_AND_BODY`, `SECTION_HEADER`, `Title and Content`, ...). A section-header layout with no body usually marks a section divider. |
| `title` | string \| null | Text of the title placeholder; lines joined with `\n`. `null` when the slide has none. |
| `blocks` | object[] | Body content in document order (see below). Empty for title-only slides. |
| `notes` | item[] | Speaker notes as text items (same shape as outline items). |
| `links` | object[] | Every hyperlink: `text`, `href`, and `"in": "notes"` for links inside notes. |

## Blocks

`type: "text"` — a text box or shape.
- `role`: `outline` (body placeholder), `subtitle`, `text` (free text box), `shape` (text inside a drawn shape), or another ODP `presentation:class`.
- `items`: the outline, one item per paragraph:
  - `id`: inventory id, `S<slide>.<n>` numbered across all text blocks of the slide.
  - `level`: 0 for top-level bullets, 1 for the next level, and so on.
  - `list`: `true` if the paragraph is a list item; `false` for plain paragraphs.
  - `text`: plain text. Line breaks inside a paragraph are `\n`, tabs `\t`; `text:s` spaces are kept; soft hyphens are removed; ordinary whitespace is collapsed as ODF requires.
  - `rich` (only when it differs from `text`): Markdown with `**bold**`, `*italic*`, `~~strike~~` and `[label](url)` taken from the character styles. Literal asterisks are escaped.
  - `heading` (converted documents only): the Markdown heading level of the line.

`type: "image"` — `id` (`S<n>.I<k>`), `order` (1-based among the slide's images), `src` (path inside the package, URL, or `inline:<sha1>`), `file` (written copy, or `null` without `--assets`), `name`, `alt` (from the frame's title/description), `width`, `height` (as in the source, e.g. `"12.3cm"`).

`type: "table"` — `id` (`S<n>.T<k>`), `rows`: a list of rows, each a list of cell strings (paragraphs inside a cell joined with `\n`; covered/merged cells are empty strings).

`type: "object"` — `id` (`S<n>.O<k>`), embedded chart, formula or OLE object that was not extracted; `src`, `name`, `note`. Its replacement image, if the file has one, follows as an image block.

## Inventory ids

| Pattern | Unit |
|---|---|
| `S12.3` | 3rd text item on slide 12 (any level) |
| `S12.N1` | 1st speaker-notes paragraph |
| `S12.I1`, `S12.T1`, `S12.O1` | 1st image, table, embedded object |

The slide title is referred to as `S12` itself. `deck-structure` maps every id to a planned slide, a merge, or a reasoned drop.

## Markdown inventory

`--md` writes the same content for reading: a header with source, extractor, metadata and warnings; then per slide `## Slide N — <title>`, a tag line (name if it differs from the title, layout, **HIDDEN**), the outline as nested lists with each item's id in backticks and Markdown emphasis, tables, image placeholders with relative paths, links, and notes as a block quote (`**Notes:** —` when there are none).
