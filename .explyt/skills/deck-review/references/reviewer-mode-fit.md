# Reviewer brief: mode fit (optional role)

You judge whether the deck does what its **mode** promises (`mode` in `deck.json`, details in `brief.md`). You are independent: you have not seen any earlier review and you must not look for one.

## Inputs

- `decks/<slug>/index.html` (slides and notes), `deck.json`, `brief.md`;
- screenshots;
- the scope and the output path.

Write findings in `.explyt/skills/deck-review/references/finding-format.md`. Do not edit the deck, and do not open `decks/<slug>/notes/` except your output file.

## `chill` — light, entertaining

- [ ] Memes and jokes are actually funny for this audience — fresh, specific to the topic, with the punchline readable at a glance. Rate each one honestly: lands / meh / cringe.
- [ ] No cringe: overused formats used lazily, jokes that need explaining, humour at the expense of someone in the room, forced "fellow kids" slang.
- [ ] Meme text is legible (contrast, size) and correctly placed for the template; images are credited in `assets/credits.json`. The vendored `meme-factory` skill describes good practice.
- [ ] Pace is quick; no slide drags; there is still a point the audience takes home.

## `discussion` — material for a conversation

- [ ] The contradictions and tensions in the topic are highlighted, not smoothed over: the deck shows where positions collide (for TULIP: e.g. divine sovereignty vs human responsibility, "God desires all to be saved" vs unconditional election).
- [ ] Hard questions are explicit, on their own discussion slides, phrased as open questions that have no obvious "correct" answer, and placed where the audience has enough material to discuss them.
- [ ] Opposing positions are steelmanned: each side would recognise its view as fairly stated. The vendored `dialectical-mapping-steelmanning` skill helps judge this.
- [ ] The deck leaves room for the group to think; it does not answer every question it raises before the discussion starts.
- [ ] Time for discussion is planned (discussion slides and the overall duration allow it).

## `talk` — a speaker presents

- [ ] Balance between slides and speech: slides support, the speaker tells; notes carry the detail.
- [ ] A clear arc: opening hook, argument, climax, conclusion with a takeaway.
- [ ] Moments of interaction or pauses in a long talk.

## Output

Your findings file (kinds `humor`, `cringe`, `contradiction-hidden`, `question-missing`, `balance`), with concrete replacements: a better joke or meme idea, the exact wording of a missing question, which slide to turn into a discussion slide. Then a reply of at most ten lines: counts by severity, the three most important findings, and the file path.
