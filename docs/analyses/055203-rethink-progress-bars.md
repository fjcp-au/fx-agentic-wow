# Analysis: rethinking the progress bars

- **Author:** `arch/analyst`
- **Fallback contact:** `arch/leadarch`, if the author is unresponsive
- **Don't edit this analysis yourself:** ask the author, or the fallback contact, by macromail
- **Backlog item:** [055203](../product-backlog/20261206055203-rethink-progress-bars.md)
- **Checked:** 2026-12-06, against the item, the progress items before it and the instructions agents follow


## Overview

- **The human's words (05:51 UTC):** the progress bars aren't working well and need rethinking
- **What's unknown:** which part fails him; only he can say, so this needs a talk before any design
- **Two open items build on today's bars:** [033713](../product-backlog/20261201033713-better-progress-feedback-from-workers.md) (progress from a shell's command, designed) and [074815](../product-backlog/z_archive/20261206074815-progress-in-name-column.md) (where the bar sits)
- **Recommended:** talk it through with the human first (`needs-human`), and hold 033713 and 074815 until the rethink says what a bar is for


## How the bars work today

- **Each agent draws its own:** it calls `set-progress` with steps done of a total, and a label
- **The instructions decide when:** three or more steps, or a few minutes
  - agents are trusted to keep it true
- **Where it shows:** beside the agent's name in FXMacroscope's sidebar and columns, and in FXIsoscope's list and header
- **It dims after 30 minutes** with no update, and clears when the job is done
- **Item progress is elsewhere:** the stage queues' board and chart show where each backlog item stands


## What may be going wrong (to check with the human)

- **The numbers are only as good as the agent:** bars left unset, `done` running ahead of the work, totals that grow so the bar slides back
- **An agent's steps aren't the human's question:** "4 of 6 mails handled" says little about how an item or a day is going
- **Too many bars,** or bars he can't compare: every agent counts different things
- **Stale bars:** a dimmed bar, or one left up while the agent waits on mail
- **Two places for one question:** agents' bars, and the board, both answer "how is it going?"


## Desired outcomes (why)

- **At a glance, the human knows how the work is going,** on the Mac or the phone, without opening a transcript
- **He can trust what he sees:** a bar never says more is done than is
- **He sees what's stuck,** not only what's moving


## Desired functionality (what), to confirm with the human

- **Progress at the level he cares about:** per item, per agent, or both
- **Progress the agents can't get wrong:** where it can, it comes from facts (a build's own percentage, an item's stage), not an agent's count
- **One look for each kind of progress,** in the same place on the Mac and the phone
- **Nothing shown that isn't moving** or doesn't need him


## Fit with the design philosophy

- **A chance to remove, not add:** the rethink may replace self-reported bars with progress taken from facts the suite already has (stages, a command's own percentage)
- **A model or a piece?**
  - item progress is arch's model (the stage queues)
  - an agent's bar is a piece of the suite
  - the rethink should keep them apart


## Questions for the human

- **What isn't working:** wrong numbers, missing bars, too many, or the wrong thing measured?
- **What do you look at a bar for:** one agent's job, an item, or the whole day's work?
- **Should agents keep drawing their own bars,** or should progress come only from facts the suite already has?
- **Hold 033713 and 074815** until this is decided?


## Next step

- **Talk first:** `needs-human` at analyse done
- **Then:** a design, with the answers; it may absorb 033713 and 074815
