import contextlib
import os
import subprocess
from pathlib import Path

import pytest

import _queue_archive as queue_archive
import _queue_retire as queue_retire

DESIGN = "2026-12-22-114857-000001-a-design.md"
OTHER  = "2026-12-22-120000-000002-b-design.md"


def lock() -> contextlib.AbstractContextManager[None]:
    return contextlib.nullcontext()


def item(folder: Path, stamp: str, status: str) -> Path:
    path = folder / f"{stamp}-x.md"
    path.write_text(f"---\nstatus: {status}\ntags: []\n---\n\n# x\n", encoding="utf-8")
    return path


@pytest.fixture
def root(tmp_path: Path) -> Path:
    docs = tmp_path / "docs"
    for folder in ("product-backlog", "designs", "analyses", "reviews", "investigations", "queues"):
        (docs / folder).mkdir(parents=True)
    item(docs / "product-backlog", "20261222000001", "done")
    item(docs / "product-backlog", "20261222000002", "doing")
    (docs / "designs" / DESIGN).write_text("[item](../product-backlog/20261222000001-x.md) [other](../designs/" + OTHER + ") [web](https://x.org/a.md) [top](#top)\n", encoding="utf-8")
    (docs / "designs" / OTHER).write_text("open\n", encoding="utf-8")
    (docs / "ways.md").write_text(f"[d](designs/{DESIGN}#part)\n", encoding="utf-8")
    (tmp_path / "README.md").write_text(f"[d](docs/designs/{DESIGN})\n", encoding="utf-8")
    (tmp_path / ".microspace" / "mail" / "archive").mkdir(parents=True)
    (tmp_path / ".microspace" / "mail" / "archive" / "m.md").write_text(f"[d](../../../docs/designs/{DESIGN})\n", encoding="utf-8")
    return tmp_path


def archiver(backlog: Path, undo: bool = False):
    def run(stamp: str) -> str | None:
        folder = backlog / queue_archive.ARCHIVE
        folder.mkdir(exist_ok=True)
        source, target = (folder, backlog) if undo else (backlog, folder)
        found = next(source.glob(f"{stamp}-*.md"), None)
        if found is None:
            return f"refused: no {stamp}"
        found.rename(target / found.name)
        return None

    return run


def run_pass(root: Path, held=lambda ident: False) -> tuple[list[Path], list[str]]:
    backlog = root / "docs" / "product-backlog"
    return queue_archive.archive_closed(root, backlog, root / "docs" / "queues", lock, archiver(backlog), held)


def test_doc_tokens_read_stamps_ids_and_skip_the_time() -> None:
    states = {"20261222000001": True, "000001": True, "015648": False}
    assert queue_archive.doc_tokens(DESIGN, states) == ["000001"]
    assert queue_archive.doc_tokens("2026-12-06-015648-name.md", states) == ["015648"]
    assert queue_archive.doc_tokens("20261222000001-name.md", states) == ["20261222000001"]
    assert queue_archive.doc_tokens("2026-12-06-name.md", states) == []
    assert queue_archive.doc_tokens("999999-name.md", states) == []


def test_a_shared_six_digit_id_matches_neither_item(tmp_path: Path) -> None:
    folder = tmp_path / "b"
    folder.mkdir()
    item(folder, "20261222000001", "done")
    item(folder, "20261223000001", "done")
    states = queue_archive.item_states(folder)
    assert "000001" not in states and states["20261222000001"] and states["20261223000001"]


def test_closing_moves_the_docs_and_the_file_and_fixes_the_links(root: Path) -> None:
    moved, lines = run_pass(root)
    docs = root / "docs"
    assert lines == []
    assert (docs / "designs" / "z_archive" / DESIGN).is_file() and not (docs / "designs" / DESIGN).exists()
    assert (docs / "product-backlog" / "z_archive" / "20261222000001-x.md").is_file()
    assert (docs / "designs" / OTHER).is_file()
    text = (docs / "designs" / "z_archive" / DESIGN).read_text(encoding="utf-8")
    assert "](../../product-backlog/z_archive/20261222000001-x.md)" in text and f"](../{OTHER})" in text
    assert "https://x.org/a.md" in text and "(#top)" in text
    assert (docs / "ways.md").read_text(encoding="utf-8") == f"[d](designs/z_archive/{DESIGN}#part)\n"
    assert (root / "README.md").read_text(encoding="utf-8") == f"[d](docs/designs/z_archive/{DESIGN})\n"
    assert f"docs/designs/{DESIGN}" in (root / ".microspace" / "mail" / "archive" / "m.md").read_text(encoding="utf-8")
    assert docs / "designs" / DESIGN in moved and docs / "ways.md" in moved


def test_a_second_pass_moves_nothing(root: Path) -> None:
    run_pass(root)
    moved, lines = run_pass(root)
    assert moved == [] and lines == []


def test_an_item_with_an_agent_left_keeps_its_file_but_its_docs_move(root: Path) -> None:
    moved, lines = run_pass(root, held=lambda ident: True)
    assert (root / "docs" / "designs" / "z_archive" / DESIGN).is_file()
    assert (root / "docs" / "product-backlog" / "20261222000001-x.md").is_file()
    assert any("still has an agent" in line for line in lines)


def test_a_doc_naming_an_open_item_stays(root: Path) -> None:
    both = root / "docs" / "analyses" / "000001-000002-both.md"
    both.write_text("x\n", encoding="utf-8")
    run_pass(root)
    assert both.is_file()


def test_a_target_that_exists_is_refused_and_the_source_stays(root: Path) -> None:
    (root / "docs" / "designs" / "z_archive").mkdir()
    (root / "docs" / "designs" / "z_archive" / DESIGN).write_text("other\n", encoding="utf-8")
    _, lines = run_pass(root)
    assert any(line.startswith("refused") for line in lines)
    assert (root / "docs" / "designs" / DESIGN).is_file()
    assert (root / "docs" / "designs" / "z_archive" / DESIGN).read_text(encoding="utf-8") == "other\n"


def test_a_sandbox_refusal_is_left_to_the_sweep(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(src: object, dst: object) -> None:
        raise PermissionError(1, "Operation not permitted")

    monkeypatch.setattr(queue_archive.os, "link", refuse)
    _, lines = run_pass(root)
    assert any(queue_archive.LEFT_TO_HOST in line for line in lines)
    assert (root / "docs" / "designs" / DESIGN).is_file()


def test_another_failure_to_move_is_refused(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(queue_archive.os, "link", lambda src, dst: (_ for _ in ()).throw(OSError("disk")))
    _, lines = run_pass(root)
    assert any(line.startswith("refused") and "disk" in line for line in lines)


def test_a_failed_unlink_puts_the_copy_back(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    source, target = root / "docs" / "ways.md", root / "docs" / "z" / "ways.md"
    monkeypatch.setattr(Path, "unlink", lambda self, missing_ok=False: (_ for _ in ()).throw(OSError("busy")) if self == source else None)
    assert "busy" in (queue_archive.move(source, target) or "")


def test_a_file_changed_while_read_is_skipped(root: Path) -> None:
    design = root / "docs" / "designs" / "z_archive" / DESIGN

    @contextlib.contextmanager
    def racing():
        design.write_text("changed\n", encoding="utf-8")
        yield

    moved, lines = queue_archive.archive_closed(root, root / "docs" / "product-backlog", root / "docs" / "queues", racing, archiver(root / "docs" / "product-backlog"))
    assert any("changed while read" in line for line in lines)
    assert design.read_text(encoding="utf-8") == "changed\n"


def test_a_refused_write_is_a_line(root: Path) -> None:
    @contextlib.contextmanager
    def broken():
        raise RuntimeError("no lock")
        yield

    _, lines = queue_archive.archive_closed(root, root / "docs" / "product-backlog", root / "docs" / "queues", broken, archiver(root / "docs" / "product-backlog"))
    assert any("no lock" in line for line in lines)


def test_an_archive_file_failure_is_reported(root: Path) -> None:
    backlog = root / "docs" / "product-backlog"
    _, lines = queue_archive.archive_closed(root, backlog, root / "docs" / "queues", lock, lambda stamp: "refused: no")
    assert "refused: no" in lines


def test_owed_list_is_a_record_and_a_pass_clears_what_it_archived(root: Path) -> None:
    out = root / "docs" / "queues"
    queue_archive.add_owed(out, "000001")
    queue_archive.add_owed(out, "000001")
    queue_archive.add_owed(out, "000002")
    assert queue_archive.owed(out) == ["000001", "000002"]
    queue_archive.add_owed(out, "999999")
    run_pass(root, held=lambda ident: True)
    assert queue_archive.owed(out) == ["000001"]  # still closed and in the backlog: owed until its agents are gone; an open or unknown id is struck off
    run_pass(root)
    assert queue_archive.owed(out) == []
    queue_archive.write_owed(out, [])
    assert queue_archive.owed(out) == []
    (out / queue_archive.OWED_FILE).write_text("{", encoding="utf-8")
    assert queue_archive.owed(out) == []
    (out / queue_archive.OWED_FILE).write_text('{"a": 1}', encoding="utf-8")
    assert queue_archive.owed(out) == []


def test_status_of_reads_the_front_matter(tmp_path: Path) -> None:
    assert queue_archive.status_of(tmp_path / "none.md") == ""
    plain = tmp_path / "plain.md"
    plain.write_text("no front matter\n", encoding="utf-8")
    assert queue_archive.status_of(plain) == ""
    open_ended = tmp_path / "open.md"
    open_ended.write_text("---\nstatus: done\n", encoding="utf-8")
    assert queue_archive.status_of(open_ended) == "done"
    ended = tmp_path / "ended.md"
    ended.write_text("---\npriority: low\n---\nstatus: done\n", encoding="utf-8")
    assert queue_archive.status_of(ended) == ""


def test_restore_puts_the_file_the_docs_and_the_links_back(root: Path) -> None:
    run_pass(root)
    backlog = root / "docs" / "product-backlog"
    seen: list[tuple[str, str]] = []
    moved, lines = queue_archive.restore(root, backlog, root / "docs" / "queues", lock, "000001", "doing", lambda ident: archiver(backlog, undo=True)("20261222000001"), lambda ident, status: seen.append((ident, status)))
    docs = root / "docs"
    assert lines == [] and seen == [("000001", "doing")]
    assert (docs / "designs" / DESIGN).is_file() and (backlog / "20261222000001-x.md").is_file()
    assert "](../product-backlog/20261222000001-x.md)" in (docs / "designs" / DESIGN).read_text(encoding="utf-8")
    assert (docs / "ways.md").read_text(encoding="utf-8") == f"[d](designs/{DESIGN}#part)\n"
    assert moved


def test_restore_stops_when_the_file_will_not_come_back(root: Path) -> None:
    moved, lines = queue_archive.restore(root, root / "docs" / "product-backlog", root / "docs" / "queues", lock, "000001", "doing", lambda ident: "refused: no", lambda ident, status: None)
    assert moved == [] and lines == ["refused: no"]


class Script:
    def __init__(self, out: str = "ok     feat/000001-a: deleted local and origin\n", code: int = 0, listed: str = "main\nfeat/000001-a\nfix/other\nfeat/000002-b\n") -> None:
        self.out, self.code, self.listed = out, code, listed
        self.seen: list[list[str]] = []

    def __call__(self, argv, **kwargs):
        self.seen.append(argv)
        if argv[0] == "git":
            return subprocess.CompletedProcess(argv, 0, self.listed, "")
        return subprocess.CompletedProcess(argv, self.code, self.out, "")


@pytest.fixture
def installed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    script = tmp_path / "git-branch-delete.py"
    script.write_text("", encoding="utf-8")
    monkeypatch.setattr(queue_retire, "BRANCH_DELETE", script)
    return script


def test_a_stray_branch_goes_to_the_branch_delete_script_with_origin_from_the_host(installed: Path) -> None:
    run   = Script()
    lines = queue_retire.retire_branches([Path("/r")], {"000001"}, True, run)
    assert lines == ["deleted: r branch feat/000001-a: deleted local and origin"]
    script = run.seen[-1]
    assert script[2:] == [str(installed), "--branches", '["feat/000001-a"]', "--remote", "true"]
    assert "000002" not in " ".join(script) and "other" not in " ".join(script)


def test_a_sandboxed_close_asks_the_script_for_local_only(installed: Path) -> None:
    run = Script()
    queue_retire.retire_branches([Path("/r")], {"000001"}, False, run)
    assert run.seen[-1][-2:] == ["--remote", "false"]


def test_a_branch_the_script_refuses_is_kept_and_listed(installed: Path) -> None:
    lines = queue_retire.retire_branches([Path("/r")], {"000001"}, True, Script("REFUSED feat/000001-a: not landed: abc has commits that are not in main\n", 1))
    assert lines == ["kept: r branch feat/000001-a: not landed: abc has commits that are not in main"]


def test_a_script_that_says_nothing_keeps_the_branch(installed: Path) -> None:
    assert queue_retire.retire_branches([Path("/r")], {"000001"}, True, Script("", 2)) == ["kept: r branch feat/000001-a (exit 2)"]


def test_no_branch_of_a_closed_item_means_no_script_run(installed: Path) -> None:
    run = Script(listed="main\nfix/other\n")
    assert queue_retire.retire_branches([Path("/r")], {"000001"}, True, run) == []
    assert all(argv[0] == "git" for argv in run.seen)


def test_a_missing_script_keeps_the_branch(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(queue_retire, "BRANCH_DELETE", tmp_path / "none.py")
    assert queue_retire.retire_branches([Path("/r")], {"000001"}, True, Script()) == ["kept: r branch feat/000001-a (the git-branch-delete script is not installed)"]


def test_a_git_that_will_not_run_is_skipped() -> None:
    def broken(argv, **kwargs):
        raise OSError("no git")

    assert queue_retire.retire_branches([Path("/r")], {"000001"}, True, broken) == []
    assert queue_retire.retire_branches([Path("/r")], {"000001"}, True, lambda argv, **kw: subprocess.CompletedProcess(argv, 1, "", "")) == []


def test_a_script_that_will_not_run_is_refused(installed: Path) -> None:
    def flaky(argv, **kwargs):
        if argv[0] == "git":
            return subprocess.CompletedProcess(argv, 0, "feat/000001-a\n", "")
        raise OSError("gone")

    assert queue_retire.retire_branches([Path("/r")], {"000001"}, True, flaky) == ["refused: r branch feat/000001-a: gone"]


def test_a_link_that_did_not_move_is_left_as_written(root: Path) -> None:
    (root / "docs" / "plain.md").write_text("[a](./ways.md) [b](designs/) [c](../README.md)\n", encoding="utf-8")
    run_pass(root)
    assert (root / "docs" / "plain.md").read_text(encoding="utf-8") == "[a](./ways.md) [b](designs/) [c](../README.md)\n"


def test_nothing_moved_means_no_scan(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    run_pass(root)
    monkeypatch.setattr(queue_archive, "link_files", lambda root: (_ for _ in ()).throw(AssertionError("scanned")))
    assert run_pass(root) == ([], [])


def test_many_items_closed_together_share_one_scan(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    item(root / "docs" / "product-backlog", "20261222000003", "done")
    (root / "docs" / "analyses" / "2026-12-22-000003-c-analysis.md").write_text("x\n", encoding="utf-8")
    scans: list[Path] = []
    real = queue_archive.link_files
    monkeypatch.setattr(queue_archive, "link_files", lambda found: scans.append(found) or real(found))
    run_pass(root)
    assert len(scans) == 1
    assert (root / "docs" / "analyses" / "z_archive" / "2026-12-22-000003-c-analysis.md").is_file()


def test_the_close_path_archives_only_the_owed_ids(root: Path) -> None:
    item(root / "docs" / "product-backlog", "20261222000003", "done")
    (root / "docs" / "analyses" / "2026-12-22-000003-c-analysis.md").write_text("x\n", encoding="utf-8")
    backlog = root / "docs" / "product-backlog"
    queue_archive.archive_closed(root, backlog, root / "docs" / "queues", lock, archiver(backlog), only={"000003"})
    assert (root / "docs" / "analyses" / "z_archive" / "2026-12-22-000003-c-analysis.md").is_file()
    assert (root / "docs" / "designs" / DESIGN).is_file() and (backlog / "20261222000001-x.md").is_file()
    assert (backlog / "z_archive" / "20261222000003-x.md").is_file()


def test_an_item_closed_long_ago_is_still_reached(root: Path) -> None:
    for path in (root / "docs").rglob("*.md"):
        os.utime(path, (1_000_000, 1_000_000))
    moved, lines = run_pass(root)
    assert lines == [] and (root / "docs" / "designs" / "z_archive" / DESIGN).is_file()


def test_a_pass_straight_after_a_restore_moves_nothing(root: Path) -> None:
    run_pass(root)
    backlog = root / "docs" / "product-backlog"

    def reopen(ident: str, status: str) -> None:
        path = next(backlog.glob(f"????????{ident}-*.md"))
        path.write_text(path.read_text(encoding="utf-8").replace("status: done", f"status: {status}"), encoding="utf-8")

    queue_archive.restore(root, backlog, root / "docs" / "queues", lock, "000001", "doing", lambda ident: archiver(backlog, undo=True)("20261222000001"), reopen)
    assert run_pass(root) == ([], [])
    assert (backlog / "20261222000001-x.md").is_file() and (root / "docs" / "designs" / DESIGN).is_file()


def test_the_mail_archive_is_never_touched(root: Path) -> None:
    mail  = root / ".microspace" / "mail" / "archive" / "m.md"
    first = mail.read_text(encoding="utf-8")
    run_pass(root)
    backlog = root / "docs" / "product-backlog"
    queue_archive.restore(root, backlog, root / "docs" / "queues", lock, "000001", "doing", lambda ident: archiver(backlog, undo=True)("20261222000001"), lambda ident, status: None)
    assert mail.read_text(encoding="utf-8") == first


def test_an_archived_file_whose_links_broke_on_the_way_down_is_repaired(root: Path) -> None:
    backlog = root / "docs" / "product-backlog"
    (backlog / "z_archive").mkdir()
    old = backlog / "z_archive" / "20261222000009-old.md"
    old.write_text(f"---\nstatus: done\n---\n[d](../designs/{OTHER}) [ok](../../designs/{OTHER}) [gone](../nowhere.md) [web](https://x.org/a.md)\n", encoding="utf-8")
    _, lines = queue_archive.archive_closed(root, backlog, root / "docs" / "queues", lock, archiver(backlog), repair=True)
    text = old.read_text(encoding="utf-8")
    assert f"[d](../../designs/{OTHER})" in text and f"[ok](../../designs/{OTHER})" in text
    assert "[gone](../nowhere.md)" in text and "https://x.org/a.md" in text
    assert lines == []


def test_a_repair_follows_a_doc_that_moved_in_the_same_pass(root: Path) -> None:
    backlog = root / "docs" / "product-backlog"
    (backlog / "z_archive").mkdir()
    old = backlog / "z_archive" / "20261222000009-old.md"
    old.write_text(f"[d](../designs/{DESIGN})\n", encoding="utf-8")
    queue_archive.archive_closed(root, backlog, root / "docs" / "queues", lock, archiver(backlog), repair=True)
    assert old.read_text(encoding="utf-8") == f"[d](../../designs/z_archive/{DESIGN})\n"


def test_only_what_needs_a_person_is_a_problem(tmp_path: Path) -> None:
    lines = ["deleted: r branch x", "left to the sweep: a.md", "kept: b", "skipped: c", "refused: d", "archive: failed: e", "x: needs the coordinator: dirty"]
    assert queue_archive.problems(lines) == ["kept: b", "skipped: c", "refused: d", "archive: failed: e", "x: needs the coordinator: dirty"]
    queue_archive.add_problems(tmp_path, [])
    assert queue_archive.read_problems(tmp_path) == []
    queue_archive.add_problems(tmp_path, ["kept: b"])
    queue_archive.add_problems(tmp_path, ["kept: b", "refused: d"])
    assert queue_archive.read_problems(tmp_path) == ["kept: b", "refused: d"]
    (tmp_path / queue_archive.PROBLEMS_FILE).write_text('{"a": 1}', encoding="utf-8")
    assert queue_archive.read_problems(tmp_path) == []
    (tmp_path / queue_archive.PROBLEMS_FILE).write_text("{", encoding="utf-8")
    assert queue_archive.read_problems(tmp_path) == []


def test_restore_fixes_the_links_of_the_item_file_itself(root: Path) -> None:
    backlog = root / "docs" / "product-backlog"
    (backlog / "20261222000001-x.md").write_text(f"---\nstatus: done\n---\n[d](../designs/{DESIGN})\n", encoding="utf-8")
    run_pass(root)
    assert f"](../../designs/z_archive/{DESIGN})" in (backlog / "z_archive" / "20261222000001-x.md").read_text(encoding="utf-8")
    moved, lines = queue_archive.restore(root, backlog, root / "docs" / "queues", lock, "000001", "doing", lambda ident: archiver(backlog, undo=True)("20261222000001"), lambda ident, status: None)
    assert lines == [] and backlog / "20261222000001-x.md" in moved
    assert f"](../designs/{DESIGN})" in (backlog / "20261222000001-x.md").read_text(encoding="utf-8")


def test_the_branch_script_is_pointed_at_the_repo_and_never_at_the_callers_cwd(installed: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MICA_CWD", "/arch/worktrees/bli-1")
    monkeypatch.setenv("MICA_MICROSPACE_ROOT", "/arch")
    envs: list[dict[str, str]] = []

    def run(argv, **kwargs):
        if argv[0] != "git":
            envs.append(kwargs["env"])
        return Script()(argv, **kwargs)

    queue_retire.retire_branches([Path("/r")], {"000001"}, True, run)
    [env] = envs
    assert env["MICA_MICROSPACE_ROOT"] == "/r" and "MICA_CWD" not in env


def test_an_archived_item_takes_its_send_back_mark_and_a_kept_one_keeps_it_034639(root: Path) -> None:
    item(root / "docs" / "product-backlog", "20261222000003", "done")
    folder = root / "docs" / "queues" / queue_archive.SENT_BACK
    folder.mkdir()
    for ident in ("000001", "000002", "000003"):
        (folder / ident).write_text("2026-12-30T15:00:00+11:00 closed\n", encoding="utf-8")
    run_pass(root, held=lambda ident: ident == "000003")
    assert sorted(path.name for path in folder.iterdir()) == ["000002", "000003"]
