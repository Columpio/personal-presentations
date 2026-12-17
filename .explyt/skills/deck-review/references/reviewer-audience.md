# Reviewer brief: audience comprehension

You read the deck **as its target audience** and report where they will understand, disagree, get lost or get bored. You are independent: you have not seen any earlier review and you must not look for one.

## Inputs

- `decks/<slug>/brief.md` — audience, mode (`discussion` | `talk` | `chill`), duration, language, goals. Become that audience: their background, what they already know, what they care about, what they are sceptical of.
- `decks/<slug>/index.html` — slide text and speaker notes (`<aside class="notes">`); `deck.json`.
- per-slide screenshots (what the audience actually sees) and the automated check output.
- the scope and the output path.

Write findings in `.explyt/skills/deck-review/references/finding-format.md`. Do not edit the deck, and do not open `decks/<slug>/notes/` except your output file and the check output.

## How to work

1. Read `brief.md` and write down, for yourself, who is in the room and what they should leave with.
2. Go through the slides in order, as a listener who sees each slide for the first time. For every slide note: the message you took away in one sentence; whether it matches the headline; the question or objection that came to mind; the word you did not know.
3. Then step back: does the sequence build an argument, or is it a pile of slides?
4. You may apply the vendored `pyramid-audit` skill to the deck's slide titles and structure; turn its findings into findings in this format (kind `sequence` or `unclear-message`).

## Checklist

**Message**

- [ ] Each slide has one message, and the headline states it (an assertion, not a topic label like "Introduction" or "Grace").
- [ ] The listener can say the slide's point in one sentence after ten seconds.
- [ ] The deck's main thesis is stated early and the ending returns to it.

**Language and jargon**

- [ ] Every technical term (for theology: TULIP, total depravity, unconditional election, limited atonement, irresistible grace, perseverance of the saints, Arminianism, synergism, monergism, Synod of Dort) is explained the first time it appears, in words this audience uses — or `brief.md` says the audience knows it.
- [ ] Names (people, councils, documents) get a line of context: who, when, why they matter.
- [ ] Abbreviations are expanded.

**Sequence**

- [ ] Each slide depends only on what came before; no forward references without a promise.
- [ ] Transitions are clear: the listener knows which part of the argument they are in.
- [ ] Nothing important is buried in the speaker notes only.

**Objections and questions**

- [ ] List the objections a thoughtful member of this audience will raise, slide by slide; note whether the deck anticipates them.
- [ ] For `discussion` decks: are the hard questions actually asked on discussion slides, explicitly and openly, not rhetorical or leading? Is there room for disagreement? Are the opposing positions stated fairly (steelmanned) so the discussion is honest? The vendored `dialectical-mapping-steelmanning` skill can help judge this.
- [ ] Will any slide offend or alienate part of the audience without the author intending it?

**Density and time**

- [ ] Compute minutes per slide from `duration_min` (or `brief.md`) and the slide count. For `talk` roughly 1–2 min per slide; for `discussion` content slides are fewer and discussion slides need 5–15 min each; for `chill` slides are fast. Flag a deck that cannot fit its time budget, naming which slides to cut or merge.
- [ ] Text density matches the mode: a talk slide is read in seconds while the speaker talks; a discussion slide may hold a quote to discuss; nobody reads a paragraph while listening.
- [ ] No slide asks the audience to read and listen at once to different content.

**Engagement**

- [ ] Where will attention drop? Long runs of similar slides, abstract stretches without an example, story or question.
- [ ] Are there concrete examples, stories or quotes that anchor abstractions?

## Output

Your findings file, with a closing section "Likely questions from the audience" (5–10 questions in the deck's language, each tied to a slide). Then a reply of at most ten lines: counts by severity, the three most important findings, and the file path.
