---
paths: ['**/*.md']
---


# Documents: several smaller, designed like good software

The human, 2026-11-28: "I'd much rather have a reasonable number of smaller documents than one massive document"; and good software design principles apply to the documents too: loosely coupled, independent, each coherent on its own.

- **Measure (proposed):** a cogency review finds no paragraph of more than one sentence and no fact kept in two documents

- **As concise as possible, but no more** (the human, 2026-11-28 20:47, on 300-line designs of simple ideas: "no way am I going to read all of that"):
  - a design's length matches the idea: a simple concept gets a page, not a treatise
  - open with the idea in a few bullets, as the human would say it, then only what a builder needs: the changes per repo, the decisions, the real edge cases
  - cut what restates, justifies at length, or lists options already rejected; a reviewer flags padding as a finding, and a cogency review checks length first
  - a doc for the human to decide on fits on one screen; detail for the builders goes below it, or in the repo's own design
- **Bullets, not prose** (the human, 2026-11-29 10:05: "bullet points, bullet points, bullet points"):
  - no paragraph of more than one sentence; everything else is a bullet
  - short sentences: one idea each; never join several with semicolons or long clauses
  - a reviewer flags every long sentence and every multi-sentence paragraph as a finding; a cogency review that passes them has failed
- **Split by topic, not by length:** a doc that grows long becomes several focused documents (a feature each), linked from a short overview that summarises each part in a line; each covers one topic in full
- **Cohesive and loosely coupled:** one purpose each, readable on its own; documents depend on each other only through links to a named section or document, never on another's wording or layout
- **One source of truth:** each fact lives in one document; others link to it
- **Clear interfaces:** the opening lines say what the document covers and what it leaves to others
