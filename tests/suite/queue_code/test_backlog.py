"""
Tests for backlog.py.
"""

import shutil
import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib        import Path
from types          import SimpleNamespace

import pytest


SCRIPT = Path(__file__).parent.parent.parent.parent / "release" / "user" / "local-reported-scripts" / "_backlog.py"
spec   = spec_from_file_location("arch_backlog", SCRIPT)
assert spec is not None and spec.loader is not None
backlog = module_from_spec(spec)
sys.modules["arch_backlog"] = backlog
spec.loader.exec_module(backlog)


def write_item(folder: Path, stamp: str, title: str, tags: str, status: str = "todo", priority: str = "high", plan: tuple[str, ...] = ()) -> None:
    body = f"---\ncreated: x\nstatus: {status}\npriority: {priority}\ntags: [{tags}]\n---\n\n# {title}\n\n\n## Request\n\n- not a plan line\n"
    if plan:
        body += "\n\n## Plan\n\n" + "\n".join(f"- {line}" for line in plan) + "\n"
    (folder / f"{stamp}-slug.md").write_text(body, encoding="utf-8")


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    write_item(tmp_path, "20261203000001", "Alpha", "bug, arch, now, design-done, code-doing, review-todo, test-todo, release-todo", plan=("2026-12-03: first", "2026-12-03 10:00+08:00: " + "x" * 100))
    write_item(tmp_path, "20261203000002", "Beta | pipe", "enh, macs, next, pause", priority="medium")
    write_item(tmp_path, "20261203000003", "Gamma", "imp, miha", priority="top", status="waiting")
    write_item(tmp_path, "20261203000004", "Delta", "imp, now, design-done, code-done, review-done, test-done, release-done", priority="top")
    write_item(tmp_path, "20261203000005", "Eps", "job, now", status="done", priority="low")
    write_item(tmp_path, "20261201000007", "Early", "job, later", priority="none", status="dropped")
    (tmp_path / "_index.md").write_text("# index\n", encoding="utf-8")
    return tmp_path


def run(folder: Path, capsys: pytest.CaptureFixture[str], *args: str) -> str:
    assert backlog.main([*args, "--backlog", str(folder)]) == 0
    return capsys.readouterr().out


def ids(out: str) -> list[str]:
    return [line.split("]")[0].split("[")[1] for line in out.splitlines()[2:] if line.startswith("| [")]


def test_order_tags_from_shuffled() -> None:
    shuffled = ["untried", "release-todo", "now", "code-doing", "macs", "ux", "bug", "pause", "arch", "design-done", "zzz", "ui", "all", "later", "code-doing"]
    assert backlog.order_tags(shuffled) == ["bug", "ux", "ui", "arch", "macs", "all", "now", "later", "pause", "design-done", "code-doing", "release-todo", "untried", "zzz"]


def test_order_tags_other_stage_like_tag_stays_last() -> None:
    assert backlog.order_tags(["design-x", "now"]) == ["now", "design-x"]


def test_table_open_items_sorted(folder: Path, capsys: pytest.CaptureFixture[str]) -> None:
    out = run(folder, capsys, "table")
    assert out.splitlines()[0] == "| ID | Priority | Status | Paused | Stage | Item | Notes |"
    assert ids(out) == ["000004", "000003", "000001", "000002"]


def test_table_all_includes_closed(folder: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert ids(run(folder, capsys, "table", "--all")) == ["000004", "000003", "000001", "000002", "000005", "000007"]


def test_table_filters(folder: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert ids(run(folder, capsys, "table", "--priority", "medium")) == ["000002"]
    assert ids(run(folder, capsys, "table", "--tag", "miha")) == ["000003"]
    assert ids(run(folder, capsys, "table", "--priority", "medium", "--tag", "miha")) == []


def test_table_by_id_ignores_status_keeps_given_order(folder: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert ids(run(folder, capsys, "table", "000005", "20261203000002")) == ["000005", "000002"]


def test_table_status_filter(folder: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert ids(run(folder, capsys, "table", "--status", "waiting")) == ["000003"]
    assert ids(run(folder, capsys, "table", "--status", "waiting", "000002", "000003")) == ["000003"]


def test_table_out_writes_page_and_renders(folder: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    calls: list[list[str]] = []
    monkeypatch.setattr(backlog.subprocess, "run", lambda command, check: calls.append(command))
    page = folder.parent / "page.md"
    out  = run(folder, capsys, "table", "--status", "waiting", "--out", str(page), "--title", "Waiting items")
    text = page.read_text(encoding="utf-8")
    assert text.startswith("# Waiting items\n\n- Made by `scripts/backlog.py table` (status waiting), as of ")
    assert f"[000003]({folder.name}/20261203000003-slug.md)" in text
    assert [call[:2] for call in calls] == [["markdown-tools", "format"], ["markdown-tools", "convert"]]
    assert calls[1][-3:] == ["-o", str(page.with_suffix(".html")), "-k"]
    assert out.startswith("wrote ")


def test_table_out_with_no_filters_says_open_items(folder: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(backlog.subprocess, "run", lambda command, check: None)
    page = folder / "sub" / "page.md"
    page.parent.mkdir()
    run(folder, capsys, "table", "--out", str(page))
    text = page.read_text(encoding="utf-8")
    assert "(open items)" in text and text.startswith("# Backlog items")
    assert "(../20261203000004-slug.md)" in text


def test_table_cells(folder: Path, capsys: pytest.CaptureFixture[str]) -> None:
    rows = {line.split("]")[0]: line for line in run(folder, capsys, "table").splitlines()[2:]}
    alpha = rows["| [000001"]
    assert "[000001]($/docs/product-backlog/20261203000001-slug.md)" in alpha
    assert "| code-doing |" in alpha
    assert "x" * 79 + "…" in alpha and "x" * 80 not in alpha
    assert "10:00" not in alpha
    assert backlog.DATE_CUT.sub("", "2026-12-03 10:19+08:00 (arch/x): y") == "(arch/x): y"
    assert backlog.DATE_CUT.sub("", "2026-12-03: z") == "z"
    assert "| paused |" in rows["| [000002"]
    assert "Beta \\| pipe" in rows["| [000002"]
    assert "| released |" in rows["| [000004"]
    assert "| waiting |" in rows["| [000003"]


def test_stage_blank_without_tags_and_partial() -> None:
    path = Path("20261203000009-x.md")
    bare = backlog.Item(path, "todo", "none", ("now",), "t", ())
    done = backlog.Item(path, "todo", "none", ("install-done", "needs-human"), "t", ())
    assert bare.stage == "" and done.stage == "install done"
    assert backlog.Item(path, "todo", "none", ("now", "design-done", "code-todo"), "t", ()).stage == "code-todo"
    assert backlog.Item(path, "todo", "none", ("review-code-doing",), "t", ()).stage == "review-code doing"


def test_in_stage_matches_stem_or_stem_and_state() -> None:
    path   = Path("20261203000001-x.md")
    queued = backlog.Item(path, "todo", "none", ("bug", "review-code-doing"), "t", ())
    assert queued.in_stage(None) and queued.in_stage("review-code") and queued.in_stage("review-code-doing")
    assert not queued.in_stage("code") and not queued.in_stage("review-code-todo")
    assert backlog.Item(path, "todo", "none", ("bug",), "t", ()).in_stage(None)
    assert not backlog.Item(path, "todo", "none", ("bug",), "t", ()).in_stage("code")
    waiting = backlog.Item(path, "todo", "none", ("bug", "review-design-done", "needs-human"), "t", ())
    assert waiting.in_stage("review-design") and waiting.in_stage("review-design-done") and not waiting.in_stage("review-design-todo")


def test_table_stage_filter_and_designed_at_every_stage(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    design = "docs/2026-12-06-x-design.md"
    write_item(tmp_path, "20261203000001", "Early", "bug, review-design-todo", plan=(f"{design} written",))
    write_item(tmp_path, "20261203000002", "Late", "bug, code-doing", plan=(f"{design} written",))
    write_item(tmp_path, "20261203000003", "Unstaged", "bug, now", plan=(f"{design} written",))
    assert ids(run(tmp_path, capsys, "table", "--stage", "code")) == ["000002"]
    assert ids(run(tmp_path, capsys, "table", "--stage", "review-design-todo")) == ["000001"]
    assert "review-design todo" in run(tmp_path, capsys, "table", "--stage", "review-design")
    out = run(tmp_path, capsys, "designed")
    assert "Early" in out and "Late" in out and "Unstaged" in out
    assert ids(run(tmp_path, capsys, "designed", "--stage", "code")) == ["000002"]


def test_immediate_priority_sorts_first(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    write_item(tmp_path, "20261203000001", "Top", "bug", priority="top")
    write_item(tmp_path, "20261203000002", "Now", "bug", priority="immediate")
    assert ids(run(tmp_path, capsys, "table")) == ["000002", "000001"]
    assert ids(run(tmp_path, capsys, "table", "--priority", "immediate")) == ["000002"]


def test_no_items(folder: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(folder, capsys, "table", "--tag", "nothing").strip() == "no items"


def test_item_without_front_matter_or_plan(tmp_path: Path) -> None:
    (tmp_path / "20261203000001-x.md").write_text("plain\n", encoding="utf-8")
    item = backlog.Item.from_path(tmp_path / "20261203000001-x.md")
    assert (item.title, item.status, item.priority, item.tags, item.notes) == ("20261203000001-x", "", "none", (), "")


@pytest.fixture
def fake(folder: Path, tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch) -> dict[str, object]:
    tools = tmp_path_factory.mktemp("bin")
    log   = tools / "log"
    exe   = tools / "pbl-tools"
    exe.write_text('#!/bin/sh\nif [ -n "$FAKE_FAIL" ]; then echo broke >&2; exit 1; fi\necho "$@" >> "' + str(log) + '"\n', encoding="utf-8")
    exe.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tools}:/usr/bin:/bin")
    return {"log": log}


def calls(fake: dict[str, object]) -> list[str]:
    log = fake["log"]
    assert isinstance(log, Path)
    return [line.split("--id ")[1] for line in log.read_text(encoding="utf-8").splitlines()] if log.exists() else []


def test_table_names_unmatched_ids(folder: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert backlog.main(["table", "000001", "999999", "888888", "--backlog", str(folder)]) == 1
    captured = capsys.readouterr()
    assert captured.out == "" and captured.err == "backlog.py: no item 999999\nno item 888888\n"


def test_notes_drop_link_targets_before_the_cut(tmp_path: Path) -> None:
    plan = "2026-12-03: see [docs/a-design.md](../2026-12-03-a-design.md) and more words to push the link across the cut-off point of eighty characters"
    write_item(tmp_path, "20261203000001", "L", "bug", plan=(plan,))
    notes = backlog.Item.from_path(tmp_path / "20261203000001-slug.md").notes
    assert notes.startswith("see docs/a-design.md and more words") and "](" not in notes and len(notes) <= 80


DESIGNS = {
    "000101": ("bug, code-doing", ("filed", "design docs/2026-12-01-a-design.md; review: passed")),
    "000102": ("bug, design-done", ("design: docs/2026-12-01-b-design.md, review: fixes asked",)),
    "000103": ("bug", ("see (docs/2026-12-01-c-investigation.md) for it", "reviewed, review: passed.")),
    "000104": ("bug, review-design-doing", ("design [d](../2026-12-01-d-design.md) written", "first pass not passed", "passes once its fixes are applied")),
    "000105": ("bug", ("design docs/2026-12-01-e-design.md", "pass words: fixes asked (the pass words)")),
    "000106": ("bug", ("plan docs/plans/2026-12-01-f-design.md", "docs/product-backlog/g-design.md", "docs/2026-12-01-notes.md", "docs/h-design.md.agent")),
    "000107": ("bug", ("design docs/2026-12-01-i-design.md and docs/2026-12-01-i-investigation.md", "i-design only: docs/2026-12-01-i-design.md review: passed", "review: fixes asked")),
    "000108": ("bug", ("design docs/2026-12-01-j-design.md review: fixes asked", "docs/2026-12-01-j-design.md again, review: passed", "later note")),
    "000109": ("bug", ("design $/docs/2026-12-01-k-design.md.", "review: passed")),
}


@pytest.fixture
def designs(tmp_path: Path) -> Path:
    for number, (tags, plan) in DESIGNS.items():
        tags = "bug, design-doing" if tags == "bug" else tags
        write_item(tmp_path, f"20261201{number}", f"Item {number}", tags, plan=plan)
    write_item(tmp_path, "20261201000110", "Closed", "bug", status="done", plan=("docs/2026-12-01-z-design.md review: passed",))
    return tmp_path


def reviewed(out: str) -> dict[str, str]:
    cells = [[cell.strip() for cell in line.strip("|").split("|")] for line in out.splitlines()[2:]]
    return {f"{row[0].split(']')[0][1:]} {row[3].split(']')[0][1:]}": row[4] for row in cells}


def test_designed_reads_every_stage_and_each_path_form(designs: Path, capsys: pytest.CaptureFixture[str]) -> None:
    out = run(designs, capsys, "designed")
    assert out.splitlines()[0] == "| ID | Item | Stage | Design | Reviewed |"
    found = reviewed(out)
    assert found["000101 2026-12-01-a-design.md"] == "passed"
    assert "| code doing |" in out
    assert found["000102 2026-12-01-b-design.md"] == "fixes asked"
    assert found["000103 2026-12-01-c-investigation.md"] == "passed"
    assert "000104 2026-12-01-d-design.md" in found
    assert not any(key.startswith(("000106", "000110")) for key in found)


def test_designed_links_each_design(designs: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert "[2026-12-01-b-design.md]($/docs/2026-12-01-b-design.md)" in run(designs, capsys, "designed")


def test_designed_no_false_pass(designs: Path, capsys: pytest.CaptureFixture[str]) -> None:
    found = reviewed(run(designs, capsys, "designed"))
    assert found["000104 2026-12-01-d-design.md"] == "unclear"
    assert found["000105 2026-12-01-e-design.md"] == "unclear"


def test_designed_two_designs_one_item(designs: Path, capsys: pytest.CaptureFixture[str]) -> None:
    found = reviewed(run(designs, capsys, "designed"))
    assert found["000107 2026-12-01-i-design.md"] == "passed"
    assert found["000107 2026-12-01-i-investigation.md"] == "unclear"


def test_designed_latest_marker_counts_and_trailing_dot(designs: Path, capsys: pytest.CaptureFixture[str]) -> None:
    found = reviewed(run(designs, capsys, "designed"))
    assert found["000108 2026-12-01-j-design.md"] == "passed"
    assert found["000109 2026-12-01-k-design.md"] == "passed"


def test_a_code_review_line_is_not_the_design_review(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    write_item(tmp_path, "20261201000111", "M", "bug, design-doing", plan=("docs/2026-12-01-m-design.md review: passed", "arch-5 code review: fixes asked"))
    assert reviewed(run(tmp_path, capsys, "designed"))["000111 2026-12-01-m-design.md"] == "passed"


def test_designed_finds_a_passed_design_at_code_as_on_2026_12_06(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    plan = (
        "design by arch/designer-4, not yet reviewed: [2026-12-06-p-design.md](../2026-12-06-p-design.md)",
        "design review by arch/reviewer-2: [review](../reviews/2026-12-06-p-review.md); review: fixes asked",
        "design re-review by arch/reviewer-2: [review](../reviews/2026-12-06-p-review.md); every finding fixed; review: passed",
    )
    write_item(tmp_path, "20261204154509", "Place", "enh, miha, code-todo", plan=plan)
    assert reviewed(run(tmp_path, capsys, "designed")) == {"154509 2026-12-06-p-design.md": "passed"}


def test_designed_reads_the_designs_folder(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    write_item(tmp_path, "20261206160017", "XDG", "enh, review-design-doing", plan=("design written: [2026-12-06-160017-x-design.md](../designs/2026-12-06-160017-x-design.md). Not yet reviewed", "review: passed"))
    write_item(tmp_path, "20261206083017", "User", "enh, code-todo", plan=("design $/docs/designs/2026-12-06-u-design.md written", "plan docs/plans/2026-12-06-u-design.md"))
    out = run(tmp_path, capsys, "designed")
    assert reviewed(out) == {"160017 designs/2026-12-06-160017-x-design.md": "passed", "083017 designs/2026-12-06-u-design.md": "unclear"}
    assert "($/docs/designs/2026-12-06-160017-x-design.md)" in out


def test_designed_leaves_out_a_review_named_like_a_design(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    write_item(tmp_path, "20261202013924", "Paths", "enh, code-todo", plan=("design docs/2026-12-02-q-design.md", "review docs/2026-12-02-q-design-review.md; review: passed"))
    assert reviewed(run(tmp_path, capsys, "designed")) == {"013924 2026-12-02-q-design.md": "passed"}


def test_designed_marker_mid_line_counts(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    write_item(tmp_path, "20261206023256", "Busy", "enh, code-todo", plan=("design docs/2026-12-06-s-design.md", "review: passed; the human to read (arch/reviewer)"))
    assert reviewed(run(tmp_path, capsys, "designed"))["023256 2026-12-06-s-design.md"] == "passed"


def test_an_analysis_review_is_not_the_design_review(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    plan = ("design docs/2026-12-02-t-design.md, not yet reviewed", "analysis reviewed by arch/reviewer-4: docs/reviews/2026-12-06-t-analysis-review.md; review: passed")
    write_item(tmp_path, "20261206073439", "Look", "enh, analyse-done", plan=plan)
    assert reviewed(run(tmp_path, capsys, "designed"))["073439 2026-12-02-t-design.md"] == "unclear"


def test_passed_designs_of_an_item(tmp_path: Path) -> None:
    write_item(tmp_path, "20261206000001", "P", "enh, code-todo", plan=("docs/2026-12-06-a-design.md review: passed", "docs/2026-12-06-b-design.md review: fixes asked"))
    assert backlog.Item.from_path(tmp_path / "20261206000001-slug.md").passed_designs == ["2026-12-06-a-design.md"]


def test_designed_none_found(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    write_item(tmp_path, "20261201000001", "Plain", "bug, design-doing", plan=("nothing",))
    assert run(tmp_path, capsys, "designed").strip() == "no designs"


def test_pbl_tools_failure_is_reported(folder: Path, fake: dict[str, object], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FAKE_FAIL", "1")
    item = backlog.Item.from_path(next(folder.glob("*000001-slug.md")))
    with pytest.raises(backlog.BacklogError, match="pbl-tools failed for 000001: broke"):
        backlog.change_tags(folder, item, add=["x"])


def test_tags_never_go_through_set_with_pbl(folder: Path) -> None:
    item = backlog.Item.from_path(next(folder.glob("*000001-slug.md")))
    with pytest.raises(ValueError, match="change_tags"):
        backlog.set_with_pbl(folder, item, "tags", "x")


@pytest.fixture
def filer(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    tools = tmp_path / "tools"
    tools.mkdir()
    exe = tools / "pbl-tools"
    exe.write_text(
        '#!/bin/sh\n'
        'while [ $# -gt 0 ]; do [ "$1" = --backlog ] && dir="$2"; shift; done\n'
        '[ -n "$FILER_FAIL" ] && exit 1\n'
        's=${FILER_STAMP:-20261211120000}\n'
        'f="$dir/$s-new.md"\n'
        'printf -- "---\\nstatus: todo\\n---\\n\\n# new\\n" > "$f"\n'
        'printf -- "- [[$s-new]]\\n" >> "$dir/_index.md"\n'
        'echo "$f"\n',
        encoding="utf-8",
    )
    exe.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tools}:/usr/bin:/bin")
    return tmp_path / "product-backlog"


def test_filing_moves_the_stamp_on_until_the_short_id_is_free(filer: Path) -> None:
    filer.mkdir()
    (filer / "_index.md").write_text("", encoding="utf-8")
    write_item(filer, "20261210120000", "Old", "bug")
    write_item(filer, "20261210120001", "Older", "bug")
    path = backlog.file_with_pbl(filer, "--title", "new")
    assert path.name == "20261211120002-new.md" and path.exists()
    assert not (filer / "20261211120000-new.md").exists()
    assert "[[20261211120002-new]]" in (filer / "_index.md").read_text(encoding="utf-8")
    assert "20261211120000-new" not in (filer / "_index.md").read_text(encoding="utf-8")


def test_filing_leaves_a_free_stamp_alone_and_reports_a_failure(filer: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    filer.mkdir()
    assert backlog.file_with_pbl(filer).name == "20261211120000-new.md"
    monkeypatch.setenv("FILER_FAIL", "1")
    with pytest.raises(backlog.BacklogError, match="pbl-tools failed to file the item"):
        backlog.file_with_pbl(filer)


def test_a_stamp_past_second_59_rolls_over_into_the_next_minute_and_year(filer: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    filer.mkdir()
    monkeypatch.setenv("FILER_STAMP", "20261231235960")
    path = backlog.file_with_pbl(filer)
    assert path.name == "20270101000000-new.md" and path.exists()
    assert not (filer / "20261231235960-new.md").exists()
    assert (filer / "_index.md").read_text(encoding="utf-8") == "- [[20270101000000-new]]\n"


def test_a_rolled_over_stamp_still_steps_past_a_clash(filer: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    filer.mkdir()
    write_item(filer, "20261212120100", "Old", "bug")
    monkeypatch.setenv("FILER_STAMP", "20261212120060")
    assert backlog.file_with_pbl(filer).name == "20261212120101-new.md"


def test_a_stamp_that_is_no_time_removes_the_file_and_its_index_line(filer: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    filer.mkdir()
    (filer / "_index.md").write_text("- [[20261210120000-keep]]\n", encoding="utf-8")
    monkeypatch.setenv("FILER_STAMP", "20261212126000")
    with pytest.raises(backlog.BacklogError, match="no time"):
        backlog.file_with_pbl(filer)
    assert not list(filer.glob("*-new.md"))
    assert (filer / "_index.md").read_text(encoding="utf-8") == "- [[20261210120000-keep]]\n"


def test_a_clash_with_an_item_of_another_day_counts_and_a_missing_index_is_fine(filer: Path) -> None:
    filer.mkdir()
    write_item(filer, "20261210120000", "Old", "bug")
    assert backlog.file_with_pbl(filer).name == "20261211120001-new.md"


def test_the_real_pbl_tools_stamp_past_second_59_is_filed_under_a_valid_free_stamp(tmp_path: Path) -> None:
    if not shutil.which("pbl-tools"):
        pytest.skip("pbl-tools is not installed")
    folder = tmp_path / "product-backlog"
    folder.mkdir()
    (folder / "_index.md").write_text("", encoding="utf-8")
    write_item(folder, "20991231235959", "Latest", "bug")
    path = backlog.file_with_pbl(folder, "--title", "new")
    assert path.exists() and path.name[:14] == "21000101000000"
    assert len(list(folder.glob("*-new.md"))) == 1


def pbl_says(monkeypatch: pytest.MonkeyPatch, code: int, said: str = "") -> list[list[str]]:
    seen: list[list[str]] = []
    monkeypatch.setattr(backlog.subprocess, "run", lambda argv, **kwargs: seen.append(argv) or SimpleNamespace(returncode=code, stdout="", stderr=said))
    return seen


def test_archiving_an_item_file_goes_through_pbl_tools(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    seen = pbl_says(monkeypatch, 0)
    assert backlog.archive_with_pbl(tmp_path, "20261203000007") is None
    assert backlog.archive_with_pbl(tmp_path, "20261203000007", undo=True) is None
    assert seen == [["pbl-tools", "archive", "--backlog", str(tmp_path), "--id", "20261203000007"], ["pbl-tools", "archive", "--backlog", str(tmp_path), "--id", "20261203000007", "--undo"]]


def test_archiving_refuses_an_item_already_there(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    seen = pbl_says(monkeypatch, 0)
    (tmp_path / "z_archive").mkdir()
    (tmp_path / "z_archive" / "20261203000007-x.md").write_text("x\n", encoding="utf-8")
    (tmp_path / "20261203000008-y.md").write_text("y\n", encoding="utf-8")
    assert "already in z_archive" in (backlog.archive_with_pbl(tmp_path, "20261203000007") or "")
    assert "already in" in (backlog.archive_with_pbl(tmp_path, "20261203000008", undo=True) or "")
    assert seen == []


def test_a_sandboxed_or_failed_archive_is_a_line(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    pbl_says(monkeypatch, 1, "Operation not permitted")
    assert (backlog.archive_with_pbl(tmp_path, "20261203000007") or "").startswith("left to the sweep")
    pbl_says(monkeypatch, 1, "no such item")
    assert backlog.archive_with_pbl(tmp_path, "20261203000007") == "refused: pbl-tools archive 000007: no such item"
