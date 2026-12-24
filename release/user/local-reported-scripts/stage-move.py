# ---
# description: "move the caller's own backlog item one step along its own stage: the word start (todo to doing), pass (doing to done) or fail (doing back to the earlier todo the stage names: review-analysis to analyse, review-design and review-arch to design, review-code, build-test, build-release and test to code, review-test to build-test, publish to build-release; for an item tagged no-build, review-test and publish go to test, from any other stage it is refused and says to use pass), so the agent names no stage; or, with item next and stage code-doing, review-code-doing or review-test-doing (lead-eng, bli-ID-engineer, bli-ID-code-reviewer, test-reviewer-N of the pool), claim the top item of the caller's own repo that its stage allows (only an item with the caller's repo tag alone; nothing to claim says so; refused when the stage's pull switch is off); a stage the human has switched off refuses start and next, and an item sent back to it goes on to the stage before it; or the old form STAGE-STATE (todo to doing, or doing to done, in the stage the item is in now), or, from a review, build, test or publish stage, send it back to the todo of the stage it checks (review-analysis to analyse, review-design and review-arch to design, review-code, build-test, build-release and test to code, review-test to build-test, publish to build-release; for an item tagged no-build, review-test and publish to test), with a one-line note. It runs a reviewed copy of arch's queues move (`_queues.py` and `_backlog.py`, beside it) on the backlog and queue data of the macrospace's fx-agents-arch repo (found above the microspace), where the agent cannot write the data itself, and guesses nothing. It refuses an item whose tags lack the caller's microspace code (it is not the caller's item; a caller whose code is arch may move any item), a word that does not fit the item's state, an id that matches no item or more than one, an item with no stage tag, a caller named bli-ID-ROLE whose role is not the role of the stage the item is in now (the refusal names the stage; coordinators, lead-eng and test-reviewer-N are not judged by role), a closed or dropped item, a move to a later stage (the coordinators move an item on between stages), a send-back from any stage but a review, build, test or publish one, a send-back to any stage but the one it checks, a move backwards within the stage or a repeat, and a note that is empty, longer than 300 characters or on more than one line. The note is prefixed with the agent's macromail address (CODE/NAME). It never sets or clears needs-human, a pause or a priority; the queue rules' own refusals (such as a stage that may not start yet) are passed on as they are"
#
# args:
#   - name:        item
#     description: "the 6-digit backlog item id (the last six digits of the item file's stamp), or next to claim the top item of the caller's own repo from the stage its role pulls"
#     required:    true
#
#   - name:        stage
#     description: "start, pass or fail (the item's own stage: todo to doing, doing to done, or back to the earlier todo), or the stage and state to move to, STAGE-STATE, e.g. analyse-doing or code-done: the item's own stage one state on (todo to doing, doing to done), or, from a review, build, test or publish stage, the todo of the stage it checks to send it back (review-code, build-test, build-release or test to code-todo, review-test to build-test-todo, publish to build-release-todo; for an item tagged no-build, review-test and publish send it to test-todo)"
#     required:    true
#
#   - name:        note
#     description: "a one-line note for the item's log (at most 300 characters), e.g. what was done"
#     required:    true
#
# when:        you start or finish your stage of a backlog item and must move it on (todo, doing, done)
# timeout:     360
# stdout:      "the answer of the move, such as the item id and its new stage"
# ---

import os
import re
import sys
import tomllib

from argparse import ArgumentParser, Namespace
from pathlib  import Path
from types    import SimpleNamespace

sys.path.insert(0, str(Path(__file__).absolute().parent))

import _arch
import _backlog
import _queues


STATES    = ("todo", "doing", "done")
STAGES    = _queues.STAGES
OLD_NAMES = {"build": "build-test"}  # alias until the rename pass is done: remove then
SEND_BACK = _queues.SEND_BACK
WORDS     = {"start": "todo", "pass": "doing", "fail": "doing"}
ARCH      = "arch"
NEXT      = "next"
PULL_BY   = {"code-doing": r"lead-eng|bli-\d+-engineer", "review-code-doing": r"lead-eng|bli-\d+-code-reviewer", "review-test-doing": r"test-reviewer-\d+"}
NOTE_MAX  = 300
STAGE_TAG = re.compile(rf"^({'|'.join((*STAGES, *OLD_NAMES))})-({'|'.join(STATES)})$")


Refused = _arch.Refused


def main() -> None:
    args = parse_args()
    _arch.fill_on_change()
    try:
        raise SystemExit(run(args))
    except Refused as e:
        print(f"ERROR: {e}", file=sys.stderr)
        raise SystemExit(1) from None


def parse_args() -> Namespace:
    ap = ArgumentParser(description="move the caller's own backlog item one step along its stage")
    ap.add_argument("--item",  required=True, help="the 6-digit item id")
    ap.add_argument("--stage", required=True, help="STAGE-STATE to move to")
    ap.add_argument("--note",  required=True, help="a one-line note")
    return ap.parse_args()


def run(args: Namespace) -> int:
    if args.item == NEXT:
        return claim_next(checked_target(args.stage), checked_note(args.note))

    word   = args.stage if args.stage in WORDS else None
    target = None if word else checked_target(args.stage)
    note   = checked_note(args.note)
    if not re.fullmatch(r"\d{6}", args.item):
        raise Refused(f"item must be a 6-digit id, not {args.item!r}")

    _arch.use_fixed_path()
    base  = _arch.macrospace(_arch.microspace_root())
    paths = _arch.arch_paths(base)
    _arch.point_queues(base)
    item  = item_file(paths.backlog, args.item)
    _arch.check_files(paths, item)
    tags  = item_tags(item)
    if (code := mail_code()) not in tags and code != ARCH:
        raise Refused(f"{item.name} is not yours: its tags have no {code!r} (the caller's microspace code)")
    stage = stage_of(item, tags)
    if word:
        check_word(args.item, stage, word)
    else:
        check_step(args.item, stage, target, tags)

    try:
        queues = _queues.Queues.from_paths(paths)
        print(apply_word(queues, word, args.item, note) if word else queues.move(args.item, target, f"{address()}: {note}"))
    except (_queues.QueueError, _backlog.BacklogError) as e:
        raise Refused(f"queues: {e}") from e
    return 0


def claim_next(target: str, note: str) -> int:
    """
    Take the top item of the caller's own repo from the stage its role pulls: the queue code picks and moves it under the lock, and refuses when pull is off
    """
    if target not in PULL_BY:
        raise Refused(f"next claims only {' or '.join(PULL_BY)}, not {target}")
    name = address().partition("/")[2]
    if not re.fullmatch(PULL_BY[target], name):
        raise Refused(f"{name} may not claim {target}: lead-eng claims review-code or code (the queue picks, review-code first), bli-ID-engineer claims its own item at code-doing, bli-ID-code-reviewer its own at review-code-doing, test-reviewer-N (the pool) review-test-doing")

    _arch.use_fixed_path()
    base  = _arch.macrospace(_arch.microspace_root())
    paths = _arch.arch_paths(base)
    _arch.point_queues(base)
    _arch.check_files(paths)
    try:
        print(_queues.Queues.from_paths(paths).claim(address(), note))
    except (_queues.QueueError, _backlog.BacklogError) as e:
        raise Refused(f"queues: {e}") from e
    return 0


def check_word(item: str, now: str, word: str) -> None:
    stage, state = split(now)
    if state != WORDS[word]:
        raise Refused(f"{item} is in {now}: {word} needs it at {stage}-{WORDS[word]}")
    if word == "fail" and stage not in _queues.SEND_BACK:
        raise Refused(f"{item} is in {now}: {stage} has nothing to send back to: use pass")


def apply_word(queues: _queues.Queues, word: str, item: str, note: str) -> str:
    """
    start, pass or fail through the queue code, so the move is logged as made by stage-move and holds the queue's lock
    """
    method = {"start": queues.start, "pass": queues.finish, "fail": queues.send_back}[word]
    return method(item, f"{address()}: {note}")


def checked_target(stage: str) -> str:
    if not STAGE_TAG.fullmatch(stage):
        raise Refused(f"stage must be start, pass, fail or STAGE-STATE (stages: {', '.join(STAGES)}; states: {', '.join(STATES)}), not {stage!r}")
    name, state = split(stage)
    return f"{name}-{state}"


def checked_note(note: str) -> str:
    if not (text := note.strip()):
        raise Refused("the note is empty")
    if len(text) > NOTE_MAX:
        raise Refused(f"the note is longer than {NOTE_MAX} characters")
    if any(not c.isprintable() for c in text):
        raise Refused("the note must be one line of plain text")
    return text


def mail_code() -> str:
    root = _arch.microspace_root()
    conf = root / ".microspace" / "config.toml"
    if not conf.is_file():
        return root.name
    try:
        code = tomllib.loads(conf.read_text(encoding="utf-8")).get("mail", {}).get("address", root.name)
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError, AttributeError) as e:
        raise Refused(f"cannot read the mail address from {conf}: {e}") from e
    if not isinstance(code, str) or not code:
        raise Refused(f"the mail address in {conf} is not a name")
    return code


def address() -> str:
    agent = os.environ.get("MICA_AGENT", "")
    if not agent:
        raise Refused("MICA_AGENT is not set: no agent name for the note")
    slug = re.sub(r"^\d{4}-\d{2}-\d{2}-\d{6}[+-]\d{4}-", "", agent)
    return f"{mail_code()}/{slug}"


def item_file(backlog: Path, item: str) -> Path:
    found = sorted(backlog.glob(f"????????{item}-*.md"))
    if not found:
        raise Refused(f"no item {item} in {backlog}")
    if len(found) > 1:
        raise Refused(f"more than one item has the id {item}")
    return found[0]


def item_tags(item: Path) -> list[str]:
    try:
        text = item.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        raise Refused(f"cannot read {item.name}: {e}") from e
    front = re.match(r"---\n(.*?)\n---\n", text, re.DOTALL)
    tags  = re.search(r"^tags:\s*\[(.*?)\]", front.group(1) if front else "", re.MULTILINE)
    return [each.strip() for each in (tags.group(1).split(",") if tags else [])]


def stage_of(item: Path, tags: list[str]) -> str:
    stages = [each for each in tags if STAGE_TAG.fullmatch(each)]
    if len(stages) != 1:
        raise Refused(f"{item.name} has no stage tag (one of STAGE-STATE) in its tags")
    return stages[0]


def check_step(item: str, now: str, target: str, tags: list[str]) -> None:
    (stage, state), (to_stage, to_state) = (split(now), split(target))
    if to_stage == stage:
        if STATES.index(to_state) != STATES.index(state) + 1:
            raise Refused(f"{item} is in {now}: the next step is {next_step(stage, state)}, not {target}")
    elif not (to_state == "todo" and sent_back_to(tags, stage) == to_stage):
        raise Refused(f"{item} is in {now}: you may move it within its own stage ({stage}) one step on, or a review, build, test or publish stage may send it back to {back_to(stage, tags)}, not to {target}")


def sent_back_to(tags: list[str], stage: str) -> str | None:
    # an item's tags only, so the item stands in as a bare object (the queue code reads .tags)
    return _queues.sent_back_to(SimpleNamespace(tags=tags), stage)  # type: ignore[arg-type]


def back_to(stage: str, tags: list[str]) -> str:
    return f"{sent_back_to(tags, stage)}-todo" if stage in SEND_BACK else "no stage (only a review, build, test or publish stage sends back)"


def split(tag: str) -> tuple[str, str]:
    stage, _, state = tag.rpartition("-")
    return OLD_NAMES.get(stage, stage), state


def next_step(stage: str, state: str) -> str:
    index = STATES.index(state)
    return f"{stage}-{STATES[index + 1]}" if index + 1 < len(STATES) else f"none ({stage} is done: the coordinators move it on)"


if __name__ == "__main__":
    main()
