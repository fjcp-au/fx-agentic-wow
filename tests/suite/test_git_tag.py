import pytest

from conftest import Repo, RunScript


@pytest.mark.parametrize("version", ["1.2.3", "v1.2.3"])
def test_tags_with_a_single_v_prefix(repo: Repo, run_script: RunScript, version: str) -> None:
    assert run_script("git-tag", version=version) == 0
    assert repo.git("tag", "--list") == "v1.2.3\n"
    assert repo.git("tag", "--list", "--format=%(contents:subject)", "v1.2.3").strip() == "v1.2.3"


def test_uses_the_given_message(repo: Repo, run_script: RunScript) -> None:
    assert run_script("git-tag", version="1.2.3", message="v1.2.3: the thing") == 0
    assert repo.git("tag", "--list", "--format=%(contents:subject)", "v1.2.3").strip() == "v1.2.3: the thing"


def test_refuses_an_existing_tag(repo: Repo, run_script: RunScript) -> None:
    repo.git("tag", "v1.2.3")

    assert run_script("git-tag", version="1.2.3") != 0
