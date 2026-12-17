# Style guide: `calvinism-problems`

For the builders of the section fragments. Read `brief.md` and `notes/plan.md` first; this file says how a slide of this deck looks and how your work gets into `index.html`. Slide text is Russian; everything else (comments, class names, this file) is English.

A rendered example of every component is `notes/build/_gallery.html` (copy from it). To see it: `python decks/calvinism-problems/notes/build/assemble.py --preview _gallery`, then open `notes/build/_preview-_gallery.html` over HTTP.

## 1. The owner's style in one paragraph

White slide, ink `#241F31`, Unbounded headline, Golos Text body. Cards have a 3px ink border and a hard offset shadow in a palette colour; pills and chains; the four-colour arch strip along the bottom (automatic, do not add or remove it). A slide is a headline that states the claim plus ONE visual with a few decisive words. The owner's standing complaints: huge empty gaps, walls of text, barely visible outlines. So: fill the slide with a large visual, not with more text; never thin grey borders.

## 2. Colour code

Colour means a stance, in the whole deck. It is set by a **stance class** on a card, chip, mark, pill, lane, eyebrow, SVG group or `l-section` slide. Never colour alone: every use has a label (chip, side label, lane tag).

| Class | Colour | Meaning | Label on the slide |
|---|---|---|---|
| `mine` | teal | the author's reading | «моё прочтение» |
| `calv` | plum | the Calvinist reading | «кальвинизм» |
| `q` | sun | an open hard question | «вопрос» |
| `clash` | ruby | a contradiction, two claims that do not fit | «противоречие» |
| (none) | ink / white | neutral: Scripture itself, shared ground, steps | — |

A stance class sets `--c` (fill), `--c-ink` (text-safe colour) and `--c-tint` (pale background). In new CSS use these or the tokens `--teal`, `--plum`, `--sun`, `--ruby` with `-ink` and `-tint`. Bright fills (`--teal`, `--sun`, `--ruby`) are never text colours: use `-ink`. No other colours, no gradients, no `data-tone`.

Scripture is neutral. A verse card gets a stance only to say whose proof text it is (`mine` = the author leans on it, `calv` = Calvinists lean on it).

## 3. Components (copy-paste)

Slide skeleton. Ids exactly as in `plan.md`, no `s-` prefix (the checker's "id is not meaningful" warning is expected and ignored).

```html
<section class="slide" id="u-offered-choice">
  <div class="head">
    <p class="eyebrow mine">U · Unconditional election</p>
    <h2>Headline: a full claim, up to 12 words</h2>
  </div>
  <!-- ONE visual block here; wrap two blocks in <div class="stack"> -->
</section>
```

The eyebrow is optional; when used it is `<letter> · <English section name>` («0 · Модель», «? · Открытые вопросы»).

**Chips**

```html
<span class="chip mine">моё прочтение</span>
<span class="chip calv">кальвинизм</span>
<span class="chip q">вопрос</span>
<span class="chip clash">противоречие</span>
<span class="chip ref">Ин&nbsp;1:12</span>
```

**Card** (`.card`, add a stance class for the shadow colour; inside `.cards` they form a grid: default 3 columns, `.cols-2`, `.cols-4`)

```html
<div class="cards cols-2">
  <div class="card mine"><h3>Short title</h3><p>Up to 25 words.</p></div>
  <div class="card calv"><h3>Short title</h3><p>Up to 25 words.</p></div>
</div>
```

A card with an icon: put `<svg class="icon" viewBox="0 0 24 24" aria-hidden="true">…</svg>` as the first child of a `.cards .card`.

**Verse card** (`.verse.big` for one verse alone on a slide)

```html
<figure class="verse card mine">
  <blockquote><q>…если кто услышит голос Мой и <mark class="mine">отворит</mark> дверь, войду к нему</q></blockquote>
  <figcaption><span class="chip ref">Откр&nbsp;3:20</span></figcaption>
</figure>
```

`<q>` prints the «ёлочки» itself: do not type them inside `<q>`. `<mark>` takes `mine`, `calv` or `clash` (or nothing: neutral). Mark 1–4 decisive words per verse, never a whole sentence.

**Two readings of one text** (plan: "Two readings"). Calvinist reading always left, the author's always right; 3–4 rows.

```html
<div class="readings visual">
  <div class="readings-head"><span class="chip calv">кальвинизм</span><span class="chip mine">моё прочтение</span></div>
  <div class="row">
    <p class="calv">Calvinist reading, up to 8 words</p>
    <div class="text"><span class="chip ref">Деян&nbsp;13:48</span><q>уверовали все, которые были <mark>предуставлены</mark></q></div>
    <p class="mine">The author's reading, up to 8 words</p>
  </div>
  <!-- more .row -->
</div>
```

The middle column is 3–6 key words of the verse, not the verse. Keep the `visual` class (it tells the checker the block is the slide's visual).

**Contradiction** (`l-versus`): two cards and the ruby marker. Sides take a stance class; two neutral cards are fine when both claims belong to one side.

```html
<section class="slide l-versus" id="t-claim">
  <div class="head"><p class="eyebrow clash">T · Total depravity</p><h2>…</h2></div>
  <div class="versus">
    <div class="card calv"><p class="side-label">Кальвинизм</p><h3>Принять = заслужить</h3><p>Up to 25 words.</p></div>
    <div class="tension"><span class="tension-mark" aria-hidden="true">≠</span><span class="tension-label">не сходится</span></div>
    <div class="card mine"><p class="side-label">Моё прочтение</p><h3>Принять ≠ заслужить</h3><p>Up to 25 words.</p></div>
  </div>
</section>
```

**Claim → objection → reply** (`l-debate`): claim and reply are teal, the objection plum, automatically.

```html
<div class="lanes">
  <div class="card lane claim"><span class="lane-tag">Тезис</span><h3>…</h3><p>…</p><span class="chip ref verdict">1&nbsp;Пет&nbsp;1:1–2</span></div>
  <div class="lane-arrow" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M5 12h14"/><path d="m12 5 7 7-7 7"/></svg></div>
  <div class="card lane objection"><span class="lane-tag">Возражение</span><h3>…</h3><p>…</p></div>
  <div class="lane-arrow" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M5 12h14"/><path d="m12 5 7 7-7 7"/></svg></div>
  <div class="card lane rebuttal"><span class="lane-tag">Ответ</span><h3>…</h3><p>…</p></div>
</div>
```

**Open question** (`l-question`): sun slide with a big «?». The `h2` is the question; options are optional (max 3).

```html
<section class="slide l-question" id="p-devil">
  <span class="chip q">вопрос</span>
  <h2>Если поглотить нельзя, зачем Пётр предупреждает?</h2>
  <div class="options">
    <div class="card option calv"><b>А · КАЛЬВИНИЗМ</b><p>Up to 15 words.</p></div>
    <div class="card option mine"><b>Б · МОЁ ПРОЧТЕНИЕ</b><p>Up to 15 words.</p></div>
  </div>
</section>
```

A question on an ordinary slide (plan column "Question on the slide"): `<p class="note q"><span class="chip q">вопрос</span> …</p>` under the visual, inside `.stack`.

**Section divider** (`l-section`): first slide of every fragment except `02-t.html`, which already has `sec-t`. Ids: `sec-0`, `sec-u`, `sec-l`, `sec-i`, `sec-p`, `sec-q`. Stance: `mine` for 0, `calv` for T U L I P, `q` for «?».

```html
<section class="slide l-section calv" id="sec-u" data-title="U — Unconditional election · Безусловное избрание">
  <p class="section-no" aria-hidden="true">U</p>
  <p class="eyebrow">Unconditional election</p>
  <h2>Безусловное избрание</h2>
  <p class="lead">One-line claim of the section, the author's position</p>
</section>
```

**Chain** (pills joined by arrows; a stance class on a pill colours it). `.chain.map` is the big letter-tile variant used on `how-to-read`.

```html
<ol class="chain">
  <li class="mine">предузнал</li><li>предопределил</li><li>призвал</li><li>оправдал</li><li>прославил</li>
</ol>
```

**Note** (the one-line takeaway under a visual): `<p class="note mine">…</p>`, up to 15 words.

**Stack** (two blocks, centred together, no gap at the bottom): `<div class="stack"> block, block </div>`.

**Fork flow** (process with a fork, also the base for any custom diagram). The viewBox is `0 0 1680 H`: 1 unit = 1 stage px, so text sizes are real. Text is 32px, labels (`.lbl`) 26px; never below 24.

```html
<figure class="forkflow">
  <svg viewBox="0 0 1680 540" role="img" aria-label="What the diagram says, in one sentence">
    <defs><marker id="SLIDEID-tip" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" orient="auto"><path class="tip" d="M0 0 10 5 0 10z"/></marker></defs>
    <path class="arrow" d="M366 240H422" marker-end="url(#SLIDEID-tip)"/>
    <path class="arrow" d="M1116 222C1190 222 1150 90 1216 90" marker-end="url(#SLIDEID-tip)"/>
    <!-- a step: shadow rect + box rect + text; a stance class on the <g> colours it -->
    <g transform="translate(24 180)">
      <rect class="sh" x="8" y="8" width="334" height="120" rx="24"/><rect class="box" width="334" height="120" rx="24"/>
      <text x="167" y="60">Бог призывает</text>
      <!-- who acts: God = filled circle with a crown, human = white circle with a person -->
      <g transform="translate(6 0)"><circle class="who god" r="24"/><g class="ico" transform="translate(-12 -12)"><path d="M11.562 3.266a.5.5 0 0 1 .876 0L15.39 8.87a1 1 0 0 0 1.516.294L21.183 5.5a.5.5 0 0 1 .798.519l-2.834 10.246a1 1 0 0 1-.956.734H5.81a1 1 0 0 1-.957-.734L2.02 6.02a.5.5 0 0 1 .798-.519l4.276 3.664a1 1 0 0 0 1.516-.294z"/><path d="M5 21h14"/></g></g>
    </g>
    <g class="mine" transform="translate(1230 30)">
      <rect class="sh" x="8" y="8" width="440" height="120" rx="24"/><rect class="box" width="440" height="120" rx="24"/>
      <text x="220" y="60">Принял: рождён от Бога</text>
    </g>
    <!-- human marker: <circle class="who" r="24"/><g class="ico" transform="translate(-12 -12)"><circle cx="12" cy="8" r="5"/><path d="M20 21a8 8 0 0 0-16 0"/></g> -->
    <!-- legend, always when markers are used -->
    <g transform="translate(48 500)">
      <circle class="who god" r="18"/><text class="lbl start" x="32" y="0">действует Бог</text>
      <circle class="who" cx="300" r="18"/><text class="lbl start" x="332" y="0">действует человек</text>
    </g>
  </svg>
</figure>
```

Rules for SVG: the marker `id` must be unique in the deck, so prefix it with the slide id; text is centred on `x`,`y` (`.start` = left-aligned); a second line of text is a second `<text>` 38px lower; pill-shaped box = `rx` half the height; keep 24px of room on the right and bottom for the shadows. The God/human markers are the same on every diagram of the deck (plan slides 3, 5, 6, 14, 20).

Engine layouts that also work here unchanged: `l-quote` (`.quote-grid` > `figure.quote` + `.card.commentary`), `l-timeline`, `l-flow`, `l-credits`, `.icon-list`. They are neutral until a stance class is set on an item. See `.explyt/skills/deck-build/references/engine.md`.

## 4. Text budgets

- Headline: a full claim (or the question itself), ≤ 12 words. Use the plan's headline unless it breaks the budget.
- Card: ≤ 25 words. ≤ 4 cards per slide.
- Readings row: ≤ 8 words per side, 3–6 key words of the verse in the middle; 3–4 rows.
- No paragraph over 30 words anywhere. No plain bullet lists.
- A verse is quoted only as far as the argument needs; the rest is cut with «…».
- One idea per slide. If it does not fit, split the slide (new id `<plan-id>-2`) rather than shrink the text.
- Running text ≥ 28px; 24px only for chips and labels.
- No speaker notes: no `<aside class="notes">`.
- No `data-step` fragments: the deck is a handbook and is read without clicking through builds.

## 5. Scripture

- Synodal translation, quoted exactly; check every quote against the text, do not quote from memory.
- Russian «ёлочки» for quotes («…»), „лапки“ for a quote inside a quote. Inside `<q>` the marks are automatic.
- Reference format: «Ин 6:37», with a non-breaking space after the book (`Ин&nbsp;6:37`, `1&nbsp;Пет&nbsp;1:1–2`); verse ranges with an en dash, separate verses with a comma («Евр 10:26, 29»). Every quote shows its reference in a `.chip.ref`.
- Book abbreviations: Быт, Исх, Лев, Втор, 2 Цар, 1 Пар, Ис, Иер, Ос, Мф, Лк, Ин, Деян, Рим, 1 Кор, 2 Кор, Гал, Еф, Флп, Кол, 1 Тим, 2 Тим, Евр, Иак, 1 Пет, 2 Пет, 1 Ин, Откр. No full stop after the abbreviation.
- Trim with «…» only where the meaning does not change. Never trim away the words the other side relies on.
- Use the corrected references from `plan.md` ("Found in the source"), not the ones in the ODP.
- Non-Scripture quotes (Calvin, Augustine, Bavinck, Jordan): author, work and place in the caption; anything not verified against the source gets `<!-- UNVERIFIED: ... -->` next to it and a line in your report.

## 6. Layouts must vary

Use the pattern named in `plan.md` for each slide. Never the same layout on three slides in a row; two "two readings" slides in a row are fine only where the plan has them (15–17). Vary card counts and column splits. Every content slide has a visual (cards, readings, versus, lanes, chain, SVG): a slide of text alone is a defect.

## 7. Icons

Lucide v1.93.0, inline: `<svg class="icon" viewBox="0 0 24 24" aria-hidden="true">` + the `<path>`/`<circle>` elements of the icon. Sources: `C:\Users\kosty\AppData\Local\Temp\calv\icons\<name>.svg` (45 pre-downloaded), or find a name with `python .explyt/skills/third-party/suggest-lucide-icons/scripts/lucide.py search "<concept>"` and take the SVG from `https://unpkg.com/lucide-static@1.93.0/icons/<name>.svg`.

An icon is used once in the deck. Before using one, check the registry; after, append a row. Builders work in parallel, so each builder may only take icons from its own pool below (ask the orchestrator for more):

| Fragment | Icon pool |
|---|---|
| `01-0` | handshake, fence, scale, route, footprints, megaphone, hand-heart, graduation-cap, split, signpost |
| `02-t` | hand, heart, scroll-text, eye, blend |
| `03-u` | key-round, door-open, compass, book-open, feather, frame, gavel, git-fork, repeat |
| `04-l` | church, life-buoy, sunrise, heart-handshake |
| `05-i` | door-closed, message-circle, zap, corner-down-left |
| `06-p` | shield, flame, milestone, sprout, undo-2, refresh-ccw, flower-2 |
| `07-q` | baby, circle-question-mark, sparkles |

Reserved for the whole deck (the "who acts" markers in diagrams, not bullets): `crown` = God, `user-round` = human. `arrow-right` is the lane arrow.

### Icon registry (append: icon → slide id)

| Icon | Slide id |
|---|---|
| crown | diagram marker «действует Бог» (all diagrams) |
| user-round | diagram marker «действует человек» (all diagrams) |
| arrow-right | `.lane-arrow` (all `l-debate` slides) |
| split, fence, scale, route | `common-ground` |
| umbrella, megaphone, lock-open, hand-heart, graduation-cap | `four-graces` |
| award, gift | `t-claim` |
| scroll-text | `t-covenants` |
| heart | `t-calvinist-texts` |
| book-open | `u-foreknowledge` |
| door-open, house, compass | `u-offered-choice` |
| frame, feather, git-fork | `u-romans-9` |
| gavel | `u-calvin-decree` |
| church, life-buoy, heart-handshake, sunrise | `l-whole-world` |
| door-closed, vote, corner-down-left | `i-resist` |
| milestone | `p-keep` |
| shield | `p-not-of-us` |
| baby | `q-infants` |

Icons taken outside the pools above: `umbrella`, `lock-open`, `award`, `gift`, `house`, `vote`. `check_deck.py` reports a repeated icon, so the registry is a convenience, not the guard.

## 8. Do not

- No walls of text, no "obvious" explanatory sentences, no paragraph that repeats the headline.
- No meeting framing («на первой встрече», «в прошлый раз», «как мне ответили»).
- Never name the other participant.
- Never change the author's position, soften it or add arguments he did not make. A doubtful argument becomes a `<!-- QUESTION FOR OWNER: ... -->` comment and a line in your report, not a rewrite.
- Do not present the Calvinist reading as a straw man: state it as a Calvinist would.
- No decorative pictures, photos, emoji, generated images. No new colours or fonts.
- No thin or grey outlines: borders are `var(--border-w) solid var(--ink)`.
- No empty lower half: enlarge the visual, use `.verse.big`, add a `.note`, or use `.stack`.
- Do not edit `index.html`, the gallery, or another builder's fragment.

## 9. Build protocol

1. Each builder writes only its own files in `decks/calvinism-problems/notes/build/`:
   - `<NN>-<section>.html`: the section's slides as plain `<section class="slide ...">` elements, in plan order. No `<html>`, `<head>`, `<style>`, `<script>`.
   - `<NN>-<section>.css` (optional): CSS only these slides need, every selector scoped by slide id (`#u-adam .fork { … }`). Reusable components are already in `index.html`; do not redefine them.

   | File | Slides (plan #) | Starts with |
   |---|---|---|
   | `01-0.html` | 3–6 | `sec-0` |
   | `02-t.html` | 7–10 | `sec-t` (already there: append after it) |
   | `03-u.html` | 11–21 | `sec-u` |
   | `04-l.html` | 22–25 | `sec-l` |
   | `05-i.html` | 26–28 | `sec-i` |
   | `06-p.html` | 29–36 | `sec-p` |
   | `07-q.html` | 37–42 (incl. `sources`) | `sec-q` |

2. Check your own fragment without touching `index.html`:

   ```bash
   python decks/calvinism-problems/notes/build/assemble.py --preview 03-u
   python .explyt/skills/deck-build/scripts/check_deck.py decks/calvinism-problems/notes/build/_preview-03-u.html --screens <dir>
   ```

   0 errors, then look at every screenshot (gaps, walls of text, weak outlines). `_preview-*.html` files are git-ignored.

3. The orchestrator assembles the deck: `python decks/calvinism-problems/notes/build/assemble.py`. It keeps `title` and `how-to-read`, writes the fragments in filename order between `<!-- BUILD:BEGIN -->` and `<!-- BUILD:END -->` (inside `SLIDES:BEGIN/END`), puts the fragment CSS between `/* FRAGMENTS:BEGIN */` and `/* FRAGMENTS:END */`, fails on duplicate slide ids, and changes nothing else. It is idempotent. Never edit those two blocks in `index.html` by hand: edit the fragment and re-run.

4. Report: slides written (ids), icons taken, every `UNVERIFIED` and `QUESTION FOR OWNER`, anything from the plan left out and why.
