---
paths: ['**/*.md']
---


# Markdown rules

- Use a level 1 heading for the document title

- Use level 2 headings for main sections

- Two blank lines before each heading line, and one blank line after

- Use sentence case for headings (never Title Case, except for proper nouns)

- Do NOT wrap/break long lines of text, that makes diffs hard to read; let the IDE soft wrap them


## Formatting markdown tables

In files, align all columns of every markdown table you write or edit: pad cells with spaces, and make separator rows all dashes, keeping any `:` alignment markers. (In chat replies don't pad them.) Do it with `markdown-tools format -i <file> -w` (in place; works inside the sandbox via `run-shell`). Without `-w` it writes to stdout (or `-o <file>`); omit `-i` to read stdin. Run `markdown-tools format --help` for details.
