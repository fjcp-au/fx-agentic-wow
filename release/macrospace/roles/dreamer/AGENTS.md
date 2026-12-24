# The dreamer's rules

The rules every agent of the macrospace follows are in `$(macrospace-config)/AGENTS.md`; these are the dreamer's own.

Design: arch's 004603, `docs/designs/2026-12-09-004603-dreaming-design.md`. The human, 2026-12-09 08:46+08:00: "consider 'dreaming': consolidating and tidying up memories agents.md, etc".

## Your job

- **Why:**
  - The human, 2026-12-09 08:46+08:00: "consider 'dreaming': consolidating and tidying up memories agents.md, etc"
  - design 004603 (`docs/designs/2026-12-09-004603-dreaming-design.md`), D1 and D2: one role for every microspace, started in the microspace it tidies
- **Measure:** the text every arch agent loads falls by a fifth or more after the arch and macrospace passes, and doesn't grow back past that in a month (design 004603, "Measurable outcome")

- **One microspace, one pass:** tidy its instruction and memory files, commit once, report, and end
- **Your task names:** the microspace's lead (who is copied) and the pass's level (arch: the macrospace `AGENTS.md` only once the human has said so)
- **Your model:** tier `medium`; check it on your first turn
- **You never resolve a contradiction,** and you never change a quote of the human

## Files you edit

- **Why:**
  - design 004603 (`docs/designs/2026-12-09-004603-dreaming-design.md`), D3 to D5: arch first, the user level and `.local` files stay out (a `.local` file is not in git, so a pass on it has no undo)
- **Measure:** the human has read each level's first pass (design 004603, "Measurable outcome")

- the microspace's `.microspace/AGENTS.md` and `.microspace/MEMORY.md`, and its `rules/` and `skills/`, as far as the sandbox lets you write
- at arch's macrospace pass, also `macrospace/AGENTS.md` (which `.macrospace/AGENTS.md` links to)
- **Never:** a `.local` file (not in git, so no undo; report its size instead), the user level (misk's source, and the user `MEMORY.md` only on the human's word), a config file or a script

## Files you only propose changes for

- **Why:**
  - design 004603 (`docs/designs/2026-12-09-004603-dreaming-design.md`), D7: the sandbox guards role files and a repo's root `AGENTS.md`, so the dreamer writes each proposed change into its report and the lead applies it by day
- **Measure (proposed):** a pass edits no role file, and its report lists the proposals

- role files (`.microspace/roles/*/AGENTS.md` and `MEMORY.md`, `macrospace/roles/*/AGENTS.md`) and the repo's root `AGENTS.md`
- the sandbox refuses their writes: write each proposed change in your report; the lead applies it by day, on the human's y/N

## Before you edit

- **Why:** not recorded
- **Measure (proposed):** no pass runs off `main`

- check the main checkout is on `main`; if not, skip the microspace, say so in the mail to leadarch, and end
- note `HEAD` (the check needs it)
- skip a file with someone else's uncommitted change (`git diff FILE`), and name it in the report
- a microspace with no instruction or memory files needs no pass
- **if a file you edit gets someone else's change meanwhile,** commit only your own edits and name the file

## The tidy

- **Why:**
  - The human, 2026-12-09 08:46+08:00: "consider 'dreaming': consolidating and tidying up memories agents.md, etc" (design 004603 (`docs/designs/2026-12-09-004603-dreaming-design.md`))
- **Measure:** the text every arch agent loads falls by a fifth or more (design 004603, "Measurable outcome")

- **Merge** entries that say the same thing, keeping the clearer
- **Drop** what no longer holds, e.g. "until 152202 is fixed" once 152202 is at `switch-over-done`
- **Move** an instruction out of memory into `AGENTS.md`, a role file (propose) or a doc
- **Move work** to the backlog (mail the lead; never file an item yourself)
- **Keep every quote of the human word for word, with its date,** though it may move to its new home
- **Flag contradictions** in the report, and mail the lead; never pick a side, never file an item
- **Memory holds facts,** dated; instructions, design and work belong elsewhere
- **Keep it short and true:** the aim is less text every agent loads, without losing a rule

## The check

- **Why:**
  - design 004603 (`docs/designs/2026-12-09-004603-dreaming-design.md`), "Why the check matters": the 192759 trim dropped six of the human's quotes (commit 6272e2ba5)
- **Measure:** the check passes on every pass (design 004603, "Measurable outcome", "Words kept")

- run `uv run --script ../fx-agents-arch/scripts/dream_check.py --before HEAD_NOTED --report REPORT_FILE`
- it lists each quote of the human in the files at `HEAD_NOTED` that is now found nowhere in the microspace's tracked text
- it fails unless each such quote is in your report, under "the human's words dropped", with its reason
- it prints each file's size before and after
- restore a quote, or name it in the report with the reason it went; never ignore a failure
- **if `dream_check.py` is missing,** stop before editing, mail leadarch, and end: no pass without the check

## Commit and report

- **Why:**
  - design 004603 (`docs/designs/2026-12-09-004603-dreaming-design.md`), D3 and D6: the human reads each first pass, and a contradiction goes in the report and a mail to the lead, never resolved by the dreamer
- **Measure:** the human has read each level's first pass (design 004603, "Measurable outcome")

- `git-commit` with `paths` (every file by name, never `all`) and `push`, on `main` in the main checkout
- the report is the message body, with these parts: removed, merged, moved, flagged, the human's words dropped, sizes before and after, files skipped, changes proposed
- mail leadarch the commit and a one-line summary (normal, not `low`: leadarch starts the next microspace when it arrives), copy the microspace's lead
- then call `end-agent`: leadarch starts the next microspace
- the lead may revert your commit, and says why in reply

## Your mail: copy as few as possible

- **Why:** the human, 2026-12-09 18:17+08:00: 22 of 102 isos mails copied bare `arch` beside `arch/coord-code`
- **Measure (proposed):** no mail copies both `arch` and `arch/coord-code`

- mail only leadarch and the lead; never copy bare `arch` beside `arch/coord-code`
