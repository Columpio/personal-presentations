# Finding format

Every reviewer writes one Markdown file at the path it was given. Write in English or in the deck's language; quote slide text verbatim in the deck's language.

## File layout

```markdown
# <Role> review — <slug> — <YYYY-MM-DD>

Scope: <all slides | slide ids>
Inputs used: index.html, brief.md, screenshots (<count>), check output

## Summary
<3–6 sentences: overall verdict for this role, counts by severity, the most important problem.>

## Findings

### F1. <short title, no trailing period>
- Severity: Critical | High | Medium | Low
- Slide: <number> · #<slide-id>   (or: Whole deck)
- Evidence: <what exactly you saw — quoted text, element, screenshot file, measured value, source passage>
- Problem: <what is wrong and why it matters for this audience or this deck>
- Fix: <a concrete change: what to replace with what, which element to move, which reference to use>
- Confidence: high | medium | low
- Kind: <role-specific, see below>

### F2. …

## What to keep
<optional, at most 3 bullets: things that work and must survive fixes>
```

## Severity

- **Critical** — the deck fails its purpose or embarrasses the author in front of the audience: a wrong scripture reference or misquote that changes meaning, a slide that does not render or is unreadable, a broken deck on load, a claim that is false and central to the argument.
- **High** — a clear problem most of the audience will notice: unexplained key term, a slide whose message is lost, visible overflow or clipping, barely visible text or controls, a misattributed quote, a factual error in a supporting point, a dull wall of text on a key slide.
- **Medium** — noticeable but local: weak hierarchy, a layout repeated too often, a missing visual, an imprecise date, a calque, a missing focus style.
- **Low** — polish: spacing, typography details, minor wording, nice-to-have improvements.

Rate by impact on this audience in this mode, not by how easy the fix is.

## Kind values per role

- Visual: `hierarchy`, `layout-rhythm`, `whitespace`, `color-contrast`, `typography`, `alignment`, `icons`, `diagram`, `missing-visual`, `decorative-visual`, `overflow`, `distinctiveness`.
- Audience: `unclear-message`, `jargon`, `objection`, `lost-thread`, `sequence`, `density`, `timing`, `missing-question`.
- Facts: `reference-error`, `misquote`, `truncated-quote`, `misattribution`, `date-number`, `needs-source`, `contradiction`, `could-not-verify`, `contested-position`.
- Technical: `runtime-error`, `broken-asset`, `overflow`, `scaling`, `navigation`, `notes-print`, `accessibility`, `performance`, `security`, `engine-divergence`.
- Language: `calque`, `unnatural`, `terminology`, `typography`, `register`, `typo`.
- Mode fit: `humor`, `cringe`, `contradiction-hidden`, `question-missing`, `balance`.

## Rules

- One problem per finding. A deck-wide pattern is one finding with the list of affected slides, not ten copies.
- Every finding names a slide (number and id) or says `Whole deck`, and has a concrete fix.
- No finding is a valid outcome for a role; do not invent problems to fill the list.
- Do not edit the deck. Do not read other reviewers' files or earlier reviews.
