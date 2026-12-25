# ---
# description: "the coordinators' commands on the stage queues of the backlog folder that the macrospace's `[queues] home` names, by a reviewed copy of arch's queue code that runs where the agents cannot write it. Commands: show [STAGE] (each queue by priority, its doing against its limit, its entrance), next STAGE [--entrance] (the items that may start now; with --entrance, only the ids build-test's queue admits at its entrance, one bare id per line, for the candidate sync), move ID STAGE[-STATE] [--merged BRANCH] [--note TEXT] (an open item, to any stage, forward, back or skipping, never past a closed stage before publish; --merged, with --note, is the way past an unmerged-branch check for a branch whose work is on main, logged with the branch tip, 160846), close ID --merged BRANCH --note TEXT (close a finished item whose branch is on main under another name, 122604), needs-human [ID] [--clear] (list the items that need the human, or flag or unflag one), priority ID P (set an item's priority, on the human's word only), pause [ID] [--clear] (list the paused items, or pause or unpause one, on the human's word only; pausing an item in a doing moves it to its own stage's to do), wait-on [ID TARGET | ID --clear [TARGET]] (list the items waiting on another, or hold ID until TARGET is installed, or lift one or all of its waits; an item in a doing moves to its stage's to do, and fill skips it until the target is installed, 092515), dial STAGE N|none (turns a stage's limit only inside the bounds the human set in queues.toml [bounds.limit]; with none set it refuses), experiment start ITEM --measure M --direction up|down --by FRACTION --within N [--guard M], experiment check [ITEM] and experiment list (a change tried small, recorded in experiments.jsonl, 164901), push ID [--note TEXT] (the human's nudge, on his word only: tell the item's stage owner again, naming him; the order is left alone, 175506), note ID TEXT (a dated line in the item's Plan), build ID none|full [--note TEXT] (none: the item has nothing to compile and skips build-test and build-release, set by the code reviewer, 142039; full: it goes through both), split ID REPO... (an open item, at code, a child per repo), check (the items that look behind their facts), board and snapshot (this copy draws nothing and says so: arch's own sweep draws the board, the chart and the snapshot; there is no sweep here), fill [retry] (the board starts the agent of each free place of a stage with fill on, quiet unless something fails; `fill STAGE on|off` is the switch, on being the human's word only), tested ITEM COMMIT TREE (164849: build test records the commit and tree whose gate passed), release-check ITEM COMMIT TREE (build release checks that the tree it tags is the one that passed; another tree sends the item back to build-test-todo), retire (123311: archive the finished agents of every microspace and remove finished worktrees, at most every 10 minutes; it keeps the agents of items waiting on the human, paused or at switch-over; a reminder on the host runs it, as the sweep runs sandboxed and cannot archive). Pass what follows the command in `args`, one word each, as arch's queues command line takes them. It refuses any other command: the queues' entrances and limits are the queue-controls tool's (except dial, which turns a limit only inside the human's bounds), an agent's own-stage moves are stage-move's, and there is no drop, migrate or watch here, and no close without --merged. Nothing checks who calls it: use it for the coordinators' work, and the controls only on the human's word"
#
# args:
#   - name:        command
#     description: "show, next, move, close, needs-human, priority, pause, wait-on, push, note, build, split, check, board, snapshot, fill, dial, experiment, retire, tested or release-check"
#     required:    true
#
#   - name:        args
#     description: "what follows the command, one word each, e.g. [\"141721\", \"code-todo\", \"--note\", \"sent back\"] for move"
#     arg-type:    array
#     items:       string
#
# when:        "you coordinate the stage queues: view them, move, flag, note or split an item"
# timeout:     360
# stdout:      the command's answer
# ---

import json
import sys

from argparse import ArgumentParser, ArgumentTypeError
from pathlib  import Path

sys.path.insert(0, str(Path(__file__).absolute().parent))

import _arch


OPTIONS  = ("--entrance", "--note", "--clear", "--measure", "--direction", "--by", "--within", "--guard", "--merged")
COMMANDS = ("show", "next", "move", "close", "needs-human", "priority", "pause", "wait-on", "push", "note", "build", "split", "check", "board", "snapshot", "fill", "dial", "experiment", "retire", "archive-closed", "restore", "tested", "release-check")


def words_arg(text: str) -> list[str]:
    try:
        words = json.loads(text)
    except ValueError as e:
        raise ArgumentTypeError(f"args must be a JSON array of strings: {e}") from e
    if not isinstance(words, list) or not all(isinstance(word, str) for word in words):
        raise ArgumentTypeError("args must be a JSON array of strings")
    return words


def main() -> None:
    ap = ArgumentParser(description="the coordinators' queue commands")
    ap.add_argument("--command", required=True)
    ap.add_argument("--args", type=words_arg, default=[])
    args = ap.parse_args()
    _arch.fill_on_change()
    _arch.run_refusing(lambda: run(args.command, args.args))


def run(command: str, words: list[str]) -> int:
    if command not in COMMANDS:
        raise _arch.Refused(f"{command!r} is not a command here (these are: {', '.join(COMMANDS)})")
    if (option := next((word for word in words if word.startswith("-") and word not in OPTIONS), None)) is not None:
        raise _arch.Refused(f"{option!r} is not allowed: only {' and '.join(OPTIONS)} may start a word")
    if "--merged" in words and command not in ("move", "close"):
        raise _arch.Refused("--merged is for move and close only")
    if command == "close" and "--merged" not in words:
        raise _arch.Refused("close needs --merged BRANCH and --note WHY: it is the way to close an item whose branch is on main under another name")
    if command == "fill" and words[-1:] == ["on"]:
        raise _arch.Refused("fill on is the human's word: use the queue-controls tool; a coordinator may only switch fill off")
    return _arch.run_queues(command, words)


if __name__ == "__main__":
    main()
