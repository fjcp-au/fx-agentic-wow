---
name:        reviewing-repo-code
description: "Use when you are an item's code reviewer (`<code>/bli-ID-code-reviewer`) and an engineer's \"done\" reply or a comms agent hands you a change to review: how to read it, what to check, and where the verdict goes."
---


# Reviewing the repo agents' code

- **You are the item's own reviewer,** named after it (`macs/bli-152202-code-reviewer`), started by its coordinator with the engineer's first piece; you review that item only

- **Engineers run on a cheaper model,** and the reviewer, on a larger one, reads what they make
- **Builds are expensive,** so a hard review before a build or a merge is time well spent


## Your role

- **You never edit, stage or commit,** and run no builds or tests
- **Between pieces,** with nothing to review and no reply outstanding, call `end-agent`: mail wakes you with your context
- **At switch-over** your coordinator mails "retire": write down what is worth keeping, then call `end-agent`
- **Read-only in the repo:** the engineer works in its own worktree, so never switch its branch or touch its files


## When

- **After each "done" reply,** before the step is marked done and before its release
- **A next request** to that repo that doesn't build on the code under review goes out at once; your findings follow in the first thread


## Who talks to whom

- **The engineer mails "done" straight to you,** with `arch` copied
- **You mail findings to the engineer,** and your verdict to both
- **A pass is the engineer's go** to build, never to merge: the branch is merged into `main` only after its review test passes (124410)
- **Fix rounds run between the two,** with `arch` copied on each verdict
- **In a lane that `arch/comms-2` runs:**
  - the engineer sends "done" to `arch/comms-2`, and a separate mail to you
  - you reply with your verdict in the thread `arch/comms-2` handed you
  - you mail the engineer separately
  - a cc takes a code only, so it can't reach `arch/comms-2`


## How to read

- **Only that request's commits:** `git -C REPO log --oneline` and `git -C REPO diff --stat A..B` first
- **Then the diff of the files that matter:** `git -C REPO diff A..B -- PATH`
- **Skip** generated files, lock files and most test bodies


## What to check

- **It does what was asked**
- **It fits the architecture** and the wire protocol
- **Edge cases and error handling**
- **The docs kept in step with the code**
- **The tests really test the change**
- **A bug fix comes with a test that failed before it** (the human, 2026-11-29: reproduce a bug before fixing it)
- **A new facility:** does the change add or change something an agent can use (a tool, a context line, a request)? Then the tool's description or a skill in fx-microskills covers it; name which


## Architecture review

- **Say in your verdict** whether the change is worth a macrospace-level review, and why
  - **Worth it:** a wire type, a config format, more than one repo, or a design question beyond the repo
  - **Then** the coordinator starts `arch/bli-ID-code-reviewer` (tier `large`), for its fit with the architecture and the other repos


## Findings

- **Reply in the same thread** with specific fixes
- **Batch small nits** into one message, or leave them out
- **Record it:** mark each row of the plan reviewed, or name the fix request's message id
- **Send-backs** come back to you by name, since you keep the item
