# ---
# description: check that main is checked out and no tracked file that is modified or staged is also changed by origin/main (other dirty files are left alone; untracked files don't count, but git still refuses a change that would overwrite one), then fast-forward main to the already-fetched origin/main (fetch first via the git-fetch script; local op, no network). Acts on the main checkout, not a worktree.
# args:        []
# when:        you need to bring main up to date with the already-fetched origin/main
# timeout:     60
# stdout:      git's fast-forward output; a dirty file that origin/main also changes, another branch checked out, or a diverged history is refused with an error (exit 1)
# ---

import sys

from _git import git, git_ok, git_out, require_no_overlap


BRANCH   = "main"
UPSTREAM = f"origin/{BRANCH}"


def main() -> int:
    if (branch := git_out("branch", "--show-current").strip()) != BRANCH:
        print(f"ERROR: {BRANCH} is not checked out (on {branch or 'a detached HEAD'}); switch to {BRANCH} before pulling", file=sys.stderr)
        return 1

    if not git_ok("merge-base", "--is-ancestor", "HEAD", UPSTREAM):
        print(f"ERROR: {BRANCH} has diverged from {UPSTREAM}; a fast-forward is impossible, so the human must resolve it", file=sys.stderr)
        return 1

    require_no_overlap(UPSTREAM, UPSTREAM)

    git("merge", "--ff-only", UPSTREAM)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
