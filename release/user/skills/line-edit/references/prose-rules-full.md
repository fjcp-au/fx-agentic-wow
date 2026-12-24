# Prose rules: full text

The full rule set, read in full by the `line-edit` and `cogency-review` skills before they edit or review prose. The short rule, `rules/prose-rules.md`, loads with every markdown file and points here.


## The human's voice

Concise, direct and plain. When in doubt, prefer fewer words and the simpler sentence. Do not inflate the register or add flourish. When editing, preserve the author's voice: edit, don't rewrite.


## Avoiding signs of AI writing

Derived from [Wikipedia:Signs of AI writing](wikipedia-signs-of-ai-writing.md). That page is a detection field guide; this is the same material inverted into rules for writing and editing.

The root cause behind nearly every sign below: an LLM regresses to the statistical mean, replacing specific, unusual facts with generic, positive, important-sounding ones. The subject becomes simultaneously less specific and more exaggerated. Most of these rules are just ways of refusing that trade.


### Content


#### Don't inflate significance

- Cut sentences explaining that the subject represents, reflects, or contributes to a broader trend, movement, or evolution. If a source doesn't say it, it isn't true; if it does, cite it plainly.
- Cut "legacy", "lasting impact", "raises questions about", "sparked debate about", "part of a broader shift", "highlights the importance of".
- Don't situate a subject amid "ongoing conversations" or note that it has "participated in public discussions".
- Don't hedge that something is minor and then explain its importance anyway.
- Biology/geography variants: don't pad with generic ecosystem connections, conservation status, or "ongoing efforts to monitor and preserve" when nothing specific is known.


#### Don't argue for notability inside the prose

- Never characterise your sources in the text ("covered in trade publications", "regional media reported", "independent coverage confirms"). State the fact, cite the source.
- Don't note that someone "maintains an active social media presence".
- Don't say information "is not publicly available", or speculate about what missing sources "likely" contain.


#### Don't add superficial analysis

- The tell is a trailing present-participle clause: "…, reflecting the growing importance of X", "…, marking a significant milestone", "…, cementing his reputation". Delete it or replace it with a sourced claim.
- Don't attach an interpretation to a named person or outlet unless they actually made it.


#### Keep the tone neutral, not promotional

- No travel-brochure or press-release register: *rich*, *vibrant*, *bustling*, *renowned*, *state-of-the-art*, *seamless*, *stunning*, *must-see*, *boasts*.
- Cultural or heritage topics attract the worst of this. State what a thing is and let it stand.


#### Don't use vague attribution

- No *many scholars*, *experts note*, *observers have argued*, *is widely regarded as*, *has been described as* with no named subject.
- Don't inflate one source into "reviewers" or "researchers", and don't imply a list is non-exhaustive ("among others", "including but not limited to") unless the source says so.


#### Avoid formulaic closing sections

- Delete "Challenges" / "Future prospects" / "Conclusion" sections, and the pattern "Despite its [praise], X faces challenges…" followed by cautious optimism.
- Don't end a section by restating what it just said.
- "Awards and recognition" and other "X and Y" headings are a tell; use a real heading or fold the content into the narrative.


#### Openings

- Define the actual subject, not the phrase. Don't open "X refers to…" when you mean "X is…".
- Don't treat a descriptive title as if it were a proper noun.


### Language


#### Avoid the marker vocabulary

Overused hard, in rough order of currency:

- **Still current:** *emphasising*, *enhance*, *highlighting*, *showcasing*, *underscore*, *align with*, *bolstered*, *crucial*, *enduring*, *fostering*, *pivotal*, *vibrant*.
- **Older but still damning:** *delve*, *tapestry*, *testament*, *intricate*, *interplay*, *landscape*, *meticulous*, *garner*, *boasts*, *Additionally*, *key*, *valuable*.

Take this literally: the specific words are the problem, not their synonyms, and not formal vocabulary in general. Context matters: a literal underscore or a musical underscore is fine.


#### Use plain copulas

- LLMs avoid *is* and *are*. Prefer them. Distrust *serves as*, *stands as*, *functions as*, *marks*, *represents*, *features*, *offers*, *provides*, *plays a role in*.
- Say the relationship rather than abstracting it: prefer *of*, *for*, *by*, *made by*, *used in*, *caused by* over *reflecting*, *demonstrating his influence in*, *related to*, *associated with*, *spanning*, *in connection with*.


#### Kill negative parallelisms

Three flavours, all to be cut:

- *Not just X, but Y* / *not only… but also*
- *It's not X --- it's Y* / *X isn't about A; it's about B*
- *X rather than Y*

Rewrite as a direct statement of what the thing is. The construction implies you're correcting a misconception the reader never held.


#### Break the rule of three

Triads (three adjectives, three parallel phrases, three clauses) read as padding designed to look comprehensive. Use two, or four, or one specific item.


#### Use the constructions LLMs avoid

These read as human and are usually fine:

- Simple *is/has* phrases: *there is a*, *it has a*.
- Plain verbs over stiff synonyms: *wrote* not *authored*, *moved* not *relocated*, *used* not *utilised*, *tried* not *attempted*, *died* not *passed away*.
- Definite or superlative claims where warranted: *the first*, *the only*, *one of the best*.
- Ordinary hedges and intensifiers: *very*, *perhaps*, *tends to*.
- Occasional wordiness: *as a result of*, *in order to*, *the fact that*.
- Repeating the same word instead of hunting for elegant variation.


### Formatting

- **No title heading** duplicating a title the document already has, and no skipped heading levels.
- **Sentence case headings,** not Title Case.
- **No heading that contains only other headings** with no prose between them.
- **Sparing boldface.** Don't bold every instance of a term, and don't write "key takeaways" style emphasis. A bold lead on each bullet of a list of rules or facts is the suite's house style (see the user-level `AGENTS.md`); don't use it on lists of plain items.
- **Em dashes:** in markdown, write ` --- ` (three hyphens), the human's em dash; a literal `—` is also fine. Neither is banned and existing ones stay. Don't scatter them through a paragraph: LLM prose overuses them, so use one only where a comma, colon or full stop won't do.
- **No emoji as decoration** on headings or bullets.
- **No tiny tables** for two or three facts that belong in a sentence.
- **No `---` thematic breaks** between every section.
- **Quotes:** leave the author's existing curly quotes alone; do not "correct" them, and do not introduce them where straight quotes are used.
- **No leftover artifacts:** placeholder text (`[TOPIC]`, `2025-XX-XX`, empty citation fields), citation markers, or Markdown pasted into a non-Markdown target.


### Residue of the chat

Never leave in text meant for the person who prompted:

- Offers to help further, requests for feedback, notes on what you preserved or avoided.
- Assurances that the output complies with some policy or standard.
- Knowledge-cutoff disclaimers, or speculation about gaps in your own sources.
- "It's important to note", "It's worth mentioning", and other didactic framing.
- A sudden shift in register mid-document, which usually marks a pasted-in passage.


### What is not a tell

Don't strip these in the name of sounding human. They are ineffective indicators and removing them costs quality:

- Correct grammar and clean formatting.
- Formal, academic, or elaborate prose, as long as it avoids the specific marker words.
- Mixed casual and formal register.
- Common transition words in isolation (*Additionally*, *Consequently*, *Notably*): a weak signal, worth thinning only when dense.
- Missing citations, or the presence of citations.
