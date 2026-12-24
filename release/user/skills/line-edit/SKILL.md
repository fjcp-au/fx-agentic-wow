---
name: line-edit
description: "Use to line-edit, proofread or polish prose in markdown, or to action inline <c> comments; not for code, config or whole-document review (use cogency-review)."
---


# Line edit

**Use when** the user says "edit this", "proofread this", "look over this", "give this a once-over", "polish this", "tighten this up", "rephrase this", "line edit", "copy edit", "process the markup", "action the comments" or "handle the marked-up document", or has a markdown file they want edited or containing <c> comment tags they want actioned. Line-edits and proofreads prose in markdown documents for the human, including actioning inline markup comments and avoiding signs of AI writing. Only for prose: not for code, config or data files. Not for a whole-document review of substance, structure or persuasiveness (use cogency-review).

Edit prose in a markdown document on the human's behalf. This covers two related jobs:

1. **Line editing and proofreading**: rephrasing, tightening, polishing or correcting text while keeping the human's voice and avoiding the tells of AI writing.

2. **Markup comments**: actioning inline `<c>` comment tags the human has placed in a document, then removing the markup.

The target is the file the user names; in an editor agent with no file named, it is the agent's own file.


## When to use

- User says "edit this", "proofread this", "look over this", "polish this", "tighten this up", "rephrase this", "rewrite this", "line edit" or "copy edit".

- User says "process the markup", "action the comments", or "handle the marked-up document".

- A markdown file contains `<c ...>...</c>` tags and the user wants them actioned.


## Voice and AI-writing rules

**Read the full prose rules ([`references/prose-rules-full.md`](references/prose-rules-full.md)) in full before editing any prose** (the short `prose-rules.md` rule loads with every markdown file; this is its full text), and apply it throughout. It holds the human's voice and the complete AI-writing rule set, including leaving existing curly quotes and dashes alone.

For a proofread, fix errors of spelling, grammar, punctuation and consistency only; do not rephrase.



## Markup comments

When a document contains inline `<c>` markup comments, action each comment as an edit to the surrounding text, then remove the markup. This lets the human mark up a document with small editing instructions inline and have them processed in a single pass.

### The markup format

A comment is a `<c>` element wrapping the markdown text the comment applies to, with a `c` attribute holding the instruction:

```markdown
<c c='instruction goes here'>the text being commented on</c>
```

- **`<c>` element** wraps the span of markdown text the comment is about.
- **`c` attribute** holds the human's instruction describing what he wants done to that text.

#### Example

Input:

```markdown
This creates a <c c='need a better term here'>negative feedback cycle</c> that compounds over time.
```

The instruction `need a better term here` applies to the wrapped text `negative feedback cycle`. After processing, replace the term and remove the markup:

```markdown
This creates a self-reinforcing decline that compounds over time.
```

#### Notes on the format

- Tags are lowercase `c`. Both an opening `<c ...>` and closing `</c>` are required.
- The `c` attribute value is the instruction. Keep the wrapped text intact when interpreting the instruction against it.
- Markup may appear inline (mid-sentence) or around larger blocks (a whole paragraph, list item, or heading).
- An instruction may be an edit ("rephrase this"), a question, or a request ("expand", "shorten", "add an example", "find a citation").



## Procedure

### 1. Locate the document

- Use the file the user names; a file agent with none named uses its own file (the `[file: $/…]` line of its turn context).
- Confirm the target file with the user if it is ambiguous.

### 2. Read the whole file

Read the full file so every edit is made with surrounding context, not in isolation.

If the user asked to process markup, find every `<c ...>...</c>` occurrence first:

```bash
grep -n '<c[ >]' <file>
```

### 3. Interpret the work

- For general edits: identify the specific spans to change based on the user's request.
- For markup comments, for each `<c c='...'>text</c>`:
  1. The wrapped `text` is the subject.
  2. The `c` attribute is the instruction.
  3. Decide the concrete change to the wrapped text (and only the minimal surrounding text needed for it to read correctly).

### 4. Present a plan

Before editing, list the proposed changes so the user can review. For markup:

```
## Markup found in <file>

1. "negative feedback cycle": instruction "need a better term here"
   → proposed: "self-reinforcing decline"

2. "...paragraph excerpt...": instruction "shorten to one sentence"
   → proposed: "...new sentence..."
```

Ask for confirmation if any instruction is ambiguous or the change is substantial. Proceed directly for small, unambiguous edits.

### 5. Apply the edits

- Make the edits with precise string replacements so only the intended spans change.
- For markup comments, **remove the markup tags**. The final document must contain no `<c>` tags. Replace `<c c='...'>RESULT</c>` with just `RESULT`.
- Throughout, apply the rules in `references/prose-rules-full.md`.

### 6. Verify

- If processing markup, re-scan the file to confirm **no `<c>` tags remain**:

  ```bash
  grep -n '<c[ >]' <file>
  ```

- Confirm the surrounding prose still reads correctly.

### 7. Report

Summarise:

- The edits made, with a short before → after for each substantive change.
- The number of markup comments processed, if any.
- Any comments left unactioned (and why), if the user must decide.



## Key rules

1. **Match the human's voice**: concise, direct, plain; prefer fewer words.
2. **Avoid AI tells**: follow `references/prose-rules-full.md`.
3. **Leave smart quotes alone**: do not "correct" the author's existing curly quotes.
4. **Always remove actioned markup**: no `<c>` tags should survive in the output.
5. **Action only what is asked**: do not make unrelated edits to the document.
6. **Preserve surrounding text**: change the minimum needed for the edit to read correctly.
7. **Ask when unsure**: if an instruction is ambiguous or implies a large rewrite, confirm first.
8. **Leave unresolved comments intact**: if you cannot action a comment, keep its markup and flag it in the report rather than guessing.
