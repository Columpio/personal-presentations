---
name: deck-structure
description: "Plans or restructures a deck's storyline: assertion headlines, section order, strongest arguments first, contradictions and open questions, an inventory so nothing is lost; writes notes/plan.md. Part of the presentations toolkit: reached through the `presentations` skill."
when_to_use: Use after the brief and before building, when a deck is created, imported from another format, merged, split, shortened or reordered.
---
# Deck structure

Goal: a slide plan in which every slide states one claim, the sequence builds an argument the audience can follow, and nothing from the source is lost by accident. The plan is written to `decks/<slug>/notes/plan.md` and approved by the owner before `deck-build` writes HTML.

Main rule: restructure deliberately, never silently. Every source item is either mapped to a planned slide, merged (say where), or dropped with a reason the owner sees.

## Inputs

- `decks/<slug>/brief.md` (mode, audience, language, length, goal). If it is missing, stop and run `deck-brief` first.
- The source: an import inventory from `deck-import` (`notes/import/*.md`), an existing deck, or the owner's notes.

## Steps

1. **Inventory.** List every source unit (slide, point, quote, reference, note, image) with an id such as `S12.3`. For an existing deck, use its slide ids. Done when the inventory covers the whole source.
2. **Governing thought and sections.** Write the deck's one-sentence governing thought, then the sections that support it. Use the vendored `pyramid-principle-core` and `pyramid-presentation` skills for the method (governing thought → key lines → support, assertion headlines). Keep a structure the owner already gave (for example "0. my model; 1–5. one section per letter of TULIP"); improve inside it rather than replacing it. Done when every section has a one-sentence claim.
3. **Arguments inside sections.** For debate material use the vendored `dialectical-mapping-steelmanning` skill: state each opposing position at its strongest, then the response. Order arguments strongest first, so that a shortened delivery still covers the best material; mark the strength you assumed (strong / medium / weak) so the owner can disagree. Done when each section lists its arguments in order with the strength mark.
4. **Slide plan.** For each slide: id (stable, kebab-case, e.g. `ue-foreknowledge`), assertion headline (a full sentence, the slide's takeaway), the content it carries (inventory ids), the visual pattern that will carry it (name a pattern from `deck-visual-language`), and for `discussion` decks the explicit hard question or contradiction the slide puts to the audience. Budget: one focal point per slide; split slides that hold two claims; a long quote gets its own slide or a quote + commentary layout. Done when every inventory id appears in the plan or in the "dropped" list.
5. **Mode-specific passes.**
   - `discussion`: each section ends with or contains an open-question slide; contradictions between texts or positions are shown side by side, not narrated; opponents' best texts appear in full, not as straw men.
   - `talk`: an opening hook, three to five key messages, a recap.
   - `chill`: pacing with light moments; memes planned where they reinforce a point.
   - Handbook decks (no fixed time): slides must explain themselves without a speaker; arguments strongest first; a section map slide so a presenter can skip.
6. **Write `notes/plan.md`** with: the governing thought; the section list; the slide table (id, headline, content ids, visual pattern, question); a "Changes from the source" list (moved, merged, dropped with reasons); a "Found in the source" list of defects (typos, wrong references, duplicated points) for the owner, not fixed silently. Done when the file exists and the counts add up (inventory items = mapped + merged + dropped).
7. **Ask for approval.** Show the owner the section list, the changes and the dropped items in a short summary; apply corrections; only then hand over to `deck-build`. If the owner said to proceed without approval, record that in `brief.md` and continue.

## Don'ts

- Do not rewrite the author's position. Restructuring changes order, grouping, headlines and visual form; the substance of the argument stays the author's.
- Do not drop a source item because it is hard to visualise; find a pattern or ask.
- Do not create topic headlines ("Predestination"); write claims ("Election in 1 Peter 1:2 follows foreknowledge").
