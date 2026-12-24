"""
Tests for 081311: a doing item whose agent is gone goes back to its todo, and a hand-off nobody picked up mails the agent behind it.
"""

import json
import sys
from datetime import datetime, timedelta
from pathlib  import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "release" / "user" / "local-reported-scripts"))

import _queue_check as queue_check             # noqa: E402
import _queue_fill as queue_fill              # noqa: E402
import _queue_retire as queue_retire            # noqa: E402
import _queue_stalls as stalls  # noqa: E402
import _queues as queues                  # noqa: E402
from test_queues import load, mail, paths, write_item  # noqa: E402,F401

STAMP = "2026-12-10-100000+0800-"


class Packages(set[str]):
    """
    The agent packages that exist, standing in for `*.agent` folders, which the sandbox won't let a test make.
    """


@pytest.fixture
def home(monkeypatch: pytest.MonkeyPatch) -> Packages:
    names = Packages()
    monkeypatch.setattr("_queue_retire.item_agents", lambda item, root, roles=None: sorted(name for name in names if name.startswith(f"bli-{item}-") and queue_retire.is_role(name, item, roles or ())))
    monkeypatch.setattr("_queue_retire.microspaces", lambda root: {"miha": root.parent / "miha"})
    monkeypatch.setattr(stalls, "package_in", lambda root, who: Path(f"/x/{found[1]}.agent") if (found := queues.AGENT_NAME.match(who)) and found[1] in names else None)
    return names


def put(paths: queues.Paths, stage: str, minutes: float, who: str, by: str = "stage-move", tags: str = "imp, arch") -> None:
    write_item(paths.backlog, "20261203000011", "Eta", f"{tags}, {stage}")
    when = (datetime.now().astimezone() - timedelta(minutes=minutes)).isoformat(timespec="seconds")
    queues.Moves(paths.moves).append(queues.Move(when, "20261203000011", "design-todo", stage, STAMP + who, by))


def gone(paths: queues.Paths) -> list[tuple[str, str, str, str]]:
    return stalls.gone_workers(load(paths), datetime.now().astimezone())


def test_a_doing_item_whose_agent_is_gone_goes_back_to_todo_once(paths: queues.Paths, home: Packages) -> None:
    put(paths, "design-doing", 3, "bli-000011-designer")
    [(ident, source, target, fact)] = gone(paths)
    assert (source, target) == ("design-doing", "design-todo") and "bli-000011-designer" in fact
    assert "design-todo" in load(paths).apply_facts([(ident, source, target, fact)])
    assert gone(paths) == []


def test_a_live_package_a_numbered_one_or_a_young_move_is_not_gone(paths: queues.Paths, home: Packages) -> None:
    put(paths, "design-doing", 3, "bli-000011-designer")
    home.add("bli-000011-designer-2")
    assert gone(paths) == []
    home.discard("bli-000011-designer-2")
    put(paths, "design-doing", 1, "bli-000011-designer")
    assert gone(paths) == []


def test_a_held_item_or_one_with_no_move_is_not_gone(paths: queues.Paths, home: Packages) -> None:
    put(paths, "design-doing", 3, "bli-000011-designer", tags="imp, arch, pause")
    assert gone(paths) == []
    write_item(paths.backlog, "20261203000012", "Theta", "imp, arch, design-doing")
    assert gone(paths) == []


def test_a_fill_move_does_not_count_coord_code_as_the_worker_and_a_standing_mover_does(paths: queues.Paths, home: Packages) -> None:
    home.add("coord-code")
    put(paths, "design-doing", 3, "coord-code", by="fill")
    assert len(gone(paths)) == 1
    put(paths, "design-doing", 3, "coord-code", by="stage-move")
    assert gone(paths) == []


def test_an_unknown_repo_is_never_gone(paths: queues.Paths, home: Packages, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(stalls, "GRACE", 0.0)
    monkeypatch.setattr("_queue_retire.microspaces", lambda root: {})
    put(paths, "code-doing", 3, "bli-000011-engineer", tags="imp, macs")
    assert gone(paths) == []
    put(paths, "code-doing", 3, "bli-000011-engineer", tags="imp, macs, miha")
    assert gone(paths) == []


def test_a_repo_item_is_gone_when_its_repo_has_no_package(paths: queues.Paths, home: Packages, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repo = tmp_path / "macs"
    repo.mkdir()
    monkeypatch.setattr("_queue_retire.microspaces", lambda root: {"macs": repo})
    put(paths, "code-doing", 3, "bli-000011-engineer", tags="imp, macs")
    assert [fact for *_, fact in gone(paths)] == ["its agent is gone (no package bli-000011-engineer)"]
    home.add("bli-000011-engineer")
    assert gone(paths) == []


def test_the_sweep_moves_a_gone_item_back(paths: queues.Paths, home: Packages, mail: list[tuple[str, str, str]], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(queues, "DRAWS", True)
    put(paths, "design-doing", 3, "bli-000011-designer")
    queues.run_sweep(load(paths), tmp_path_repos(paths))
    assert queues.stage_of(load(paths)._find("20261203000011").tags) == ("design", "todo")


def tmp_path_repos(paths: queues.Paths) -> Path:
    return paths.out.parent


def handoff(paths: queues.Paths, minutes: float, who: str) -> None:
    put(paths, "analyse-todo", minutes, who)


def test_a_hand_off_mails_its_sender_after_5_minutes_and_the_coordinator_after_20(paths: queues.Paths, home: Packages, mail: list[tuple[str, str, str]]) -> None:
    home.add("bli-000011-designer")
    handoff(paths, 6, "bli-000011-designer")
    now = datetime.now().astimezone()
    assert load(paths).flag_stalls(now) == []
    assert [address for address, subject, _ in mail if subject.startswith("000011")] == ["arch/bli-000011-designer"]
    assert load(paths).flag_stalls(now) == [] and len(mail) == 1
    load(paths).flag_stalls(now + timedelta(minutes=16))
    assert [address for address, subject, _ in mail if subject.startswith("000011")] == ["arch/bli-000011-designer", "arch/coord-analysis"]


@pytest.mark.parametrize("lead", sorted(queues.LEADS))
def test_a_hand_off_with_no_package_or_from_a_lead_goes_to_the_coordinator(paths: queues.Paths, home: Packages, mail: list[tuple[str, str, str]], lead: str) -> None:
    handoff(paths, 6, "bli-000011-designer")
    load(paths).flag_stalls(datetime.now().astimezone())
    home.add(lead)
    handoff(paths, 6, lead)
    load(paths).flag_stalls(datetime.now().astimezone() + timedelta(seconds=1))
    assert {address for address, subject, _ in mail if subject.startswith("000011")} == {"arch/coord-analysis"}


def test_a_doing_stall_goes_to_the_live_package_preferring_the_movers_else_the_highest_number(paths: queues.Paths, home: Packages, mail: list[tuple[str, str, str]]) -> None:
    for name in ("bli-000011-designer", "bli-000011-designer-2", "bli-000011-designer-3"):
        home.add(name)
    put(paths, "design-doing", 1, "bli-000011-designer-2")
    stall = stalls.Stall("20261203000011", "Eta", "design", "doing", load(paths).moves.of("20261203000011")[0].time, 100.0, 10.0, 1)
    assert load(paths)._first(load(paths)._find("20261203000011"), stall) == "arch/bli-000011-designer-2"
    put(paths, "design-doing", 1, "bli-000011-designer-9")
    stall = stalls.Stall("20261203000011", "Eta", "design", "doing", load(paths).moves.of("20261203000011")[-1].time, 100.0, 10.0, 1)
    assert load(paths)._first(load(paths)._find("20261203000011"), stall) == "arch/bli-000011-designer-3"


def cause(paths: queues.Paths, queue: str = "analyse", fill: bool = True) -> str:
    board = load(paths)
    item  = board._find("20261203000011")
    stall = stalls.Stall(item.full_id, "Eta", queue, "todo", "", 400.0, 0.0, 1)
    board.controls.queues[queue].extra["fill"] = fill
    return board._cause(item, stall)


def test_the_cause_line_says_what_blocks_the_start(paths: queues.Paths, home: Packages) -> None:
    handoff(paths, 6, "bli-000011-designer")
    paths.out.mkdir(parents=True, exist_ok=True)
    fill = paths.out / "fill.json"
    assert cause(paths) == "Mail the coordinator."
    assert cause(paths, fill=False).startswith("Fill is off")
    fill.write_text(json.dumps({"items": {}, "outage": {"kind": "no-token", "since": "x", "checked": "x"}, "spells": {}}), encoding="utf-8")
    assert "queues fill retry" in cause(paths)
    fill.write_text(json.dumps({"items": {"20261203000011": {"stage": "design", "key": "k", "tries": 3, "refused": "boom"}}, "outage": None, "spells": {}}), encoding="utf-8")
    assert "gave up" in cause(paths)
    fill.write_text(json.dumps({"items": {}, "outage": None, "spells": {"arch": "2026-12-10T10:00:00+08:00"}}), encoding="utf-8")
    assert "arch refuses starts" in cause(paths)
    fill.unlink()


def test_check_lists_a_level_2_hand_off_as_idle_and_not_a_level_1(paths: queues.Paths, home: Packages) -> None:
    handoff(paths, 6, "bli-000011-designer")
    ahead = lambda minutes: [line for line in queue_check.Check(load(paths), [], now=datetime.now().astimezone() + timedelta(minutes=minutes)).lines() if "idle in analyse-todo" in line and line.startswith("000011")]  # noqa: E731
    assert ahead(0) == [] and len(ahead(20)) == 1


def test_a_standing_worker_is_not_gone_in_a_stage_that_has_one(paths: queues.Paths, home: Packages, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(stalls, "GRACE", 0.0)
    monkeypatch.setattr("_queue_retire.microspaces", lambda root: {})
    home.update({"test-reviewer-1", "lead-eng"})
    put(paths, "review-test-doing", 3, "test-reviewer-1")
    assert gone(paths) == []
    put(paths, "code-doing", 3, "lead-eng", tags="imp, arch")
    assert gone(paths) == []


def test_an_arch_agent_moving_a_repo_item_by_hand_is_not_gone(paths: queues.Paths, home: Packages, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repo = tmp_path / "macs"
    repo.mkdir()
    monkeypatch.setattr("_queue_retire.microspaces", lambda root: {"macs": repo})
    seen: list[Path] = []
    here = paths.backlog.parents[1]

    def package_in(root: Path, who: str) -> Path | None:
        seen.append(root)
        return root if root == here else None

    monkeypatch.setattr(stalls, "package_in", package_in)
    put(paths, "code-doing", 3, "coord-code", tags="imp, macs")
    assert gone(paths) == [] and repo in seen


def test_a_doing_stall_with_no_live_package_goes_to_the_mover_when_its_package_is_found(paths: queues.Paths, home: Packages, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("_queue_retire.microspaces", lambda root: {})
    put(paths, "review-test-doing", 1, "test-reviewer-1")
    item = load(paths)._find("20261203000011")
    stall = stalls.Stall(item.full_id, "Eta", "review-test", "doing", load(paths).moves.of(item.full_id)[0].time, 100.0, 10.0, 1)
    assert load(paths)._first(item, stall) == queues.RECIPIENTS["review-test"]
    home.add("test-reviewer-1")
    assert load(paths)._first(item, stall) == "arch/test-reviewer-1"


def test_a_code_todo_with_no_sender_package_flags_at_level_1_to_the_coordinator(paths: queues.Paths, home: Packages, mail: list[tuple[str, str, str]], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("_queue_retire.microspaces", lambda root: {})
    put(paths, "code-todo", 6, "bli-000011-engineer")
    load(paths).flag_stalls(datetime.now().astimezone())
    assert {address for address, subject, _ in mail if subject.startswith("000011")} == {queues.RECIPIENTS["code"]}


def only_in(monkeypatch: pytest.MonkeyPatch, paths: queues.Paths, space: str, *agents: str) -> None:
    """
    005157: only the microspace `space` (a repo's folder beside arch) holds the packages of `agents`.
    """
    here = paths.backlog.parents[1]
    monkeypatch.setattr(stalls, "package_in", lambda root, who: root if root == here.parent / space and (m := queues.AGENT_NAME.match(who)) and m[1] in agents else None)


@pytest.mark.parametrize(("stage", "agent"), [("publish-doing", "bli-000011-publisher"), ("build-release-doing", "bli-000011-publisher")])
def test_a_publisher_running_in_a_repo_microspace_is_not_gone(paths: queues.Paths, home: Packages, monkeypatch: pytest.MonkeyPatch, stage: str, agent: str) -> None:
    put(paths, stage, 3, agent)
    assert len(gone(paths)) == 1
    only_in(monkeypatch, paths, "miha", agent)
    assert gone(paths) == []


def test_a_bundled_publisher_named_for_another_item_still_holds_the_item(paths: queues.Paths, home: Packages, monkeypatch: pytest.MonkeyPatch) -> None:
    put(paths, "publish-doing", 3, "bli-000010-publisher")
    only_in(monkeypatch, paths, "miha", "bli-000010-publisher")
    assert gone(paths) == []


def test_a_mover_with_no_package_in_any_microspace_is_gone_and_no_microspace_list_is_not(paths: queues.Paths, home: Packages, monkeypatch: pytest.MonkeyPatch) -> None:
    put(paths, "publish-doing", 3, "bli-000010-publisher")
    only_in(monkeypatch, paths, "miha")
    assert len(gone(paths)) == 1
    monkeypatch.setattr("_queue_retire.microspaces", lambda root: {})
    assert gone(paths) == []


def test_a_board_started_item_is_still_judged_by_name_even_when_the_mover_runs_elsewhere(paths: queues.Paths, home: Packages, monkeypatch: pytest.MonkeyPatch) -> None:
    put(paths, "publish-doing", 3, "bli-000010-publisher", by=queues.BY_FILL)
    only_in(monkeypatch, paths, "miha", "bli-000010-publisher")
    assert len(gone(paths)) == 1


def test_a_stall_on_a_bundled_publisher_in_a_repo_goes_to_it(paths: queues.Paths, home: Packages, monkeypatch: pytest.MonkeyPatch) -> None:
    put(paths, "publish-todo", 1, "bli-000010-publisher")
    only_in(monkeypatch, paths, "miha", "bli-000010-publisher")
    stall = stalls.Stall("20261203000011", "Eta", "publish", "todo", load(paths).moves.of("20261203000011")[0].time, 100.0, 10.0, 1)
    assert load(paths)._first(load(paths)._find("20261203000011"), stall) == "miha/bli-000010-publisher"


def test_a_bundle_member_with_no_package_of_its_own_stays_in_doing_while_the_leaders_engineer_lives(paths: queues.Paths, home: Packages) -> None:
    put(paths, "design-doing", 3, "coord-code", by="fill")
    item = next(each for each in load(paths).items if each.id == "000011")
    item.path.write_text(item.path.read_text(encoding="utf-8") + "\n- 2026-12-18 09:00+08:00: " + queue_fill.bundle_note("arch/bli-000022-designer", "000022") + "\n", encoding="utf-8")
    assert len(gone(paths)) == 1
    home.add("bli-000022-designer")
    assert gone(paths) == []
    assert stalls.bundle_leader(item, "designer") == "000022"


def test_a_note_for_another_role_or_an_older_start_does_not_hide_a_gone_agent(paths: queues.Paths, home: Packages) -> None:
    put(paths, "design-doing", 3, "coord-code", by="fill")
    item = next(each for each in load(paths).items if each.id == "000011")
    note = "\n- 2026-12-18 09:00+08:00: " + queue_fill.bundle_note("arch/bli-000022-engineer", "000022") + "\n"
    item.path.write_text(item.path.read_text(encoding="utf-8") + note, encoding="utf-8")
    home.add("bli-000022-engineer")
    assert stalls.bundle_leader(item, "designer") == "" and len(gone(paths)) == 1
    item.path.write_text(item.path.read_text(encoding="utf-8") + queue_fill.bundle_note("arch/bli-000022-designer", "000022") + "\n- 2026-12-18 09:05+08:00: started by the board: arch/bli-000011-designer\n", encoding="utf-8")
    home.add("bli-000022-designer")
    assert stalls.bundle_leader(item, "designer") == "" and len(gone(paths)) == 1


def test_no_leader_is_named_when_the_plan_has_none_or_the_file_is_missing(paths: queues.Paths, home: Packages) -> None:
    put(paths, "design-doing", 3, "bli-000011-designer")
    item = next(each for each in load(paths).items if each.id == "000011")
    assert stalls.bundle_leader(item, "designer") == ""
    item.path.unlink()
    assert stalls.bundle_leader(item, "designer") == ""


def stopped_names(*names: str):
    return lambda package: package.name.removesuffix(".agent") in names


def test_082129_an_agent_that_stopped_itself_is_gone_only_when_a_stop_test_is_given(paths: queues.Paths, home: Packages) -> None:
    home.add("bli-000011-designer")
    put(paths, "design-doing", 3, "bli-000011-designer")
    assert gone(paths) == []
    [(_, source, target, fact)] = stalls.gone_workers(load(paths), datetime.now().astimezone(), stopped_names("bli-000011-designer"))
    assert (source, target, fact) == ("design-doing", "design-todo", "its agent stopped itself (bli-000011-designer)")


def test_082129_one_live_numbered_agent_keeps_the_item(paths: queues.Paths, home: Packages) -> None:
    home.update({"bli-000011-designer", "bli-000011-designer-2"})
    put(paths, "design-doing", 3, "bli-000011-designer")
    now = datetime.now().astimezone()
    assert stalls.gone_workers(load(paths), now, stopped_names("bli-000011-designer")) == []
    assert len(stalls.gone_workers(load(paths), now, stopped_names("bli-000011-designer", "bli-000011-designer-2"))) == 1


def test_082129_a_stopped_mover_with_no_bli_package_is_gone_and_a_live_one_is_not(paths: queues.Paths, home: Packages) -> None:
    home.add("coord-code")
    put(paths, "design-doing", 3, "coord-code")
    now = datetime.now().astimezone()
    assert stalls.gone_workers(load(paths), now) == []
    [(*_, fact)] = stalls.gone_workers(load(paths), now, stopped_names("coord-code"))
    assert fact == "its agent stopped itself (coord-code)"
    assert stalls.gone_workers(load(paths), now, stopped_names("other")) == []


def test_082129_apply_facts_names_who_made_the_move(paths: queues.Paths, home: Packages) -> None:
    home.add("bli-000011-designer")
    put(paths, "design-doing", 3, "bli-000011-designer")
    due = stalls.gone_workers(load(paths), datetime.now().astimezone(), stopped_names("bli-000011-designer"))
    load(paths).apply_facts(due, by=queues.BY_FILL)
    [last] = [move for move in queues.Moves(paths.moves).read() if move.target == "design-todo"]
    assert last.by == queues.BY_FILL
