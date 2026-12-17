---
name: deck-review
description: 'Independent multi-role review of a deck — fresh parallel reviewers for visual design, audience comprehension, facts and code; findings merged, deduplicated and fact-checked before the user sees them. Part of the presentations toolkit: reached through the `presentations` skill.'
when_to_use: 'Use when the user asks to review, critique, check or proofread a deck, asks whether it is good, beautiful or correct, or after a deck is built or substantially changed.'
---
# Review a deck

> **Language.** Talk to the user in the user's language; the merged findings list is in that language too. Briefs to reviewers and their findings files may be in English; quotes from the deck stay verbatim.

**Goal:** one honest, verified, prioritised list of what is wrong with the deck and how to fix each item — from several independent angles, not one reviewer's taste.

**Main rules:**

- **Independence.** Each role is a separate, fresh reviewer running in parallel with the others. Every review cycle uses **new** reviewers. A reviewer gets only its brief, the deck, `brief.md`, the screenshots and the automated check — never previous reviews, the merged list or your opinion.
- **Nothing unverified reaches the user.** Every Critical and High finding is checked against the actual slide or source before it is shown.
- **No fixes before the user sees the list**, unless the user already asked to fix everything.
- **Be critical.** The owner wants honest reviews. "Fine overall" with three cosmetic notes is a failed review if the deck has real problems; praise is allowed only where it tells the author what to keep.

`<slug>` is the deck folder under `decks/`. Paths below are relative to the repository root.

## Roles

Each role has a brief in `.explyt/skills/deck-review/references/` (written `references/` below). Pass the brief file's full text (or its path, if the reviewer can read files) to the reviewer.

| Role | Brief | Runs |
|---|---|---|
| Visual beauty | `references/reviewer-visual.md` | default |
| Audience comprehension | `references/reviewer-audience.md` | default |
| Factual accuracy | `references/reviewer-facts.md` | default |
| Technical | `references/reviewer-technical.md` | default; via `code-review-orchestrated` when the deck's code changed substantially (step 4) |
| Language & style | `references/reviewer-language.md` | optional: text-heavy decks, after rewrites, or on request |
| Mode fit | `references/reviewer-mode-fit.md` | optional: chill decks with memes, discussion decks |

All reviewers write findings in the format of `references/finding-format.md`. Verification uses `references/verification.md`.

## Steps

### 1. Agree the scope and the roles

Read `decks/<slug>/brief.md` and `decks/<slug>/deck.json` to know the audience, mode, language and duration. Then, unless the user already said, ask **one** structured question (multiple choice) covering both:

- scope: the whole deck, or only the changed slides (name them; get them from `git diff --stat decks/<slug>` and the slide ids);
- roles: default all four for a new deck or a large rewrite; for small edits propose a reduced set that matches the change (wording → Facts + Language; layout → Visual + Technical); list the optional roles with one line on why they might help this deck;
- one option: "fix everything found without asking first".

If `brief.md` is missing, say so and ask the user for audience, mode, language and duration in the same question (or route to the `deck-brief` skill). The audience and facts reviewers cannot work without them.

*Done when:* scope, role set and the fix policy are known.

### 2. Produce the evidence pack

```bash
python .explyt/skills/deck-build/scripts/check_deck.py <slug> --screens <system-temp>/<slug>-review-<date>
```

This runs the automated check and writes `slide-NN.png` for every slide into that folder (outside the repository, so screenshots are never committed); pass the folder's path to the visual and technical reviewers. Keep the check's text output: save it to `decks/<slug>/notes/reviews/<YYYY-MM-DD>-check.txt`.

If the check reports errors that make the deck unusable (it does not load, slides are missing), stop and report them instead of starting reviewers.

*Done when:* screenshots exist for every slide in scope and the check output is saved.

### 3. Prepare the cycle

- Pick the cycle date `<YYYY-MM-DD>` (today). If files for that date already exist in `decks/<slug>/notes/reviews/`, use the suffix `-2`, `-3`, … for this cycle: `<YYYY-MM-DD>-2-visual.md`.
- Do not read previous reviews into the reviewers' context. You may read them yourself later only to note which issues reappeared, after the new reviewers are done.

### 4. Launch the reviewers in parallel

Start one independent reviewer subagent per role, all in one batch so they run in parallel. Give each only:

1. its brief from `references/` and `references/finding-format.md`;
2. the deck path `decks/<slug>/index.html` (plus `deck.json` and `assets/`), and the scope (all slides or the listed slide ids);
3. `decks/<slug>/brief.md`;
4. the screenshot folder and the saved check output;
5. its output path: `decks/<slug>/notes/reviews/<YYYY-MM-DD>-<role>.md` with `<role>` one of `visual`, `audience`, `facts`, `technical`, `language`, `mode-fit`;
6. the instruction to return a summary of at most ten lines (counts by severity, the three most important findings) and the path to the file.

Tell every reviewer explicitly not to open `decks/<slug>/notes/` except its own output file and the check output, and not to edit the deck.

If you cannot start subagents, run each role yourself as a separate sequential pass, finish and write one role's file before starting the next, and do not let one role's conclusions leak into another.

**Technical role via `code-review-orchestrated`.** When the deck's HTML/CSS/JS changed substantially (a new deck, a new layout or component, engine changes, new scripts), run the technical role by applying the built-in `code-review-orchestrated` skill yourself, right after launching the other reviewers, with arguments that answer all its questions so it does not ask the user again:

```text
Review target: the deck folder decks/<slug>/ — index.html, deck.json and assets/ (exclude notes/, source/ and *.md). Scope: <all files | the diff from `git diff <base> -- decks/<slug>`>.
Reviewers (confirmed, do not ask): Line-by-line; Cross-file tracer — compare the deck against the engine template of the deck-build skill (.explyt/skills/deck-build/) and report divergences that break navigation, notes, print or scaling; AI-slop hygiene; ad-hoc reviewer "Deck runtime & accessibility" with the checklist in .explyt/skills/deck-review/references/reviewer-technical.md.
Validation: <on for a new deck | off for small edits> (confirmed, do not ask).
Report in <the user's language>.
```

When it finishes, convert its confirmed findings to `references/finding-format.md` (Error → High or Critical by impact, Warning → Medium, WeakWarning/Info/Typo → Low) and write them to `decks/<slug>/notes/reviews/<YYYY-MM-DD>-technical.md`. Do not publish its report to the user separately; it becomes part of the merged list. For small code edits or no code changes, run the technical role as an ordinary reviewer subagent with `references/reviewer-technical.md` instead.

*Done when:* every chosen role has written its findings file.

### 5. Read, merge and deduplicate

Read every findings file in full — not only the summaries. Merge findings that describe the same problem on the same slide (or the same deck-wide problem): keep the most precise description and the most concrete fix, list all roles that raised it, and take the higher severity only if the reasoning supports it. Drop findings without a slide reference or a concrete problem. Where two roles contradict each other (Visual wants more on a slide, Audience wants less), keep both and mark the conflict for the user.

*Done when:* you have one deduplicated list with provenance.

### 6. Verify Critical and High findings

For every Critical or High finding run one verification pass following `references/verification.md`: a fresh subagent per finding (or per small group from the same slide), or yourself — strictly one finding at a time, reading the actual slide, screenshot or source passage. Medium and Low findings from the facts role that assert an error of fact or reference are verified as well; other Medium/Low findings are spot-checked.

Apply the verdicts: drop rejected findings, change severity where the verifier showed it is wrong, and keep "could not verify" items in a separate group. Write the merged, verified list to `decks/<slug>/notes/reviews/<YYYY-MM-DD>-summary.md`.

*Done when:* every Critical/High finding has a verdict.

### 7. Publish one list to the user

In the user's language, numbered continuously, grouped by severity in the order Critical, High, Medium, Low. Each item:

```text
<n>. [Slide <number> · #<slide-id>] <problem, one or two sentences>
   Fix: <concrete proposed change>
   Roles: <visual, audience, …> · <verified | not verified>
```

Deck-wide items use `[Whole deck]`. After the list:

- **Could not verify** — claims nobody could check against a source, with what is needed to check them;
- **Author's positions the audience may challenge** — contested views flagged by the facts or audience reviewers; these are not errors and are not "fixed";
- **Conflicts** between roles, if any;
- one paragraph verdict: is the deck ready for its audience, and the three changes that would improve it most;
- the question: fix all, fix selected numbers, or leave as is.

Do not paste whole findings files into the chat.

*Done when:* the user has the list and the question.

### 8. Fix on request, then re-check

Fix only what the user chose (everything, if they asked so at step 1). Use the skills that own the change: `deck-build` for code and layout, `deck-visual-language` for palette and type, `deck-images` for visuals, `deck-structure` for sequence. Never "correct" an author's contested position; at most propose wording the author approves.

After fixing, run `check_deck.py <slug> --screens <dir>` again and look at the screenshots of every changed slide yourself. Report what was fixed (by number) and what was not.

Then offer a new review cycle with **fresh** reviewers (back to step 1, usually with a reduced role set focused on the changed slides). Do not reuse the previous reviewers or show them their old reports.

*Done when:* the fixes are applied, the check passes, and the user has been offered the next cycle.

## Leave to the user

- Which findings to fix, and every change to the author's theological, political or personal positions.
- Trade-offs between roles (more visuals vs. less density).
- Whether to start another cycle.

## Don't

- Don't give reviewers previous reports, the merged list or your own impressions — it destroys independence.
- Don't show unverified Critical/High findings, and don't mark a fact as verified without reading the source passage.
- Don't edit the deck during the review cycle (steps 1–7).
- Don't soften findings to be polite; don't inflate cosmetic issues to look thorough.
