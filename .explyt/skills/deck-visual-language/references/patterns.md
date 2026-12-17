# Visual information patterns

Pick by the shape of the content. Each pattern names the engine layout class from `deck-build` (`references/engine.md` there) where one exists; otherwise build it with plain HTML/CSS and inline SVG. Patterns 16–22 suit dense `discussion` decks: they keep the quote, its source, the opposing argument, the reply and the open question visible at once.

| # | Pattern | Use when the content is | Implementation hint |
|---|---|---|---|
| 1 | Comparison matrix | alternatives × criteria | `<table>` with highlighted cells, ✓/✗ icons plus words, compact legend |
| 2 | Side-by-side cards | two or three options or positions | CSS grid cards with aligned fields in the same order |
| 3 | Ranked bars | ordered quantities | inline SVG horizontal bars, label and value at the bar end |
| 4 | Slopegraph | before/after change or rank shift | SVG points joined by lines, labels at both ends |
| 5 | Small multiples | one measure across groups | repeated compact SVG plots on one shared scale |
| 6 | Timeline | sequence, milestones, history of salvation | horizontal axis with annotated nodes; highlight the current node |
| 7 | Process flow | ordered steps, an "order of salvation" | numbered boxes and arrows; who acts at each step shown by colour + icon |
| 8 | Decision tree | conditional choices | SVG branches, decision diamonds, outcome leaves |
| 9 | Causal chain | cause → mechanism → effect | connected nodes with verb labels on arrows |
| 10 | Feedback loop | reinforcing or balancing dynamics | circular SVG arrows with numbered stages |
| 11 | Hierarchy / tree | levels, taxonomy | indented tree or SVG connectors |
| 12 | Part-to-whole | composition | stacked bar or labelled nested rectangles, not an unexplained pie |
| 13 | System map | components and relations | nodes and edges with an edge-type key |
| 14 | Concept map | definitions and dependencies | clustered nodes, short verbs on links |
| 15 | Two-axis map of positions | where views or authors stand | labelled quadrants, plotted actors, the author's position marked |
| 16 | Contradiction panel | two statements in tension | two columns joined by a central "tension" marker; the clashing words highlighted in both |
| 17 | Claim → objection → rebuttal | debate on one point | three lanes left to right, each with its source reference; the decisive phrase highlighted |
| 18 | Quote + commentary | a text and its reading | large quote block, reference visible, callouts anchored to specific words |
| 19 | Claim–evidence graph | a claim supported or challenged by several texts | claim node, text nodes, green/red edges plus labels "supports" / "challenges" |
| 20 | Question funnel | from broad to the hard question | narrowing cards ending in one explicit open question |
| 21 | Definition anatomy | a term and its boundaries | central definition, labelled inclusions and exclusions |
| 22 | Two readings of one text | the same verse read by two systems | the quote once in the middle, each reading as an annotation layer on one side |
| 23 | Scenario strip | outcomes under different assumptions | aligned cards sharing the same fields |
| 24 | Annotated artefact | a document, screenshot, manuscript | the image with numbered callouts |
| 25 | Big question | an open question for discussion | one large question, a short context line, optional "what each side would answer" |
| 26 | Section map | where we are in the deck | the section list with the current one highlighted (useful in handbook decks) |

## Evidence-based rules (with sources)

- Words plus purposeful graphics beat words alone, but only when the graphic carries meaning (Mayer, multimedia principle). https://onlinelibrary.wiley.com/doi/10.1111/jcal.12197
- Remove extraneous material; signal the important relation; place labels next to what they describe (coherence, signalling, spatial contiguity). https://sites.uw.edu/somlearningtech/principles-for-teaching-with-multimedia/
- An assertion headline with visual evidence was understood and remembered better than topic + bullets (Alley et al.). https://writing.engr.psu.edu/research.html
- Bullet outlines fragment reasoning (Tufte, The Cognitive Style of PowerPoint). https://www.edwardtufte.com/book/the-cognitive-style-of-powerpoint-pitching-out-corrupts-within-ebook/
- Projected text needs large sizes; contrast at least 4.5:1 for normal text; never colour alone. https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html , https://www.w3.org/WAI/WCAG21/Understanding/use-of-color

## Background: visual answers in AI assistants

ChatGPT moved from plain Markdown towards visual answers: inline images (Nov 2025), "More visual responses" with at-a-glance summaries and highlighted entities (Jan 2026), interactive learning modules where changing a variable updates a diagram (Mar 2026, https://openai.com/index/new-ways-to-learn-math-and-science-in-chatgpt/), Visualizations (charts, maps, diagrams; https://learn.chatgpt.com/docs/visualizations) and "Intelligent UI" composing text, cards, tables, timelines and interactive elements by question type (Oct 2026). Claude has inline HTML visuals in chat; Gemini has "visual layout" and "dynamic view". The shared lesson for slides: choose the visual form by the shape of the content, show relationships rather than list facts, and keep a text summary so nothing depends on colour or interaction alone.
