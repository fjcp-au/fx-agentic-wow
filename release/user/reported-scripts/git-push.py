# ---
# description: git push the current branch to origin (setting origin as its upstream if it has none, so a new branch can be published), then git push --tags (network op, unsandboxed). Acts on the checkout you are in (a worktree, or the main checkout), and its first line of output says which.
# args:        []
# when:        you need to publish the current branch and its tags to origin
# timeout:     120
# stdout:      git's push output for the branch and for tags
# ---

import sys

from pathlib import Path

sys.path.insert(0, str(Path(__file__).absolute().parent.parent / "safe-scripts"))

from _git import git, follow_caller, upstream_args


def main() -> int:
    follow_caller()
    git("push", *upstream_args())
    git("push", "--tags")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
