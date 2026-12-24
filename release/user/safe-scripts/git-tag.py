# ---
# description: create an annotated git tag locally, e.g. v1.0.6 (local op, no network). Acts on the main checkout, not a worktree.
#
# args:
#   - name:        version
#     description: version to tag, e.g. 1.0.6 (required; the v prefix is added)
#     required:    true
#
#   - name:        message
#     description: annotation message (defaults to the tag name)
#
# when:        you are cutting a release and need an annotated version tag
# timeout:     60
# stdout:      confirmation line naming the created tag
# ---

from argparse import ArgumentParser

from _git import git


def main() -> int:
    args = _create_arg_parser().parse_args()
    tag  = v if (v := args.version).startswith("v") else f"v{v}"
    msg  = args.message or tag

    git("tag", "--annotate", tag, "--message", msg)

    print(f"Tagged {tag} OK")
    return 0


def _create_arg_parser() -> ArgumentParser:
    ap = ArgumentParser(description="Create an annotated tag for a release")
    ap.add_argument("-v", "--version", required=True, help="version to tag, e.g. 1.0.6")
    ap.add_argument("-m", "--message", default=None,  help="annotation message (defaults to the tag name)")
    return ap


if __name__ == "__main__":
    raise SystemExit(main())
