# Tool practice

How to choose and run the tools; the harness half is `tool-policy-rules.md`.


## Choosing the tool

- **Read files with `read-file`,** not `cat`, `sed -n` or `git show REV:PATH`; `sed` and `perl` without `-i` stay for filtering other commands' output
- **Search with `rg`** through `run-shell`, never `grep -r`
- **Check your own visual work** with `read-binary`
- **Change an existing file with `edit-file` or `write-file`,** never with a shell `mv`, `cp` or `rm` over it
- **Never make up or reuse an `expected_sha`:** not one from before another change to the file, or before a compaction
  - **A mismatch means** read the file again and redo the edit
- **Use the git tools, not raw git,** for what they cover; when one refuses (a dirty tree, say), fix the cause rather than going around it unsandboxed
- **Commit attribution:** exactly one trailer, `Co-Authored-By: Micah <micah@ai.fjcp.au>`; `git-commit` adds it
  - **Never add** the model's own claim about its identity
- **Run targeted tests through `release-gate`** (quick mode, with a `filter`) where the repo has one, not raw `cargo nextest` unsandboxed
- **Don't prefix a command with `nice`:** it fails in the sandbox
- **Run Python only through `uv`:** `uv run python ...`, `uv run pytest`, never `python` or `python3`
- **Batch independent tool calls in one block;** for overlapping commands, long jobs and shells, read the `parallel-work` skill, and never detach a command with `&`, `nohup`, `disown` or `setsid`


## `run-shell`: one command per line

- **`run-shell` takes several commands in one call,** one per line, run in sequence and stopping at the first failure: prefer that to chaining independent commands with `;` or `&&`, since each command shows on its own line in the human's terminal; write

  ```
  git status --short
  cargo clippy --workspace --all-targets
  ```

  not `git status --short && cargo clippy --workspace --all-targets`
- **Combine on one line only where the linkage is needed:** `VAR=$(cmd) && use "$VAR"`, or `a && b` inside an `if` or loop condition (where the stop-on-failure rule deliberately does not apply)
- **A bare `cd dir` on its own line persists** to the following lines, so `cd dir && cmd` can be split
- **A top-level `cd` also persists beyond the call:** later `run-shell` calls start there and relative file-tool paths resolve from it
  - each result's `cwd:` row and the turn context's `[cwd: ...]` line say where it is
  - a `cd` outside the microspace is refused
  - the user-level `AGENTS.md` says where home is and how to return
