import json
import runpy

from dataclasses import dataclass
from pathlib     import Path

import pytest

from conftest import RunScript


STUB = """\
#!/bin/sh
echo "$@" >> "$PBL_LOG"
"""


@dataclass
class World:
    macro: Path

    @property
    def docs(self) -> Path:
        return self.macro / "fx-agents-arch" / "docs"

    def item(self, id6: str, tags: str, stamp: str = "20261206", mine: bool = True) -> None:
        tags = f"{tags}, misk" if mine else tags
        (self.docs / "product-backlog" / f"{stamp}{id6.zfill(6)}-some-title.md").write_text(f"---\nstatus: doing\npriority: top\ntags: [{tags}]\n---\n\n# T\n", encoding="utf-8")

    def controls(self, text: str) -> None:
        (self.docs / "queues").mkdir(exist_ok=True)
        (self.docs / "queues" / "queues.toml").write_text(text, encoding="utf-8")

    @property
    def log(self) -> Path:
        return self.macro.parent / "pbl.log"

    def calls(self) -> list[str]:
        return self.log.read_text(encoding="utf-8").splitlines() if self.log.exists() else []

    def called(self) -> bool:
        return bool(self.calls())

    def plan(self, id6: str = "141721") -> str:
        return next((self.docs / "product-backlog").glob(f"*{id6}-*.md")).read_text(encoding="utf-8")


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    (macro := tmp_path / "macro").mkdir()
    (macro / ".macrospace").mkdir()
    (macro / ".macrospace" / "config.toml").write_text('[queues]\nhome = "fx-agents-arch"\n', encoding="utf-8")
    (macro / "misk").mkdir()
    (docs := macro / "fx-agents-arch" / "docs").mkdir(parents=True)
    (docs / "product-backlog").mkdir()
    (bin_ := tmp_path / "home" / ".local" / "bin").mkdir(parents=True)
    (stub := bin_ / "pbl-tools").write_text(STUB, encoding="utf-8")
    stub.chmod(0o755)
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    (tmp_path / "home" / ".config" / "fx-agents").mkdir(parents=True)
    (tmp_path / "home" / ".config" / "fx-agents" / "macrospace.toml").write_text(f'[build-queue]\nhome = "{macro / ".macrospace"}"\n', encoding="utf-8")
    monkeypatch.setenv("PBL_LOG", str(tmp_path / "pbl.log"))
    monkeypatch.setenv("MICA_MICROSPACE_ROOT", str(macro / "misk"))
    monkeypatch.setenv("MICA_AGENT", "2026-12-06-000538+0800-engineer")
    return World(macro)


def move(run_script: RunScript, item: str = "141721", stage: str = "analyse-doing", note: str = "started") -> int:
    return run_script("stage-move", item=item, stage=stage, note=note)


def test_it_moves_the_item_one_step_with_a_note_from_the_agent(world: World, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    world.item("141721", "imp, arch, analyse-todo")

    assert move(run_script) == 0

    assert any(call.startswith("tags ") and "analyse-doing" in call for call in world.calls())
    assert "misk/engineer: started" in world.plan()
    assert "analyse-doing" in capsys.readouterr().out


def test_the_stage_list_is_the_queue_copys_so_it_knows_human_review_and_regression_031430() -> None:
    names = runpy.run_path(str(Path(__file__).parent.parent.parent / "release" / "user" / "local-reported-scripts" / "stage-move.py"))
    assert names["STAGES"] is names["_queues"].STAGES
    assert "human-review" in names["STAGES"] and "regression" in names["STAGES"]
    for tag in ("human-review-todo", "regression-todo"):
        assert names["stage_of"](Path("item.md"), ["imp", "misk", tag]) == tag


def test_doing_moves_on_to_done(world: World, run_script: RunScript) -> None:
    world.item("141721", "imp, code-doing")

    assert move(run_script, stage="code-done", note="built") == 0
    assert any(call.startswith("tags ") and "code-done" in call for call in world.calls())


@pytest.mark.parametrize(("tags", "stage"), [
    ("analyse-todo",  "analyse-done"),
    ("analyse-doing", "analyse-todo"),
    ("analyse-doing", "analyse-doing"),
    ("analyse-done",  "analyse-doing"),
    ("analyse-todo",  "design-doing"),
    ("analyse-done",  "design-todo"),
    ("code-doing",    "analyse-done"),
    ("code-doing",    "analyse-doing"),
    ("code-doing",    "code-todo"),
    ("code-doing",    "design-todo"),
    ("design-done",   "analyse-todo"),
    ("review-code-doing", "analyse-todo"),
    ("review-code-doing", "code-doing"),
    ("test-doing",    "design-todo"),
    ("test-doing",    "review-code-todo"),
    ("review-code-doing", "code-doing"),
    ("build-test-doing", "review-code-todo"),
    ("build-test-doing", "test-todo"),
    ("build-test-doing", "design-todo"),
    ("build-release-doing", "test-todo"),
    ("build-release-doing", "publish-todo"),
    ("build-doing",   "review-code-todo"),
    ("build-doing",   "test-todo"),
    ("build-doing",   "design-todo"),
])
def test_only_the_next_step_of_the_items_own_stage_or_a_send_back_is_allowed(world: World, run_script: RunScript, tags: str, stage: str) -> None:
    world.item("141721", f"imp, {tags}")

    assert move(run_script, stage=stage) == 1
    assert not world.called()


@pytest.mark.parametrize(("tags", "stage"), [
    ("review-code-doing", "code-todo"),
    ("test-doing",        "code-todo"),
    ("build-test-doing",  "code-todo"),
    ("build-release-doing", "code-todo"),
    ("build-doing",       "code-todo"),
    ("review-code-todo",  "code-todo"),
    ("review-analysis-doing", "analyse-todo"),
    ("review-design-done", "design-todo"),
    ("review-arch-doing", "design-todo"),
    ("review-test-doing",  "build-test-todo"),
    ("publish-doing",      "build-release-todo"),
])
def test_an_item_can_be_sent_back_to_an_earlier_stages_todo(world: World, run_script: RunScript, tags: str, stage: str) -> None:
    world.item("141721", f"imp, {tags}")

    assert move(run_script, stage=stage, note="needs work") == 0
    set_calls = [call.split() for call in world.calls() if "tags" in call.split() and "--set" in call.split()]
    assert any(stage in words and tags not in words for words in set_calls)


@pytest.mark.parametrize(("tags", "stage"), [
    ("review-test-doing", "test-todo"),
    ("publish-doing",     "test-todo"),
])
def test_a_no_build_item_can_be_sent_back_to_test_142039(world: World, run_script: RunScript, tags: str, stage: str) -> None:
    world.item("141721", f"imp, no-build, {tags}")

    assert move(run_script, stage=stage, note="needs work") == 0
    set_calls = [call.split() for call in world.calls() if "tags" in call.split() and "--set" in call.split()]
    assert any(stage in words and tags not in words for words in set_calls)


@pytest.mark.parametrize(("tags", "stage"), [
    ("review-test-doing", "build-test-todo"),
    ("publish-doing",     "build-release-todo"),
])
def test_a_no_build_item_is_refused_a_send_back_to_a_build_stage_142039(world: World, run_script: RunScript, tags: str, stage: str, capsys: pytest.CaptureFixture[str]) -> None:
    world.item("141721", f"imp, no-build, {tags}")

    assert move(run_script, stage=stage, note="needs work") == 1
    assert "test-todo" in capsys.readouterr().err
    assert not world.called()


@pytest.mark.parametrize("stage", ["analyse", "analyse-", "nothing-doing", "analyse-started", "ANALYSE-doing", "--help", "analyse-doing --x", ""])
def test_a_stage_must_be_a_stage_and_a_state(world: World, run_script: RunScript, stage: str) -> None:
    world.item("141721", "analyse-todo")

    assert move(run_script, stage=stage) in (1, 2)
    assert not world.called()


def test_an_item_with_no_stage_tag_is_refused(world: World, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    world.item("141721", "imp, arch")

    assert move(run_script) == 1
    assert "no stage" in capsys.readouterr().err
    assert not world.called()


@pytest.mark.parametrize("item", ["14172", "1417211", "abc123", "../x", "141721.md", " 141721", ""])
def test_the_item_must_be_a_six_digit_id(world: World, run_script: RunScript, item: str) -> None:
    world.item("141721", "analyse-todo")

    assert move(run_script, item=item) in (1, 2)
    assert not world.called()


def test_an_item_of_another_repo_is_refused(world: World, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    world.item("141721", "imp, arch, analyse-todo", mine=False)

    assert move(run_script) == 1
    assert "not yours" in capsys.readouterr().err
    assert not world.called()


def test_the_code_comes_from_the_microspaces_mail_address(world: World, run_script: RunScript) -> None:
    world.item("141721", "imp, other, analyse-todo", mine=False)
    (conf := world.macro / "misk" / ".microspace").mkdir()
    (conf / "config.toml").write_text('[mail]\naddress = "other"\n', encoding="utf-8")

    assert move(run_script) == 0
    assert "other/engineer: started" in world.plan()


@pytest.mark.parametrize("config", ["[mail\n", "[mail]\naddress = 3\n"])
def test_a_malformed_microspace_config_is_refused(world: World, run_script: RunScript, config: str, capsys: pytest.CaptureFixture[str]) -> None:
    world.item("141721", "analyse-todo")
    (conf := world.macro / "misk" / ".microspace").mkdir()
    (conf / "config.toml").write_text(config, encoding="utf-8")

    assert move(run_script) == 1
    assert "config.toml" in capsys.readouterr().err
    assert not world.called()


def test_an_unknown_id_is_refused(world: World, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    world.item("141721", "analyse-todo")

    assert move(run_script, item="999999") == 1
    assert "no item 999999" in capsys.readouterr().err
    assert not world.called()


def test_the_same_id_on_two_dates_is_refused(world: World, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    world.item("141721", "analyse-todo", stamp="20261206")
    world.item("141721", "analyse-todo", stamp="20261207")

    assert move(run_script) == 1
    assert "more than one item" in capsys.readouterr().err
    assert not world.called()


def test_an_item_with_unreadable_tags_is_refused(world: World, run_script: RunScript) -> None:
    (world.docs / "product-backlog" / "20261206141721-some-title.md").write_text("no front matter\n", encoding="utf-8")

    assert move(run_script) == 1
    assert not world.called()


def test_a_binary_item_file_is_refused(world: World, run_script: RunScript) -> None:
    (world.docs / "product-backlog" / "20261206141721-some-title.md").write_bytes(b"\xff\xfe\x00")

    assert move(run_script) == 1
    assert not world.called()


@pytest.mark.parametrize("note", ["", "   ", "two\nlines", "tab\there", "x" * 301])
def test_the_note_is_one_short_line(world: World, run_script: RunScript, note: str) -> None:
    world.item("141721", "analyse-todo")

    assert move(run_script, note=note) == 1
    assert not world.called()


def test_a_note_starting_with_a_dash_is_passed_as_text(world: World, run_script: RunScript) -> None:
    world.item("141721", "analyse-todo")

    assert move(run_script, note="-x --flag") == 0
    assert "misk/engineer: -x --flag" in world.plan()


def test_the_agent_name_is_used_whole_when_it_has_no_stamp(world: World, run_script: RunScript, monkeypatch: pytest.MonkeyPatch) -> None:
    world.item("141721", "analyse-todo")
    monkeypatch.setenv("MICA_AGENT", "odd")

    assert move(run_script) == 0
    assert "misk/odd: started" in world.plan()


def test_no_agent_name_is_refused(world: World, run_script: RunScript, monkeypatch: pytest.MonkeyPatch) -> None:
    world.item("141721", "analyse-todo")
    monkeypatch.delenv("MICA_AGENT")

    assert move(run_script) == 1
    assert not world.called()


def test_the_queue_rules_refusing_is_reported_with_their_words(world: World, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    world.item("141721", "analyse-todo")
    world.controls('[limits]\non = true\n\n[analyse]\nopen-for = "none"\nlimit = "0"\n')

    assert move(run_script) == 1
    assert "ERROR: queues: analyse has 0 doing" in capsys.readouterr().err
    assert not world.called()


def test_it_finds_the_macrospace_from_a_deeper_microspace(world: World, run_script: RunScript, monkeypatch: pytest.MonkeyPatch) -> None:
    world.item("141721", "analyse-todo, sub", mine=False)
    (deep := world.macro / "misk" / "sub").mkdir()
    monkeypatch.setenv("MICA_MICROSPACE_ROOT", str(deep))

    assert move(run_script) == 0


def test_no_macrospace_is_refused(world: World, run_script: RunScript, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    alone = Path("/")
    monkeypatch.setenv("MICA_MICROSPACE_ROOT", str(alone))

    assert move(run_script) == 1
    assert "no macrospace" in capsys.readouterr().err


@pytest.mark.parametrize("folder", ["fx-agents-arch", "fx-agents-arch/docs", "fx-agents-arch/docs/product-backlog"])
def test_a_link_in_the_data_path_is_refused(world: World, run_script: RunScript, tmp_path: Path, folder: str, capsys: pytest.CaptureFixture[str]) -> None:
    world.item("141721", "analyse-todo")
    target = world.macro / folder
    (moved := tmp_path / "elsewhere").mkdir()
    target.rename(moved / "x")
    target.symlink_to(moved / "x")

    assert move(run_script) == 1
    assert "not a link" in capsys.readouterr().err
    assert not world.called()


def test_no_backlog_folder_is_refused(world: World, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    (world.docs / "product-backlog").rmdir()

    assert move(run_script) == 1
    assert "no backlog" in capsys.readouterr().err


def test_a_data_path_that_is_a_file_is_refused(world: World, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    (world.docs / "queues").write_text("x", encoding="utf-8")

    assert move(run_script) == 1
    assert "real folder" in capsys.readouterr().err


def test_the_front_matter_names_the_three_arguments() -> None:
    import yaml

    text  = (Path(__file__).parent.parent.parent / "release" / "user" / "local-reported-scripts" / "stage-move.py").read_text(encoding="utf-8")
    front = yaml.safe_load("\n".join(line[2:] for line in text.splitlines()[1:text.splitlines().index("# ---", 1)]))

    assert [arg["name"] for arg in front["args"]] == ["item", "stage", "note"]
    assert all(arg["required"] for arg in front["args"])
    assert "unsandboxed" not in text.split("# ---")[1]


def made_by(world: World) -> str:
    lines = (world.docs / "queues" / "moves.jsonl").read_text(encoding="utf-8").splitlines()
    return json.loads(lines[-1])["by"]


def test_start_moves_the_item_to_doing_in_its_own_stage(world: World, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    world.item("141721", "imp, design-todo")

    assert move(run_script, stage="start", note="starting") == 0

    assert any(call.startswith("tags ") and "design-doing" in call for call in world.calls())
    assert "misk/engineer: starting" in world.plan()
    assert made_by(world) == "stage-move"


@pytest.mark.parametrize("tags", ["build-test-doing", "build-doing"])
def test_an_old_build_target_moves_the_item_to_the_new_stage_name(world: World, run_script: RunScript, tags: str) -> None:
    world.item("141721", f"imp, {tags}")

    assert move(run_script, stage="build-done", note="built abc1234") == 0

    tag_calls = [call.split() for call in world.calls() if call.startswith("tags ")]
    assert any("build-test-done" in words for words in tag_calls)
    assert not any("build-done" in words for words in tag_calls)


def test_pass_moves_the_item_to_done_in_its_own_stage(world: World, run_script: RunScript) -> None:
    world.item("141721", "imp, code-doing")

    assert move(run_script, stage="pass", note="built abc1234") == 0

    assert any(call.startswith("tags ") and "code-done" in call for call in world.calls())
    assert "misk/engineer: built abc1234" in world.plan()


@pytest.mark.parametrize(("tags", "back"), [
    ("review-analysis-doing", "analyse-todo"),
    ("review-design-doing",   "design-todo"),
    ("review-arch-doing",     "design-todo"),
    ("review-code-doing",     "code-todo"),
    ("build-test-doing",      "code-todo"),
    ("build-release-doing",   "code-todo"),
    ("build-doing",           "code-todo"),
    ("test-doing",            "code-todo"),
])
def test_fail_sends_the_item_back_to_the_earlier_todo(world: World, run_script: RunScript, tags: str, back: str) -> None:
    world.item("141721", f"imp, {tags}")

    assert move(run_script, stage="fail", note="needs work") == 0

    assert any(call.startswith("tags ") and back in call.split() for call in world.calls())
    assert made_by(world) == "stage-move"


@pytest.mark.parametrize("tags", ["code-doing", "design-doing", "analyse-doing", "install-doing"])
def test_fail_from_a_stage_with_nothing_to_send_back_to_says_to_use_pass(world: World, run_script: RunScript, tags: str, capsys: pytest.CaptureFixture[str]) -> None:
    world.item("141721", f"imp, {tags}")

    assert move(run_script, stage="fail") == 1

    assert "use pass" in capsys.readouterr().err
    assert not world.called()


@pytest.mark.parametrize(("tags", "word"), [
    ("code-doing", "start"),
    ("code-done",  "start"),
    ("code-todo",  "pass"),
    ("code-done",  "pass"),
    ("review-code-todo", "fail"),
    ("review-code-done", "fail"),
])
def test_a_word_that_does_not_fit_the_items_state_is_refused(world: World, run_script: RunScript, tags: str, word: str, capsys: pytest.CaptureFixture[str]) -> None:
    world.item("141721", f"imp, {tags}")

    assert move(run_script, stage=word) == 1

    assert f"{word} needs it at" in capsys.readouterr().err
    assert not world.called()


def test_a_word_still_needs_the_callers_repo_tag(world: World, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    world.item("141721", "imp, arch, code-todo", mine=False)

    assert move(run_script, stage="start") == 1
    assert "not yours" in capsys.readouterr().err
    assert not world.called()


def test_a_caller_whose_code_is_arch_may_move_any_item(world: World, run_script: RunScript) -> None:
    world.item("141721", "imp, miha, design-todo", mine=False)
    (conf := world.macro / "misk" / ".microspace").mkdir()
    (conf / "config.toml").write_text('[mail]\naddress = "arch"\n', encoding="utf-8")

    assert move(run_script, stage="start", note="designing") == 0
    assert "arch/engineer: designing" in world.plan()


def test_the_old_form_is_still_a_hand_move(world: World, run_script: RunScript) -> None:
    world.item("141721", "imp, analyse-todo")

    assert move(run_script) == 0
    assert made_by(world) == "move"


def test_the_front_matter_names_the_words() -> None:
    text = (Path(__file__).parent.parent.parent / "release" / "user" / "local-reported-scripts" / "stage-move.py").read_text(encoding="utf-8")
    head = text.split("# ---")[1]

    assert all(word in head for word in ("start", "pass", "fail"))


def pull(world: World, stage: str = "code", on: bool = True) -> None:
    world.controls(f'[{stage}]\nopen-for = "none"\npull = {"true" if on else "false"}\n')


def test_next_claims_the_top_item_of_the_callers_repo_for_an_engineer(world: World, run_script: RunScript, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    world.item("141721", "imp, code-todo")
    pull(world)
    monkeypatch.setenv("MICA_AGENT", "2026-12-06-000538+0800-bli-141721-engineer")

    assert move(run_script, item="next", stage="code-doing", note="free") == 0

    assert any(call.startswith("tags ") and "code-doing" in call for call in world.calls())
    assert "claimed by misk/bli-141721-engineer" in world.plan()
    assert made_by(world) == "stage-move"


@pytest.mark.parametrize("agent", ["bli-141721-engineer"])
def test_an_items_engineer_claims_code(world: World, run_script: RunScript, monkeypatch: pytest.MonkeyPatch, agent: str) -> None:
    world.item("141721", "imp, code-todo")
    pull(world)
    monkeypatch.setenv("MICA_AGENT", f"2026-12-06-000538+0800-{agent}")

    assert move(run_script, item="next", stage="code-doing", note="free") == 0
    assert f"claimed by misk/{agent}" in world.plan()


def test_a_reviewer_claims_review_code(world: World, run_script: RunScript, monkeypatch: pytest.MonkeyPatch) -> None:
    world.item("141721", "imp, review-code-todo")
    pull(world, "review-code")
    monkeypatch.setenv("MICA_AGENT", "2026-12-06-000538+0800-bli-141721-code-reviewer")

    assert move(run_script, item="next", stage="review-code-doing", note="free") == 0
    assert any(call.startswith("tags ") and "review-code-doing" in call for call in world.calls())


def test_a_test_reviewer_of_the_pool_claims_review_test(world: World, run_script: RunScript, monkeypatch: pytest.MonkeyPatch) -> None:
    world.item("141721", "imp, review-test-todo")
    pull(world, "review-test")
    monkeypatch.setenv("MICA_AGENT", "2026-12-06-000538+0800-test-reviewer-2")

    assert move(run_script, item="next", stage="review-test-doing", note="free") == 0
    assert any(call.startswith("tags ") and "review-test-doing" in call for call in world.calls())
    assert "claimed by misk/test-reviewer-2" in world.plan()


def test_review_test_is_refused_while_its_pull_is_off(world: World, run_script: RunScript, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    world.item("141721", "imp, review-test-todo")
    pull(world, "review-test", on=False)
    monkeypatch.setenv("MICA_AGENT", "2026-12-06-000538+0800-test-reviewer-2")

    assert move(run_script, item="next", stage="review-test-doing", note="free") == 1
    assert "pull is off" in capsys.readouterr().err


@pytest.mark.parametrize(("agent", "stage"), [
    ("bli-141721-test-reviewer", "review-test-doing"),
    ("test-reviewer", "review-test-doing"),
    ("test-reviewer-2", "code-doing"),
    ("bli-141721-code-reviewer", "code-doing"),
    ("bli-141721-engineer",      "review-code-doing"),
    ("bli-141721-designer",      "code-doing"),
    ("engineer",                 "code-doing"),
    ("engineer-2",               "code-doing"),
    ("reviewer",                 "review-code-doing"),
    ("coord-code",               "code-doing"),
])
def test_a_role_may_claim_only_its_own_stage(world: World, run_script: RunScript, monkeypatch: pytest.MonkeyPatch, agent: str, stage: str, capsys: pytest.CaptureFixture[str]) -> None:
    world.item("141721", "imp, code-todo")
    pull(world)
    monkeypatch.setenv("MICA_AGENT", f"2026-12-06-000538+0800-{agent}")

    assert move(run_script, item="next", stage=stage, note="free") == 1
    assert "may not claim" in capsys.readouterr().err
    assert not world.called()


@pytest.mark.parametrize("stage", ["design-doing", "code-todo", "code-done", "start", "analyse-doing"])
def test_next_claims_only_code_doing_or_review_code_doing(world: World, run_script: RunScript, stage: str) -> None:
    world.item("141721", "imp, code-todo")
    pull(world)

    assert move(run_script, item="next", stage=stage, note="free") == 1
    assert not world.called()


@pytest.fixture
def item_engineer(world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MICA_AGENT", "2026-12-06-000538+0800-bli-141721-engineer")


@pytest.mark.usefixtures("item_engineer")
def test_next_is_refused_while_pull_is_off(world: World, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    world.item("141721", "imp, code-todo")
    pull(world, on=False)

    assert move(run_script, item="next", stage="code-doing", note="free") == 1
    assert "pull is off" in capsys.readouterr().err
    assert not world.called()


@pytest.mark.usefixtures("item_engineer")
def test_next_with_nothing_waiting_says_so(world: World, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    pull(world)

    assert move(run_script, item="next", stage="code-doing", note="free") == 0
    assert capsys.readouterr().out.strip() == "nothing to claim"
    assert not world.called()


def test_lead_eng_claims_code_then_review_code(world: World, run_script: RunScript, monkeypatch: pytest.MonkeyPatch) -> None:
    world.item("141721", "imp, code-todo")
    pull(world)
    monkeypatch.setenv("MICA_AGENT", "2026-12-06-000538+0800-lead-eng")

    assert move(run_script, item="next", stage="code-doing", note="free") == 0
    assert "claimed by misk/lead-eng" in world.plan()


@pytest.mark.usefixtures("item_engineer")
def test_an_items_engineer_does_not_claim_another_items_todo(world: World, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    world.item("141722", "imp, code-todo")
    pull(world)

    assert move(run_script, item="next", stage="code-doing", note="free") == 0
    assert capsys.readouterr().out.startswith("nothing to claim")
    assert not any("code-doing" in call for call in world.calls())


def test_next_skips_an_item_of_another_repo_or_of_several(world: World, run_script: RunScript, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MICA_AGENT", "2026-12-06-000538+0800-lead-eng")
    world.item("141721", "imp, arch, code-todo", mine=False)
    world.item("141722", "imp, arch, code-todo")
    pull(world)

    assert move(run_script, item="next", stage="code-doing", note="free") == 0
    assert not world.called()


@pytest.mark.usefixtures("item_engineer")
def test_next_never_claims_a_held_item(world: World, run_script: RunScript) -> None:
    world.item("141721", "imp, code-todo, needs-human")
    pull(world)

    assert move(run_script, item="next", stage="code-doing", note="free") == 0
    assert not world.called()


@pytest.mark.usefixtures("item_engineer")
def test_next_takes_a_note_like_any_move(world: World, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    pull(world)

    assert move(run_script, item="next", stage="code-doing", note="") == 1
    assert "note is empty" in capsys.readouterr().err
