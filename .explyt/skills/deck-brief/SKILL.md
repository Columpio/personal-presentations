---
name: deck-brief
description: "Interviews the owner about a new or reworked deck (mode, audience, language, length, goal, visuals) with quick structured questions and writes decks/<slug>/brief.md. Part of the presentations toolkit: reached through the `presentations` skill."
when_to_use: Use before building a new deck, or when an existing deck has no brief.md, or when its audience or mode changes.
---
# Deck brief

Goal: before any slide is written, pin down who the deck is for and what kind of deck it is, then record it in `decks/<slug>/brief.md`. Every later step (structure, visuals, build, review) reads that file, so a vague brief makes every later step guess.

Main rule: ask, do not assume. Use a structured question tool with selectable options when you have one (several short questions in one call, options with a recommended default first); otherwise a numbered plain-text list the owner can answer by numbers. Skip any question the request or the source material already answers, and say what you inferred.

## 1. Collect what is already known

Read the request, the source material (an imported deck inventory from `deck-import`, notes, a document), and an existing `brief.md` if there is one. Note what is already decided.

Done when you have a list of the open questions only.

## 2. Ask the open questions in one round

Ask at most four questions per call and at most two calls. The core set:

1. **Mode** — the kind of deck. Options:
   - `discussion` — concentrated, maximum information, for a thoughtful or expert audience; contradictions highlighted, hard questions asked explicitly on slides; no decorative pictures, visuals are design and diagrams of ideas.
   - `talk` — an ordinary talk that carries ideas across; meaningful pictures, a few memes, a few hard questions.
   - `chill` — relaxed, entertaining; memes and illustrations welcome.
2. **Language** of the slides (any language; the repository itself stays English).
3. **Audience** — who they are, what they already know, what they believe or object to, what they should think or do afterwards.
4. **Length and delivery** — minutes, or "handbook" (a self-explaining reference deck presented at different speeds); projector, video call or reading alone; speaker notes yes/no.

Ask these too when they matter and are not obvious: the goal in one sentence; the source of truth (which translation of a text, which data); tone; things that must be included or avoided; image policy beyond the mode default (photos, generated images, memes); whether the deck is public on the site or a draft.

Done when every core field has an answer or an explicit default the owner accepted.

## 3. Write `decks/<slug>/brief.md`

If the deck does not exist yet, write just `decks/<slug>/brief.md`; `deck-build`'s `new_deck.py` later creates the rest in the same folder (it accepts a folder without `index.html` and `deck.json`). Until then the folder holds no `deck.json`, so do not run the catalog build in between. `brief.md` is not deployed to the site, but it is committed to a public repository: keep confidential details out of it.

Format:

```markdown
# Brief: <title>

- Slug: <slug>
- Mode: discussion | talk | chill
- Language: <code and name>
- Audience: <who, what they know, what they believe, likely objections>
- Goal: <one sentence: what the audience should think or do afterwards>
- Length: <N minutes | handbook (self-explaining, any speed)>
- Delivery: <projector | video call | reading>; speaker notes: <yes | no>
- Source of truth: <e.g. Synodal translation; dataset X>
- Visual policy: <mode default, plus exceptions>
- Must include: <...>
- Must avoid: <...>
- Publication: <published | draft>

## Decisions and open questions
- <decision with date>
- <open question>
```

Once `deck.json` exists, its `mode`, `lang`, `audience` and `duration_min` (when a length in minutes is known) must match the brief: pass them to `new_deck.py`, or edit an existing `deck.json`.

Done when `brief.md` exists, every field is filled or marked "not applicable", and `deck.json` agrees with it.

## Don'ts

- Do not ask about things the owner already answered in this conversation or in an earlier brief.
- Do not invent the audience's beliefs; if unknown, write "unknown" and ask.
- Do not put the brief's private details (names of third parties, internal context) on slides unless the owner asks.
