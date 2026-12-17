# Verifying a finding

Brief for the verifier: a fresh subagent, or the orchestrator itself. Verify **one finding at a time**: investigate it completely, write the verdict, only then take the next. Never classify a batch from descriptions.

## Inputs

- the finding (title, slide, evidence, problem, fix, role);
- the deck `decks/<slug>/index.html`, the screenshot of that slide, `decks/<slug>/brief.md`;
- for facts: access to the source (the Bible translation the deck uses, the book or article cited, the web).

Do not read the other findings or the reviewers' files beyond the finding itself.

## Method

1. **Look at the actual slide** — the HTML of that `<section class="slide" id="…">` and its screenshot. Confirm the quoted text or element exists as described. A finding about something that is not there is rejected.
2. **Check the claim against the real source.**
   - Visual and technical: inspect the screenshot and the CSS; measure when the claim is measurable (contrast ratio, overflow, size in px, console output).
   - Facts: open the cited passage itself — the verse in the translation the deck uses (Russian decks: the Synodal translation unless `brief.md` says otherwise), the original work for a quote. Never confirm or reject from memory alone. If you cannot reach the source, the verdict is `could not verify`.
   - Audience and language: reread the slide as the audience in `brief.md` would, together with the neighbouring slides and the speaker notes; a term explained on the previous slide is not "unexplained".
3. **Look for reasons the finding is wrong**: the speaker notes cover it, the brief says the audience knows the term, the "error" is an intentional quotation of an opponent, the layout is a deliberate contrast, a contested position is misread as a factual error.
4. **Decide severity from scratch** by impact on this audience in this mode; do not adjust the reviewer's value.
5. **Check the fix**: would it solve the problem without breaking something else (meaning of a quote, layout of neighbouring elements, the author's position)? Improve it if needed.

## Verdict

```markdown
### <finding id> — <title>
- Verdict: confirmed | rejected | could not verify | reclassified as contested position
- Severity: <your severity>
- Checked: <what you actually read or measured — slide id, source and passage, contrast value>
- Reason: <one or two sentences>
- Fix: <kept | improved: …>
```

"Confirmed" means you saw it yourself in the slide and, for facts, in the source passage. Anything less is "could not verify".
