import sys
import json
import subprocess
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "release" / "user" / "local-reported-scripts"))

import _queue_retire as queue_retire  # noqa: E402

RECIPIENT = "2026-11-03-100834+1100"


class Calls:
    """
    Stands in for subprocess.run, at the call only: records each argv and cwd and answers by program.
    """

    def __init__(self, recipient: str = f"{RECIPIENT} (nominated, live as x.agent)\n", archive_code: int = 0, archive_out: str = "", recipient_code: int = 0) -> None:
        self.recipient      = recipient
        self.recipient_code = recipient_code
        self.archive_code = archive_code
        self.archive_out  = archive_out
        self.seen: list[tuple[list[str], Path]] = []

    def __call__(self, argv, cwd, **kwargs):
        self.seen.append((argv, cwd))
        if argv[0] == "fx-macromail":
            return subprocess.CompletedProcess(argv, self.recipient_code, self.recipient, "")
        return subprocess.CompletedProcess(argv, self.archive_code, self.archive_out, "")

    def archived(self) -> list[str]:
        return [argv[2] for argv, _ in self.seen if argv[0] == "fx-microharness"]


@pytest.fixture(autouse=True)
def package_suffix(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(queue_retire, "PACKAGE_SUFFIX", ".pkg")


def test_the_shipped_package_suffix_is_agent(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.undo()
    assert queue_retire.PACKAGE_SUFFIX == ".agent"


def agent(root: Path, name: str, stamp: str = "2026-12-12-000000+0800", starred: bool = False) -> None:
    package = root / f"{name}{queue_retire.PACKAGE_SUFFIX}"
    (package / "conversation").mkdir(parents=True)
    (package / "agent.json").write_text(json.dumps({"name": name, "stamp": stamp}), encoding="utf-8")
    (package / "conversation" / "meta.json").write_text(json.dumps({"starred": True} if starred else {}), encoding="utf-8")


def test_archives_each_item_agent_by_queues_in_the_microspace(tmp_path):
    agent(tmp_path, "bli-164855-engineer")
    agent(tmp_path, "bli-164855-code-reviewer")
    agent(tmp_path, "bli-999999-engineer")
    calls = Calls()
    lines = queue_retire.retire_item_agents("164855", tmp_path, calls)
    assert lines == ["archived: bli-164855-code-reviewer", "archived: bli-164855-engineer"]
    assert calls.archived() == ["bli-164855-code-reviewer", "bli-164855-engineer"]
    assert all(cwd == tmp_path for _, cwd in calls.seen)
    assert ["fx-microharness", "--archive-agent", "bli-164855-engineer", "--by", "queues"] in [argv for argv, _ in calls.seen]


def test_a_starred_agent_is_refused_and_not_archived(tmp_path):
    agent(tmp_path, "bli-164855-engineer", starred=True)
    calls = Calls()
    assert queue_retire.retire_item_agents("164855", tmp_path, calls) == ["refused: bli-164855-engineer is starred (unstar it first)"]
    assert calls.archived() == []


def test_the_mail_recipient_is_refused(tmp_path):
    agent(tmp_path, "bli-164855-engineer", stamp=RECIPIENT)
    calls = Calls()
    assert queue_retire.retire_item_agents("164855", tmp_path, calls) == ["refused: bli-164855-engineer is the mail recipient"]
    assert calls.archived() == []


def test_no_recipient_set_archives(tmp_path):
    agent(tmp_path, "bli-164855-engineer")
    assert queue_retire.retire_item_agents("164855", tmp_path, Calls(recipient="")) == ["archived: bli-164855-engineer"]


def test_a_failing_recipient_lookup_refuses_every_agent(tmp_path):
    agent(tmp_path, "bli-164855-engineer")
    calls = Calls(recipient="", recipient_code=1)
    assert queue_retire.retire_item_agents("164855", tmp_path, calls) == ["refused: can't read the mail recipient: bli-164855-engineer left alone"]
    assert calls.archived() == []


def test_an_unreadable_recipient_refuses_every_agent(tmp_path):
    def broken(argv, cwd, **kwargs):
        if argv[0] == "fx-macromail":
            raise FileNotFoundError("fx-macromail")
        return subprocess.CompletedProcess(argv, 0, "", "")
    agent(tmp_path, "bli-164855-engineer")
    assert queue_retire.retire_item_agents("164855", tmp_path, broken) == ["refused: can't read the mail recipient: bli-164855-engineer left alone"]


def test_an_active_agent_the_archive_refuses_is_reported_not_raised(tmp_path):
    agent(tmp_path, "bli-164855-engineer")
    lines = queue_retire.retire_item_agents("164855", tmp_path, Calls(archive_code=1, archive_out="agent is active"))
    assert lines == ["refused: bli-164855-engineer: agent is active"]


def test_a_silent_failure_names_the_exit_code(tmp_path):
    agent(tmp_path, "bli-164855-engineer")
    assert queue_retire.retire_item_agents("164855", tmp_path, Calls(archive_code=3)) == ["refused: bli-164855-engineer: exit 3"]


@pytest.mark.parametrize("error", [FileNotFoundError("fx-microharness"), subprocess.TimeoutExpired("x", 1)])
def test_a_failed_launch_is_reported(tmp_path, error):
    def broken(argv, cwd, **kwargs):
        if argv[0] == "fx-macromail":
            return subprocess.CompletedProcess(argv, 0, "", "")
        raise error
    agent(tmp_path, "bli-164855-engineer")
    [line] = queue_retire.retire_item_agents("164855", tmp_path, broken)
    assert line.startswith("refused: bli-164855-engineer: ")


@pytest.mark.parametrize("name", ["../x", "a/b", "-x", "", "a b"])
def test_only_plain_names_pass(tmp_path, name):
    assert queue_retire.refusal(name, tmp_path, "") == "not a plain agent name"


@pytest.mark.parametrize("item", ["", "1648", "16485x", "164855-engineer", "../164855"])
def test_a_bad_item_id_is_refused(tmp_path, item):
    calls = Calls()
    [line] = queue_retire.retire_item_agents(item, tmp_path, calls)
    assert "not a 6-digit item id" in line and calls.seen == []


def test_the_default_root_is_the_microspace_root(tmp_path, monkeypatch):
    monkeypatch.setenv("MICA_MICROSPACE_ROOT", str(tmp_path))
    agent(tmp_path, "bli-164855-engineer")
    calls = Calls()
    queue_retire.retire_item_agents("164855", run=calls)
    assert calls.seen[-1][1] == tmp_path


def test_an_item_with_no_agents_gives_no_lines(tmp_path):
    assert queue_retire.retire_item_agents("164855", tmp_path, Calls()) == []


@pytest.mark.parametrize("text", ["", "not json", "[1]"])
def test_read_json_gives_an_empty_dict_for_bad_files(tmp_path, text):
    path = tmp_path / "f.json"
    path.write_text(text, encoding="utf-8")
    assert queue_retire.read_json(path) == {}
    assert queue_retire.read_json(tmp_path / "missing.json") == {}


STAGES = ("analyse", "review-analysis", "design", "review-design", "code", "review-code", "build-test", "test", "review-test", "build-release", "publish", "install", "switch-over")
ALL    = (*queue_retire.EARLY, *queue_retire.BUILT, *queue_retire.TESTED, *queue_retire.MERGED, *queue_retire.PUBLISHED)


@pytest.mark.parametrize(
    ("stage", "expected"),
    [
        (None,                        ()),
        (("design", "doing"),         ()),
        (("code", "todo"),            queue_retire.EARLY),
        (("review-code", "doing"),    queue_retire.EARLY),
        (("review-test", "doing"),    queue_retire.EARLY),
        (("review-test", "done"),     (*queue_retire.EARLY, *queue_retire.BUILT)),
        (("build-release", "todo"),   (*queue_retire.EARLY, *queue_retire.BUILT)),
        (("publish", "todo"),         (*queue_retire.EARLY, *queue_retire.BUILT, *queue_retire.TESTED, *queue_retire.MERGED)),
        (("install", "doing"),        (*queue_retire.EARLY, *queue_retire.BUILT, *queue_retire.TESTED, *queue_retire.MERGED)),
        (("install", "done"),         ALL),
        (("switch-over", "todo"),     ALL),
    ],
)
def test_due_roles_follow_the_retire_points(stage, expected):
    assert queue_retire.due_roles(STAGES, stage) == expected


def test_a_finished_item_retires_every_role():
    assert queue_retire.due_roles(STAGES, ("code", "todo"), finished=True) is None
    assert queue_retire.due_roles(STAGES, None, finished=True) is None


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("bli-1-engineer", True),
        ("bli-1-engineer-2", True),
        ("bli-1-miha-publisher", True),
        ("bli-1-tester", False),
        ("bli-1-engineers", False),
    ],
)
def test_is_role_matches_a_role_with_a_repo_prefix_or_number(name, expected):
    assert queue_retire.is_role(name, "1", ("engineer", "publisher")) is expected


def test_only_the_roles_asked_for_are_archived(tmp_path):
    agent(tmp_path, "bli-164855-engineer")
    agent(tmp_path, "bli-164855-analyst")
    calls = Calls()
    assert queue_retire.retire_item_agents("164855", tmp_path, calls, ("analyst",)) == ["archived: bli-164855-analyst"]
    assert calls.archived() == ["bli-164855-analyst"]


def test_no_agents_means_no_recipient_lookup(tmp_path):
    calls = Calls()
    assert queue_retire.retire_item_agents("164855", tmp_path, calls, ("analyst",)) == []
    assert calls.seen == []


def test_retire_item_covers_this_microspace_and_the_repos_of_the_item(tmp_path):
    root, macs, miha = tmp_path / "arch", tmp_path / "macs", tmp_path / "miha"
    for path, name in ((root, "bli-164855-analyst"), (macs, "bli-164855-engineer"), (miha, "bli-164855-engineer")):
        path.mkdir()
        agent(path, name)
    calls = Calls()
    lines = queue_retire.retire_item("164855", ["macs"], None, root, {"macs": macs, "miha": miha}, calls)
    assert lines == ["archived: bli-164855-analyst", "archived: bli-164855-engineer"]
    assert [cwd for argv, cwd in calls.seen if argv[0] == "fx-microharness"] == [root, macs]


def test_all_names_every_repo(tmp_path):
    root, macs, miha = tmp_path / "arch", tmp_path / "macs", tmp_path / "miha"
    for path in (root, macs, miha):
        path.mkdir()
    agent(macs, "bli-164855-engineer")
    agent(miha, "bli-164855-engineer")
    calls = Calls()
    assert queue_retire.retire_item("164855", ["all"], None, root, {"macs": macs, "miha": miha}, calls) == ["archived: bli-164855-engineer"] * 2


def test_retire_item_with_no_repos_looks_only_here(tmp_path):
    agent(tmp_path, "bli-164855-engineer")
    assert queue_retire.retire_item("164855", [], None, tmp_path, None, Calls()) == ["archived: bli-164855-engineer"]


def test_microspaces_parses_the_address_listing(tmp_path):
    macs = tmp_path / "macs"
    macs.mkdir()
    listing = f"macs  {macs}\n    macs/lead-eng\ngone  {tmp_path / 'gone'}\nrelative  here\n"
    calls = Calls(recipient=listing)
    assert queue_retire.microspaces(tmp_path, calls) == {"macs": macs}
    assert calls.seen[0][0] == ["fx-macromail", "addresses", "--microbox", str(tmp_path)]


def test_microspaces_is_empty_on_an_error(tmp_path):
    assert queue_retire.microspaces(tmp_path, Calls(recipient="macs  /x\n", recipient_code=1)) == {}


@pytest.mark.parametrize("error", [OSError("no such program"), subprocess.TimeoutExpired("x", 1)])
def test_microspaces_is_empty_when_the_call_fails(tmp_path, error):
    def run(*args, **kwargs):
        raise error

    assert queue_retire.microspaces(tmp_path, run) == {}


@pytest.fixture
def default_run(tmp_path, monkeypatch) -> Calls:
    macs = tmp_path / "macs"
    macs.mkdir()
    calls = Calls(recipient=f"macs  {macs}\n")
    monkeypatch.setattr(queue_retire, "_MICROSPACES", {})
    monkeypatch.setattr(queue_retire.subprocess, "run", calls)
    return calls


def test_microspaces_looks_up_once_per_root_with_the_default_runner(tmp_path, default_run):
    first = queue_retire.microspaces(tmp_path)
    first["extra"] = tmp_path
    assert queue_retire.microspaces(tmp_path) == {"macs": tmp_path / "macs"}
    assert len(default_run.seen) == 1


def test_microspaces_caches_no_empty_answer(tmp_path, default_run):
    default_run.recipient_code = 1
    assert queue_retire.microspaces(tmp_path) == {}
    default_run.recipient_code = 0
    assert queue_retire.microspaces(tmp_path) == {"macs": tmp_path / "macs"}
    assert len(default_run.seen) == 2


def test_a_passed_runner_bypasses_the_cache(tmp_path, default_run):
    queue_retire.microspaces(tmp_path)
    mine = Calls(recipient="")
    assert queue_retire.microspaces(tmp_path, mine) == {}
    assert len(mine.seen) == 1
    assert queue_retire.microspaces(tmp_path, Calls(recipient=f"wow  {tmp_path}\n")) == {"wow": tmp_path}
    assert queue_retire.microspaces(tmp_path) == {"macs": tmp_path / "macs"}
    assert len(default_run.seen) == 1


def test_tool_env_adds_the_cargo_and_local_bins(monkeypatch):
    monkeypatch.setenv("PATH", "/usr/bin")
    env = queue_retire.tool_env()
    assert env["PATH"].split(":")[0] == "/usr/bin"
    assert env["PATH"].endswith(".cargo/bin:" + str(Path.home() / ".local" / "bin"))


def test_microspaces_reads_the_padded_listing_and_skips_agent_lines(tmp_path):
    wow, macs = tmp_path / "fx-agents-wow", tmp_path / "fx-agents-macs"
    wow.mkdir()
    macs.mkdir()
    listing = f"arch  {tmp_path}\n    arch/tech-lead\nwow   {wow}\n    wow/lead-eng\nmacs  {macs}\n"
    assert queue_retire.microspaces(tmp_path, Calls(recipient=listing)) == {"arch": tmp_path, "wow": wow, "macs": macs}


def test_a_sandboxed_archive_is_left_to_the_sweep(tmp_path):
    agent(tmp_path, "bli-164855-engineer")
    calls = Calls(archive_code=1, archive_out="Error: Operation not permitted (os error 1)")
    assert queue_retire.retire_item_agents("164855", tmp_path, calls) == ["left to the sweep: bli-164855-engineer (a sandboxed run can't archive)"]


def git(repo: Path, *arguments: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *arguments], capture_output=True, text=True, check=True).stdout.strip()


class Remover:
    """
    Stands in for subprocess.run at the removal script only; git runs for real.
    """

    def __init__(self, code: int = 0, said: str = "") -> None:
        self.code  = code
        self.said  = said
        self.calls: list[list[str]] = []

    def __call__(self, argv, **kwargs):
        if queue_retire.REMOVER.name in " ".join(argv):
            self.calls.append(argv)
            return subprocess.CompletedProcess(argv, self.code, self.said, "")
        return subprocess.run(argv, **kwargs)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "arch"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.email", "t@example.com")
    git(root, "config", "user.name", "T")
    (root / "a.txt").write_text("a\n", encoding="utf-8")
    git(root, "add", "a.txt")
    git(root, "commit", "-q", "-m", "first")
    (root / ".git" / "info" / "exclude").write_text("/worktrees/\n", encoding="utf-8")
    return root


def worktree(root: Path, name: str, unmerged: bool = False) -> Path:
    git(root, "worktree", "add", "-q", "--detach", f"worktrees/{name}", "main")
    folder = root / "worktrees" / name
    if unmerged:
        (folder / "b.txt").write_text("b\n", encoding="utf-8")
        git(folder, "add", "b.txt")
        git(folder, "commit", "-q", "-m", "step")
    return folder


def states(**by_id: str | None):
    return lambda ident: by_id.get(f"i{ident}")


def sweep(root: Path, remover: Remover, state, clock=lambda: 0.0, spaces=None) -> list[str]:
    return queue_retire.retire_worktrees(root, spaces or {}, state, remover, clock)


def test_a_published_item_with_its_head_on_main_is_removed(repo: Path) -> None:
    worktree(repo, "bli-000001-engineer")
    remover = Remover()
    assert sweep(repo, remover, states(i000001=queue_retire.STATE_PUBLISHED)) == ["removed: arch/worktrees/bli-000001-engineer"]
    assert remover.calls[0][-2:] == ["--name", "bli-000001-engineer"] and "--unmerged" not in remover.calls[0] and remover.calls[0][1] == "-I"


def left(lines: list[str], count: int = 1) -> bool:
    return len(lines) == count and all(line.startswith("left alone: ") for line in lines)


def test_an_open_item_before_publish_and_an_unknown_item_are_left_alone(repo: Path) -> None:
    worktree(repo, "bli-000001-engineer")
    worktree(repo, "bli-000002")
    remover = Remover()
    assert left(sweep(repo, remover, states(i000001=queue_retire.STATE_OPEN)), 2) and remover.calls == []


def test_a_published_item_whose_head_is_not_on_main_waits_for_its_close(repo: Path) -> None:
    worktree(repo, "bli-000001", unmerged=True)
    remover = Remover()
    assert left(sweep(repo, remover, states(i000001=queue_retire.STATE_PUBLISHED))) and remover.calls == []


def test_a_finished_item_is_removed_unmerged_when_its_head_is_not_on_main(repo: Path) -> None:
    worktree(repo, "bli-000001", unmerged=True)
    remover = Remover()
    lines   = sweep(repo, remover, states(i000001=queue_retire.STATE_FINISHED))
    assert lines == ["removed: arch/worktrees/bli-000001 (branch not on main, kept)"] and remover.calls[0][-2:] == ["--unmerged", "true"]


def test_a_finished_item_with_its_head_on_main_is_removed_merged(repo: Path) -> None:
    worktree(repo, "bli-000001")
    remover = Remover()
    assert sweep(repo, remover, states(i000001=queue_retire.STATE_FINISHED)) == ["removed: arch/worktrees/bli-000001"] and "--unmerged" not in remover.calls[0]


def test_a_name_without_an_item_id_is_never_touched(repo: Path) -> None:
    worktree(repo, "engineer-2")
    remover = Remover()
    assert left(sweep(repo, remover, lambda ident: queue_retire.STATE_FINISHED)) and remover.calls == []


@pytest.mark.parametrize("name", ["bli-000001-engineer", "bli-000001-engineer-2"])
def test_an_unarchived_engineer_keeps_the_worktree(repo: Path, name: str) -> None:
    worktree(repo, "bli-000001-engineer")
    agent(repo, name)
    remover = Remover()
    assert left(sweep(repo, remover, states(i000001=queue_retire.STATE_FINISHED))) and remover.calls == []


def test_an_item_two_items_share_leaves_its_worktree_alone(repo: Path) -> None:
    worktree(repo, "bli-000001")
    remover = Remover()
    assert left(sweep(repo, remover, lambda ident: None)) and remover.calls == []


def test_retire_item_archives_a_package_in_worktrees(repo: Path) -> None:
    (repo / "worktrees").mkdir(exist_ok=True)
    agent(repo / "worktrees", "bli-000001-engineer")
    calls = Calls()
    assert queue_retire.retire_item_agents("000001", repo, calls) == ["archived: bli-000001-engineer"]
    assert calls.archived() == ["bli-000001-engineer"]


def test_the_budget_counts_from_the_start_of_the_sweep(repo: Path) -> None:
    worktree(repo, "bli-000001")
    remover = Remover()
    lines   = queue_retire.retire_worktrees(repo, {}, states(i000001=queue_retire.STATE_FINISHED), remover, lambda: queue_retire.BUDGET + 5.0, started=0.0)
    assert lines[0].startswith("left to the next sweep: ") and remover.calls == []


def test_an_engineer_package_in_worktrees_keeps_it_until_it_is_archived(repo: Path) -> None:
    worktree(repo, "bli-000001-engineer")
    (repo / "worktrees").joinpath(f"bli-000001-engineer{queue_retire.PACKAGE_SUFFIX}").mkdir()
    assert queue_retire.item_agents("000001", repo, queue_retire.MERGED) == ["bli-000001-engineer"]
    remover = Remover()
    assert left(sweep(repo, remover, states(i000001=queue_retire.STATE_FINISHED)))
    (repo / "worktrees" / f"bli-000001-engineer{queue_retire.PACKAGE_SUFFIX}").rmdir()
    assert remover.calls == [] and sweep(repo, remover, states(i000001=queue_retire.STATE_FINISHED)) == ["removed: arch/worktrees/bli-000001-engineer"]


def test_a_reviewer_package_does_not_keep_the_worktree(repo: Path) -> None:
    worktree(repo, "bli-000001-engineer")
    agent(repo, "bli-000001-code-reviewer")
    assert sweep(repo, Remover(), states(i000001=queue_retire.STATE_FINISHED)) == ["removed: arch/worktrees/bli-000001-engineer"]


@pytest.mark.parametrize(("change", "reason"), [("untracked", "uncommitted"), ("modified", "uncommitted"), ("deleted", "only deletions")])
def test_a_dirty_worktree_needs_the_coordinator(repo: Path, change: str, reason: str) -> None:
    folder = worktree(repo, "bli-000001")
    match change:
        case "untracked": (folder / "new.txt").write_text("n\n", encoding="utf-8")
        case "modified":  (folder / "a.txt").write_text("changed\n", encoding="utf-8")
        case "deleted":   (folder / "a.txt").unlink()
    remover = Remover()
    lines   = sweep(repo, remover, states(i000001=queue_retire.STATE_FINISHED))
    assert len(lines) == 1 and f"{queue_retire.COORDINATOR}: {reason}" in lines[0] and remover.calls == []


def test_a_worktree_holding_an_agents_conversation_needs_the_coordinator(repo: Path) -> None:
    folder = worktree(repo, "bli-000001")
    pkg = f"x{queue_retire.PACKAGE_SUFFIX}"
    (folder / pkg / "conversation").mkdir(parents=True)
    (folder / pkg / "conversation" / "meta.json").write_text("{}", encoding="utf-8")
    remover = Remover()
    lines   = sweep(repo, remover, states(i000001=queue_retire.STATE_FINISHED))
    assert f"{queue_retire.COORDINATOR}: holds an agent's conversation" in lines[0] and remover.calls == []


def test_a_tracked_agent_json_without_a_conversation_does_not_block(repo: Path) -> None:
    folder = worktree(repo, "bli-000001")
    pkg = f"x{queue_retire.PACKAGE_SUFFIX}"
    (folder / pkg).mkdir()
    (folder / pkg / "agent.json").write_text("{}", encoding="utf-8")
    git(folder, "add", f"{pkg}/agent.json")
    git(folder, "commit", "-q", "-m", "agent")
    git(repo, "merge", "-q", "--ff-only", git(folder, "rev-parse", "HEAD"))
    assert sweep(repo, Remover(), states(i000001=queue_retire.STATE_FINISHED)) == ["removed: arch/worktrees/bli-000001"]


def test_conversations_under_build_folders_are_not_looked_for(tmp_path: Path) -> None:
    (tmp_path / "target" / f"x{queue_retire.PACKAGE_SUFFIX}" / "conversation").mkdir(parents=True)
    assert not queue_retire.holds_conversation(tmp_path)


def test_no_removal_starts_after_the_budget(repo: Path) -> None:
    worktree(repo, "bli-000001")
    remover = Remover()
    lines   = sweep(repo, remover, states(i000001=queue_retire.STATE_FINISHED), clock=iter([0.0, queue_retire.BUDGET + 1]).__next__)
    assert lines[0].startswith("left to the next sweep: ") and remover.calls == []


def test_a_sandboxed_run_leaves_it_to_the_host_sweep_and_another_refusal_is_a_line(repo: Path) -> None:
    worktree(repo, "bli-000001")
    assert sweep(repo, Remover(1, queue_retire.SANDBOXED), states(i000001=queue_retire.STATE_FINISHED))[0].startswith("left to the sweep: ")
    assert sweep(repo, Remover(2, "ERROR: no"), states(i000001=queue_retire.STATE_FINISHED)) == ["refused: arch/worktrees/bli-000001: ERROR: no"]


def test_a_repo_of_the_spaces_is_walked_too_and_its_worktrees_are_removed(repo: Path, tmp_path: Path) -> None:
    other = tmp_path / "macs"
    other.mkdir()
    git(other, "init", "-q", "-b", "main")
    git(other, "config", "user.email", "t@example.com")
    git(other, "config", "user.name", "T")
    (other / "a.txt").write_text("a\n", encoding="utf-8")
    git(other, "add", "a.txt")
    git(other, "commit", "-q", "-m", "first")
    (other / ".git" / "info" / "exclude").write_text("/worktrees/\n", encoding="utf-8")
    worktree(other, "bli-000001-engineer")
    remover = Remover()
    assert sweep(repo, remover, states(i000001=queue_retire.STATE_FINISHED), spaces={"macs": other}) == ["removed: macs/worktrees/bli-000001-engineer"]
    assert remover.calls[0][remover.calls[0].index("--repo") + 1] == str(other)


def test_a_repo_with_no_worktrees_or_no_git_gives_no_names(tmp_path: Path) -> None:
    assert queue_retire.worktree_names(tmp_path, subprocess.run) == []
    assert queue_retire.worktree_names(tmp_path, lambda *a, **k: (_ for _ in ()).throw(OSError("x"))) == []


def test_the_head_comparison_that_fails_is_left_alone(repo: Path) -> None:
    folder = worktree(repo, "bli-000001")
    git(repo, "switch", "-q", "-c", "other")
    git(repo, "branch", "-q", "-D", "main")
    assert queue_retire.on_main(folder, repo, subprocess.run) is None
    assert left(sweep(repo, Remover(), states(i000001=queue_retire.STATE_FINISHED)))


def test_the_engineer_outlives_review_test_to_merge_its_branch():
    assert "engineer" not in queue_retire.due_roles(STAGES, ("review-test", "done"))
    assert "engineer" not in queue_retire.due_roles(STAGES, ("build-release", "doing"))
    assert "engineer" in queue_retire.due_roles(STAGES, ("publish", "todo"))
    assert "code-reviewer" in queue_retire.due_roles(STAGES, ("review-test", "done"))


def test_an_agent_in_the_agents_folder_is_found_and_retired(tmp_path: Path) -> None:
    (tmp_path / "agents").mkdir()
    agent(tmp_path / "agents", "bli-164855-engineer")
    assert queue_retire.item_agents("164855", tmp_path) == ["bli-164855-engineer"]
    assert queue_retire.package_path(tmp_path, "bli-164855-engineer") == tmp_path / "agents" / f"bli-164855-engineer{queue_retire.PACKAGE_SUFFIX}"
    assert queue_retire.retire_item_agents("164855", tmp_path, Calls(recipient="")) == ["archived: bli-164855-engineer"]


def test_a_starred_agent_in_the_agents_folder_is_refused(tmp_path: Path) -> None:
    (tmp_path / "agents").mkdir()
    agent(tmp_path / "agents", "bli-164855-engineer", starred=True)
    assert queue_retire.retire_item_agents("164855", tmp_path, Calls()) == ["refused: bli-164855-engineer is starred (unstar it first)"]


def test_package_path_prefers_agents_then_the_root_and_defaults_to_agents(tmp_path: Path) -> None:
    suffix = queue_retire.PACKAGE_SUFFIX
    assert queue_retire.package_path(tmp_path, "x") == tmp_path / "agents" / f"x{suffix}"
    agent(tmp_path, "x")
    assert queue_retire.package_path(tmp_path, "x") == tmp_path / f"x{suffix}"
    (tmp_path / "agents").mkdir()
    agent(tmp_path / "agents", "x")
    assert queue_retire.package_path(tmp_path, "x") == tmp_path / "agents" / f"x{suffix}"


def test_the_remover_is_the_microspaces_own_when_it_has_one(tmp_path: Path) -> None:
    own = tmp_path / queue_retire.REMOVER
    own.parent.mkdir(parents=True)
    own.write_text("", encoding="utf-8")

    assert queue_retire.remover(tmp_path) == own


def test_the_remover_is_the_packages_when_the_microspace_has_none(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # 122608
    package = tmp_path / "package"
    package.mkdir()
    (package / "git-worktree-remove.py").write_text("", encoding="utf-8")
    monkeypatch.setattr(queue_retire, "REMOVER_FOLDERS", (tmp_path / "nowhere", package))
    monkeypatch.setattr(queue_retire, "__file__", str(tmp_path / "elsewhere" / "scripts" / "_queue_retire.py"))

    assert queue_retire.remover(tmp_path / "root") == package / "git-worktree-remove.py"
