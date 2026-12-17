# Deck engine reference

Everything a deck needs lives in one file, `decks/<slug>/index.html`, copied from `templates/deck.html`. The demo slides in the template are the canonical markup for every layout: copy from them.

## File anatomy

| Part | What it is | Edit it? |
|---|---|---|
| `<head>` meta | title, description, `og:*` (image is the relative `preview.png`), theme-color, inline SVG favicon, Google Fonts link | Yes, per deck |
| `DESIGN TOKENS` (`:root`) | palette, type scale, spacing, radii, shadow, motion | Yes: this is how a deck is restyled |
| Slide tones | `data-tone` colour sets | Yes, when the palette changes |
| `ENGINE` CSS | stage, slide switching, chrome, overlays, presenter | No |
| `CONTENT STYLES` | type, icons, cards, layouts | Extend when a deck needs a new layout |
| `PRINT / PDF` | one slide per page | No |
| `<!-- SLIDES:BEGIN -->` ... `<!-- SLIDES:END -->` | the slides | Yes |
| Chrome markup and `<script>` | progress, counter, overlays, engine code | No |

The stage is 1920x1080 and is scaled as a whole to the viewport, so every size in a slide is in stage px. Slides are switched with `visibility` and `opacity`; all of them stay laid out and can be measured.

## Slide skeleton

```html
<section class="slide l-assert" id="s-review-time" data-tone="ink">
  <div class="head">
    <p class="eyebrow">Short context label</p>
    <h2>The takeaway as a full sentence</h2>
  </div>
  ... one focal visual ...
  <p class="source">Source: ...</p>
  <aside class="notes"><p>What to say.</p></aside>
</section>
```

- `id`: stable and meaningful, `s-<topic>`. Used by deep links and reviews.
- `data-tone`: `ink`, `violet`, `pink`, `yellow`, `blue`; omit for the default paper. Chart colours are tuned for paper and `ink`. Use the four colour tones for title, divider, question and quote slides, not for data slides: a blue bar on a blue slide disappears and the checker does not test non-text contrast.
- `data-title="..."`: label for the overview and screen readers when the slide has no heading.
- The slide is a flex column with `--gap-l` between children. A block with `flex: 1` (most layouts) takes the remaining height and centres its content.

## Layouts

The class on `<section>` names the layout; the inner block carries the styles.

| Layout | Section class | Inner markup | Use for |
|---|---|---|---|
| Title | `l-title` | `.eyebrow`, `h1`, `.lead`, `.meta` | First slide. Long titles: shorten, or lower `--fs-hero` on that slide |
| Section divider | `l-section` | `.section-no`, `.eyebrow`, `h2`, `.lead` | Start of a part |
| Assertion + visual | `l-assert` | `.head`, `.body` (figure + 520px side card; `.body.solo` for the figure alone), `.source` | A claim and the one figure that proves it |
| Split | `l-split` | `.head`, `.split` (two equal columns) | Text or icon list beside a visual |
| Comparison / contradiction | `l-versus` | `.head`, `.versus` > `.card.side-a`, `.tension`, `.card.side-b` | Two positions in tension |
| Quote + commentary | `l-quote` | `.quote-grid` > `figure.quote`, `.card.commentary` | A quote and what to make of it |
| Claim, objection, rebuttal | `l-debate` | `.head`, `.lanes` > `.lane.claim`, `.lane-arrow`, `.lane.objection`, `.lane-arrow`, `.lane.rebuttal` | Steelmanned argument |
| Timeline | `l-timeline` | `.head`, `ol.timeline` > `li` (`time`, `h3`, `p`), `li.is-now` | Events in time, 3 to 6 points |
| Process / flow | `l-flow` | `.head`, `ol.flow` > `li.card` | Ordered steps, 3 to 5 |
| Card grid | `l-cards` | `.head`, `.cards` (`.cols-2`, `.cols-4`) > `.card` with an icon | Parallel items |
| Open question | `l-question` | `.eyebrow`, `h2` (the question), `.options` > `.card.option`, `.stakes` | A question put to the room |
| Credits | `l-credits` | `.head`, `dl.credits`, `.thanks` | Sources and thanks |

## Components

- `.head`, `.eyebrow`, `.lead`, `.source`, `.muted`, `.mark` (highlighter on a word).
- `.card`: white paper with an ink edge and a hard offset shadow; set its colour with `style="--card-shadow: var(--yellow)"`. Cards stay white on every tone.
- `.chip`: small pill label. `.stat`: `<b>` big number + `<span>` unit or caption; colour with `--stat-color`.
- `.figure`: wrapper for the focal visual, with optional `figcaption`. `.bars` > `.bar` (`style="--v:.5"`, `.is-key` for the highlighted bar) is a CSS bar chart. `.donut` is an SVG ring chart with a `.legend`.
- Images: `<img>` inside `.figure`, always with `alt`. Files go in `assets/`, licences in `assets/credits.json`.
- Diagrams the template does not have: write inline SVG inside a `.figure`, colours from the tokens, text no smaller than 24 stage px, `role="img"` plus `aria-label`.

### Icon lists

```html
<ul class="icon-list">
  <li><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="..."/></svg><span><b>Term:</b> explanation</span></li>
</ul>
```

Each `<li>` starts with its own inline `<svg class="icon" aria-hidden="true">`: 24x24 viewBox, strokes only, `currentColor`. The tile colour cycles through six palette tints automatically. One icon per bullet, never repeated in the deck. Up to six bullets fit beside a visual.

## Tokens

| Group | Tokens |
|---|---|
| Palette | `--paper`, `--paper-2`, `--ink`, `--ink-2`, and for each of `pink`, `blue`, `yellow`, `green`, `orange`, `violet`: `--X` (fill), `--X-ink` (text-safe on white), `--X-tint` (pale background); `--letterbox` |
| Roles | `--bg`, `--fg`, `--fg-2`, `--accent`, `--accent-ink`, `--surface`, `--surface-fg`, `--edge`, `--track`, `--qmark`, `--deco-a`, `--deco-b`, `--deco-blend` |
| Type | `--font-display`, `--font-body`, `--font-mono`; `--fs-hero` 128, `--fs-h1` 96, `--fs-h2` 64, `--fs-h3` 40, `--fs-lead` 38, `--fs-body` 32, `--fs-small` 28, `--fs-label` 24; `--lh-*`, `--track-display` |
| Space and shape | `--pad-x`, `--pad-y`, `--gap-xs` to `--gap-xl`, `--radius-s/m/l`, `--border-w`, `--shadow-x`, `--shadow-y` |
| Motion | `--motion`, `--ease` |

Rules when you change them:

- Running text is never below 28px; `--fs-label` (24px) is for mono labels, sources and captions only. The checker fails anything under 24px.
- Use `--X-ink` for coloured text on white or paper; the bright `--X` fills do not have enough contrast as text. Text must reach WCAG AA (4.5:1, or 3:1 from 32px, or from 24px bold).
- When you change fonts, keep a system fallback stack with Cyrillic and update the Google Fonts link. The deck must stay readable with the fonts blocked.
- Update `theme-color` and the favicon colours with the palette.

## Speaker notes

`<aside class="notes">` inside a slide, any HTML. Never visible on the slide or in print. `N` opens the notes drawer in the audience window; the presenter window shows them large.

## Fragments

Add `data-step="1"`, `"2"`, ... to elements. They appear in that order, one key press each, before the deck advances; elements sharing a number appear together. Going back to a slide shows all of its builds. Fragments are ignored on the first slide, in print and in the overview, and appear without animation under reduced motion. Use them to pace an argument, not for decoration.

## Keyboard and pointer

| Input | Action |
|---|---|
| Right, Down, PageDown, Space | Next build or slide |
| Left, Up, PageUp, Shift+Space | Previous |
| Home / End | First / last slide |
| `O` | Overview grid; arrows move, Enter or click opens, Esc closes |
| `N` | Notes drawer (Esc closes) |
| `S` | Presenter window |
| `B` or `.` | Black screen |
| `F` | Fullscreen |
| `H` | Hide or show the progress bar and counter |
| `?` | Keyboard help, with the link back to all presentations |
| Click or tap | Right 70% of the screen advances, left 30% goes back |
| Swipe | Left advances, right goes back |
| Wheel | One step per gesture |
| In the presenter | The same navigation keys; `P` pauses the timer, `R` resets it |

Add `data-no-nav` to an element whose clicks must not change the slide. Links, buttons and form controls never do.

## URLs

- `#/N` (1-based) opens slide N and survives reload; `#/s-some-id` also works and is rewritten to the number.
- `?presenter`: presenter view (current slide, next slide or build, notes, elapsed timer, clock, slide x/N). Normally opened with `S` as a popup.
- `?preview=N`: one slide with no chrome; used by the presenter's frames.
- `?debug`: red outline on slides and elements flagged by the overflow guard.

The audience and presenter windows sync both ways over `BroadcastChannel`, with a `localStorage` event fallback. Either window can be reloaded: it asks the other for the current slide and build. Two audience tabs do not sync with each other. Sync needs both windows in the same browser on the same origin, so serve the deck over HTTP (`python -m http.server` in the repository root) rather than opening it as a file.

## Chrome

The progress bar and counter are hidden on slide 1, so the gallery thumbnail is clean. The "All presentations" link (`../../`) sits in the top-left corner and shows only on hover or keyboard focus; it is also in the help overlay.

The fullscreen button sits in the top-right corner: it shows on hover or keyboard focus, and stays half-transparent on touch screens, where there is no hover and no `F` key. Fullscreen asks the browser to turn a phone to landscape. Where the browser has no page fullscreen (Safari on iPhone), the button shows a hint to add the page to the Home Screen.

## Overflow guard

On load and resize the engine measures every slide and logs a console warning for any element outside the stage or clipped by its container. It never resizes anything. Open the deck with `?debug` to see the outlines. Decoration that leaves the stage on purpose gets `data-bleed`. `window.deck.checkOverflow()` returns the report.

## Script API

`window.deck`: `index`, `step`, `total`, `slides`, `labels`, `mode`, `steps(i)`, `go(i, step)`, `next()`, `prev()`, `checkOverflow()`, `toggleOverview()`, `toggleNotes()`, `toggleHelp()`, `toggleBlackout()`.

## Print and PDF

Print from the browser, or `page.pdf(prefer_css_page_size=True, print_background=True)` in Playwright: one slide per 1920x1080 page, all builds shown, backgrounds kept, chrome and notes hidden.

## Accessibility built in

`lang` on `<html>`; each slide is a labelled group with `aria-roledescription="slide"`; slides other than the current one are `inert`; a polite live region announces "Slide N of M: headline"; overlays trap and return focus; `prefers-reduced-motion` turns transitions off. Your part: a real `alt` on images, `aria-label` on SVG figures, `aria-hidden="true"` on decorative icons, and a headline on every slide.

## What check_deck.py enforces

`python .explyt/skills/deck-build/scripts/check_deck.py <slug-or-path> [--screens DIR] [--width 1920 --height 1080]`

Errors (exit code 1):

- an element outside the stage, content clipped by its container, or content spilling below its box;
- text under 24 stage px (SVG text included);
- `<img>` without `alt`;
- an `.icon-list` bullet that does not start with its own `<svg class="icon">`, or two bullets on a slide with the same icon;
- no `<h1>`/`<h2>` headline (exempt: `l-title`, `l-section`, `l-quote`, or `data-no-headline`);
- text contrast below WCAG AA where the background is a plain colour;
- notes visible on a slide, duplicate slide ids, missing `lang` or head meta tags;
- console errors and failed requests;
- any engine check failing: keyboard navigation, `#/N` deep link, overview, notes drawer, help and blackout, presenter sync, print mode.

Warnings (exit code 0, still read them):

- no visual element on a slide (exempt: `l-title`, `l-section`, `l-question`, `l-credits`, or `data-no-visual`);
- a headline under four words, which is usually a topic label;
- the same icon on more than one slide;
- plain `<ul>`/`<ol>` bullets;
- SVG with `role="img"` but no label, icon without `aria-hidden`;
- slide id missing or not meaningful;
- slides without notes; demo slides left from the template.

Not checked, so look at the screenshots: spacing and balance, whether the visual actually supports the headline, non-text contrast (chart colours against the slide tone), text over images or gradients, and whether an icon fits its bullet.

`--screens DIR` saves `slide-NN.png` for every slide with all builds shown, and `slide-01-1280x720.png`, the view the gallery thumbnail uses.
