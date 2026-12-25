---
created: 2026-12-15 14:11:14+00:00
status: todo
priority: medium
tags: [imp, misk, code-todo]
---

# The user AGENTS.md should say: if you're going to tell the human they're wrong, prove it


## Plan

- The human decided it at 14:06 UTC, through wow/wow-lead (wow's `docs/wow-design.md`, Decisions, 14:06 UTC); priority medium by default (he gave none)
- Clear, so straight to code: an instruction edit in misk's shipped user `AGENTS.md`; goes in the next wave
- It replaces the "assume the human is right" line wow-lead first proposed (14:03 UTC); the macrospace "get it moving" rule (arch `macrospace/AGENTS.md`, beside "the human's word wins", 14:01 UTC) stands without it


## The change

- Add to misk's user-level `AGENTS.md`, read by every agent in every project:
  - **If you're going to tell the human they're wrong, prove it:** trying to prove them wrong first is fine; saying they're wrong without proof is not
  - Proof is something checked now (the record, the logs, the code, a run), never "it's in hand"
- Use "going to", not "gonna" (the human, 14:06 UTC)


## The human's words

- 2026-12-15 14:03+00:00: "if I say that, assume I'm right unless you can prove I'm wrong, rather than assuming I'm wrong until I ask you to prove I'm right"
- 2026-12-15 14:04+00:00: "potentially the first thing you do is try to prove the human is wrong. That's okay. But don't just tell them they're wrong. Prove that they're wrong ... Not assume the human is right"
- 2026-12-15 14:06+00:00: "That sounds good, I think probably going to rather than gonna, but other than that, it's good"
