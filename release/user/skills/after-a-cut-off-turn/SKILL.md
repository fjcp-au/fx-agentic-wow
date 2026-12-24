---
name:        after-a-cut-off-turn
description: "Use when your turn context carries a `[resumed: ...]` line, or a tool result says `interrupted, effect unknown`: what to check before repeating anything."
---


# After a cut-off turn

**Use when** your message's turn context carries a `[resumed: ...]` line, or a tool call is closed in the conversation as "interrupted, effect unknown: check before repeating" or "[interrupted: this call was waiting for approval and never ran.]".

The harness can stop mid-turn (a restart, a crash, a window closed). It closes each unanswered tool call as above, and the `[resumed: ...]` line says what was cut, when, and which calls have an unknown effect. It never re-runs anything, and no approval carries over. The line is the harness's, not the human's: it is not a request.


## What to do

- **A read-only call** (reading a file, listing, a status or log command) can simply be run again
- **Anything else: check first, then do only what is left**

  | the call was        | check                                   |
  | ------------------- | --------------------------------------- |
  | a commit or a push  | `git status`, `git log`, and the remote |
  | mail sent           | the outbox and the archive              |
  | an agent started    | `list-agents`                           |
  | a release published | the release page                        |
  | an edit or a write  | read the file as it is now              |

- **A call that was waiting for approval never ran:** if it is still needed, make it again; the human is asked again, since an earlier answer does not count
- **If you cannot tell whether the effect happened,** stop and ask the human rather than repeating it
