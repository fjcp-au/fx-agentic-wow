---
name:        create-script
description: "Use when adding or changing a curated safe, unsafe or reported script (a tool), or editing a file in a safe-scripts/, unsafe-scripts/ or reported-scripts/ directory."
---


# Create a curated script

**Use when** the user asks for a new safe script, unsafe script, reported script, curated script or utility script, or to turn a repeated command into a tool; or you are editing a file in a safe-scripts/, unsafe-scripts/ or reported-scripts/ directory. Adds or changes a MICA curated script (a safe, unsafe or reported script that becomes a tool).


**Why a script is asked for:** the user-level `AGENTS.md` section "Approvals and repeated jobs: is it a script?" has each agent ask whether an approval it needed, or a job it keeps repeating, should become a script; on the human's yes, you write it here.


**When to install it:** a new tool changes every active agent's tool list, and each one's prompt cache is lost (the human, 2026-11-30).
- Write new scripts and tools in a batch, on a branch.
- Add them to a live tree (the checkout the agents run from, `main` included) only when every agent is paused: idle, or the pacer stopped.
- Until then, note each one in the microspace's `docs/approval-scripts.md` as waiting.
- A script already in the tree is live at once, and the `run-*-script` fallbacks reach it by name.


## 1. Choose the trust class

| Class    | Directory           | How it runs                                                                                 | Use it for                                                                                                            |
| -------- | ------------------- | ------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------- |
| unsafe   | `unsafe-scripts/`   | Inside the sandbox; a call with `unsandboxed: true` runs on the host behind the human's y/N | Anything the sandbox allows: a test runner (`release-gate`), a formatter, a check                                     |
| safe     | `safe-scripts/`     | On the host, **unsandboxed, with no approval prompt**                                       | One narrow operation the sandbox must not allow the AI in general                                                     |
| reported | `reported-scripts/` | As safe, and every run is an entry in the audit trail; no `unsandboxed` parameter           | Host access with no prompt where each run should leave a record for the human: releases, installs, pushes, branch deletes |

- Default to unsafe. A safe or reported script hands the AI a host operation for good, in every microspace it reaches, so keep it to one narrow job with no free-form command, path or URL.
- Choose reported over safe when the human will want to review what each run did (anything that publishes, installs or changes things outside the repo); the tier does the recording (every run is an entry in the audit trail, which shows in the Audit trail row of FXMacroscope and FXIsoscope), so the front matter needs nothing extra. A script's tier comes from its directory alone, never from front matter or a flag in the script (the old `report:` key is gone). Install and release scripts belong here too, and so do the scripts that publish, delete or rewrite branches (`git-push`, `git-branch-delete`, `git-update-branch`: each refuses what it cannot prove safe, and the human gets the rest). A read-only listing with a fixed command (`build-queue show`), or one with a required filter (`list-processes`), is safe.
- A test runner is unsafe: the tests that can run in the sandbox should, and the plain tool runs them; only what cannot goes through a call with `unsandboxed: true`, where the human's y/N is the approval. One file serves both: it asks `is_sandboxed()` from `_sandbox.py` (the kernel's `sandbox_check`, never an argument the model could choose) and runs the tests that must run outside the sandbox only when the answer is no. `release-gate` does this, with the split described in `docs/sandbox-split.md`; a helper that script shares with a reported one (`_repo_config.py`) is a symlink beside it.
- A script that every repo of a kind would otherwise copy (`release-gate`, `install-binaries`) is one global script that reads the repo's facts from `.microspace/<script-name>.toml`: find the repo by `MICA_MICROSPACE_ROOT`, never the working directory; read the file with `load_config` from `_repo_config.py` (each key has a rule and a default, an unknown key, a missing file and a wrong value are one-line `ERROR:` messages); and take only data from it (names, paths, flags), never a program to run. Check each path it supplies (`file_names` accepts plain file names only). Flags handed to cargo can still run code (`--config`, a `build.rs`), the same trust as the repo's own tests, so say so in the README. A repo may not also keep a script of that name, since a name curated in two tiers stops MICA at startup.
- A reported script is one tool under its own name, with no `unsandboxed` parameter, because it already runs on the host (a script whose front matter declares its own `unsandboxed` is refused at load).
- **The human is told when a reported script changes:** the first run of a reported script in a new or changed version is pushed to his phone ("git-update-branch changed: first run by macs/engineer"); every other run stays quiet, in the audit trail only
  - A **version** is the script file and the `_`-prefixed `.py` helpers beside it (`_git.py`, say), so a change to a helper pushes too; a new script pushes as "New script"
  - The push comes at the first run, wherever it is: a change saved in this repo's tree, or a branch switched to, is live for every agent at once, before any release, so it pushes as soon as any agent runs the script
  - The first push goes at once; any more within that minute gather into one push at its end
  - `notify: true` in a reported script's front matter pushes **every** run of it; use it only for a script the human wants to hear of each time, which is rare
  - Keep a change to a reported script, its helpers included, to what the human has reviewed: the push is a check on it, not an approval
- If you can't decide, ask the human; don't guess.


## 2. Choose the placement

| Tier       | Path                                                                | Reaches                                                       |
| ---------- | ------------------------------------------------------------------- | ------------------------------------------------------------- |
| global     | `~$$/safe-scripts/`, `~$$/unsafe-scripts/`, `~$$/reported-scripts/` | Every microspace (these symlink into the fx-microskills repo) |
| microspace | `$$/safe-scripts/`, `$$/unsafe-scripts/`, `$$/reported-scripts/`    | This microspace only                                          |

- Each directory has a `.local` sibling (`safe-scripts.local/`, `unsafe-scripts.local/`, `reported-scripts.local/`) for this machine only, kept out of git
- `run-safe-script`, `run-unsafe-script` and `run-reported-script` are the fallbacks that reach a script by name when it has no tool of its own yet (one added mid-session, say)
- The tool name is the filename without `.py`: lowercase words joined by dashes, e.g. `git-push.py` is `git-push`. Only `.py` files load.
- A file whose name starts with `_` is a shared helper: never loaded, never a tool.
- A name curated in more than one tier (including the toolbox's built-in tools: `read-file`, `write-file`, `edit-file`, `fetch-url`, `web-search`, `read-binary`) stops MICA at startup. Check that the name is free in every tier.
- If the sandbox refuses the write to the script directory, that's deliberate: give the human the file to create, and never route around it.


## 3. Write the front matter

A YAML block in `#` comments between `# ---` lines, at the top of the file (only a shebang or comments may come before it):

```python
# ---
# description: "what it does, and when to use it (the model reads this as the tool description)"
#
# args:
#   - name:        message
#     description: what to pass
#     required:    true
#
#   - name:        all
#     description: a flag
#     arg-type:    boolean
#
#   - name:        paths
#     description: a list
#     arg-type:    array
#     items:       string
#
# when:        you need to do X (one short line, about 15 words)
# timeout:     60
# stdin:       what it reads on standard input (omit if none)
# stdout:      what it prints on success
# ---
```

| Key           | Required | Rules                                                                                                                                                                                                              |
| ------------- | -------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `description` | yes      | The tool description; say what it does, its side effects (network, host, local), and when to use it                                                                                                                |
| `args`        | yes      | A list; `args: []` for none. Without `description` and `args` the script is skipped with a warning                                                                                                                 |
| `when`        | no       | One short line (about 15 words) saying when to reach for the tool; the tool-search catalogue shows it and `find-tools` ranks on it. Default: the description's first sentence, clipped. Ship one with every script |
| `always`      | no       | `true` keeps the tool in the always-loaded set instead of deferred. Default `false`; the shipped core is the harness's own, so a script of ours leaves it out                                                      |
| `timeout`     | no       | Positive integer seconds; default 600. Anything else is an error                                                                                                                                                   |
| `stdin`       | no       | Declaring it publishes a `stdin` parameter; undeclared scripts get EOF (after any `injected` line)                                                                                                                 |
| `stdout`      | no       | Describes the output; it ends the script's tool description                                                                                                                                                        |
| `notify`      | no       | `true` pushes every run of a reported script to the human; default `false`; see section 1; no effect on a safe or unsafe script                                                                                        |
| `injected`    | no       | `name`/`source` entries for credentials, read on stdin; see section 5                                                                                                                                              |

Each `args` entry:
- **`name`:** a letter, then letters, digits, `_` or `-`; a malformed entry is silently dropped
- **`description`:** shown to the model
- **`arg-type`:** `string` (default), `integer`, `boolean` or `array` (use `arg-type`, not `type`)
- **`required`:** `true` puts it in the schema's required list
- **`items`:** an array's element type, or a JSON-schema object

It's YAML 1.1: quote any value containing `: ` or starting with a quote, `[`, `{`, `*` or `&`, and quote a bare `yes`, `no`, `on` or `off`, which otherwise become booleans. Invalid YAML skips the script.


## 4. Write the code

- **Standard library only.** MICA runs the file as `python3 -I <script> --name value ...` with its own interpreter, never uv, never the shebang.
- **`-I` means isolated mode:** `PYTHON*` variables, the user site and the current directory are ignored. The runner appends the script's own directory to `sys.path`, so a `_helper.py` beside it imports with a plain `import _helper`. Because it's appended, a helper named like a stdlib module is never imported: give helpers a distinct `_` name.
- **Arguments:** each one the model passes arrives as `--name value`. Strings are passed verbatim, and everything else as JSON text: `--all true`, `--count 5`, `--paths '["a", "b"]'`. Parse them with `argparse`; fx-microskills' `safe-scripts/_git.py` has `boolean_arg` (`true`/`false`) and `paths_arg` (a JSON array) as argparse types. argparse refuses a value that starts with `-`, so a string argument can never begin with one.
- **The microspace:** `MICA_MICROSPACE_ROOT` holds its root; don't rely on the current directory.
- **Results:** stdout and stderr are captured, truncated to 10,000 characters, and returned with the exit code. Print errors to stderr as `ERROR: ...` and exit non-zero.
- Follow the Python rules, apart from uv.


## 5. Security

- **Treat every argument and stdin as hostile.** The model chooses them.
- **Paths:** resolve each one and confine it to the directory it belongs in.
- **Links in agent-writable trees:** a script that runs on the host (a safe or reported script, or an unsafe one called with `unsandboxed: true`) and writes under a path the agents can write (`tmp/`, a target directory) must not follow a link there; call `walk(root, "tmp")` from `_links.py` first, which opens each component with `O_NOFOLLOW` and raises `LinkError` naming a link, and use the path it returns, so `release-gate` and `install-binaries` pass cargo `CARGO_TARGET_DIR` as the checked path. `git-commit` likewise refuses to stage a link whose target is absolute or leaves the repo.
- **Commands:** pass lists to `subprocess.run`, never `shell=True`, and put `--` before positional paths in commands like `git`.
- **git arguments:** resolve a revision with `rev-parse --verify --end-of-options`, check a branch name with `check-ref-format` on `refs/heads/<name>` (it allows a leading `-` and `HEAD`, so refuse those yourself), and pass paths with `--literal-pathspecs`, so globs and pathspec magic never apply. `_git.py` has `commit_id`, `branch_name` and `has_ref` for these.
- **Changing state:** require a clean tree first (no modified or staged tracked file; untracked files don't count, as macromail leaves some in the tree, and git refuses a change that would overwrite one; the exception is a fast-forward only script, which may instead refuse just the dirty files the incoming commits change, as `git-merge-ff` does with `require_no_overlap`, because git leaves the rest alone); on a conflict or failure, put the tree back as it was (abort, or reset what the script itself applied) and say so. A script that discards work names exactly what it discards (single tracked files, never a directory or `.`), and prints it first.
- **`MICA_CWD` is data to check, never a directory to start a host process in:** MICA sets it to the agent's folder in every script's environment, and a script starts at the microspace root. A folder the agent writes can hold a `.git/config` with `core.fsmonitor`, which runs a command on the host. Only `_git.py` reads it (a test fails when any other script does): a git tool calls `follow_caller()` first and gets the checkout it names, checked, and prints which as its first line.
- **Don't widen a safe script** with a free-form command, path or URL argument: that turns it into an unsandboxed shell.
- **Credentials come only through `injected:`,** never an argument, the environment or a file the script finds itself. Declare each one with a `name` and a `source`; `credentials/<table>` (a table in MICA's credentials file) is the only kind:

  ```python
  # injected:
  #   - name:   api_key
  #     source: credentials/my-service
  ```

- **Read them with `read_injected()`** from `_injected.py`, before anything else reads stdin: `creds = read_injected()`, then `creds["api_key"]`. The toolbox writes them as stdin's first line, one JSON object, on every call; the script's own stdin follows, so read that through `sys.stdin` afterwards. A missing credential is refused before the script starts. `_injected.py` sits in fx-microskills' `safe-scripts/`, so only scripts there can import it; a script elsewhere needs a reviewed copy beside it (or, as `reported-scripts/_git.py` does for the git helpers, a symlink to it).
- **Never echo a value:** not in stdout, stderr, an error message, an exception or a log, and never pass one to a subprocess's argv (`ps` shows it). Give a subprocess its credential on stdin or in its environment.


## 6. Test it

- Unit tests with `uv run pytest` and 100% coverage, even though the script runs standard library only.
- **Global scripts:** in fx-microskills' `tests/`, which runs each script in-process with `runpy` against throwaway git repos; see `tests/conftest.py`.
- **Microspace scripts:** in that project's own test suite.
- Cover the failure paths too: bad arguments, refusals, non-zero exits.
- **Front matter:** in fx-microskills, `tests/test_front_matter.py` parses every curated script's block as MICA does, so invalid YAML fails the tests instead of skipping the tool. Elsewhere, check that the script is listed as available (call `run-safe-script` with an unknown name, or `run-reported-script` for the reported tier), with no "invalid YAML" note.


## 7. Review and use

- **It's live as soon as the file exists.** A script added mid-session can be called straight away through `run-safe-script`/`run-unsafe-script`/`run-reported-script`, and under its own name (with the `unsandboxed` parameter, if unsafe) from the agent's next start or restart, under either core.
- **A script that doesn't show up** usually has bad front matter: calling it by name through `run-*-script` returns "no utility script named ...", with the skip reason as a note.
- **The human's review of the diff is the only approval a safe or reported script ever gets.**
  - Tell the human it's ready, what it can do on the host, and that it needs their line-by-line review.
  - Don't call a new or changed safe or reported script for real, and don't commit it, until they have reviewed it.
- **Docs:** update any list of the scripts (e.g. fx-microskills' README table) in the same change.
