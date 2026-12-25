---
created: 2026-12-15 14:14:31+00:00
status: todo
priority: medium
tags: [imp, arch, misk, code-todo]
---

# The user AGENTS.md should say: ask the human a question with the ask-human tool, never only at the end of a reply


## Plan

- The human decided it at 2026-12-15 14:13 UTC, through wow/wow-lead (wow's `docs/wow-design.md`, Decisions, 14:13 UTC); priority medium by default (he gave none)
- Clear, so straight to code; ships with 141114 (prove the human wrong) in the same misk release
- Added to arch's `macrospace/AGENTS.md` at 22:14 as a stopgap, beside "the human's word wins"; this item removes that copy once misk ships it


## The change

- Add to misk's user-level `AGENTS.md`, read by every agent in every project: a question for the human goes through the `ask-human` tool, never only at the end of a turn's reply
- Remove the macrospace copy from arch's `macrospace/AGENTS.md`


## The human's words

- 2026-12-15 14:13+00:00 (relayed by wow/wow-lead): "Lead art needs to stop just ending its turn with a question ... if it's got a question for me, use the ask human tool. Because it's just sitting there, I think it's idle. But it's actually ended asking me a question. And that's a general rule for all of the agents ... Otherwise I won't necessarily know that they've got a question for me"
