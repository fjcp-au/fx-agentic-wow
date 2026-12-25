# ---
# description: "change a stage queue's controls, on the human's word only: entrance QUEUE VALUE (the lowest priority let in: immediate, top, high, medium, low or none, or closed), limit QUEUE VALUE (the size units allowed in doing: none, 0 or N), notify QUEUE on|off (the stage's notice mails to its coordinator or gate) advance QUEUE on|off (the move of the stage's done items on to the next todo; on switch-over, on means close and off means items wait in switch-over done), pull QUEUE on|off (code, review-code or review-test only: a free engineer or reviewer claims the next item itself with stage-move, and an item entering the todo wakes one), fill QUEUE on|off (the board starts the stage's next agent itself in a free place and moves its item to doing; refused for a stage with pull on; the human may switch it on, a coordinator off), active QUEUE on|off (off: the stage stays on the chart, and an item reaching it passes straight on to the next stage that is on; not switch-over) and min-free-gib heavy N|none (refused unless queues.toml has a [heavy] table added by hand; the disk floor is set with build-queue set --key min-free-gib); notify, advance, pull and fill are off until the human turns them on, active is on. It runs a reviewed copy of arch's queue code on the backlog folder that the macrospace's `[queues] home` names, where the agents cannot write it. Nothing checks who calls it, so call it only when the human has said to; the build queue's limit is build-queue's, not this tool's"
#
# args:
#   - name:        command
#     description: "entrance, limit, notify, advance, pull, fill, active or min-free-gib"
#     required:    true
#
#   - name:        queue
#     description: "the stage queue, e.g. code; heavy for min-free-gib (which refuses without a hand-added [heavy] table)"
#     required:    true
#
#   - name:        value
#     description: "for entrance: immediate, top, high, medium, low, none or closed; for limit: none, 0 or a number; for notify, advance, pull, fill and active: on or off; for min-free-gib: a number or none"
#     required:    true
#
# when:        the human has told you to open or close a stage queue, or to change how much may be in doing
# timeout:     360
# stdout:      the queue's controls after the change
# ---

import sys

from argparse import ArgumentParser
from pathlib  import Path

sys.path.insert(0, str(Path(__file__).absolute().parent))

import _arch


COMMANDS = ("entrance", "limit", "notify", "advance", "pull", "fill", "active", "min-free-gib")


def main() -> None:
    ap = ArgumentParser(description="change a stage queue's entrance, limit, notify, advance, pull, fill, active or min-free-gib")
    ap.add_argument("--command", required=True, choices=COMMANDS)
    ap.add_argument("--queue",   required=True)
    ap.add_argument("--value",   required=True)
    args = ap.parse_args()
    _arch.fill_on_change()
    _arch.run_refusing(lambda: _arch.run_queues(args.command, [args.queue, args.value]))


if __name__ == "__main__":
    main()
