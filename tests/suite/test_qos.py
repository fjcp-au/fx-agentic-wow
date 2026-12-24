from _qos import HEAVY, PREFIX, under_prefix


def test_a_build_command_gets_the_prefix_in_front() -> None:
    for tool in HEAVY:
        assert under_prefix([tool, "x"]) == [*PREFIX, tool, "x"]


def test_any_other_command_and_an_empty_one_are_unchanged() -> None:
    assert under_prefix(["git", "log"]) == ["git", "log"]
    assert under_prefix([]) == []
