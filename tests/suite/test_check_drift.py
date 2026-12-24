import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent.parent / "scripts" / "check-drift.py"
spec   = importlib.util.spec_from_file_location("check_drift", SCRIPT)
mod    = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def put(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def layout(tmp_path: Path) -> tuple[Path, Path, Path]:
    content, arch, macro = tmp_path / "release", tmp_path / "arch", tmp_path / "macro"
    for base, live in (("arch/roles/a/AGENTS.md", ".microspace/roles/a/AGENTS.md"), ("arch/skills/s/SKILL.md", ".microspace/skills/s/SKILL.md"),
                       ("docs/ways-of-working.md", "docs/ways-of-working.md")):
        put(content / base, "x\n")
        put(arch / live, "x\n")
    for base, live in (("AGENTS.md", "AGENTS.md"), ("roles/coding/AGENTS.md", "roles/coding/AGENTS.md"), ("rules/r.md", "rules/r.md")):
        put(content / base, "x\n")
        put(macro / live, "x\n")
    return content, arch, macro


def test_identical_content_has_no_drift(tmp_path):
    assert mod.drift(*layout(tmp_path)) == []


def test_a_changed_file_is_listed(tmp_path):
    content, arch, macro = layout(tmp_path)
    put(macro / "AGENTS.md", "y\n")
    put(arch / ".microspace" / "roles" / "a" / "AGENTS.md", "y\n")
    assert mod.drift(content, arch, macro) == ["differs:         AGENTS.md", "differs:         arch/roles/a/AGENTS.md"]


def test_files_on_one_side_only_are_listed(tmp_path):
    content, arch, macro = layout(tmp_path)
    put(content / "roles" / "coding" / "new.md", "x\n")
    put(arch / ".microspace" / "skills" / "s" / "other.md", "x\n")
    assert mod.drift(content, arch, macro) == ["only in release: roles/coding/new.md", "only live:       arch/skills/s/other.md"]


def test_gitkeep_is_not_drift(tmp_path):
    content, arch, macro = layout(tmp_path)
    put(arch / ".microspace" / "skills" / ".gitkeep", "")
    assert mod.drift(content, arch, macro) == []


def test_role_memory_is_not_drift(tmp_path):
    content, arch, macro = layout(tmp_path)
    put(arch / ".microspace" / "roles" / "a" / "MEMORY.md", "live\n")
    put(content / "arch" / "roles" / "a" / "MEMORY.md", "old\n")
    assert mod.drift(content, arch, macro) == []


def test_an_unreadable_file_is_listed(tmp_path):
    content, arch, macro = layout(tmp_path)
    locked = macro / "roles" / "coding" / "AGENTS.md"
    locked.chmod(0)
    try:
        assert mod.drift(content, arch, macro) == ["unreadable:      roles/coding/AGENTS.md"]
    finally:
        locked.chmod(0o644)
